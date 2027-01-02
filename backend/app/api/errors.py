"""Xử lý lỗi tập trung"""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.domain import exceptions as ex

logger = logging.getLogger("fungihub.api")

# Lớp con phải đứng trước lớp cha
STATUS_CODES: list[tuple[type[ex.DomainError], int]] = [
    (ex.NotFoundError, 404),
    (ex.ConflictError, 409),
    (ex.AuthenticationError, 401),
    (ex.PermissionDeniedError, 403),
    (ex.TooManyRequestsError, 429),
    (ex.DomainError, 400),
]


def problem(status: int, title: str, detail: str, **extra) -> JSONResponse:
    body = {"type": f"https://httpstatuses.io/{status}", "title": title, "status": status, "detail": detail, **extra}
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    return JSONResponse(body, status_code=status, headers=headers, media_type="application/problem+json")


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ex.DomainError)
    def handle_domain_error(_request: Request, error: ex.DomainError):
        status = next(code for kind, code in STATUS_CODES if isinstance(error, kind))
        return problem(status, error.title, error.detail)

    @app.exception_handler(RequestValidationError)
    def handle_validation_error(_request: Request, error: RequestValidationError):
        fields = [{"field": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]} for e in error.errors()]
        names = ", ".join(f["field"] for f in fields if f["field"]) or "nội dung gửi lên"
        return problem(400, "Dữ liệu không hợp lệ", f"Bạn kiểm tra lại: {names}.", errors=fields)

    @app.exception_handler(HTTPException)
    def handle_http_error(_request: Request, error: HTTPException):
        title = "Không tìm thấy" if error.status_code == 404 else "Yêu cầu không hợp lệ"
        return problem(error.status_code, title, str(error.detail))

    @app.exception_handler(Exception)
    def handle_unexpected_error(request: Request, error: Exception):
        # Ghi chi tiết vào log, chỉ trả lời chung chung cho người dùng
        logger.exception("Lỗi không mong đợi tại %s %s", request.method, request.url.path, exc_info=error)
        return problem(500, "Lỗi hệ thống", "Có lỗi xảy ra, bạn thử lại sau ít phút.")
