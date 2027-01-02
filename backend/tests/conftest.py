"""Đồ dùng chung cho mọi bài test"""
import os

# Phải đặt trước khi import app để test không đụng tới DB và file .env thật
os.environ.update(
    DATABASE_URL="sqlite:///:memory:", JWT_SECRET="khoa-chi-dung-cho-test-dai-hon-32-ky-tu", APP_ENV="test",
    RATE_LIMIT_ENABLED="false", SEED_ADMIN_PASSWORD="Admin@12345", SEED_STAFF_PASSWORD="NhanVien@12345",
    BANK_ACCOUNT="0000000000", FREE_SHIP_FROM="300000", QR_EXPIRE_MINUTES="15",
)

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.infrastructure.database import build_engine, build_session_factory
from app.infrastructure.orm import metadata
from app.infrastructure.unit_of_work import SqlUnitOfWork
from app.main import create_app
from seed.run import seed_all

SESSION = "phien-test-0001"
RECEIVER = {"receiver_name": "Trần Thị Lan", "phone": "0901234567", "address": "45 Nguyễn Huệ, Phường 2, TP. Cao Lãnh"}


@pytest.fixture(scope="session")
def sample_db():
    """Nạp dữ liệu mẫu đúng một lần, mỗi bài test nhận một bản sao cho nhanh"""
    engine = build_engine("sqlite:///:memory:")
    metadata.create_all(engine)
    with build_session_factory(engine)() as session:
        seed_all(SqlUnitOfWork(session), get_settings(), with_orders=False)
    yield engine
    engine.dispose()


@pytest.fixture
def app(sample_db):
    app = create_app("sqlite:///:memory:")
    with sample_db.connect() as source, app.state.engine.connect() as target:
        source.connection.driver_connection.backup(target.connection.driver_connection)
    yield app
    app.state.engine.dispose()


@pytest.fixture
def client(app):
    return TestClient(app, headers={"X-Session-Id": SESSION})


@pytest.fixture
def uow(app):
    """Nhìn thẳng vào DB để kiểm tra kết quả"""
    with app.state.session_factory() as session:
        yield SqlUnitOfWork(session)


def login(client, username, password):
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def admin(client):
    return login(client, "admin", "Admin@12345")


@pytest.fixture
def staff(client):
    return login(client, "nhanvien", "NhanVien@12345")


@pytest.fixture
def shop(client):
    return Shop(client)


class Shop:
    """Các thao tác mua hàng hay dùng trong test"""

    def __init__(self, client):
        self.client = client

    def variant(self, code="BN01", weight=500):
        product = self.client.get(f"/api/products/{code}").json()
        return next(v for v in product["variants"] if v["weight"] == weight)

    def add(self, code="BN01", weight=500, quantity=1):
        return self.client.post(
            "/api/cart/items", json={"variant_id": self.variant(code, weight)["id"], "quantity": quantity})

    def order(self, key="khoa-dat-hang-1", method="COD", headers=None, **changes):
        return self.client.post(
            "/api/orders", json={**RECEIVER, "payment_method": method, **changes},
            headers={"Idempotency-Key": key, **(headers or {})})