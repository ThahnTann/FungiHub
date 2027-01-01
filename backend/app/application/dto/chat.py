"""DTO của chatbot: câu trả lời có cấu trúc để giao diện chỉ việc hiển thị"""
from pydantic import Field

from app.application.dto.common import Dto, UtcDatetime
from app.application.dto.sales import OrderOut
from app.domain.enums import ChatSender, ChatState


class ChatIn(Dto):
    session_id: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9\-]+$")
    message: str = Field("", max_length=500)
    context_product_id: int | None = None
    action: str | None = Field(None, max_length=100)


class ChatButton(Dto):
    label: str
    action: str
    hint: str = ""


class ChatProduct(Dto):
    id: int
    code: str
    name: str
    image_url: str
    detail: str
    price: int


class SummaryLine(Dto):
    name: str
    detail: str
    image_url: str
    line_total: int


class OrderSummary(Dto):
    """Phiếu xác nhận đơn (Bảng 3.3)"""
    lines: list[SummaryLine]
    subtotal: int
    shipping_fee: int
    total: int
    receiver_name: str
    phone: str
    address: str
    payment_method: str


class ChatOut(Dto):
    text: str = ""
    quick_replies: list[str] = Field(default_factory=list)
    products: list[ChatProduct] = Field(default_factory=list)
    buttons: list[ChatButton] = Field(default_factory=list)
    order_summary: OrderSummary | None = None
    order: OrderOut | None = None
    qr_image: str | None = None
    state: ChatState = ChatState.IDLE
    is_error: bool = False
    cart_changed: bool = False


class ChatMessageOut(Dto):
    sender: ChatSender
    content: str
    intent: str | None
    created_at: UtcDatetime


class ChatSessionOut(Dto):
    id: int
    state: ChatState
    updated_at: UtcDatetime
    messages: list[ChatMessageOut]