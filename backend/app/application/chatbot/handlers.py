"""Chuỗi bộ xử lý tin nhắn (Chain of Responsibility)"""
import re
from abc import ABC, abstractmethod

from app.application.chatbot.answers import answer_about, compare, suggest
from app.application.chatbot.context import ChatContext
from app.application.chatbot.intents import MUSHROOM_INTENTS, QUESTION_INTENTS, Intent, looks_like_question
from app.application.chatbot.order_states import ChoosePack, CollectReceiver, OrderFlow
from app.application.order_service import PlaceOrderCommand
from app.domain.enums import ChatState, OrderChannel, OrderStatus, PaymentMethod
from app.domain.exceptions import ConflictError, DomainError, NotFoundError, OutOfStockError, PriceChangedError
from app.domain.order import Order
from app.domain.receiver import Receiver
from app.domain.text import normalize

SAMPLE_QUESTIONS = ("Ăn chay nên mua nấm gì?", "Nấm nào nấu lẩu ngon?", "Tôi muốn mua nấm", "Tra cứu đơn hàng")


class Handler(ABC):
    def __init__(self, flow: OrderFlow):
        self.flow = flow

    @abstractmethod
    def handle(self, ctx: ChatContext) -> bool: ...

    def ask_again(self, ctx: ChatContext) -> None:
        """Trả lời xong câu hỏi chen ngang thì nhắc lại bước đặt hàng đang dở"""
        if ctx.is_ordering:
            self.flow.run(ctx, absorb=False)


