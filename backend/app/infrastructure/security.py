"""Băm mật khẩu bằng Argon2id, tạo và kiểm tra JWT"""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher as Argon2
from argon2.exceptions import InvalidHashError, VerificationError

from app.application.ports import PasswordHasher, TokenService
from app.domain.enums import Role
from app.domain.exceptions import AuthenticationError

ALGORITHM = "HS256"


class Argon2PasswordHasher(PasswordHasher):
    def __init__(self):
        self._argon2 = Argon2()  # mặc định là Argon2id

    def hash(self, password: str) -> str:
        return self._argon2.hash(password)

    def verify(self, password: str, password_hash: str) -> bool:
        try:
            return self._argon2.verify(password_hash, password)
        except (VerificationError, InvalidHashError):
            return False


class JwtTokenService(TokenService):
    def __init__(self, secret: str, access_minutes: int):
        self._secret = secret
        self.access_seconds = access_minutes * 60

    def create_access_token(self, role: Role, user_id: int, name: str) -> str:
        now = datetime.now(timezone.utc)
        claims = {
            "sub": str(user_id), "role": role.value, "name": name, "jti": uuid.uuid4().hex,
            "iat": now, "exp": now + timedelta(seconds=self.access_seconds),
        }
        return jwt.encode(claims, self._secret, algorithm=ALGORITHM)

    def read_access_token(self, token: str) -> tuple[Role, int]:
        try:
            # Ép đúng thuật toán để không chấp nhận token "none"
            claims = jwt.decode(token, self._secret, algorithms=[ALGORITHM], options={"require": ["exp", "sub"]})
            return Role(claims["role"]), int(claims["sub"])
        except (jwt.PyJWTError, KeyError, ValueError) as error:
            raise AuthenticationError("Phiên đăng nhập không hợp lệ hoặc đã hết hạn.") from error

    def new_refresh_token(self) -> str:
        return secrets.token_urlsafe(48)

    def hash_refresh_token(self, token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()
