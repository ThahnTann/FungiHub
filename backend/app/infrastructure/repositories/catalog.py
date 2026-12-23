"""Truy vấn sản phẩm và gói bán"""
from sqlalchemy import select

from app.domain.cart import CartItem
from app.domain.catalog import Product, ProductVariant
from app.domain.order import OrderItem
from app.domain.repositories import ProductRepository
from app.infrastructure.orm.sales import cart_items, order_items
from app.infrastructure.repositories.base import SqlRepository


class SqlProductRepository(SqlRepository, ProductRepository):
    entity = Product

    def list_active(self) -> list[Product]:
        return list(self.session.scalars(select(Product).where(Product.is_active.is_(True)).order_by(Product.id)))

    def get_by_code(self, code: str) -> Product | None:
        return self.session.scalar(select(Product).where(Product.code == code.upper()))

    def get_variant(self, variant_id: int) -> ProductVariant | None:
        return self.session.get(ProductVariant, variant_id)

    def variant_is_used(self, variant_id: int) -> bool:
        """Gói đã có trong đơn hoặc giỏ thì không được xóa, nếu xóa thì đơn cũ mất thông tin"""
        in_order = select(OrderItem.id).where(order_items.c.variant_id == variant_id).limit(1)
        in_cart = select(CartItem.id).where(cart_items.c.variant_id == variant_id).limit(1)
        return self.session.scalar(in_order) is not None or self.session.scalar(in_cart) is not None