# --- 1. Nút bấm --------------------------------------------------------------------
class ActionHandler(Handler):
    """Các nút trong khung chat: Xác nhận, Hủy bỏ, chọn thanh toán..."""

    def handle(self, ctx: ChatContext) -> bool:
        if not ctx.action:
            return False
        name, _, value = ctx.action.partition(":")
        action = {
            "confirm_order": self._confirm, "cancel_flow": self._cancel_flow, "pay": self._pay,
            "cancel_placed": self._cancel_placed, "check_payment": self._check_payment,
        }.get(name)
        if action is None:
            return False
        action(ctx, value)
        return True

    def _confirm(self, ctx: ChatContext, key: str) -> None:
        """B6"""
        ctx.intent = Intent.DAT_HANG
        draft = ctx.draft
        if ctx.session.state is not ChatState.XAC_NHAN or key != draft.confirm_key:
            if draft.last_order_code:
                ctx.reply.text(f"Phiếu này đã được xử lý rồi. Đơn gần nhất của bạn là **{draft.last_order_code}**.")
            else:
                ctx.reply.text("Phiếu này không còn hiệu lực. Bạn đặt lại giúp mình nhé.")
            return
        if self._item_ran_out(ctx):
            return
        try:
            order, _ = ctx.orders.place_order(PlaceOrderCommand(
                cart=ctx.cart, lines=ctx.order_lines(),
                receiver=Receiver.create(draft.name, draft.phone, draft.address),
                payment_method=PaymentMethod(draft.payment_method), channel=OrderChannel.CHATBOT,
                idempotency_key=key, customer_id=ctx.customer.id if ctx.customer else None,
                expected_total=draft.shown_total,
            ))
        except (PriceChangedError, OutOfStockError, ConflictError) as error:
            ctx.reply.error(error.detail)
            self.flow.run(ctx, absorb=False)
            return
        self._finish(ctx, order)

    def _item_ran_out(self, ctx: ChatContext) -> bool:
        """Kiểm tra lại tồn kho ngay trước khi tạo đơn"""
        lines = ctx.order_lines()
        if not lines:
            ctx.draft.clear_order()
            ctx.session.transition_to(ChatState.IDLE)
            ctx.reply.error("Giỏ hàng đang trống. Bạn chọn lại sản phẩm giúp mình nhé.")
            return True
        for variant, quantity in lines:
            try:
                variant.ensure_can_sell(quantity)
            except DomainError as error:
                ctx.reply.error(f"{variant.product.name}: {error.detail} Bạn chọn lại giúp mình nhé.")
                ctx.cart.remove_variant(variant.id)
                ctx.reply.cart_changed()
                ctx.draft.clear_item()
                # Còn gói khác thì chỉ chọn lại gói. Hết sạch hoặc đã ngừng bán thì chọn loại nấm khác
                if ctx.product_by_id(variant.product.id) and variant.product.in_stock():
                    ctx.draft.product_id = variant.product.id
                    ctx.session.transition_to(ChatState.CHON_SO_LUONG)
                else:
                    ctx.session.transition_to(ChatState.CHON_SAN_PHAM)
                self.flow.run(ctx, absorb=False)
                return True
        return False

    @staticmethod
    def _finish(ctx: ChatContext, order: Order) -> None:
        draft = ctx.draft
        draft.clear_order()
        draft.last_order_code, draft.last_order_phone = order.code, order.phone
        waiting = order.status is OrderStatus.CHO_THANH_TOAN
        ctx.session.transition_to(ChatState.CHO_THANH_TOAN if waiting else ChatState.IDLE)
        ctx.reply.cart_changed().order(order, ctx.bank)
        if waiting:
            minutes = round((order.expires_at - order.created_at).total_seconds() / 60)
            ctx.reply.text(f"Đơn sẽ tự hủy nếu sau {minutes} phút chưa nhận được tiền."
                           f" Bạn có thể hỏi “đơn {order.code} tới đâu rồi” để tra cứu.")
        else:
            ctx.reply.text(f"Cửa hàng sẽ chuẩn bị đơn ngay. Bạn có thể hỏi “đơn {order.code} tới đâu rồi” để tra cứu.")
        ctx.reply.quick("Đơn của tôi tới đâu rồi?", "Mua thêm nấm khác")

    @staticmethod
    def _cancel_flow(ctx: ChatContext, _value: str) -> None:
        cancel_flow(ctx)

    def _pay(self, ctx: ChatContext, method: str) -> None:
        ctx.intent = Intent.NHAP_LIEU
        if ctx.session.state is not ChatState.CHON_THANH_TOAN or method not in PaymentMethod.__members__:
            ctx.reply.text("Lựa chọn này không còn hiệu lực.")
            self.ask_again(ctx)
            return
        ctx.draft.payment_method = method
        self.flow.run(ctx, absorb=False)

    @staticmethod
    def _cancel_placed(ctx: ChatContext, code: str) -> None:
        ctx.intent = Intent.HUY
        phone = ctx.draft.last_order_phone if code == ctx.draft.last_order_code else None
        try:
            order = ctx.orders.cancel_by_customer(code, phone, ctx.customer.id if ctx.customer else None)
        except DomainError as error:
            ctx.reply.error(error.detail)
            return
        ctx.reply.text(f"Mình đã hủy đơn **{order.code}**. Cần mua lại bạn cứ nhắn nhé.")
        ctx.reply.quick("Tôi muốn mua nấm")

    @staticmethod
    def _check_payment(ctx: ChatContext, code: str) -> None:
        ctx.intent = Intent.TRA_DON
        phone = ctx.draft.last_order_phone if code == ctx.draft.last_order_code else None
        show_order(ctx, code, phone, after_transfer=True)


def cancel_flow(ctx: ChatContext) -> None:
    ctx.intent = Intent.HUY
    if not ctx.is_ordering:
        ctx.reply.text("Hiện bạn không có đơn nào đang đặt dở.")
        return
    for variant_id, quantity in ctx.draft.previous.items():
        ctx.cart.restore(int(variant_id), quantity)
    ctx.draft.clear_order()
    ctx.session.transition_to(ChatState.IDLE)
    ctx.reply.cart_changed().text("Mình đã hủy phiên đặt hàng này, chưa có đơn nào được tạo. Bạn cần gì cứ hỏi nhé.")
    ctx.reply.quick(*SAMPLE_QUESTIONS[:3])


