"""Dependency Injection: nơi duy nhất quyết định dùng lớp cụ thể nào cho mỗi interface"""
from functools import lru_cache
from typing import Annotated, Iterator

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.application.auth_service import AuthService
from app.application.cart_service import CartService, Visitor
from app.application.catalog_service import CatalogService
from app.application.chatbot.knowledge_service import KnowledgeService
from app.application.chatbot.service import ChatbotService
from app.application.dto.sales import BankInfo
from app.application.order_service import OrderService
from app.application.payment import CodPayment, PaymentFactory, VietQrPayment
from app.application.report_service import ReportService
from app.config import Settings, get_settings
from app.domain.enums import Role
from app.domain.exceptions import AuthenticationError, PermissionDeniedError
from app.domain.repositories import UnitOfWork
from app.domain.users import Customer, StaffUser
from app.infrastructure.notifiers import EmailNotifier, LogNotifier
from app.infrastructure.security import Argon2PasswordHasher, JwtTokenService
from app.infrastructure.unit_of_work import SqlUnitOfWork
from app.infrastructure.vietqr import VietQrGenerator

SettingsDep = Annotated[Settings, Depends(get_settings)]


# --- Cơ sở dữ liệu ---------------------------------------------------------------
def get_uow(request: Request) -> Iterator[UnitOfWork]:
    """Mỗi request một phiên DB"""
    with request.app.state.session_factory() as session:
        yield SqlUnitOfWork(session)


UowDep = Annotated[UnitOfWork, Depends(get_uow)]


# --- Service -----------------------------------------------------------------------
def build_order_service(uow: UnitOfWork, settings: Settings) -> OrderService:
    payments = PaymentFactory([CodPayment(), VietQrPayment(settings.qr_expire_minutes)])
    return OrderService(uow, payments, [LogNotifier(), EmailNotifier()], settings.free_ship_from)


def get_order_service(uow: UowDep, settings: SettingsDep) -> OrderService:
    return build_order_service(uow, settings)


def get_cart_service(uow: UowDep) -> CartService:
    return CartService(uow)


def get_catalog_service(uow: UowDep) -> CatalogService:
    return CatalogService(uow)


def get_knowledge_service(uow: UowDep) -> KnowledgeService:
    return KnowledgeService(uow)


def get_report_service(uow: UowDep) -> ReportService:
    return ReportService(uow)


def get_bank(settings: SettingsDep) -> BankInfo:
    return BankInfo(settings.bank_name, settings.bank_account, settings.bank_account_name, settings.bank_is_demo)


def get_qr_generator(settings: SettingsDep) -> VietQrGenerator:
    return VietQrGenerator(settings.bank_bin, settings.bank_account)


@lru_cache
def get_hasher() -> Argon2PasswordHasher:
    return Argon2PasswordHasher()


OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]
CartServiceDep = Annotated[CartService, Depends(get_cart_service)]
CatalogServiceDep = Annotated[CatalogService, Depends(get_catalog_service)]
KnowledgeServiceDep = Annotated[KnowledgeService, Depends(get_knowledge_service)]
ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]
BankDep = Annotated[BankInfo, Depends(get_bank)]
QrDep = Annotated[VietQrGenerator, Depends(get_qr_generator)]
HasherDep = Annotated[Argon2PasswordHasher, Depends(get_hasher)]


def get_auth_service(uow: UowDep, carts: CartServiceDep, hasher: HasherDep, settings: SettingsDep) -> AuthService:
    tokens = JwtTokenService(settings.jwt_secret, settings.access_token_minutes)
    return AuthService(uow, hasher, tokens, carts, settings.refresh_token_days)


def get_chatbot(uow: UowDep, orders: OrderServiceDep, carts: CartServiceDep, bank: BankDep) -> ChatbotService:
    return ChatbotService(uow, orders, carts, bank)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
ChatbotDep = Annotated[ChatbotService, Depends(get_chatbot)]


# --- Người dùng hiện tại --------------------------------------------------------------
bearer = HTTPBearer(auto_error=False)


def get_account(
    auth: AuthServiceDep, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Customer | StaffUser | None:
    """Không gửi token = khách vãng lai"""
    if credentials is None:
        return None
    account = auth.find_account(*auth.tokens.read_access_token(credentials.credentials))
    if account is None:
        raise AuthenticationError("Tài khoản không còn hoạt động.")
    return account


AccountDep = Annotated[Customer | StaffUser | None, Depends(get_account)]


def get_optional_customer(account: AccountDep) -> Customer | None:
    return account if isinstance(account, Customer) else None


OptionalCustomer = Annotated[Customer | None, Depends(get_optional_customer)]


def get_customer(account: AccountDep) -> Customer:
    if account is None:
        raise AuthenticationError("Bạn cần đăng nhập.")
    if not isinstance(account, Customer):
        raise PermissionDeniedError("Chức năng này dành cho khách hàng.")
    return account


CurrentCustomer = Annotated[Customer, Depends(get_customer)]


def require_role(*roles: Role):
    """Thiếu token: 401"""
    def check(account: AccountDep) -> StaffUser:
        if account is None:
            raise AuthenticationError("Bạn cần đăng nhập.")
        if account.role not in roles:
            raise PermissionDeniedError("Tài khoản của bạn không có quyền dùng chức năng này.")
        return account
    return check


CurrentStaff = Annotated[StaffUser, Depends(require_role(Role.ADMIN, Role.STAFF))]
CurrentAdmin = Annotated[StaffUser, Depends(require_role(Role.ADMIN))]


def get_visitor(
    customer: OptionalCustomer,
    x_session_id: Annotated[str | None, Header(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9\-]+$")] = None,
) -> Visitor:
    return Visitor(x_session_id, customer.id if customer else None)


VisitorDep = Annotated[Visitor, Depends(get_visitor)]
