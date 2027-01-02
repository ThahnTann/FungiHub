"""Quy trình đặt hàng qua chat (Bảng 3.2), mỗi bước là một lớp theo mẫu State"""
import uuid
from abc import ABC, abstractmethod

from app.application.chatbot.context import ChatContext
from app.application.chatbot.reply import describe_packs
from app.application.dto.chat import OrderSummary, SummaryLine
from app.domain.catalog import Product, ProductVariant
from app.domain.enums import ChatState, PaymentMethod
from app.domain.exceptions import DomainError
from app.domain.receiver import validate_address, validate_name, validate_phone
from app.domain.text import format_money, format_weight


class OrderState(ABC):
    state: ChatState
    next_state: ChatState

    @abstractmethod
    def absorb(self, ctx: ChatContext) -> None: ...

    @abstractmethod
    def is_done(self, ctx: ChatContext) -> bool: ...

    @abstractmethod
    def ask(self, ctx: ChatContext) -> None: ...

    def leave(self, ctx: ChatContext) -> None:
        """Việc cần làm khi rời bước này để sang bước sau"""


class ChooseProduct(OrderState):
    """B1"""
    state = ChatState.CHON_SAN_PHAM
    next_state = ChatState.CHON_SO_LUONG

    def absorb(self, ctx: ChatContext) -> None:
        if ctx.entities.mentions:
            product = ctx.choose(ctx.entities.mentions[0])
            ctx.draft.product_id = product.id if product else None
        ChoosePack.read_amounts(ctx)

    def is_done(self, ctx: ChatContext) -> bool:
        product = ctx.product_by_id(ctx.draft.product_id)
        if product is None:
            return False
        if product.in_stock():
            return True
        ctx.draft.clear_item()
        others = self._alternatives(ctx, product)
        ctx.reply.error(f"**{product.name}** đang tạm hết hàng. Bạn thử loại khác nhé:")
        for other in others:
            ctx.reply.product(other)
        ctx.reply.quick(*(p.name for p in others))
        return False

    def ask(self, ctx: ChatContext) -> None:
        if ctx.reply.has_error:
            return
        mention = ctx.entities.mentions[0] if ctx.entities.mentions else []
        if len(mention) > 1:
            ctx.reply.text("Cửa hàng có mấy loại này, bạn lấy loại nào?")
            choices = mention
        else:
            ctx.reply.text("Bạn muốn mua loại nấm nào?")
            choices = [p for p in ctx.products if p.in_stock()]
        ctx.reply.quick(*(p.name for p in choices))

    @staticmethod
    def _alternatives(ctx: ChatContext, product: Product) -> list[Product]:
        """Gợi ý loại thay thế: còn hàng và có nhiều nhãn giống nhất"""
        tags = {t.slug for t in product.mushroom.tags}
        others = [p for p in ctx.products if p is not product and p.in_stock()]
        return sorted(others, key=lambda p: -len(tags & {t.slug for t in p.mushroom.tags}))[:3]
