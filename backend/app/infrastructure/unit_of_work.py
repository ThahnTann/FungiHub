"""Unit of Work bằng SQLAlchemy: các repository dùng chung một phiên làm việc"""
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

import app.infrastructure.orm  # noqa: F401  (nối lớp domain với bảng)
from app.domain.catalog import Faq, Mushroom, Recipe, Tag
from app.domain.exceptions import ConflictError
from app.domain.repositories import UnitOfWork
from app.infrastructure.repositories.base import SqlRepository
from app.infrastructure.repositories.catalog import SqlProductRepository
from app.infrastructure.repositories.chat import SqlChatRepository
from app.infrastructure.repositories.sales import SqlCartRepository, SqlOrderRepository
from app.infrastructure.repositories.users import SqlCustomerRepository, SqlRefreshTokenRepository, SqlStaffRepository


class SqlUnitOfWork(UnitOfWork):
    def __init__(self, session: Session):
        self.session = session
        self.products = SqlProductRepository(session)
        self.mushrooms = SqlRepository(session, Mushroom)
        self.recipes = SqlRepository(session, Recipe)
        self.tags = SqlRepository(session, Tag)
        self.faqs = SqlRepository(session, Faq)
        self.carts = SqlCartRepository(session)
        self.orders = SqlOrderRepository(session)
        self.customers = SqlCustomerRepository(session)
        self.staff = SqlStaffRepository(session)
        self.refresh_tokens = SqlRefreshTokenRepository(session)
        self.chats = SqlChatRepository(session)

    def flush(self) -> None:
        self._run(self.session.flush)

    def commit(self) -> None:
        self._run(self.session.commit)

    def rollback(self) -> None:
        self.session.rollback()

    def _run(self, action) -> None:
        """Đổi lỗi của SQLAlchemy thành lỗi nghiệp vụ để lớp trên không phải biết về DB"""
        try:
            action()
        except StaleDataError as error:
            self.session.rollback()
            raise ConflictError("Dữ liệu vừa được người khác cập nhật. Bạn thử lại giúp mình.") from error
        except IntegrityError as error:
            self.session.rollback()
            raise ConflictError("Dữ liệu bị trùng hoặc đang được dùng ở nơi khác.") from error
