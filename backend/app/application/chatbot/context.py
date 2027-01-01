"""Mọi thứ cần để xử lý một tin nhắn, được truyền qua các bộ xử lý và các bước đặt hàng"""
from dataclasses import dataclass

from app.application.cart_service import CartService, Visitor
from app.application.chatbot.entities import Entities
from app.application.chatbot.intents import Intent
from app.application.chatbot.reply import ReplyBuilder
from app.application.dto.sales import BankInfo
from app.application.order_service import Lines, OrderService
from app.domain.cart import Cart
from app.domain.catalog import Product
from app.domain.chat import ChatSession, DraftOrder
from app.domain.enums import ChatState
from app.domain.repositories import UnitOfWork
from app.domain.users import Customer


@dataclass
class ChatContext:
    uow: UnitOfWork
    orders: OrderService
    carts: CartService
    bank: BankInfo
    session: ChatSession
    draft: DraftOrder
    message: str
    action: str | None
    intent: Intent
    entities: Entities
    products: list[Product]            # các sản phẩm đang bán
    page_product: Product | None       # sản phẩm của trang khách đang xem
    customer: Customer | None
    reply: ReplyBuilder

    @property
    def cart(self) -> Cart:
        customer_id = self.customer.id if self.customer else None
        return self.carts.get_cart(Visitor(self.session.session_id, customer_id))

    @property
    def is_ordering(self) -> bool:
        return self.session.state not in (ChatState.IDLE, ChatState.CHO_THANH_TOAN)

    def product_by_id(self, product_id: int | None) -> Product | None:
        return next((p for p in self.products if p.id == product_id), None)

    @property
    def current_product(self) -> Product | None:
        """"Nấm này" là nấm nào: ưu tiên trang đang xem, sau đó tới loại vừa nhắc trong chat"""
        return self.page_product or self.product_by_id(self.session.context_product_id)

    def choose(self, mention: list[Product]) -> Product | None:
        """Một tên có thể ứng với vài sản phẩm ("bào ngư" có trắng, xám, hồng)"""
        if len(mention) == 1:
            return mention[0]
        return self.current_product if self.current_product in mention else None

    def order_lines(self) -> Lines:
        """Các món sẽ lên đơn: cả giỏ, hoặc chỉ những món vừa chọn trong chat"""
        return [
            (item.variant, item.quantity) for item in self.cart.items
            if not self.draft.only_new_items or str(item.variant.id) in self.draft.previous
        ]