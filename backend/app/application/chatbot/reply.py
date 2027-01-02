"""Builder: dựng câu trả lời gồm văn bản, nút gợi ý, thẻ sản phẩm, phiếu đơn..."""
from app.application.dto.chat import ChatButton, ChatOut, ChatProduct, OrderSummary
from app.application.dto.sales import BankInfo, OrderOut
from app.domain.catalog import Product
from app.domain.enums import ChatState
from app.domain.order import Order
from app.domain.text import format_money, format_weight


class ReplyBuilder:
    """Mỗi lần gọi text() là một bong bóng chat mới (cách nhau bằng dòng trống)"""

    def __init__(self):
        self._texts: list[str] = []
        self._reply = ChatOut()

    def text(self, content: str) -> "ReplyBuilder":
        self._texts.append(content.strip())
        return self

    def error(self, content: str) -> "ReplyBuilder":
        self._reply.is_error = True
        return self.text(content)

    @property
    def has_error(self) -> bool:
        return self._reply.is_error

    @property
    def is_empty(self) -> bool:
        return not self._texts

    def quick(self, *labels: str) -> "ReplyBuilder":
        self._reply.quick_replies = list(dict.fromkeys(labels))[:15]
        return self

    def button(self, label: str, action: str, hint: str = "") -> "ReplyBuilder":
        self._reply.buttons.append(ChatButton(label=label, action=action, hint=hint))
        return self

    def product(self, product: Product, detail: str = "", price: int | None = None) -> "ReplyBuilder":
        if not detail:
            packs = " · ".join(format_weight(v.weight) for v in product.sellable_variants())
            detail = packs or "Tạm hết hàng"
        self._reply.products.append(ChatProduct(
            id=product.id, code=product.code, name=product.name, image_url=product.image_url,
            detail=detail, price=product.min_price() if price is None else price,
        ))
        return self

    def summary(self, summary: OrderSummary) -> "ReplyBuilder":
        self._reply.order_summary = summary
        return self

    def order(self, order: Order, bank: BankInfo) -> "ReplyBuilder":
        self._reply.order = OrderOut.of(order, bank)
        if self._reply.order.transfer:
            self._reply.qr_image = self._reply.order.transfer.qr_url
        return self

    def cart_changed(self) -> "ReplyBuilder":
        self._reply.cart_changed = True
        return self

    def build(self, state: ChatState) -> ChatOut:
        self._reply.text = "\n\n".join(self._texts)
        self._reply.state = state
        return self._reply


def describe_packs(product: Product) -> str:
    return ", ".join(f"**{format_weight(v.weight)}** giá {format_money(v.price)}" for v in product.sellable_variants())