# --- 2. An toàn -----------------------------------------------------------------------
class SafetyHandler(Handler):
    """Quy định an toàn (mục 3.4, BR10): không nhận định nấm lạ, không khuyên chữa bệnh"""

    WILD_TEXT = (
        "FungiHub chỉ tư vấn các loại nấm đang bán tại cửa hàng. Với nấm mọc tự nhiên, bạn **tuyệt đối không nên ăn** "
        "khi chưa được chuyên gia xác định. Nếu có dấu hiệu ngộ độc, hãy gọi cấp cứu **115** ngay."
    )

    def handle(self, ctx: ChatContext) -> bool:
        waiting_info = ctx.session.state is ChatState.NHAP_THONG_TIN and not looks_like_question(ctx.message)
        if ctx.intent is Intent.NGO_DOC:
            ctx.reply.error(
                "Nếu có người đang đau bụng, nôn, chóng mặt sau khi ăn nấm, bạn hãy **gọi cấp cứu 115 ngay** hoặc đến "
                "cơ sở y tế gần nhất, mang theo mẫu nấm còn lại. Đừng chờ triệu chứng tự hết."
            )
            return True
        if ctx.intent is Intent.CHUA_BENH and not waiting_info:
            ctx.reply.text(
                "Mình không tư vấn chữa bệnh. Nấm là thực phẩm, thông tin dinh dưỡng chỉ để tham khảo. "
                "Nếu đang điều trị, bạn hỏi ý kiến bác sĩ giúp mình nhé."
            )
            self.ask_again(ctx)
            return True
        if ctx.entities.unknown_mushroom and not waiting_info:
            ctx.intent = Intent.NAM_HOANG
            ctx.reply.text(self.WILD_TEXT)
            if not ctx.is_ordering:
                ctx.reply.quick("Cửa hàng có những loại nấm nào?", "Nấm nào nấu lẩu ngon?")
            self.ask_again(ctx)
            return True
        return False


# --- 3. Hủy và sửa -------------------------------------------------------------------------
class CancelHandler(Handler):
    """"Hủy": đang đặt dở thì bỏ phiên đặt, đã có đơn thì hỏi lại cho chắc rồi mới hủy đơn"""

    PATTERN = re.compile(r"^(minh |toi |em |cho (minh|toi) )?(muon )?(huy|thoi khong|thoi khoi|khong mua|khong dat|dung lai|bo qua)\b")

    def handle(self, ctx: ChatContext) -> bool:
        if not self.PATTERN.search(normalize(ctx.message)):
            return False
        ctx.intent = Intent.HUY
        if ctx.is_ordering and not ctx.entities.order_code:
            cancel_flow(ctx)
            return True
        code = ctx.entities.order_code or ctx.draft.last_order_code
        if code is None:
            cancel_flow(ctx)
            return True
        phone = ctx.entities.phone or (ctx.draft.last_order_phone if code == ctx.draft.last_order_code else None)
        try:
            order = ctx.orders.get_for_customer(code, phone, ctx.customer.id if ctx.customer else None)
        except NotFoundError:
            ctx.reply.text(f"Để hủy đơn {code}, bạn nhắn kèm số điện thoại đặt hàng, ví dụ: “Hủy đơn {code} 09...”.")
            return True
        ctx.draft.last_order_code, ctx.draft.last_order_phone = order.code, order.phone
        if order.status in (OrderStatus.CHO_XU_LY, OrderStatus.DA_XAC_NHAN):
            ctx.reply.text(f"Bạn chắc chắn muốn hủy đơn **{order.code}** chứ?")
            ctx.reply.button("Hủy đơn này", f"cancel_placed:{order.code}")
        elif order.status is OrderStatus.CHO_THANH_TOAN:
            ctx.reply.text(f"Đơn {order.code} chưa thanh toán nên sẽ tự hủy khi hết hạn chuyển khoản, bạn không cần làm gì thêm.")
        else:
            ctx.reply.text(f"Đơn {order.code} đang ở trạng thái **{order.status.label}** nên không hủy được nữa.")
        return True


