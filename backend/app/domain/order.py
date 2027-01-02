"""Đơn hàng: tạo đơn, tính tiền và kiểm soát chuyển trạng thái"""
from __future__ import annotations

import secrets
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from app.domain.catalog import ProductVariant
from app.domain.clock import to_vn, utcnow
from app.domain.delivery import shipping_fee
from app.domain.enums import OrderChannel, OrderStatus, PaymentMethod, PaymentStatus
from app.domain.exceptions import InvalidTransitionError, ValidationError
from app.domain.receiver import Receiver
from app.domain.text import format_weight

# Bỏ các ký tự dễ đọc nhầm: 0/O, 1/I/L
CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"

# Bảng 4.1: trạng thái hiện tại -> các trạng thái được phép chuyển tới
ALLOWED_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.CHO_THANH_TOAN: {OrderStatus.CHO_XU_LY, OrderStatus.DA_HUY},
    OrderStatus.CHO_XU_LY: {OrderStatus.DA_XAC_NHAN, OrderStatus.DA_HUY},
    OrderStatus.DA_XAC_NHAN: {OrderStatus.DANG_GIAO, OrderStatus.DA_HUY},
    OrderStatus.DANG_GIAO: {OrderStatus.DA_GIAO},
    OrderStatus.DA_GIAO: set(),
    OrderStatus.DA_HUY: set(),
}


def new_order_code() -> str:
    """Ngày đặt + 6 ký tự ngẫu nhiên, ví dụ FH-20261126-K7M2QX (không đoán được)"""
    suffix = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
    return f"FH-{to_vn(utcnow()):%Y%m%d}-{suffix}"


@dataclass(eq=False)
class OrderItem:
    """Lưu lại tên và giá tại thời điểm mua, sau này đổi giá cũng không ảnh hưởng"""
    variant: ProductVariant
    product_name: str
    unit_price: int
    quantity: int
    id: int | None = None

    def line_total(self) -> int:
        return self.unit_price * self.quantity


@dataclass(eq=False)
class Payment:
    method: PaymentMethod
    amount: int
    qr_content: str | None = None
    paid_at: datetime | None = None
    confirmed_by: str | None = None
    id: int | None = None


@dataclass(eq=False)
class Order:
    code: str
    receiver_name: str
    phone: str
    address: str
    payment_method: PaymentMethod
    channel: OrderChannel
    items: list[OrderItem] = field(default_factory=list)
    note: str = ""
    subtotal: int = 0
    shipping_fee: int = 0
    total: int = 0
    status: OrderStatus = OrderStatus.CHO_XU_LY
    payment_status: PaymentStatus = PaymentStatus.CHUA_THANH_TOAN
    payment: Payment | None = None
    customer_id: int | None = None
    idempotency_key: str | None = None
    created_at: datetime = field(default_factory=utcnow)
    expires_at: datetime | None = None
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    @staticmethod
    def create(
        lines: list[tuple[ProductVariant, int]],
        receiver: Receiver,
        payment_method: PaymentMethod,
        channel: OrderChannel,
        free_ship_from: int,
        note: str = "",
        customer_id: int | None = None,
        idempotency_key: str | None = None,
    ) -> Order:
        """Cách duy nhất để tạo đơn: tiền hàng, phí giao và tổng tiền đều do hàm này tính, không nhận con số nào từ trình duyệt gửi lên"""
        if not lines:
            raise ValidationError("Đơn hàng chưa có sản phẩm nào.")
        items = []
        for variant, quantity in lines:
            if quantity <= 0:
                raise ValidationError("Số lượng phải lớn hơn 0.")
            name = f"{variant.product.name} - gói {format_weight(variant.weight)}"
            items.append(OrderItem(variant, name, variant.price, quantity))
        subtotal = sum(item.line_total() for item in items)
        fee = shipping_fee(receiver.address, subtotal, free_ship_from)
        return Order(
            code=new_order_code(), receiver_name=receiver.name, phone=receiver.phone,
            address=receiver.address, payment_method=payment_method, channel=channel,
            items=items, note=note.strip()[:300], subtotal=subtotal, shipping_fee=fee,
            total=subtotal + fee, customer_id=customer_id, idempotency_key=idempotency_key,
        )

    # --- Chuyển trạng thái -------------------------------------------------
    def _move_to(self, new_status: OrderStatus) -> None:
        """Mọi lần đổi trạng thái đều đi qua đây nên không thể nhảy cóc, ví dụ Chờ xử lý -> Đã giao"""
        if new_status not in ALLOWED_TRANSITIONS[self.status]:
            raise InvalidTransitionError(
                f"Đơn đang ở trạng thái “{self.status.label}” nên không thể chuyển sang “{new_status.label}”."
            )
        self.status = new_status

    def wait_for_payment(self, minutes: int) -> None:
        """Đơn QR vừa tạo: giữ hàng và chờ tiền trong số phút quy định"""
        self.status = OrderStatus.CHO_THANH_TOAN
        self.expires_at = self.created_at + timedelta(minutes=minutes)

    def mark_paid(self, confirmed_by: str) -> None:
        """Đã nhận tiền chuyển khoản: Chờ thanh toán -> Chờ xử lý"""
        if self.status is not OrderStatus.CHO_THANH_TOAN:
            raise InvalidTransitionError(
                f"Đơn đang ở trạng thái “{self.status.label}” nên không thể xác nhận chuyển khoản."
            )
        self._move_to(OrderStatus.CHO_XU_LY)
        self._record_payment(confirmed_by)
        self.expires_at = None

    def confirm(self) -> None:
        self._move_to(OrderStatus.DA_XAC_NHAN)

    def ship(self) -> None:
        self._move_to(OrderStatus.DANG_GIAO)

    def complete(self, confirmed_by: str) -> None:
        """Giao xong"""
        self._move_to(OrderStatus.DA_GIAO)
        if self.payment_status is PaymentStatus.CHUA_THANH_TOAN:
            self._record_payment(confirmed_by)

    def cancel(self) -> None:
        """Khách hoặc cửa hàng hủy: chỉ khi Chờ xử lý hoặc Đã xác nhận"""
        if self.status is OrderStatus.CHO_THANH_TOAN:
            raise InvalidTransitionError("Đơn chờ thanh toán sẽ tự hủy khi hết hạn, không cần hủy tay.")
        self._move_to(OrderStatus.DA_HUY)
        self._release_stock()
        if self.payment_status is PaymentStatus.DA_THANH_TOAN:
            self.payment_status = PaymentStatus.HOAN_TIEN

    def is_overdue(self, now: datetime | None = None) -> bool:
        return (
            self.status is OrderStatus.CHO_THANH_TOAN
            and self.expires_at is not None
            and self.expires_at <= (now or utcnow())
        )

    def expire(self, now: datetime | None = None) -> None:
        """Quá hạn chuyển khoản (BR07): hủy đơn và hoàn tồn kho"""
        if not self.is_overdue(now):
            raise InvalidTransitionError("Đơn chưa quá hạn thanh toán.")
        self._move_to(OrderStatus.DA_HUY)
        self._release_stock()

    def _release_stock(self) -> None:
        for item in self.items:
            item.variant.release(item.quantity)

    def _record_payment(self, confirmed_by: str) -> None:
        self.payment_status = PaymentStatus.DA_THANH_TOAN
        if self.payment:
            self.payment.paid_at = utcnow()
            self.payment.confirmed_by = confirmed_by
