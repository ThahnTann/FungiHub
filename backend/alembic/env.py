"""Alembic đọc địa chỉ DB từ app/config.py và so sánh với các bảng trong app/infrastructure/orm"""
from alembic import context

from app.config import get_settings
from app.infrastructure.database import build_engine
from app.infrastructure.orm import metadata


def run_migrations() -> None:
    engine = build_engine(get_settings().database_url)
    with engine.connect() as connection:
        # render_as_batch: SQLite không sửa được cột trực tiếp nên phải chép sang bảng mới
        context.configure(connection=connection, target_metadata=metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    context.configure(url=get_settings().database_url, target_metadata=metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    run_migrations()