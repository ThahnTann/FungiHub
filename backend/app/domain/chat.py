"""Phiên trò chuyện, đơn nháp và tin nhắn của chatbot"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime

from app.domain.clock import utcnow
from app.domain.enums import ChatSender, ChatState
from app.domain.exceptions import InvalidTransitionError

S = ChatState
# Từ mỗi bước được đi tiếp hoặc quay lại những bước nào (về IDLE thì lúc nào cũng được)
CHAT_TRANSITIONS: dict[ChatState, set[ChatState]] = {
    S.IDLE: {S.CHON_SAN_PHAM, S.NHAP_THONG_TIN},
    S.CHON_SAN_PHAM: {S.CHON_SO_LUONG},
    S.CHON_SO_LUONG: {S.CHON_SAN_PHAM, S.NHAP_THONG_TIN},
    S.NHAP_THONG_TIN: {S.CHON_SAN_PHAM, S.CHON_SO_LUONG, S.CHON_THANH_TOAN},
    S.CHON_THANH_TOAN: {S.CHON_SAN_PHAM, S.CHON_SO_LUONG, S.NHAP_THONG_TIN, S.XAC_NHAN},
    S.XAC_NHAN: {S.CHON_SAN_PHAM, S.CHON_SO_LUONG, S.NHAP_THONG_TIN, S.CHON_THANH_TOAN, S.CHO_THANH_TOAN},
    S.CHO_THANH_TOAN: {S.CHON_SAN_PHAM, S.NHAP_THONG_TIN},
}


@dataclass
class DraftOrder:
    """Những gì bot đã biết về đơn đang đặt"""
    # Món đang chọn
    product_id: int | None = None
    weight: int | None = None
    quantity: int | None = None
    item_done: bool = False
    # Số lượng trước khi chat sửa giỏ {variant_id: số lượng cũ}, để khi hủy thì trả lại như cũ
    previous: dict[str, int] = field(default_factory=dict)
    only_new_items: bool = False
    # Người nhận
    name: str | None = None
    phone: str | None = None
    address: str | None = None
    payment_method: str | None = None
    # Phiếu xác nhận
    confirm_key: str | None = None
    shown_total: int | None = None
    # Đơn gần nhất trong phiên chat này và việc tra cứu đơn
    last_order_code: str | None = None
    last_order_phone: str | None = None
    lookup_code: str | None = None
    waiting_lookup: bool = False
    # Khách hỏi mà chưa nói loại nấm nào: nhớ câu hỏi để trả lời sau khi khách chọn
    pending_intent: str | None = None

    def clear_item(self) -> None:
        self.product_id = self.weight = self.quantity = None
        self.item_done = False

    def clear_order(self) -> None:
        """Xong hoặc hủy đơn: quên món hàng, giữ lại thông tin người nhận cho lần sau"""
        self.clear_item()
        self.previous = {}
        self.only_new_items = False
        self.payment_method = self.confirm_key = self.shown_total = None


@dataclass(eq=False)
class ChatMessage:
    sender: ChatSender
    content: str
    intent: str | None = None
    created_at: datetime = field(default_factory=utcnow)
    id: int | None = None


@dataclass(eq=False)
class ChatSession:
    session_id: str
    customer_id: int | None = None
    state: ChatState = ChatState.IDLE
    context_product_id: int | None = None
    draft_data: dict = field(default_factory=dict)
    messages: list[ChatMessage] = field(default_factory=list)
    updated_at: datetime = field(default_factory=utcnow)
    id: int | None = None

    def transition_to(self, state: ChatState) -> None:
        if state not in (self.state, ChatState.IDLE) and state not in CHAT_TRANSITIONS[self.state]:
            raise InvalidTransitionError(f"Không thể chuyển hội thoại từ {self.state.value} sang {state.value}.")
        self.state = state
        self.updated_at = utcnow()

    def load_draft(self) -> DraftOrder:
        return DraftOrder(**(self.draft_data or {}))

    def save_draft(self, draft: DraftOrder) -> None:
        self.draft_data = asdict(draft)