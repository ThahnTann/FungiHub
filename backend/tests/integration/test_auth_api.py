"""Đăng ký, đăng nhập, làm mới token và phân quyền"""
from fastapi.testclient import TestClient

from tests.conftest import login

LAN = {"full_name": "Trần Thị Lan", "phone": "0901234567", "password": "MatKhau123", "address": "12 Lê Lợi, TP. Cao Lãnh"}


def bearer(response):
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_register_login_and_profile(client):
    response = client.post("/api/auth/register", json=LAN)
    assert response.status_code == 201
    assert "refresh_token" not in response.json()
    assert "httponly" in response.headers["set-cookie"].lower()
    headers = login(client, "0901234567", "MatKhau123")
    assert client.get("/api/auth/me", headers=headers).json()["full_name"] == "Trần Thị Lan"
    updated = client.put("/api/auth/me", headers=headers, json={"full_name": "Lan Trần", "address": "Sa Đéc, Đồng Tháp"})
    assert updated.json()["full_name"] == "Lan Trần"


def test_register_rejects_duplicate_and_weak_password(client):
    client.post("/api/auth/register", json=LAN)
    assert client.post("/api/auth/register", json=LAN).status_code == 409
    assert client.post("/api/auth/register", json={**LAN, "phone": "0911111111", "password": "123"}).status_code == 400


def test_wrong_password_and_unknown_user_look_the_same(client):
    client.post("/api/auth/register", json=LAN)
    wrong = client.post("/api/auth/login", json={"username": LAN["phone"], "password": "saimatkhau1"})
    unknown = client.post("/api/auth/login", json={"username": "0977777777", "password": "saimatkhau1"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_password_is_stored_as_argon2id(client, uow):
    client.post("/api/auth/register", json=LAN)
    assert uow.customers.find_by_login(LAN["phone"]).password_hash.startswith("$argon2id$")


def test_refresh_rotates_and_detects_reuse(client, app):
    client.post("/api/auth/register", json=LAN)
    old = client.cookies.get("fh_refresh")
    assert client.post("/api/auth/refresh").status_code == 200
    assert client.cookies.get("fh_refresh") != old
    thief = TestClient(app, cookies={"fh_refresh": old})
    assert thief.post("/api/auth/refresh").status_code == 401
    # Token cũ bị dùng lại nghĩa là có kẻ lấy trộm: khóa luôn mọi phiên của tài khoản
    assert client.post("/api/auth/refresh").status_code == 401


def test_logout(client):
    client.post("/api/auth/register", json=LAN)
    assert client.post("/api/auth/logout").status_code == 204
    assert client.post("/api/auth/refresh").status_code == 401


def test_bad_token_is_rejected(client):
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer abc.def.ghi"}).status_code == 401
    assert client.get("/api/auth/me").status_code == 401


def test_guest_cart_follows_customer_after_login(client, shop):
    shop.add(quantity=2)
    headers = bearer(client.post("/api/auth/register", json=LAN))
    other_device = {**headers, "X-Session-Id": "thiet-bi-khac-1"}
    assert client.get("/api/cart", headers=other_device).json()["count"] == 2


def test_customer_sees_own_orders_only(client, shop):
    headers = bearer(client.post("/api/auth/register", json=LAN))
    variant = shop.variant()
    client.post("/api/cart/items", json={"variant_id": variant["id"], "quantity": 1}, headers=headers)
    code = shop.order(headers=headers).json()["code"]
    assert [o["code"] for o in client.get("/api/orders/mine", headers=headers).json()] == [code]
    assert client.get(f"/api/orders/{code}", headers=headers).status_code == 200
    stranger = bearer(client.post("/api/auth/register", json={**LAN, "phone": "0912345678"}))
    assert client.get("/api/orders/mine", headers=stranger).json() == []
    assert client.get(f"/api/orders/{code}", headers=stranger).status_code == 404


def test_admin_api_needs_token_and_role(client, staff):
    assert client.get("/api/admin/orders").status_code == 401
    assert client.get("/api/admin/products").status_code == 401
    customer = bearer(client.post("/api/auth/register", json=LAN))
    assert client.get("/api/admin/orders", headers=customer).status_code == 403
    assert client.get("/api/admin/orders", headers=staff).status_code == 200
    assert client.get("/api/admin/products", headers=staff).status_code == 403


def test_login_accepts_phone_with_spaces(client):
    account = {"full_name": "Trần Thị Lan", "phone": "0901 234 567", "password": "matkhau123"}
    assert client.post("/api/auth/register", json=account).status_code == 201
    result = client.post("/api/auth/login", json={"username": "0901 234 567", "password": "matkhau123"})
    assert result.status_code == 200