class EditHandler(Handler):
    """"Sửa địa chỉ", "đổi số lượng thành 3", "thêm sản phẩm"..."""
    VERB = re.compile(r"\b(sua|doi|thay|nhap lai|cap nhat)\b")
    ADD = re.compile(r"^(mua them|dat them|lay them|them (san pham|mon|nam|loai|hang))\b")
    VALUE = re.compile(r"(?:\bthành\b|\bthanh\b(?! toan)|\blà\b|:)\s*(.+)$", re.I)
    FIELDS = (
        ("address", r"\bdia chi\b|\bcho giao\b"),
        ("phone", r"\b(so dien thoai|sdt|so dt|dien thoai)\b"),
        ("name", r"\b(ten|nguoi nhan)\b"),
        ("payment", r"\b(thanh toan|hinh thuc|cach tra)\b"),
        ("pack", r"\b(so luong|goi|khoi luong)\b"),
        ("product", r"\b(san pham|loai nam|mon)\b"),
    )

    def handle(self, ctx: ChatContext) -> bool:
        if not ctx.is_ordering:
            return False
        text = normalize(ctx.message)
        if text == "chi dat mon vua chon" and ctx.draft.previous:
            ctx.intent = Intent.SUA
            ctx.draft.only_new_items = True
            self.flow.run(ctx, absorb=False)
            return True
        if self.ADD.search(text):
            start_order(ctx, self.flow, use_page=False)
            return True
        if not self.VERB.search(text):
            return False
        field_name = next((name for name, pattern in self.FIELDS if re.search(pattern, text)), None)
        if field_name is None:
            if text not in ("sua", "sua don", "doi", "sua thong tin"):
                return False
            ctx.intent = Intent.SUA
            ctx.reply.text("Bạn muốn sửa thông tin nào?")
            ctx.reply.quick("Sửa địa chỉ", "Sửa số điện thoại", "Sửa tên", "Đổi số lượng", "Đổi thanh toán")
            return True
        ctx.intent = Intent.SUA
        self._edit(ctx, field_name)
        return True

    def _edit(self, ctx: ChatContext, field_name: str) -> None:
        """Xóa phần cần sửa rồi lùi về đúng bước đó"""
        draft = ctx.draft
        if field_name in ("name", "phone", "address"):
            setattr(draft, field_name, None)
            value = self.VALUE.search(ctx.message)
            if value:
                CollectReceiver.fill(ctx, field_name, value.group(1))
            self.flow.go_back(ctx, ChatState.NHAP_THONG_TIN)
        elif field_name == "payment":
            draft.payment_method = ctx.entities.payment.value if ctx.entities.payment else None
            self.flow.go_back(ctx, ChatState.CHON_THANH_TOAN)
        elif field_name == "pack" and ctx.product_by_id(draft.product_id):
            number = re.search(r"\d+", ctx.message)
            draft.item_done = False
            draft.quantity = int(number.group()) if number and not ctx.entities.weight else None
            if draft.quantity is None:
                draft.weight = None
            ChoosePack.read_amounts(ctx)
            self.flow.go_back(ctx, ChatState.CHON_SO_LUONG)
        else:
            draft.clear_item()
            self.flow.go_back(ctx, ChatState.CHON_SAN_PHAM)


# --- 4. Tra cứu đơn ----------------------------------------------------------------------------
class LookupHandler(Handler):
    """Cần đủ mã đơn và số điện thoại (BR11)"""

    def handle(self, ctx: ChatContext) -> bool:
        draft, found = ctx.draft, ctx.entities
        answering = draft.waiting_lookup and (found.order_code or found.phone)
        if ctx.intent is not Intent.TRA_DON and not answering:
            draft.waiting_lookup = False
            return False
        ctx.intent = Intent.TRA_DON
        code = found.order_code or draft.lookup_code
        phone = found.phone
        if code is None and phone is None:
            code = draft.last_order_code or self._latest_of_customer(ctx)
        if code and code == draft.last_order_code:
            phone = phone or draft.last_order_phone

        if code is None:
            ctx.reply.text("Bạn cho mình **mã đơn** (dạng FH-20261126-K7M2QX) và **số điện thoại** đặt hàng nhé.")
        elif phone is None and ctx.customer is None:
            ctx.reply.text(f"Bạn cho mình **số điện thoại** đã đặt đơn {code} để kiểm tra nhé.")
        else:
            draft.lookup_code, draft.waiting_lookup = None, False
            show_order(ctx, code, phone)
            return True
        draft.lookup_code, draft.waiting_lookup = code, True
        return True

    @staticmethod
    def _latest_of_customer(ctx: ChatContext) -> str | None:
        orders = ctx.orders.list_of_customer(ctx.customer.id) if ctx.customer else []
        return orders[0].code if orders else None


def show_order(ctx: ChatContext, code: str, phone: str | None, after_transfer: bool = False) -> None:
    try:
        order = ctx.orders.get_for_customer(code, phone, ctx.customer.id if ctx.customer else None)
    except NotFoundError as error:
        ctx.reply.error(error.detail)
        ctx.reply.quick("Tra cứu đơn hàng")
        return
    ctx.draft.last_order_code, ctx.draft.last_order_phone = order.code, order.phone
    if after_transfer and order.status is OrderStatus.CHO_THANH_TOAN:
        ctx.reply.text("Cảm ơn bạn. Cửa hàng đang đối chiếu giao dịch, khi nhận được tiền đơn sẽ chuyển sang **Chờ xử lý**.")
        ctx.reply.button("Kiểm tra lại", f"check_payment:{order.code}")
        return
    ctx.reply.text(f"Đơn **{order.code}** đang ở trạng thái **{order.status.label}**, {order.payment_status.label.lower()}.")
    ctx.reply.order(order, ctx.bank)


