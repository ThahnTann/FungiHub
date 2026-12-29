"""Đơn hàng mẫu cho 7 ngày gần nhất (phần của Thiện) để trang thống kê có số liệu"""
import random
from datetime import timedelta

from app.domain.catalog import Product
from app.domain.clock import to_vn, utcnow
from app.domain.enums import OrderChannel, OrderStatus, PaymentMethod
from app.domain.order import Order, Payment
from app.domain.receiver import Receiver

# Người nhận và số điện thoại đều là dữ liệu giả
RECEIVERS = [
    ("Khách Mẫu Một", "0900000001", "45 Nguyễn Huệ, Phường 2, TP. Cao Lãnh"),
    ("Khách Mẫu Hai", "0900000002", "12 Lê Lợi, Phường 1, TP. Cao Lãnh"),
    ("Khách Mẫu Ba", "0900000003", "88 Hùng Vương, Sa Đéc"),
    ("Khách Mẫu Bốn", "0900000004", "Ấp 3, xã Mỹ Tân, TP. Cao Lãnh"),
    ("Khách Mẫu Năm", "0900000005", "20 Lý Thường Kiệt, Lấp Vò"),
]


def build_orders(products: list[Product], free_ship_from: int) -> list[Order]:
    rng = random.Random(4211)  # cố định hạt giống: chạy lại vẫn ra đúng bộ đơn này
    variants = [v for p in products for v in p.variants if v.stock >= 10]
    orders = []
    for days_ago in range(6, -1, -1):
        for index in range(rng.randint(4, 7)):
            lines = [(v, rng.randint(1, 2)) for v in rng.sample(variants, rng.randint(1, 3))]
            method = rng.choice([PaymentMethod.COD, PaymentMethod.VIETQR])
            channel = rng.choice([OrderChannel.SHOP, OrderChannel.CHATBOT])
            order = Order.create(lines, Receiver.create(*rng.choice(RECEIVERS)), method, channel, free_ship_from)
            order.payment = Payment(method, order.total)
            order.created_at = utcnow() - timedelta(days=days_ago, minutes=20 + index * 25)
            order.code = f"FH-{to_vn(order.created_at):%Y%m%d}-{order.code[-6:]}"
            _advance(order, days_ago, index)
            orders.append(order)
    return orders


def _advance(order: Order, days_ago: int, index: int) -> None:
    """Đơn cũ đã giao xong (mỗi ngày có một đơn hủy), đơn hôm nay nằm rải ở các trạng thái"""
    if order.payment_method is PaymentMethod.VIETQR:
        order.wait_for_payment(15)
        order.mark_paid("nhanvien")
        order.payment.paid_at = order.created_at + timedelta(minutes=5)
    is_cancelled = days_ago > 0 and index == 3
    steps = index % 4 if days_ago == 0 else 3
    if is_cancelled or steps < 2:  # đơn chưa giao đang giữ hàng trong kho
        for item in order.items:
            item.variant.reserve(item.quantity)
    if is_cancelled:
        order.cancel()
        return
    for step in (order.confirm, order.ship, lambda: order.complete("nhanvien"))[:steps]:
        step()
    if order.status is OrderStatus.DA_GIAO and order.payment_method is PaymentMethod.COD:
        order.payment.paid_at = order.created_at + timedelta(hours=3 if days_ago else 0, minutes=15)
