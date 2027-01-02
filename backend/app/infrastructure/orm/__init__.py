"""Import đủ các file bảng để SQLAlchemy và Alembic nhìn thấy toàn bộ mô hình"""
from app.infrastructure.orm import catalog, chat, sales, users  # noqa: F401
from app.infrastructure.orm.base import metadata  # noqa: F401