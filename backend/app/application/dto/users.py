"""DTO của mảng tài khoản"""
from pydantic import Field

from app.application.dto.common import Dto, UtcDatetime
from app.domain.enums import Role
from app.domain.users import Customer, StaffUser

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterIn(Dto):
    full_name: str
    phone: str
    password: str = Field(max_length=128)
    email: str | None = Field(None, pattern=EMAIL_PATTERN, max_length=120)
    address: str = ""


class LoginIn(Dto):
    username: str = Field(min_length=1, max_length=120, description="Tên đăng nhập, số điện thoại hoặc email")
    password: str = Field(min_length=1, max_length=128)


class ProfileIn(Dto):
    full_name: str
    email: str | None = Field(None, pattern=EMAIL_PATTERN, max_length=120)
    address: str = ""


class UserOut(Dto):
    role: Role
    full_name: str
    phone: str | None = None
    email: str | None = None
    address: str | None = None

    @staticmethod
    def of(account: Customer | StaffUser) -> "UserOut":
        return UserOut.model_validate(account)


class TokenOut(Dto):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int
    user: UserOut


class CustomerOut(Dto):
    id: int
    full_name: str
    phone: str
    email: str | None
    address: str
    created_at: UtcDatetime


class StaffOut(Dto):
    id: int
    username: str
    full_name: str
    role: Role
    is_active: bool


class StaffIn(Dto):
    username: str = Field(pattern=r"^[a-z0-9_.]{3,50}$")
    full_name: str
    password: str = Field(max_length=128)
    role: Role


class StaffUpdateIn(Dto):
    full_name: str
    role: Role
    is_active: bool
    password: str | None = Field(None, max_length=128)
