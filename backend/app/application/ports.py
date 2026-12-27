"""Các "cổng" mà lớp application cần nhưng không tự cài đặt"""
from abc import ABC, abstractmethod
from enum import Enum

from app.domain.enums import Role
from app.domain.order import Order


class PasswordHasher(ABC):
    @abstractmethod
    def hash(self, password: str) -> str: ...

    @abstractmethod
    def verify(self, password: str, password_hash: str) -> bool: ...


class TokenService(ABC):
    access_seconds: int

    @abstractmethod
    def create_access_token(self, role: Role, user_id: int, name: str) -> str: ...

    @abstractmethod
    def read_access_token(self, token: str) -> tuple[Role, int]: ...

    @abstractmethod
    def new_refresh_token(self) -> str: ...

    @abstractmethod
    def hash_refresh_token(self, token: str) -> str: ...


class QrGenerator(ABC):
    @abstractmethod
    def png(self, amount: int, content: str) -> bytes: ...


class OrderEvent(str, Enum):
    CREATED = "ORDER_CREATED"
    PAID = "ORDER_PAID"
    STATUS_CHANGED = "ORDER_STATUS_CHANGED"
    CANCELLED = "ORDER_CANCELLED"
    EXPIRED = "ORDER_EXPIRED"


class OrderObserver(ABC):
    """Observer: bên nhận tin khi đơn hàng có thay đổi"""

    @abstractmethod
    def notify(self, event: OrderEvent, order: Order) -> None: ...
