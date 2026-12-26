"""Truy vấn giỏ hàng và đơn hàng"""
from datetime import datetime

from sqlalchemy import func, or_, select

from app.domain.cart import Cart
from app.domain.enums import OrderStatus
from app.domain.order import Order
from app.domain.repositories import CartRepository, OrderRepository
from app.infrastructure.repositories.base import SqlRepository


class SqlCartRepository(SqlRepository, CartRepository):
    entity = Cart

    def find(self, session_id: str | None, customer_id: int | None) -> Cart | None:
        if customer_id is not None:
            return self.session.scalar(select(Cart).where(Cart.customer_id == customer_id))
        return self.session.scalar(select(Cart).where(Cart.session_id == session_id))


class SqlOrderRepository(SqlRepository, OrderRepository):
    entity = Order

    def get_by_code(self, code: str) -> Order | None:
        return self.session.scalar(select(Order).where(Order.code == code.upper()))

    def get_by_idempotency_key(self, key: str) -> Order | None:
        return self.session.scalar(select(Order).where(Order.idempotency_key == key))

    def list_overdue(self, now: datetime) -> list[Order]:
        query = select(Order).where(Order.status == OrderStatus.CHO_THANH_TOAN, Order.expires_at <= now)
        return list(self.session.scalars(query))

    def list_by_customer(self, customer_id: int) -> list[Order]:
        query = select(Order).where(Order.customer_id == customer_id).order_by(Order.created_at.desc())
        return list(self.session.scalars(query))

    def search(self, status: OrderStatus | None, keyword: str, page: int, page_size: int) -> tuple[list[Order], int]:
        query = select(Order)
        if status:
            query = query.where(Order.status == status)
        if keyword:
            # autoescape: khách gõ % hay _ thì tìm đúng ký tự đó, không hiểu thành ký tự đại diện của SQL
            query = query.where(or_(
                Order.code.icontains(keyword, autoescape=True),
                Order.phone.contains(keyword, autoescape=True),
                Order.receiver_name.icontains(keyword, autoescape=True),
            ))
        total = self.session.scalar(select(func.count()).select_from(query.subquery()))
        query = query.order_by(Order.created_at.desc(), Order.id).offset((page - 1) * page_size).limit(page_size)
        return list(self.session.scalars(query)), total

    def list_since(self, since: datetime) -> list[Order]:
        return list(self.session.scalars(select(Order).where(Order.created_at >= since)))

    def count_by_status(self) -> dict[OrderStatus, int]:
        rows = self.session.execute(select(Order.status, func.count()).group_by(Order.status))
        return {status: count for status, count in rows}