class ChoosePack(OrderState):
    """B2"""
    state = ChatState.CHON_SO_LUONG
    next_state = ChatState.NHAP_THONG_TIN

    @staticmethod
    def read_amounts(ctx: ChatContext) -> None:
        if ctx.entities.weight is not None:
            ctx.draft.weight = ctx.entities.weight
        if ctx.entities.quantity is not None:
            ctx.draft.quantity = ctx.entities.quantity

    def absorb(self, ctx: ChatContext) -> None:
        self.read_amounts(ctx)
        number = ctx.entities.bare_number
        if number is None:
            return
        product = ctx.product_by_id(ctx.draft.product_id)
        if ctx.draft.weight is None and product and product.find_variant(number):
            ctx.draft.weight = number  # khách gõ "500" nghĩa là gói 500g
        else:
            ctx.draft.quantity = number

    def is_done(self, ctx: ChatContext) -> bool:
        if ctx.draft.item_done:
            return True
        variant = self._resolve_variant(ctx)
        if ctx.draft.quantity is not None and ctx.draft.quantity <= 0:
            ctx.reply.error("Số lượng phải lớn hơn 0. Bạn muốn lấy mấy gói?")
            ctx.draft.quantity = None
        if variant is None or ctx.draft.quantity is None:
            return False
        try:
            variant.ensure_can_sell(ctx.draft.quantity)
        except DomainError as error:
            ctx.reply.error(f"{variant.product.name} {format_weight(variant.weight)}: {error.detail} Bạn chọn lại số lượng nhé.")
            ctx.draft.quantity = None
            return False
        return True

    def leave(self, ctx: ChatContext) -> None:
        """Đưa món vừa chọn vào giỏ hàng chung với trang shop"""
        draft = ctx.draft
        if draft.item_done:
            return
        variant = ctx.product_by_id(draft.product_id).find_variant(draft.weight)
        draft.previous.setdefault(str(variant.id), ctx.cart.quantity_of(variant.id))
        item = ctx.cart.set_item(variant, draft.quantity)
        draft.item_done = True
        ctx.session.context_product_id = draft.product_id
        ctx.reply.cart_changed()
        ctx.reply.text(
            f"**{variant.product.name}** gói {format_weight(variant.weight)} × {item.quantity}, "
            f"tạm tính {format_money(item.line_total())}."
        )

    def ask(self, ctx: ChatContext) -> None:
        product = ctx.product_by_id(ctx.draft.product_id)
        packs = product.sellable_variants()
        variant = product.find_variant(ctx.draft.weight) if ctx.draft.weight else None
        if variant is None:
            if not ctx.reply.has_error:
                ctx.reply.text(f"**{product.name}** có các gói: {describe_packs(product)}. Bạn lấy gói nào, số lượng bao nhiêu?")
            ctx.reply.quick(*(format_weight(v.weight) for v in packs))
        else:
            if not ctx.reply.has_error:
                ctx.reply.text(
                    f"**{product.name}** gói {format_weight(variant.weight)} giá {format_money(variant.price)}. "
                    "Bạn lấy mấy gói?"
                )
            ctx.reply.quick(*(f"{n} gói" for n in (1, 2, 3, 5) if n <= variant.available()))

    @staticmethod
    def _resolve_variant(ctx: ChatContext) -> ProductVariant | None:
        draft = ctx.draft
        product = ctx.product_by_id(draft.product_id)
        packs = product.sellable_variants()
        if draft.weight is None:
            if len(packs) == 1:
                draft.weight = packs[0].weight
            return packs[0] if len(packs) == 1 else None
        variant = product.find_variant(draft.weight)
        if variant and variant.available() > 0:
            return variant
        if variant:
            ctx.reply.error(f"Gói {format_weight(draft.weight)} đang hết hàng. Còn các gói: {describe_packs(product)}.")
        else:
            # "2kg nấm rơm" không có gói 2kg thì quy ra 2 gói 1kg
            bigger = [v for v in packs if draft.weight % v.weight == 0 and draft.weight > v.weight]
            if bigger and draft.quantity is None:
                draft.quantity = draft.weight // bigger[-1].weight
                draft.weight = bigger[-1].weight
                return bigger[-1]
            ctx.reply.error(f"{product.name} không có gói {format_weight(draft.weight)}. Các gói đang bán: {describe_packs(product)}.")
        draft.weight = None
        return None
class CollectReceiver(OrderState):
    """B3"""
    state = ChatState.NHAP_THONG_TIN
    next_state = ChatState.CHON_THANH_TOAN

    FIELDS = (
        ("name", validate_name, "Cho mình xin **họ tên người nhận** nhé."),
        ("phone", validate_phone, "**Số điện thoại** liên hệ của bạn là gì?"),
        ("address", validate_address, "Bạn cho mình xin **địa chỉ giao hàng**."),
    )

    def missing(self, ctx: ChatContext) -> str | None:
        return next((name for name, _, _ in self.FIELDS if not getattr(ctx.draft, name)), None)

    def absorb(self, ctx: ChatContext) -> None:
        waiting, found = self.missing(ctx), ctx.entities
        if found.phone and (found.name or found.address):
            # Khách ghi nhiều thông tin trong một câu: "Lan 0901234567, 45 Nguyễn Huệ"
            if waiting == "name" and not found.name:
                found.name = ctx.message.split(found.phone)[0].strip(" ,.-")
                if not found.name and not any(char.isdigit() for char in found.address):
                    # "0901234567 Trần Thị Lan": phần sau số điện thoại không có số nhà nên là tên
                    found.name, found.address = found.address, None
            self.read_receiver(ctx)
            return
        # Khách trả lời câu bot vừa hỏi: tách số điện thoại ra, phần còn lại là câu trả lời
        rest = ctx.message
        if found.phone:
            self.fill(ctx, "phone", found.phone)
            rest = rest.replace(found.phone, " ").strip(" ,.;:-")
            if waiting == "phone":
                return
        if rest:
            self.fill(ctx, waiting, getattr(found, waiting) or rest)

    @classmethod
    def read_receiver(cls, ctx: ChatContext) -> None:
        """Lấy những thông tin người nhận khách đã ghi sẵn trong câu"""
        for name, _, _ in cls.FIELDS:
            value = getattr(ctx.entities, name)
            if value:
                cls.fill(ctx, name, value)

    @classmethod
    def fill(cls, ctx: ChatContext, field_name: str, value: str) -> None:
        validate = next(check for name, check, _ in cls.FIELDS if name == field_name)
        try:
            setattr(ctx.draft, field_name, validate(value))
        except DomainError as error:
            setattr(ctx.draft, field_name, None)
            ctx.reply.error(f"{error.detail} Bạn nhập lại giúp mình.")

    def is_done(self, ctx: ChatContext) -> bool:
        return self.missing(ctx) is None

    def ask(self, ctx: ChatContext) -> None:
        if not ctx.reply.has_error:
            waiting = self.missing(ctx)
            ctx.reply.text(next(question for name, _, question in self.FIELDS if name == waiting))