# --- 5. Đặt hàng -----------------------------------------------------------------------------------
def start_order(ctx: ChatContext, flow: OrderFlow, use_page: bool = True) -> None:
    """Vào bước 1"""
    ctx.intent = Intent.DAT_HANG
    draft, customer = ctx.draft, ctx.customer
    if not ctx.is_ordering:
        draft.clear_order()
    draft.clear_item()
    if customer:  # khách đã đăng nhập: điền sẵn từ tài khoản
        draft.name = draft.name or customer.full_name
        draft.phone = draft.phone or customer.phone
        draft.address = draft.address or customer.address or None

    if ctx.entities.mentions:
        product = ctx.choose(ctx.entities.mentions[0])
    else:
        product = ctx.current_product if use_page else None
    ChoosePack.read_amounts(ctx)
    CollectReceiver.read_receiver(ctx)
    if ctx.entities.payment:
        draft.payment_method = ctx.entities.payment.value

    if product is None and not ctx.entities.mentions and use_page and is_checkout(ctx.message) and ctx.cart.items:
        draft.item_done = True  # "thanh toán giỏ hàng": dùng những món đã có trong giỏ
        ctx.session.transition_to(ChatState.NHAP_THONG_TIN)
    else:
        draft.product_id = product.id if product else None
        ctx.session.transition_to(ChatState.CHON_SAN_PHAM)
    if len(ctx.entities.mentions) > 1:
        ctx.reply.text("Mình lên từng món một nhé. Xong món đầu, bạn bấm “Thêm sản phẩm” để đặt món tiếp theo.")
    flow.run(ctx, absorb=False)


def is_checkout(message: str) -> bool:
    return bool(re.search(r"thanh toan|gio hang|dat hang", normalize(message)))


class OrderHandler(Handler):
    """Câu có ý định mua: bắt đầu đơn mới hoặc chuyển sang món khác"""

    def handle(self, ctx: ChatContext) -> bool:
        if ctx.intent is not Intent.DAT_HANG:
            return False
        # Đang hỏi tên/địa chỉ mà câu có chữ "đặt", "Đạt", "lấy"... thì chưa chắc là mua món mới
        if ctx.is_ordering and not ctx.entities.mentions:
            return False
        start_order(ctx, self.flow)
        return True


class FlowInputHandler(Handler):
    """Khách đang trả lời câu hỏi của bước đặt hàng hiện tại"""

    def handle(self, ctx: ChatContext) -> bool:
        if not ctx.is_ordering or not self._is_answer(ctx):
            return False
        ctx.intent = Intent.NHAP_LIEU
        if ctx.session.state is ChatState.XAC_NHAN:
            ActionHandler(self.flow)._confirm(ctx, ctx.draft.confirm_key)
            return True
        if ctx.session.state is ChatState.CHON_SO_LUONG and ctx.entities.mentions:
            # Đổi ý sang loại nấm khác ngay ở bước chọn gói
            ctx.draft.clear_item()
            ctx.session.transition_to(ChatState.CHON_SAN_PHAM)
        self.flow.run(ctx)
        return True

    @staticmethod
    def _is_answer(ctx: ChatContext) -> bool:
        """Phân biệt câu trả lời với câu hỏi chen ngang"""
        state, found = ctx.session.state, ctx.entities
        if state is ChatState.NHAP_THONG_TIN:
            return not (ctx.intent in QUESTION_INTENTS and looks_like_question(ctx.message))
        if state is ChatState.XAC_NHAN:
            return bool(re.match(r"^(xac nhan|dong y|ok|oke|okie|dung roi|chot|dat luon)\b", normalize(ctx.message)))
        if ctx.intent in QUESTION_INTENTS:
            return False
        if state is ChatState.CHON_THANH_TOAN:
            return found.payment is not None
        has_amount = found.weight or found.quantity is not None or found.bare_number is not None
        return bool(found.mentions or (has_amount and state is ChatState.CHON_SO_LUONG))


