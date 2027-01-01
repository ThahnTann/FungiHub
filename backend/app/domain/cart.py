"""Giỏ hàng dùng chung cho trang shop và chatbot"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.domain.catalog import ProductVariant
from app.domain.clock import utcnow
from app.domain.exceptions import NotFoundError, ValidationError


@dataclass(eq=False)
class CartItem:
    variant: ProductVariant
    quantity: int
    id: int | None = None

    def line_total(self) -> int:
        return self.variant.price * self.quantity


@dataclass(eq=False)
class Cart:
    """Khách đăng nhập: giỏ gắn với customer_id"""
    session_id: str | None = None
    customer_id: int | None = None
    items: list[CartItem] = field(default_factory=list)
    updated_at: datetime = field(default_factory=utcnow)
    id: int | None = None

    def find(self, variant_id: int) -> CartItem | None:
        return next((i for i in self.items if i.variant.id == variant_id), None)

    def quantity_of(self, variant_id: int) -> int:
        item = self.find(variant_id)
        return item.quantity if item else 0

    def add_item(self, variant: ProductVariant, quantity: int) -> CartItem:
        """Thêm vào giỏ, cộng dồn nếu gói đó đã có"""
        if quantity <= 0:
            raise ValidationError("Số lượng phải lớn hơn 0.")
        return self.set_item(variant, self.quantity_of(variant.id) + quantity)

    def set_item(self, variant: ProductVariant, quantity: int) -> CartItem:
        """Đặt đúng số lượng cho một gói (không cộng dồn)"""
        variant.ensure_can_sell(quantity)
        item = self.find(variant.id)
        if item is None:
            item = CartItem(variant, quantity)
            self.items.append(item)
        item.quantity = quantity
        self.updated_at = utcnow()
        return item

    def update_quantity(self, item_id: int, quantity: int) -> CartItem:
        item = self._by_id(item_id)
        return self.set_item(item.variant, quantity)

    def remove_item(self, item_id: int) -> None:
        self.items.remove(self._by_id(item_id))
        self.updated_at = utcnow()

    def remove_variant(self, variant_id: int) -> None:
        item = self.find(variant_id)
        if item:
            self.items.remove(item)
            self.updated_at = utcnow()

    def restore(self, variant_id: int, quantity: int) -> None:
        """Trả một gói về số lượng trước đó (dùng khi khách hủy đặt hàng trong chat)"""
        item = self.find(variant_id)
        if item is None:
            return
        if quantity <= 0:
            self.remove_variant(variant_id)
        else:
            item.quantity = quantity

    def total(self) -> int:
        return sum(item.line_total() for item in self.items)

    def _by_id(self, item_id: int) -> CartItem:
        item = next((i for i in self.items if i.id == item_id), None)
        if item is None:
            raise NotFoundError("Sản phẩm này không có trong giỏ hàng.")
        return item