class ChoosePayment(OrderState):
    """B4"""
    state = ChatState.CHON_THANH_TOAN
    next_state = ChatState.XAC_NHAN

    def absorb(self, ctx: ChatContext) -> None:
        if ctx.entities.payment:
            ctx.draft.payment_method = ctx.entities.payment.value

    def is_done(self, ctx: ChatContext) -> bool:
        return ctx.draft.payment_method is not None

    def ask(self, ctx: ChatContext) -> None:
        ctx.reply.text("Bạn muốn thanh toán bằng cách nào?")
        ctx.reply.button("Chuyển khoản QR", "pay:VIETQR", "Quét mã VietQR")
        ctx.reply.button("Tiền mặt khi nhận hàng", "pay:COD", "Trả cho người giao")


class ConfirmOrder(OrderState):
    """B5"""
    state = ChatState.XAC_NHAN
    next_state = ChatState.CHO_THANH_TOAN

    def absorb(self, ctx: ChatContext) -> None:
        pass

    def is_done(self, ctx: ChatContext) -> bool:
        return False  # chỉ nút Xác nhận mới được đi tiếp

    def ask(self, ctx: ChatContext) -> None:
        draft = ctx.draft
        lines = ctx.order_lines()
        quote = ctx.orders.quote(lines, draft.address)
        # Khóa mới cho mỗi phiếu: nút của phiếu cũ hết hiệu lực, bấm hai lần chỉ ra một đơn
        draft.confirm_key = uuid.uuid4().hex
        draft.shown_total = quote.total

        ctx.reply.text("Bạn kiểm tra lại đơn hàng giúp mình nhé:")
        ctx.reply.summary(OrderSummary(
            lines=[
                SummaryLine(
                    name=v.product.name, detail=f"{v.product.code} · {format_weight(v.weight)} × {q}",
                    image_url=v.product.image_url, line_total=v.price * q,
                )
                for v, q in lines
            ],
            subtotal=quote.subtotal, shipping_fee=quote.shipping_fee, total=quote.total,
            receiver_name=draft.name, phone=draft.phone, address=draft.address,
            payment_method=PaymentMethod(draft.payment_method).label,
        ))
        ctx.reply.button("Xác nhận", f"confirm_order:{draft.confirm_key}")
        ctx.reply.button("Hủy bỏ", "cancel_flow")
        quick = ["Sửa địa chỉ", "Đổi số lượng", "Thêm sản phẩm"]
        old_items = [v for v, _ in lines if str(v.id) not in draft.previous]
        if draft.previous and old_items:
            ctx.reply.text(f"Phiếu này gồm cả {len(old_items)} món đang có sẵn trong giỏ của bạn.")
            quick.insert(0, "Chỉ đặt món vừa chọn")
        ctx.reply.quick(*quick)
class OrderFlow:
    """Chạy các bước theo thứ tự"""

    def __init__(self):
        steps = (ChooseProduct(), ChoosePack(), CollectReceiver(), ChoosePayment(), ConfirmOrder())
        self.steps = {step.state: step for step in steps}

    def run(self, ctx: ChatContext, absorb: bool = True) -> None:
        """absorb=False: chỉ hỏi lại hoặc đi tiếp, không đọc câu vừa gõ (vì nó là nút bấm hay câu hỏi khác)"""
        step = self.steps[ctx.session.state]
        if absorb:
            step.absorb(ctx)
        while step.is_done(ctx):
            step.leave(ctx)
            ctx.session.transition_to(step.next_state)
            step = self.steps[step.next_state]
        step.ask(ctx)

    def go_back(self, ctx: ChatContext, state: ChatState) -> None:
        """Quay lại một bước trước đó"""
        order = list(self.steps)
        if order.index(state) < order.index(ctx.session.state):
            ctx.session.transition_to(state)
        self.run(ctx, absorb=False)