"""Điểm khởi động của backend: ghép cấu hình, DB, router và giao diện tĩnh"""
import asyncio
import contextlib
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.deps import build_order_service
from app.api.errors import register_error_handlers
from app.api.routers import (
    admin_catalog, admin_chatbot, admin_orders, admin_reports, admin_users, auth, cart, catalog, chat, orders,
)
from app.config import FRONTEND_DIR, get_settings
from app.infrastructure.database import build_engine, build_session_factory
from app.infrastructure.unit_of_work import SqlUnitOfWork

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("fungihub")

EXPIRE_CHECK_SECONDS = 30
# Trình duyệt chỉ được chạy JavaScript của chính trang web, chặn script lạ bị chèn vào
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; script-src 'self'; img-src 'self' data: blob: https:; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
    "connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
)


def expire_orders_once(app: FastAPI) -> None:
    with app.state.session_factory() as session:
        count = build_order_service(SqlUnitOfWork(session), get_settings()).expire_overdue()
    if count:
        logger.info("Đã tự hủy %s đơn quá hạn chuyển khoản", count)


async def expire_orders_forever(app: FastAPI) -> None:
    """BR07: cứ 30 giây tìm các đơn QR quá hạn để hủy và hoàn tồn kho"""
    while True:
        try:
            await asyncio.to_thread(expire_orders_once, app)
        except Exception:
            logger.exception("Không quét được đơn quá hạn")
        await asyncio.sleep(EXPIRE_CHECK_SECONDS)


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(expire_orders_forever(app))
    yield
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task


def create_app(database_url: str | None = None) -> FastAPI:
    settings = get_settings()
    settings.check()
    app = FastAPI(title="FungiHub API", version="1.0", description="Bán nấm sạch và chatbot FungiBot", lifespan=lifespan)
    app.state.engine = build_engine(database_url or settings.database_url)
    app.state.session_factory = build_session_factory(app.state.engine)

    app.add_middleware(
        CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
        allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Session-Id", "Idempotency-Key"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        if not request.url.path.startswith(("/docs", "/redoc")):  # trang Swagger cần tải script từ CDN
            response.headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
        if not request.url.path.startswith(("/api", "/images")):
            response.headers["Cache-Control"] = "no-cache"  # sửa giao diện là thấy ngay
        return response

    register_error_handlers(app)
    for module in (
        catalog, cart, orders, chat, auth, admin_catalog, admin_chatbot, admin_orders, admin_reports, admin_users,
    ):
        app.include_router(module.router)

    @app.get("/healthz", tags=["Hệ thống"])
    def health() -> dict:
        with app.state.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ok"}

    if settings.serve_frontend and FRONTEND_DIR.exists():
        app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
    return app


app = create_app()