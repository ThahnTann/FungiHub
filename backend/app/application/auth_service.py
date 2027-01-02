"""Đăng ký, đăng nhập và cấp lại token (refresh token xoay vòng)"""
from dataclasses import dataclass
from datetime import timedelta

from app.application.cart_service import CartService
from app.application.ports import PasswordHasher, TokenService
from app.domain.clock import utcnow
from app.domain.enums import Role
from app.domain.exceptions import AuthenticationError, ConflictError, ValidationError
from app.domain.receiver import clean_phone, validate_address, validate_name, validate_phone
from app.domain.repositories import UnitOfWork
from app.domain.users import Customer, RefreshToken, StaffUser

Account = Customer | StaffUser


@dataclass(frozen=True)
class LoginResult:
    account: Account
    access_token: str
    refresh_token: str
    expires_in: int


def validate_password(password: str) -> str:
    if len(password) < 8 or not any(c.isdigit() for c in password) or not any(c.isalpha() for c in password):
        raise ValidationError("Mật khẩu cần từ 8 ký tự, có cả chữ và số.")
    return password


class AuthService:
    def __init__(
        self, uow: UnitOfWork, hasher: PasswordHasher, tokens: TokenService, carts: CartService, refresh_days: int,
    ):
        self.uow = uow
        self.hasher = hasher
        self.tokens = tokens
        self.carts = carts
        self.refresh_days = refresh_days

    def register(
        self, full_name: str, phone: str, password: str, email: str | None, address: str, session_id: str | None,
    ) -> LoginResult:
        customer = Customer(
            full_name=validate_name(full_name),
            phone=validate_phone(phone),
            email=email.strip().lower() if email else None,
            address=validate_address(address) if address else "",
            password_hash=self.hasher.hash(validate_password(password)),
        )
        if self.uow.customers.find_by_login(customer.phone):
            raise ConflictError("Số điện thoại này đã có tài khoản.")
        if customer.email and self.uow.customers.find_by_login(customer.email):
            raise ConflictError("Email này đã có tài khoản.")
        self.uow.customers.add(customer)
        self.uow.flush()
        self.carts.merge_guest_cart(session_id, customer.id)
        return self._issue(customer)

    def login(self, login: str, password: str, session_id: str | None) -> LoginResult:
        """Nhân viên đăng nhập bằng tên đăng nhập, khách bằng số điện thoại hoặc email"""
        login = login.strip().lower()
        account = self.uow.staff.get_by_username(login) or self.uow.customers.find_by_login(
            login if "@" in login else clean_phone(login))
        # Sai tài khoản hay sai mật khẩu đều báo giống nhau để không lộ tài khoản nào có thật
        if (
            account is None
            or not account.password_hash
            or not self.hasher.verify(password, account.password_hash)
            or not getattr(account, "is_active", True)
        ):
            raise AuthenticationError("Tài khoản hoặc mật khẩu không đúng.")
        if isinstance(account, Customer):
            self.carts.merge_guest_cart(session_id, account.id)
        return self._issue(account)

    def refresh(self, refresh_token: str) -> LoginResult:
        """Đổi refresh token cũ lấy cặp token mới"""
        stored = self.uow.refresh_tokens.get_by_hash(self.tokens.hash_refresh_token(refresh_token))
        if stored is None:
            raise AuthenticationError("Phiên đăng nhập không hợp lệ.")
        if stored.revoked_at is not None:
            # Token cũ bị đem ra dùng lại: có thể đã bị đánh cắp nên thu hồi cả phiên
            self.uow.refresh_tokens.revoke_all(stored.role, stored.user_id)
            self.uow.commit()
            raise AuthenticationError("Phiên đăng nhập đã bị thu hồi. Bạn đăng nhập lại giúp mình.")
        account = self.find_account(stored.role, stored.user_id)
        if stored.is_expired() or account is None:
            raise AuthenticationError("Phiên đăng nhập đã hết hạn.")
        stored.revoke()
        return self._issue(account)

    def logout(self, refresh_token: str | None) -> None:
        if not refresh_token:
            return
        stored = self.uow.refresh_tokens.get_by_hash(self.tokens.hash_refresh_token(refresh_token))
        if stored:
            stored.revoke()
            self.uow.commit()

    def find_account(self, role: Role, user_id: int) -> Account | None:
        if role is Role.CUSTOMER:
            return self.uow.customers.get(user_id)
        staff = self.uow.staff.get(user_id)
        return staff if staff and staff.is_active else None

    def update_profile(self, customer: Customer, full_name: str, email: str | None, address: str) -> Customer:
        email = email.strip().lower() if email else None
        owner = self.uow.customers.find_by_login(email) if email else None
        if owner and owner.id != customer.id:
            raise ConflictError("Email này đã có tài khoản khác dùng.")
        customer.full_name = validate_name(full_name)
        customer.email = email
        customer.address = validate_address(address) if address else ""
        self.uow.commit()
        return customer

    def _issue(self, account: Account) -> LoginResult:
        """Cấp access token (sống ngắn, gửi kèm mỗi yêu cầu) và refresh token (sống dài, nằm trong cookie)"""
        refresh_token = self.tokens.new_refresh_token()
        self.uow.refresh_tokens.add(RefreshToken(
            token_hash=self.tokens.hash_refresh_token(refresh_token),
            role=account.role,
            user_id=account.id,
            expires_at=utcnow() + timedelta(days=self.refresh_days),
        ))
        self.uow.commit()
        access_token = self.tokens.create_access_token(account.role, account.id, account.full_name)
        return LoginResult(account, access_token, refresh_token, self.tokens.access_seconds)
