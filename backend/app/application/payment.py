"""Hình thức thanh toán: Strategy (mỗi cách trả tiền một lớp) và Factory (chọn lớp)"""
from abc import ABC, abstractmethod

from app.domain.enums import PaymentMethod
from app.domain.exceptions import ValidationError
from app.domain.order import Order, Payment


class PaymentStrategy(ABC):
    method: PaymentMethod

    @abstractmethod
    def prepare(self, order: Order) -> None:
        """Gắn thông tin thanh toán vào đơn vừa tạo"""


class CodPayment(PaymentStrategy):
    method = PaymentMethod.COD

    def prepare(self, order: Order) -> None:
        order.payment = Payment(self.method, order.total)


class VietQrPayment(PaymentStrategy):
    method = PaymentMethod.VIETQR

    def __init__(self, expire_minutes: int):
        self.expire_minutes = expire_minutes

    def prepare(self, order: Order) -> None:
        # Nội dung chuyển khoản chỉ gồm chữ và số nên bỏ dấu gạch trong mã đơn
        order.payment = Payment(self.method, order.total, qr_content=order.code.replace("-", ""))
        order.wait_for_payment(self.expire_minutes)


class PaymentFactory:
    """Nhận tên hình thức, trả về lớp xử lý"""

    def __init__(self, strategies: list[PaymentStrategy]):
        self._strategies = {strategy.method: strategy for strategy in strategies}

    def get(self, method: PaymentMethod) -> PaymentStrategy:
        strategy = self._strategies.get(method)
        if strategy is None:
            raise ValidationError("Hình thức thanh toán này chưa được hỗ trợ.")
        return strategy