# --- 6. Hỏi đáp --------------------------------------------------------------------------------------
class FaqHandler(Handler):
    """Câu hỏi về cửa hàng (giờ mở cửa, phí ship, đổi trả...) lấy từ bảng faqs"""

    def handle(self, ctx: ChatContext) -> bool:
        if ctx.entities.mentions:
            return False
        text = f" {normalize(ctx.message)} "
        for faq in ctx.uow.faqs.list_all():
            if any(f" {normalize(keyword)} " in text for keyword in faq.keywords if keyword.strip()):
                ctx.intent = Intent.FAQ
                ctx.reply.text(faq.answer)
                self.ask_again(ctx)
                return True
        return False


class SmallTalkHandler(Handler):
    """Chào hỏi và cảm ơn"""

    def handle(self, ctx: ChatContext) -> bool:
        if ctx.intent is Intent.CHAO_HOI:
            ctx.reply.text(
                "Chào bạn, mình là FungiBot. Mình có thể tư vấn về các loại nấm của cửa hàng, "
                "giúp bạn đặt hàng và tra cứu đơn."
            ).quick(*SAMPLE_QUESTIONS)
        elif ctx.intent is Intent.CAM_ON:
            ctx.reply.text("Không có gì đâu ạ. Chúc bạn nấu ăn ngon!")
        else:
            return False
        self.ask_again(ctx)
        return True


class MushroomQuestionHandler(Handler):
    """Hỏi về nấm: ăn được không, có độc không, dinh dưỡng, món ăn, giá, tồn kho..."""

    def handle(self, ctx: ChatContext) -> bool:
        mentions = ctx.entities.mentions
        if ctx.intent is Intent.KHONG_HIEU and mentions:
            # Khách chỉ gõ tên nấm: trả lời câu đang chờ, hoặc giới thiệu loại nấm đó
            ctx.intent = Intent(ctx.draft.pending_intent or Intent.GIOI_THIEU)
        if ctx.intent is Intent.SO_SANH:
            compare(ctx)
        elif ctx.intent is Intent.GOI_Y and not mentions:
            suggest(ctx)
        elif ctx.intent in MUSHROOM_INTENTS or ctx.intent is Intent.GOI_Y:
            self._answer(ctx)
        else:
            return False
        self.ask_again(ctx)
        return True

    @staticmethod
    def _answer(ctx: ChatContext) -> None:
        mentions = ctx.entities.mentions
        product = ctx.choose(mentions[0]) if mentions else ctx.current_product
        if product is None:
            choices = mentions[0] if mentions else ctx.products
            ctx.draft.pending_intent = ctx.intent.value
            ctx.reply.text("Bạn đang hỏi về loại nấm nào?").quick(*(p.name for p in choices))
            return
        ctx.draft.pending_intent = None
        ctx.session.context_product_id = product.id
        answer_about(ctx, product)


class FallbackHandler(Handler):
    """Không hiểu: nói thật và gợi ý câu hỏi mẫu, không đoán bừa"""

    def handle(self, ctx: ChatContext) -> bool:
        if ctx.intent in (Intent.DAT_HANG, Intent.NHAP_LIEU) and ctx.is_ordering:
            self.ask_again(ctx)
            return True
        ctx.intent = Intent.KHONG_HIEU
        ctx.reply.text("Mình chưa hiểu ý bạn. Bạn thử hỏi theo các gợi ý dưới đây, hoặc gọi 1900 6868 để được hỗ trợ.")
        ctx.reply.quick(*SAMPLE_QUESTIONS)
        self.ask_again(ctx)
        return True


def build_handlers() -> list[Handler]:
    """Thứ tự quyết định ai được ưu tiên: nút bấm chắc chắn nhất nên đứng đầu, an toàn (ngộ độc, nấm hoang) đứng trước mọi câu trả lời khác, còn "chưa hiểu" đứng cuối để không cướp câu của ai"""
    flow = OrderFlow()
    return [handler(flow) for handler in (
        ActionHandler, SafetyHandler, CancelHandler, EditHandler, LookupHandler, OrderHandler,
        FlowInputHandler, FaqHandler, SmallTalkHandler, MushroomQuestionHandler, FallbackHandler,
    )]