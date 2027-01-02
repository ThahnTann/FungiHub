"""DTO của mảng giỏ hàng và đơn hàng"""
from dataclasses import dataclass

from pydantic import Field

from app.application.dto.common import Dto, UtcDatetime
from app.domain.cart import Cart
from app.domain.enums import OrderChannel, OrderStatus, PaymentMethod, PaymentStatus
from app.domain.order import ALLOWED_TRANSITIONS, Order
from app.domain.text import format_weight


class CartItemIn(Dto):
    variant_id: int
    quantity: int = Field(1, gt=0, le=1000)


class QuantityIn(Dto):
    quantity: int = Field(gt=0, le=1000)


class CartItemOut(Dto):
    id: int
    variant_id: int
    product_id: int
    code: str
    name: str
    image_url: str
    weight_label: str
    price: int
    quantity: int
    stock: int
    line_total: int


class CartOut(Dto):
    items: list[CartItemOut]
    count: int
    subtotal: int
    free_ship_from: int

    @staticmethod
    def of(cart: Cart, free_ship_from: int) -> "CartOut":
        items = [
            CartItemOut(
                id=item.id, variant_id=item.variant.id, product_id=item.variant.product.id,
                code=item.variant.product.code, name=item.variant.product.name,
                image_url=item.variant.product.image_url, weight_label=format_weight(item.variant.weight),
                price=item.variant.price, quantity=item.quantity,
                stock=item.variant.available() if item.variant.product.is_active else 0,
                line_total=item.line_total(),
            )
            for item in cart.items
        ]
        return CartOut(
            items=items, count=sum(i.quantity for i in items), subtotal=cart.total(), free_ship_from=free_ship_from,
        )


class QuoteIn(Dto):
    address: str = Field("", max_length=200)


class QuoteOut(Dto):
    subtotal: int
    shipping_fee: int
    total: int
    address: str


class OrderIn(Dto):
    """Không có giá tiền: giá luôn lấy từ DB"""
    receiver_name: str
    phone: str
    address: str
    note: str = Field("", max_length=300)
    payment_method: PaymentMethod
    expected_total: int | None = None


class PhoneIn(Dto):
    phone: str | None = None


class StatusIn(Dto):
    status: OrderStatus


@dataclass(frozen=True)
class BankInfo:
    name: str
    account: str
    holder: str
    is_demo: bool


class OrderItemOut(Dto):
    product_id: int
    code: str
    name: str
    image_url: str
    unit_price: int
    quantity: int
    line_total: int


class TransferOut(Dto):
    """Thông tin chuyển khoản, chỉ có khi đơn đang chờ thanh toán QR"""
    amount: int
    content: str
    bank_name: str
    account: str
    holder: str
    is_demo: bool
    qr_url: str


class OrderOut(Dto):
    code: str
    status: OrderStatus
    status_label: str
    payment_method: PaymentMethod
    payment_method_label: str
    payment_status: PaymentStatus
    payment_status_label: str
    receiver_name: str
    phone: str
    address: str
    note: str
    items: list[OrderItemOut]
    subtotal: int
    shipping_fee: int
    total: int
    created_at: UtcDatetime
    expires_at: UtcDatetime | None
    paid_at: UtcDatetime | None
    can_cancel: bool
    transfer: TransferOut | None

    @staticmethod
    def fields_of(order: Order, bank: BankInfo) -> dict:
        transfer = None
        if order.status is OrderStatus.CHO_THANH_TOAN:
            transfer = TransferOut(
                amount=order.total, content=order.payment.qr_content, bank_name=bank.name, account=bank.account,
                holder=bank.holder, is_demo=bank.is_demo, qr_url=f"/api/orders/{order.code}/qr?phone={order.phone}",
            )
        return dict(
            code=order.code, status=order.status, status_label=order.status.label,
            payment_method=order.payment_method, payment_method_label=order.payment_method.label,
            payment_status=order.payment_status, payment_status_label=order.payment_status.label,
            receiver_name=order.receiver_name, phone=order.phone, address=order.address, note=order.note,
            items=[
                OrderItemOut(
                    product_id=i.variant.product.id, code=i.variant.product.code, name=i.product_name,
                    image_url=i.variant.product.image_url, unit_price=i.unit_price, quantity=i.quantity,
                    line_total=i.line_total(),
                )
                for i in order.items
            ],
            subtotal=order.subtotal, shipping_fee=order.shipping_fee, total=order.total,
            created_at=order.created_at, expires_at=order.expires_at,
            paid_at=order.payment.paid_at if order.payment else None,
            can_cancel=order.status in (OrderStatus.CHO_XU_LY, OrderStatus.DA_XAC_NHAN), transfer=transfer,
        )

    @staticmethod
    def of(order: Order, bank: BankInfo) -> "OrderOut":
        return OrderOut(**OrderOut.fields_of(order, bank))


class OrderAdminOut(OrderOut):
    id: str
    channel: OrderChannel
    confirmed_by: str | None
    next_statuses: list[OrderStatus]

    @staticmethod
    def of(order: Order, bank: BankInfo) -> "OrderAdminOut":
        # Đơn chờ thanh toán chỉ đi tiếp bằng nút "Đã nhận tiền" hoặc tự hủy khi hết hạn
        waiting = order.status is OrderStatus.CHO_THANH_TOAN
        next_statuses = [] if waiting else [s for s in OrderStatus if s in ALLOWED_TRANSITIONS[order.status]]
        return OrderAdminOut(
            **OrderOut.fields_of(order, bank), id=order.id, channel=order.channel,
            confirmed_by=order.payment.confirmed_by if order.payment else None, next_statuses=next_statuses,
        )
