"""API tài khoản"""
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Response

from app.api.deps import AccountDep, AuthServiceDep, CurrentCustomer, SettingsDep, VisitorDep
from app.api.rate_limit import login_limit
from app.application.auth_service import LoginResult
from app.application.dto.users import LoginIn, ProfileIn, RegisterIn, TokenOut, UserOut
from app.config import Settings
from app.domain.exceptions import AuthenticationError

router = APIRouter(prefix="/api/auth", tags=["Tài khoản"])
COOKIE = "fh_refresh"
RefreshCookie = Annotated[str | None, Cookie(alias=COOKIE)]


def send_tokens(response: Response, result: LoginResult, settings: Settings) -> TokenOut:
    response.set_cookie(
        COOKIE, result.refresh_token, max_age=settings.refresh_token_days * 86400, path="/api/auth",
        httponly=True, samesite="strict", secure=settings.cookie_secure,
    )
    return TokenOut(access_token=result.access_token, expires_in=result.expires_in, user=UserOut.of(result.account))


@router.post("/register", status_code=201, dependencies=[Depends(login_limit)])
def register(
    data: RegisterIn, response: Response, auth: AuthServiceDep, visitor: VisitorDep, settings: SettingsDep,
) -> TokenOut:
    result = auth.register(data.full_name, data.phone, data.password, data.email, data.address, visitor.session_id)
    return send_tokens(response, result, settings)


@router.post("/login", dependencies=[Depends(login_limit)])
def login(
    data: LoginIn, response: Response, auth: AuthServiceDep, visitor: VisitorDep, settings: SettingsDep,
) -> TokenOut:
    return send_tokens(response, auth.login(data.username, data.password, visitor.session_id), settings)


@router.post("/refresh")
def refresh(response: Response, auth: AuthServiceDep, settings: SettingsDep, token: RefreshCookie = None) -> TokenOut:
    if not token:
        raise AuthenticationError("Bạn chưa đăng nhập.")
    return send_tokens(response, auth.refresh(token), settings)


@router.post("/logout", status_code=204)
def logout(auth: AuthServiceDep, token: RefreshCookie = None) -> Response:
    auth.logout(token)
    response = Response(status_code=204)
    response.delete_cookie(COOKIE, path="/api/auth")
    return response


@router.get("/me")
def me(account: AccountDep) -> UserOut:
    if account is None:
        raise AuthenticationError("Bạn chưa đăng nhập.")
    return UserOut.of(account)


@router.put("/me")
def update_me(data: ProfileIn, customer: CurrentCustomer, auth: AuthServiceDep) -> UserOut:
    return UserOut.of(auth.update_profile(customer, data.full_name, data.email, data.address))
