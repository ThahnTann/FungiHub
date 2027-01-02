"""Trang quản trị: xử lý đơn hàng và tài khoản nhân viên"""


def test_staff_processes_qr_order(client, shop, staff):
    shop.add(quantity=2)
    shop.order(method="VIETQR")
    page = client.get("/api/admin/orders?status=CHO_THANH_TOAN", headers=staff).json()
    assert page["total"] == 1 and page["counts"]["CHO_THANH_TOAN"] == 1
    order_id = page["items"][0]["id"]
    url = f"/api/admin/orders/{order_id}"
    assert client.patch(f"{url}/status", json={"status": "DA_XAC_NHAN"}, headers=staff).status_code == 400
    paid = client.post(f"{url}/confirm-payment", headers=staff).json()
    assert (paid["status"], paid["payment_status"], paid["confirmed_by"]) == ("CHO_XU_LY", "DA_THANH_TOAN", "nhanvien")
    assert client.post(f"{url}/confirm-payment", headers=staff).status_code == 400
    for status in ("DA_XAC_NHAN", "DANG_GIAO", "DA_GIAO"):
        assert client.patch(f"{url}/status", json={"status": status}, headers=staff).json()["status"] == status
    assert client.patch(f"{url}/status", json={"status": "DA_HUY"}, headers=staff).status_code == 400


def test_search_orders_by_phone(client, shop, staff):
    shop.add()
    shop.order()
    assert client.get("/api/admin/orders?search=0901234567", headers=staff).json()["total"] == 1
    assert client.get("/api/admin/orders?search=0999999999", headers=staff).json()["total"] == 0


def test_manage_staff(client, admin):
    form = {"username": "nhanvien2", "full_name": "Nhân Viên Hai", "password": "MatKhau123", "role": "STAFF"}
    created = client.post("/api/admin/staff", json=form, headers=admin)
    assert created.status_code == 201
    assert client.post("/api/admin/staff", json=form, headers=admin).status_code == 409
    locked = {"full_name": "Nhân Viên Hai", "role": "STAFF", "is_active": False}
    assert client.put(f"/api/admin/staff/{created.json()['id']}", json=locked, headers=admin).json()["is_active"] is False
    credentials = {"username": "nhanvien2", "password": "MatKhau123"}
    assert client.post("/api/auth/login", json=credentials).status_code == 401
    me = next(s for s in client.get("/api/admin/staff", headers=admin).json() if s["username"] == "admin")
    assert client.put(f"/api/admin/staff/{me['id']}", json=locked, headers=admin).status_code == 400
    assert client.get("/api/admin/customers", headers=admin).json() == []
