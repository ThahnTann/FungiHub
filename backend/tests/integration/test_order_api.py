"""API giỏ hàng và đặt hàng trên trang shop"""
from tests.conftest import RECEIVER


def test_cart_add_update_remove(client, shop):
    cart = shop.add(quantity=2).json()
    assert (cart["count"], cart["subtotal"]) == (2, 110_000)
    item = cart["items"][0]["id"]
    assert client.patch(f"/api/cart/items/{item}", json={"quantity": 3}).json()["subtotal"] == 165_000
    assert client.delete(f"/api/cart/items/{item}").status_code == 204
    assert client.get("/api/cart").json()["items"] == []


def test_cart_rejects_more_than_stock(client, shop):
    assert shop.add("BN02", 200, 7).status_code == 409
    assert shop.add("BN02", 200, 0).status_code == 400


def test_carts_of_two_visitors_are_separate(client, shop):
    item = shop.add().json()["items"][0]["id"]
    other = {"X-Session-Id": "phien-nguoi-khac"}
    assert client.get("/api/cart", headers=other).json()["items"] == []
    assert client.patch(f"/api/cart/items/{item}", json={"quantity": 9}, headers=other).status_code == 404


def test_quote(client, shop):
    shop.add(quantity=2)
    result = client.post("/api/cart/quote", json={"address": "88 Hùng Vương, Sa Đéc"}).json()
    assert (result["subtotal"], result["shipping_fee"], result["total"]) == (110_000, 30_000, 140_000)
    assert client.post("/api/cart/quote", json={"address": "Quận 1, TP.HCM"}).status_code == 400


def test_cod_order(client, shop, uow):
    shop.add(quantity=2)
    response = shop.order()
    order = response.json()
    assert response.status_code == 201
    assert (order["status"], order["total"], order["transfer"]) == ("CHO_XU_LY", 125_000, None)
    assert client.get("/api/cart").json()["items"] == []
    assert uow.products.get_by_code("BN01").find_variant(500).stock == 46


def test_same_idempotency_key_creates_one_order(client, shop, uow):
    shop.add(quantity=2)
    first, second = shop.order(key="khoa-trung-nhau"), shop.order(key="khoa-trung-nhau")
    assert (first.status_code, second.status_code) == (201, 200)
    assert first.json()["code"] == second.json()["code"]
    assert len(uow.orders.list_all()) == 1


def test_order_needs_valid_data(client, shop):
    assert shop.order().status_code == 400  # giỏ trống
    shop.add()
    assert shop.order(phone="123").status_code == 400
    assert shop.order(address="Hà Nội, Hoàn Kiếm").status_code == 400
    assert shop.order(payment_method="BITCOIN").status_code == 400
    assert client.post("/api/orders", json={**RECEIVER, "payment_method": "COD"}).status_code == 400  # thiếu khóa


def test_price_change_is_reported(client, shop, uow):
    shop.add(quantity=1)
    uow.products.get_by_code("BN01").find_variant(500).price = 60_000
    uow.commit()
    assert shop.order(expected_total=70_000).status_code == 409
    assert shop.order(expected_total=75_000).status_code == 201


def test_sold_out_while_in_cart(client, shop, uow):
    shop.add(quantity=3)
    uow.products.get_by_code("BN01").find_variant(500).stock = 2
    uow.commit()
    response = shop.order()
    assert response.status_code == 409
    assert "chỉ còn 2" in response.json()["detail"]
    assert uow.orders.list_all() == []


def test_lookup_needs_code_and_phone(client, shop):
    shop.add()
    code = shop.order().json()["code"]
    assert client.get(f"/api/orders/{code}?phone=0901234567").status_code == 200
    assert client.get(f"/api/orders/{code}?phone=0999999999").status_code == 404
    assert client.get(f"/api/orders/{code}").status_code == 404


def test_qr_order_shows_image_and_bank(client, shop):
    shop.add()
    order = shop.order(method="VIETQR").json()
    assert order["status"] == "CHO_THANH_TOAN"
    assert order["transfer"]["content"] == order["code"].replace("-", "")
    assert order["transfer"]["is_demo"] is True
    image = client.get(order["transfer"]["qr_url"])
    assert image.headers["content-type"] == "image/png"


def test_customer_cancels_order(client, shop, uow):
    shop.add(quantity=2)
    code = shop.order().json()["code"]
    assert client.post(f"/api/orders/{code}/cancel", json={"phone": "0999999999"}).status_code == 404
    assert client.post(f"/api/orders/{code}/cancel", json={"phone": RECEIVER["phone"]}).json()["status"] == "DA_HUY"
    assert client.post(f"/api/orders/{code}/cancel", json={"phone": RECEIVER["phone"]}).status_code == 400
    assert uow.products.get_by_code("BN01").find_variant(500).stock == 48


def test_lookup_accepts_phone_with_spaces_or_country_code(client, shop):
    shop.add()
    code = shop.order().json()["code"]
    for phone in ("0901 234 567", "+84901234567"):
        assert client.get(f"/api/orders/{code}", params={"phone": phone}).status_code == 200
