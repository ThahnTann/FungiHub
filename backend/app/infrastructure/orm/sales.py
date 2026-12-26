"""Bảng của mảng giỏ hàng, đơn hàng và thanh toán"""
from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String, Table, UniqueConstraint
from sqlalchemy.orm import relationship

from app.domain.cart import Cart, CartItem
from app.domain.catalog import ProductVariant
from app.domain.enums import OrderChannel, OrderStatus, PaymentMethod, PaymentStatus
from app.domain.order import Order, OrderItem, Payment
from app.infrastructure.orm.base import enum_column, mapper, metadata

carts = Table(
    "carts", metadata,
    Column("id", Integer, primary_key=True),
    Column("customer_id", ForeignKey("customers.id"), unique=True),
    Column("session_id", String(64), unique=True),
    Column("updated_at", DateTime, nullable=False),
)
cart_items = Table(
    "cart_items", metadata,
    Column("id", Integer, primary_key=True),
    Column("cart_id", ForeignKey("carts.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("variant_id", ForeignKey("product_variants.id"), nullable=False),
    Column("quantity", Integer, nullable=False),
    UniqueConstraint("cart_id", "variant_id", name="uq_cart_variant"),
    CheckConstraint("quantity > 0", name="quantity"),
)
orders = Table(
    "orders", metadata,
    Column("id", String(36), primary_key=True),
    Column("code", String(30), nullable=False, unique=True),
    Column("customer_id", ForeignKey("customers.id"), index=True),
    Column("receiver_name", String(50), nullable=False),
    Column("phone", String(10), nullable=False, index=True),
    Column("address", String(255), nullable=False),
    Column("note", String(300), nullable=False),
    Column("subtotal", Integer, nullable=False),
    Column("shipping_fee", Integer, nullable=False),
    Column("total", Integer, nullable=False),
    Column("payment_method", enum_column(PaymentMethod), nullable=False),
    Column("status", enum_column(OrderStatus), nullable=False, index=True),
    Column("payment_status", enum_column(PaymentStatus), nullable=False),
    Column("channel", enum_column(OrderChannel), nullable=False),
    # UNIQUE ở DB: hai yêu cầu trùng khóa gửi cùng lúc cũng chỉ tạo được một đơn (BR08)
    Column("idempotency_key", String(64), unique=True),
    Column("created_at", DateTime, nullable=False, index=True),
    Column("expires_at", DateTime),
    Column("version", Integer, nullable=False),
)
order_items = Table(
    "order_items", metadata,
    Column("id", Integer, primary_key=True),
    Column("order_id", ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("variant_id", ForeignKey("product_variants.id"), nullable=False, index=True),
    Column("product_name", String(150), nullable=False),
    Column("unit_price", Integer, nullable=False),
    Column("quantity", Integer, nullable=False),
)
payments = Table(
    "payments", metadata,
    Column("id", Integer, primary_key=True),
    Column("order_id", ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, unique=True),
    Column("method", enum_column(PaymentMethod), nullable=False),
    Column("amount", Integer, nullable=False),
    Column("qr_content", String(50)),
    Column("paid_at", DateTime),
    Column("confirmed_by", String(50)),
)

CHILD = {"cascade": "all, delete-orphan", "lazy": "selectin"}

mapper.map_imperatively(CartItem, cart_items, properties={
    "variant": relationship(ProductVariant, lazy="selectin"),
})
mapper.map_imperatively(Cart, carts, properties={
    "items": relationship(CartItem, order_by=cart_items.c.id, **CHILD),
})
mapper.map_imperatively(OrderItem, order_items, properties={
    "variant": relationship(ProductVariant, lazy="selectin"),
})
mapper.map_imperatively(Payment, payments)
mapper.map_imperatively(Order, orders, version_id_col=orders.c.version, properties={
    "items": relationship(OrderItem, order_by=order_items.c.id, **CHILD),
    "payment": relationship(Payment, uselist=False, **CHILD),
})
