"""Khách hàng, nhân viên và refresh token"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.domain.clock import utcnow
from app.domain.enums import Role


@dataclass(eq=False)
class Customer:
    full_name: str
    phone: str
    email: str | None = None
    address: str = ""
    password_hash: str | None = None
    created_at: datetime = field(default_factory=utcnow)
    id: int | None = None

    @property
    def role(self) -> Role:
        return Role.CUSTOMER


@dataclass(eq=False)
class StaffUser:
    username: str
    full_name: str
    password_hash: str
    role: Role = Role.STAFF
    is_active: bool = True
    id: int | None = None


@dataclass(eq=False)
class RefreshToken:
    """Chỉ lưu bản băm của token"""
    token_hash: str
    role: Role
    user_id: int
    expires_at: datetime
    revoked_at: datetime | None = None
    id: int | None = None

    def is_expired(self) -> bool:
        return self.expires_at <= utcnow()

    def revoke(self) -> None:
        self.revoked_at = self.revoked_at or utcnow()
