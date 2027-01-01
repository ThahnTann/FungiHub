"""Thống kê cho trang quản trị (F14)"""
from collections import Counter
from datetime import datetime, time, timedelta

from app.domain.clock import VN_TZ, to_vn, today_vn, utcnow
from app.domain.enums import OrderChannel, OrderStatus, PaymentMethod, PaymentStatus
from app.domain.order import Order
from app.domain.repositories import UnitOfWork
from app.domain.text import format_weight

LOW_STOCK = 10
EXPIRING_DAYS = 2


def start_of_day_utc(days_ago: int) -> datetime:
    """0 giờ sáng (giờ Việt Nam) của ngày cách đây days_ago ngày, đổi ra UTC để so với DB"""
    midnight = datetime.combine(today_vn() - timedelta(days=days_ago), time.min, tzinfo=VN_TZ)
    return (midnight - midnight.utcoffset()).replace(tzinfo=None)


def is_revenue(order: Order) -> bool:
    return order.payment_status is PaymentStatus.DA_THANH_TOAN and order.status is not OrderStatus.DA_HUY


class ReportService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def revenue(self, days: int) -> dict:
        orders = self.uow.orders.list_since(start_of_day_utc(days - 1))
        by_day = {today_vn() - timedelta(days=i): {"SHOP": 0, "CHATBOT": 0} for i in range(days - 1, -1, -1)}
        products: Counter = Counter()
        for order in orders:
            day = to_vn(order.created_at).date()
            if is_revenue(order) and day in by_day:
                by_day[day][order.channel.value] += order.total
            if order.status is not OrderStatus.DA_HUY:
                for item in order.items:
                    products[item.variant.product] += item.quantity
        counted = [o for o in orders if o.status is not OrderStatus.DA_HUY]
        return {
            "days": [{"date": day.isoformat(), "shop": v["SHOP"], "chatbot": v["CHATBOT"]} for day, v in by_day.items()],
            "total": sum(v["SHOP"] + v["CHATBOT"] for v in by_day.values()),
            "order_count": len(counted),
            "chatbot_count": sum(o.channel is OrderChannel.CHATBOT for o in counted),
            "qr_count": sum(o.payment_method is PaymentMethod.VIETQR for o in counted),
            "top_products": [
                {"code": p.code, "name": p.name, "image_url": p.image_url, "quantity": quantity}
                for p, quantity in products.most_common(5)
            ],
        }

    def overview(self) -> dict:
        since_yesterday = self.uow.orders.list_since(start_of_day_utc(1))
        today_start = start_of_day_utc(0)
        today = [o for o in since_yesterday if o.created_at >= today_start]
        yesterday = [o for o in since_yesterday if o.created_at < today_start]
        waiting = [o for o in since_yesterday if o.status is OrderStatus.CHO_THANH_TOAN]
        counts = self.uow.orders.count_by_status()
        return {
            "revenue_today": sum(o.total for o in today if is_revenue(o)),
            "revenue_yesterday": sum(o.total for o in yesterday if is_revenue(o)),
            "orders_today": len(today),
            "orders_yesterday": len(yesterday),
            "waiting_payment": counts.get(OrderStatus.CHO_THANH_TOAN, 0),
            "waiting_soon": sum(o.expires_at <= utcnow() + timedelta(minutes=5) for o in waiting if o.expires_at),
            "to_process": counts.get(OrderStatus.CHO_XU_LY, 0),
            "low_stock": self._low_stock(),
            "expiring": self._expiring(),
        }

    def _low_stock(self) -> list[dict]:
        rows = [
            {"code": p.code, "name": p.name, "image_url": p.image_url, "weight": format_weight(v.weight),
             "stock": v.available()}
            for p in self.uow.products.list_active() for v in p.variants if v.available() <= LOW_STOCK
        ]
        return sorted(rows, key=lambda row: row["stock"])[:6]

    def _expiring(self) -> list[dict]:
        limit = today_vn() + timedelta(days=EXPIRING_DAYS)
        return [
            {"code": p.code, "name": p.name, "weight": format_weight(v.weight), "expiry_date": v.expiry_date.isoformat()}
            for p in self.uow.products.list_active() for v in p.variants if v.stock > 0 and v.expiry_date <= limit
        ]
