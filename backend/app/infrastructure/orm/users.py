"""Bảng của mảng tài khoản"""
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Table

from app.domain.enums import Role
from app.domain.users import Customer, RefreshToken, StaffUser
from app.infrastructure.orm.base import enum_column, mapper, metadata

customers = Table(
    "customers", metadata,
    Column("id", Integer, primary_key=True),
    Column("full_name", String(50), nullable=False),
    Column("phone", String(10), nullable=False, unique=True),
    Column("email", String(120), unique=True),
    Column("address", String(255), nullable=False),
    Column("password_hash", String(255)),
    Column("created_at", DateTime, nullable=False),
)
staff_users = Table(
    "staff_users", metadata,
    Column("id", Integer, primary_key=True),
    Column("username", String(50), nullable=False, unique=True),
    Column("full_name", String(50), nullable=False),
    Column("password_hash", String(255), nullable=False),
    Column("role", enum_column(Role), nullable=False),
    Column("is_active", Boolean, nullable=False),
)
refresh_tokens = Table(
    "refresh_tokens", metadata,
    Column("id", Integer, primary_key=True),
    Column("token_hash", String(64), nullable=False, unique=True),
    Column("role", enum_column(Role), nullable=False),
    Column("user_id", Integer, nullable=False, index=True),
    Column("expires_at", DateTime, nullable=False),
    Column("revoked_at", DateTime),
)

mapper.map_imperatively(Customer, customers)
mapper.map_imperatively(StaffUser, staff_users)
mapper.map_imperatively(RefreshToken, refresh_tokens)
