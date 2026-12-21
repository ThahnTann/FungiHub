"""Cấu hình đọc từ biến môi trường hoặc file .env (mẫu: .env.example)"""
import sys
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BACKEND_DIR.parent / "frontend"

# Cửa sổ lệnh của Windows mặc định không in được tiếng Việt, nên chuyển sang UTF-8
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

DEV_JWT_SECRET = "chi-dung-khi-hoc-tap-hay-doi-khoa-nay-truoc-khi-trien-khai"
DEMO_BANK_ACCOUNT = "0000000000"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"  # development | production
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'fungihub.db').as_posix()}"

    jwt_secret: str = DEV_JWT_SECRET
    access_token_minutes: int = 30
    refresh_token_days: int = 7

    free_ship_from: int = 300_000
    qr_expire_minutes: int = 15

    # Tài khoản nhận tiền VietQR. Số 0000000000 là tài khoản DEMO, web sẽ hiện cảnh báo
    bank_bin: str = "970436"
    bank_name: str = "Vietcombank"
    bank_account: str = DEMO_BANK_ACCOUNT
    bank_account_name: str = "FUNGIHUB DEMO"

    cors_origins: str = "http://localhost:5500,http://127.0.0.1:5500"
    cookie_secure: bool = False  # đặt true khi chạy bằng HTTPS
    rate_limit_enabled: bool = True
    serve_frontend: bool = True

    # Tài khoản quản trị được tạo khi nạp dữ liệu mẫu
    seed_admin_password: str = ""
    seed_staff_password: str = ""
    # Bật: mỗi lần khởi động tự gia hạn lô nấm mẫu đã quá hạn (chỉ để demo)
    demo_restock: bool = False

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def bank_is_demo(self) -> bool:
        return self.bank_account == DEMO_BANK_ACCOUNT

    def check(self) -> None:
        """Không cho chạy bản triển khai với khóa JWT yếu hoặc khóa mẫu"""
        if self.is_production and (self.jwt_secret == DEV_JWT_SECRET or len(self.jwt_secret) < 32):
            raise RuntimeError("Hãy đặt JWT_SECRET riêng, dài từ 32 ký tự, trước khi triển khai.")


@lru_cache
def get_settings() -> Settings:
    return Settings()