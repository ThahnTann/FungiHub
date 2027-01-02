"""Nghiệp vụ đặt hàng"""
import logging
from dataclasses import dataclass

from app.application.payment import PaymentFactory
from app.application.ports import OrderEvent, OrderObserver
from app.domain.cart import Cart
from app.domain.catalog import ProductVariant
from app.domain.clock import utcnow
from app.domain.delivery import shipping_fee
from app.domain.enums import OrderChannel, OrderStatus, PaymentMethod
from app.domain.exceptions import (
    ConflictError, InvalidTransitionError, NotFoundError, OutOfStockError, PriceChangedError,
)
from app.domain.order import Order
from app.domain.receiver import Receiver, clean_phone
from app.domain.repositories import UnitOfWork
from app.domain.text import format_money

logger = logging.getLogger(__name__)

Lines = list[tuple[ProductVariant, int]]


@dataclass(frozen=True)
class Quote:
    subtotal: int
    shipping_fee: int

    @property
    def total(self) -> int:
        return self.subtotal + self.shipping_fee


@dataclass
class PlaceOrderCommand:
    cart: Cart
    lines: Lines
    receiver: Receiver
    payment_method: PaymentMethod
    channel: OrderChannel
    idempotency_key: str
    note: str = ""
    customer_id: int | None = None
    expected_total: int | None = None  # tổng tiền khách đã nhìn thấy


class OrderService:
    def __init__(
        self, uow: UnitOfWork, payments: PaymentFactory, observers: list[OrderObserver], free_ship_from: int,
    ):
        self.uow = uow
        self.payments = payments
        self.observers = observers
        self.free_ship_from = free_ship_from

    # --- Khách hàng ---------------------------------------------------------
    def quote(self, lines: Lines, address: str) -> Quote:
        subtotal = sum(variant.price * quantity for variant, quantity in lines)
        return Quote(subtotal, shipping_fee(address, subtotal, self.free_ship_from))

    def place_order(self, command: PlaceOrderCommand) -> tuple[Order, bool]:
        """Tạo đơn"""
        existing = self._find_duplicate(command)
        if existing:
            return existing, False

        order = Order.create(
            command.lines, command.receiver, command.payment_method, command.channel,
            self.free_ship_from, command.note, command.customer_id, command.idempotency_key,
        )
        # BR01: giá luôn lấy từ DB. Nếu khác số khách đã thấy thì hỏi lại chứ không tự tạo đơn
        if command.expected_total is not None and command.expected_total != order.total:
            raise PriceChangedError(
                f"Tổng tiền vừa đổi từ {format_money(command.expected_total)} thành "
                f"{format_money(order.total)}. Bạn kiểm tra lại rồi đặt giúp mình."
            )
        for variant, quantity in command.lines:  # BR02, BR03, BR09
            self._reserve(variant, quantity)
        self.payments.get(command.payment_method).prepare(order)
        self.uow.orders.add(order)
        for variant, _ in command.lines:
            command.cart.remove_variant(variant.id)

        try:
            self.uow.commit()
        except ConflictError:
            # Hai yêu cầu cùng khóa chạy song song: yêu cầu đến sau nhận lại đơn đã tạo (BR08)
            existing = self._find_duplicate(command)
            if existing:
                return existing, False
            raise
        self._notify(OrderEvent.CREATED, order)
        return order, True

    def get_for_customer(self, code: str, phone: str | None, customer_id: int | None) -> Order:
        """BR11: phải đúng chủ đơn, hoặc đúng cả mã đơn lẫn số điện thoại"""
        order = self.uow.orders.get_by_code(code.strip())
        is_owner = order and customer_id is not None and order.customer_id == customer_id
        is_phone_match = order and phone and order.phone == clean_phone(phone)
        if not (is_owner or is_phone_match):
            raise NotFoundError("Không tìm thấy đơn hàng khớp với mã đơn và số điện thoại này.")
        self._expire_if_overdue(order)
        return order

    def cancel_by_customer(self, code: str, phone: str | None, customer_id: int | None) -> Order:
        order = self.get_for_customer(code, phone, customer_id)
        return self._cancel(order)

    def list_of_customer(self, customer_id: int) -> list[Order]:
        return self.uow.orders.list_by_customer(customer_id)

    # --- Nhân viên ----------------------------------------------------------
    def get(self, order_id: str) -> Order:
        order = self.uow.orders.get(order_id)
        if order is None:
            raise NotFoundError("Không tìm thấy đơn hàng.")
        self._expire_if_overdue(order)
        return order

    def confirm_payment(self, order_id: str, staff_name: str) -> Order:
        order = self.get(order_id)
        order.mark_paid(staff_name)
        self.uow.commit()
        self._notify(OrderEvent.PAID, order)
        return order

    def change_status(self, order_id: str, new_status: OrderStatus, staff_name: str) -> Order:
        order = self.get(order_id)
        if new_status is OrderStatus.DA_HUY:
            return self._cancel(order)
        actions = {
            OrderStatus.DA_XAC_NHAN: order.confirm,
            OrderStatus.DANG_GIAO: order.ship,
            OrderStatus.DA_GIAO: lambda: order.complete(staff_name),
        }
        if new_status not in actions:
            raise InvalidTransitionError(f"Không thể chuyển đơn sang “{new_status.label}” bằng thao tác này.")
        actions[new_status]()
        self.uow.commit()
        self._notify(OrderEvent.STATUS_CHANGED, order)
        return order

    def expire_overdue(self) -> int:
        """BR07: hủy các đơn QR quá hạn"""
        count = 0
        for order in self.uow.orders.list_overdue(utcnow()):
            try:
                self._expire_if_overdue(order)
                count += 1
            except ConflictError:  # nhân viên vừa xác nhận tiền đúng lúc này, bỏ qua
                continue
        return count

    # --- Nội bộ -------------------------------------------------------------
    def _find_duplicate(self, command: PlaceOrderCommand) -> Order | None:
        """BR08: cùng khóa Idempotency-Key và cùng số điện thoại là cùng một lần đặt hàng"""
        order = self.uow.orders.get_by_idempotency_key(command.idempotency_key)
        if order and order.phone != command.receiver.phone:
            raise ConflictError("Khóa chống trùng đơn này đã được dùng cho một đơn khác.")
        return order

    def _reserve(self, variant: ProductVariant, quantity: int) -> None:
        try:
            variant.reserve(quantity)
        except OutOfStockError as error:
            # Các món đứng trước có thể đã bị trừ kho, phải bỏ hết: hoặc đặt được cả đơn, hoặc không gì cả
            self.uow.rollback()
            raise OutOfStockError(f"{variant.product.name}: {error.detail}") from error

    def _cancel(self, order: Order) -> Order:
        order.cancel()
        self.uow.commit()
        self._notify(OrderEvent.CANCELLED, order)
        return order

    def _expire_if_overdue(self, order: Order) -> None:
        """Gọi mỗi khi mở một đơn, để không phải chờ lượt quét định kỳ mới thấy đơn đã hết hạn"""
        if order.is_overdue():
            order.expire()
            self.uow.commit()
            self._notify(OrderEvent.EXPIRED, order)

    def _notify(self, event: OrderEvent, order: Order) -> None:
        for observer in self.observers:
            try:
                observer.notify(event, order)
            except Exception:  # lỗi gửi thông báo không được làm hỏng đơn hàng
                logger.exception("Gửi thông báo thất bại")
