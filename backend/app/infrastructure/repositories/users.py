"""Truy vấn khách hàng, nhân viên và refresh token"""
from sqlalchemy import or_, select, update

from app.domain.clock import utcnow
from app.domain.enums import Role
from app.domain.repositories import CustomerRepository, RefreshTokenRepository, StaffRepository
from app.domain.users import Customer, RefreshToken, StaffUser
from app.infrastructure.repositories.base import SqlRepository


class SqlCustomerRepository(SqlRepository, CustomerRepository):
    entity = Customer

    def find_by_login(self, login: str) -> Customer | None:
        return self.session.scalar(select(Customer).where(or_(Customer.phone == login, Customer.email == login)))


class SqlStaffRepository(SqlRepository, StaffRepository):
    entity = StaffUser

    def get_by_username(self, username: str) -> StaffUser | None:
        return self.session.scalar(select(StaffUser).where(StaffUser.username == username))


class SqlRefreshTokenRepository(SqlRepository, RefreshTokenRepository):
    entity = RefreshToken

    def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        return self.session.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))

    def revoke_all(self, role: Role, user_id: int) -> None:
        self.session.execute(
            update(RefreshToken)
            .where(RefreshToken.role == role, RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=utcnow())
        )
