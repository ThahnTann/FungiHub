"""Interface truy cập dữ liệu"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Generic, TypeVar

from app.domain.cart import Cart
from app.domain.catalog import Faq, Mushroom, Product, ProductVariant, Recipe, Tag
from app.domain.chat import ChatMessage, ChatSession
from app.domain.enums import OrderStatus, Role
from app.domain.order import Order
from app.domain.users import Customer, RefreshToken, StaffUser

T = TypeVar("T")


class Repository(ABC, Generic[T]):
    @abstractmethod
    def get(self, entity_id) -> T | None: ...

    @abstractmethod
    def add(self, entity: T) -> None: ...

    @abstractmethod
    def delete(self, entity: T) -> None: ...

    @abstractmethod
    def list_all(self) -> list[T]: ...


class ProductRepository(Repository[Product]):
    @abstractmethod
    def list_active(self) -> list[Product]: ...

    @abstractmethod
    def get_by_code(self, code: str) -> Product | None: ...

    @abstractmethod
    def get_variant(self, variant_id: int) -> ProductVariant | None: ...

    @abstractmethod
    def variant_is_used(self, variant_id: int) -> bool:
        """Gói đã từng nằm trong đơn hàng hoặc giỏ hàng thì không được xóa"""


class CartRepository(Repository[Cart]):
    @abstractmethod
    def find(self, session_id: str | None, customer_id: int | None) -> Cart | None: ...


class OrderRepository(Repository[Order]):
    @abstractmethod
    def get_by_code(self, code: str) -> Order | None: ...

    @abstractmethod
    def get_by_idempotency_key(self, key: str) -> Order | None: ...

    @abstractmethod
    def list_overdue(self, now: datetime) -> list[Order]: ...

    @abstractmethod
    def list_by_customer(self, customer_id: int) -> list[Order]: ...

    @abstractmethod
    def search(self, status: OrderStatus | None, keyword: str, page: int, page_size: int) -> tuple[list[Order], int]: ...

    @abstractmethod
    def list_since(self, since: datetime) -> list[Order]: ...

    @abstractmethod
    def count_by_status(self) -> dict[OrderStatus, int]: ...


class CustomerRepository(Repository[Customer]):
    @abstractmethod
    def find_by_login(self, login: str) -> Customer | None:
        """Tìm theo số điện thoại hoặc email"""


class StaffRepository(Repository[StaffUser]):
    @abstractmethod
    def get_by_username(self, username: str) -> StaffUser | None: ...


class RefreshTokenRepository(Repository[RefreshToken]):
    @abstractmethod
    def get_by_hash(self, token_hash: str) -> RefreshToken | None: ...

    @abstractmethod
    def revoke_all(self, role: Role, user_id: int) -> None: ...


class ChatRepository(Repository[ChatSession]):
    @abstractmethod
    def get_by_session(self, session_id: str) -> ChatSession | None: ...

    @abstractmethod
    def recent_sessions(self, limit: int) -> list[ChatSession]: ...

    @abstractmethod
    def user_messages_since(self, since: datetime) -> list[ChatMessage]: ...


class UnitOfWork(ABC):
    """Gom mọi thay đổi của một request vào MỘT giao dịch: tạo đơn và trừ kho cùng thành công hoặc cùng bị hủy"""
    products: ProductRepository
    mushrooms: Repository[Mushroom]
    recipes: Repository[Recipe]
    tags: Repository[Tag]
    faqs: Repository[Faq]
    carts: CartRepository
    orders: OrderRepository
    customers: CustomerRepository
    staff: StaffRepository
    refresh_tokens: RefreshTokenRepository
    chats: ChatRepository

    @abstractmethod
    def flush(self) -> None:
        """Gửi thay đổi xuống DB để lấy id, chưa chốt giao dịch"""

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...
