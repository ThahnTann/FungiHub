"""Chạy toàn bộ web bằng một lệnh: python run.py 1) tạo file .env nếu chưa có, 2) tạo hoặc nâng cấp bảng, 3) nạp dữ liệu mẫu nếu DB còn trống, 4) mở máy chủ"""
import os
import secrets

import uvicorn
from alembic import command
from alembic.config import Config

from app.config import BACKEND_DIR


def create_env_file() -> None:
    env = BACKEND_DIR / ".env"
    if env.exists() or os.getenv("APP_ENV") == "production":
        return
    sample = (BACKEND_DIR / ".env.example").read_text(encoding="utf-8")
    env.write_text(sample.replace("JWT_SECRET=", f"JWT_SECRET={secrets.token_urlsafe(48)}", 1), encoding="utf-8")
    print("Đã tạo file .env từ .env.example")


def prepare_database() -> None:
    # import ở đây vì tới lúc này file .env mới chắc chắn đã có
    from seed.run import main as seed

    command.upgrade(Config(BACKEND_DIR / "alembic.ini"), "head")
    seed()


if __name__ == "__main__":
    os.chdir(BACKEND_DIR)  # bấm Run từ thư mục nào cũng chạy đúng
    create_env_file()
    prepare_database()
    port = int(os.getenv("PORT", "8000"))
    print(f"\n  Trang web:      http://localhost:{port}")
    print(f"  Trang quản trị: http://localhost:{port}/admin/login.html")
    print(f"  Swagger API:    http://localhost:{port}/docs\n")
    uvicorn.run("app.main:app", host=os.getenv("HOST", "127.0.0.1"), port=port,
                reload=os.getenv("RELOAD", "1") == "1", reload_dirs=["app"])