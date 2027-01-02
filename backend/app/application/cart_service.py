"""Nghiệp vụ giỏ hàng, dùng chung cho trang shop và chatbot"""
from dataclasses import dataclass

from app.domain.cart import Cart
from app.domain.catalog import ProductVariant
from app.domain.exceptions import NotFoundError, ValidationError
from app.domain.repositories import UnitOfWork


@dataclass(frozen=True)
class Visitor:
    """Người đang dùng web: luôn có session_id, đăng nhập rồi thì có thêm customer_id"""
    session_id: str | None
    customer_id: int | None = None


class CartService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def get_cart(self, visitor: Visitor) -> Cart:
        """Lấy giỏ hiện có hoặc tạo giỏ mới (giỏ mới chỉ được lưu khi commit)"""
        if visitor.customer_id is None and not visitor.session_id:
            raise ValidationError("Thiếu mã phiên. Bạn tải lại trang giúp mình.")
        cart = self.uow.carts.find(visitor.session_id, visitor.customer_id)
        if cart is None:
            session_id = None if visitor.customer_id is not None else visitor.session_id
            cart = Cart(session_id=session_id, customer_id=visitor.customer_id)
            self.uow.carts.add(cart)
        return cart

    def add_item(self, visitor: Visitor, variant_id: int, quantity: int) -> Cart:
        cart = self.get_cart(visitor)
        cart.add_item(self.sellable_variant(variant_id), quantity)
        self.uow.commit()
        return cart

    def update_quantity(self, visitor: Visitor, item_id: int, quantity: int) -> Cart:
        cart = self.get_cart(visitor)
        cart.update_quantity(item_id, quantity)
        self.uow.commit()
        return cart

    def remove_item(self, visitor: Visitor, item_id: int) -> None:
        cart = self.get_cart(visitor)
        cart.remove_item(item_id)
        self.uow.commit()

    def merge_guest_cart(self, session_id: str | None, customer_id: int) -> None:
        """Khách đăng nhập: gộp giỏ vãng lai vào giỏ của tài khoản"""
        guest = self.uow.carts.find(session_id, None) if session_id else None
        if guest is None:
            return
        cart = self.get_cart(Visitor(session_id, customer_id))
        for item in guest.items:
            # Cộng dồn hai giỏ nhưng không vượt quá số gói còn trong kho
            wanted = cart.quantity_of(item.variant.id) + item.quantity
            quantity = min(wanted, item.variant.available())
            if quantity > 0:
                cart.set_item(item.variant, quantity)
        self.uow.carts.delete(guest)

    def sellable_variant(self, variant_id: int) -> ProductVariant:
        variant = self.uow.products.get_variant(variant_id)
        if variant is None or not variant.product.is_active:
            raise NotFoundError("Sản phẩm này không còn bán.")
        return variant
