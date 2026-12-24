"""Trang quản trị: sản phẩm, công thức, thống kê"""
from datetime import date, timedelta

NEW_PRODUCT = {
    "code": "TT02", "name": "Nấm thử nghiệm", "category": "TUOI", "summary": "Để test", "image_url": "images/mo.jpg",
    "variants": [{"weight": 200, "price": 30_000, "stock": 5, "expiry_date": str(date.today() + timedelta(days=5))}],
}


def product_form(client, admin, code):
    """Dữ liệu sản phẩm đúng dạng mà form sửa của trang quản trị gửi lên"""
    product = next(p for p in client.get("/api/admin/products", headers=admin).json() if p["code"] == code)
    return product["id"], {**product, "variants": product["raw_variants"]}


def test_create_update_hide_product(client, admin):
    mushroom = client.get("/api/admin/mushrooms", headers=admin).json()[0]["id"]
    created = client.post("/api/admin/products", json={**NEW_PRODUCT, "mushroom_id": mushroom}, headers=admin)
    assert created.status_code == 201
    product_id, form = product_form(client, admin, "TT02")
    form["name"] = "Nấm đã đổi tên"
    form["variants"].append({**NEW_PRODUCT["variants"][0], "weight": 500, "price": 70_000})
    assert client.put(f"/api/admin/products/{product_id}", json=form, headers=admin).status_code == 200
    shown = client.get("/api/products/TT02").json()
    assert shown["name"] == "Nấm đã đổi tên" and len(shown["variants"]) == 2
    assert client.delete(f"/api/admin/products/{product_id}", headers=admin).status_code == 204
    assert client.get("/api/products/TT02").status_code == 404


def test_duplicate_code_and_bad_image_are_rejected(client, admin):
    mushroom = client.get("/api/admin/mushrooms", headers=admin).json()[0]["id"]
    body = {**NEW_PRODUCT, "mushroom_id": mushroom}
    assert client.post("/api/admin/products", json={**body, "code": "BN01"}, headers=admin).status_code == 409
    assert client.post("/api/admin/products", json={**body, "image_url": "javascript:alert(1)"}, headers=admin).status_code == 400


def test_restock(client, admin):
    product_id, form = product_form(client, admin, "HS01")
    form["variants"][0]["stock"] = 12
    assert client.put(f"/api/admin/products/{product_id}", json=form, headers=admin).status_code == 200
    assert client.get("/api/products/HS01").json()["in_stock"] is True


def test_old_form_cannot_overwrite_stock_after_a_sale(client, admin, shop):
    """Quản trị mở form, khách mua mất 1 gói, quản trị bấm Lưu: phải báo chứ không ghi đè tồn kho"""
    product_id, form = product_form(client, admin, "BN01")
    for variant in form["variants"]:
        variant["known_stock"] = variant["stock"]
    before = shop.variant()["stock"]
    shop.add()
    shop.order()
    assert client.put(f"/api/admin/products/{product_id}", json=form, headers=admin).status_code == 409
    assert shop.variant()["stock"] == before - 1


def test_reports(client, shop, staff, admin):
    shop.add(quantity=2)
    shop.order(method="VIETQR")
    order_id = client.get("/api/admin/orders", headers=staff).json()["items"][0]["id"]
    assert client.get("/api/admin/reports/revenue", headers=admin).json()["total"] == 0
    client.post(f"/api/admin/orders/{order_id}/confirm-payment", headers=staff)
    report = client.get("/api/admin/reports/revenue?days=7", headers=admin).json()
    assert report["total"] == 125_000 and len(report["days"]) == 7
    assert report["top_products"][0]["code"] == "BN01"
    overview = client.get("/api/admin/reports/overview", headers=admin).json()
    assert overview["revenue_today"] == 125_000 and overview["to_process"] == 1
    assert "BN02" in {row["code"] for row in overview["low_stock"]}


def test_recipe_crud(client, admin):
    form = {"name": "Nấm hấp gừng", "ingredients": "Nấm\nGừng", "steps": "Hấp 10 phút", "cook_time": 10}
    recipe = client.post("/api/admin/recipes", json=form, headers=admin).json()
    updated = client.put(f"/api/admin/recipes/{recipe['id']}", json={**form, "cook_time": 12}, headers=admin)
    assert updated.json()["cook_time"] == 12
    assert client.delete(f"/api/admin/recipes/{recipe['id']}", headers=admin).status_code == 204
