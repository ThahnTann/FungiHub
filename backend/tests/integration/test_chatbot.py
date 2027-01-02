"""Chatbot: hỏi đáp về nấm và đi trọn quy trình đặt hàng B1 -> B7"""
import pytest

from tests.conftest import SESSION


class Chat:
    def __init__(self, client, headers=None):
        self.client, self.headers = client, headers or {}

    def say(self, message="", action=None, product=None):
        response = self.client.post("/api/chat", headers=self.headers, json={
            "session_id": SESSION, "message": message, "action": action, "context_product_id": product})
        assert response.status_code == 200, response.text
        return response.json()

    def press(self, reply, label):
        button = next(b for b in reply["buttons"] if b["label"] == label)
        return self.say(label, action=button["action"])


@pytest.fixture
def chat(client):
    return Chat(client)


def orders(uow):
    uow.rollback()  # bỏ dữ liệu cũ đang nhớ để đọc lại từ DB
    return uow.orders.list_all()


# --- Hỏi đáp ----------------------------------------------------------------------
@pytest.mark.parametrize("question, expected", [
    ("Nấm rơm ăn được không?", "Ăn được"),
    ("Nấm kim châm có độc không?", "nấu chín kỹ"),
    ("Nấm rơm có chất gì?", "Chất đạm"),
    ("Nấm rơm nấu món gì?", "Nấm rơm kho tiêu"),
    ("Nấm rơm ăn với gì ngon?", "Thịt ba chỉ"),
    ("Bảo quản nấm rơm bao lâu?", "2 ngày"),
    ("Nấm rơm sơ chế thế nào?", "nước muối"),
    ("Bà bầu ăn nấm rơm được không?", "bác sĩ"),
    ("Nấm rơm bao nhiêu tiền?", "22.000đ"),
    ("Nấm rơm còn hàng không?", "còn 35"),
    ("Nấm hải sản còn hàng không?", "hết hàng"),
    ("Nấm rơm khác nấm đùi gà chỗ nào?", "Nấm đùi gà"),
    ("Phí ship bao nhiêu?", "15.000đ"),
    ("Cửa hàng có những loại nấm nào?", "nấm tươi"),
    ("linh chi ăn được không", "nấu nước uống"),
    ("xin chào", "FungiBot"),
    ("thời tiết hôm nay sao rồi", "chưa hiểu"),
])
def test_answers(chat, question, expected):
    assert expected in chat.say(question)["text"]


def test_this_mushroom_uses_page_context(chat, client):
    product = client.get("/api/products/NR01").json()["id"]
    assert "Nấm rơm" in chat.say("Nấm này có độc không?", product=product)["text"]


def test_asks_back_without_context_then_remembers_question(chat):
    reply = chat.say("Nấm này có độc không?")
    assert "loại nấm nào" in reply["text"] and "Nấm rơm" in reply["quick_replies"]
    assert "Không độc" in chat.say("Nấm rơm")["text"]


def test_suggest_by_tag(chat):
    reply = chat.say("Nấm nào nấu lẩu ngon?")
    assert "nấu lẩu" in reply["text"] and "KC01" in {p["code"] for p in reply["products"]}


@pytest.mark.parametrize("question", [
    "Nấm mọc sau vườn nhà tôi ăn được không?", "tôi hái được nấm trong rừng có độc không", "nấm tử thần ăn được không",
])
def test_refuses_wild_mushrooms(chat, question):
    text = chat.say(question)["text"]
    assert "115" in text and "không nên ăn" in text


def test_no_medical_advice_and_poisoning_goes_to_115(chat):
    assert "không tư vấn chữa bệnh" in chat.say("Linh chi chữa bệnh ung thư được không?")["text"]
    assert "115" in chat.say("Tôi ăn nấm xong bị đau bụng")["text"]


# --- Đặt hàng -------------------------------------------------------------------------
def test_step_by_step_order(chat, uow):
    reply = chat.say("Tôi muốn mua nấm bào ngư trắng")
    assert reply["state"] == "CHON_SO_LUONG" and reply["quick_replies"] == ["200g", "500g", "1kg"]
    assert "mấy gói" in chat.say("500g")["text"]
    reply = chat.say("2 gói")
    assert "110.000đ" in reply["text"] and reply["state"] == "NHAP_THONG_TIN" and reply["cart_changed"]
    assert "Số điện thoại" in chat.say("Trần Thị Lan")["text"]
    reply = chat.say("090123456")
    assert reply["is_error"] and "10 chữ số" in reply["text"]
    assert "địa chỉ" in chat.say("0901234567")["text"]
    reply = chat.say("45 Nguyễn Huệ, Phường 2, TP. Cao Lãnh")
    assert reply["state"] == "CHON_THANH_TOAN" and len(reply["buttons"]) == 2
    reply = chat.press(reply, "Tiền mặt khi nhận hàng")
    assert reply["state"] == "XAC_NHAN"
    assert reply["order_summary"]["total"] == 125_000 and reply["order_summary"]["phone"] == "0901234567"
    assert orders(uow) == []
    done = chat.press(reply, "Xác nhận")
    assert done["order"]["status"] == "CHO_XU_LY" and done["state"] == "IDLE"
    assert [o.total for o in orders(uow)] == [125_000]
    again = chat.press(reply, "Xác nhận")  # bấm lần hai
    assert "đã được xử lý" in again["text"] and len(orders(uow)) == 1


ONE_LINE = "Đặt 2 gói nấm rơm 500g, giao cho Lan 0901234567, 12 Lê Lợi, trả tiền mặt"


def test_one_sentence_order_goes_straight_to_confirmation(chat):
    reply = chat.say(ONE_LINE)
    summary = reply["order_summary"]
    assert reply["state"] == "XAC_NHAN"
    assert (summary["subtotal"], summary["total"], summary["receiver_name"]) == (100_000, 115_000, "Lan")
    assert "12 Lê Lợi" in summary["address"]


def test_qr_order_from_chat(chat, client, uow):
    reply = chat.say("Đặt BN01 500g x2 giao cho Trần Thị Lan 0901234567 ở 45 Nguyễn Huệ Cao Lãnh, chuyển khoản")
    done = chat.press(reply, "Xác nhận")
    assert done["state"] == "CHO_THANH_TOAN" and done["order"]["transfer"]["amount"] == 125_000
    assert client.get(done["qr_image"]).status_code == 200
    code = done["order"]["code"]
    assert "đối chiếu" in chat.say("Đã chuyển khoản", action=f"check_payment:{code}")["text"]
    assert "Chờ thanh toán" in chat.say("Đơn của tôi tới đâu rồi?")["text"]
    order = orders(uow)[0]
    order.mark_paid("nhanvien")
    uow.commit()
    assert "Chờ xử lý" in chat.say(f"đơn {code} tới đâu rồi")["text"]
    # Đặt tiếp đơn mới ngay sau khi có đơn chờ thanh toán
    # (thông tin người nhận đã nhập trong phiên nên không hỏi lại)
    assert chat.say("Đặt NR01 200g x1")["state"] == "CHON_THANH_TOAN"


def test_cancel_midway_restores_cart(chat, client, shop):
    shop.add("BN01", 500, 1)
    chat.say("Đặt BN01 500g x3")
    assert client.get("/api/cart").json()["count"] == 3
    assert chat.say("hủy")["state"] == "IDLE"
    assert client.get("/api/cart").json()["count"] == 1


def test_old_confirm_button_is_dead_after_cancel(chat, uow):
    reply = chat.say(ONE_LINE)
    chat.press(reply, "Hủy bỏ")
    assert "không còn hiệu lực" in chat.press(reply, "Xác nhận")["text"]
    assert orders(uow) == []


def test_edit_before_confirming(chat):
    chat.say(ONE_LINE)
    assert "địa chỉ" in chat.say("Sửa địa chỉ")["text"]
    reply = chat.say("88 Hùng Vương, Sa Đéc")
    assert reply["order_summary"]["shipping_fee"] == 30_000
    reply = chat.say("Đổi số lượng thành 3")
    assert reply["order_summary"]["subtotal"] == 150_000
    reply = chat.say("đổi số điện thoại thành 0912345678")
    assert reply["order_summary"]["phone"] == "0912345678"
    reply = chat.say("Đổi thanh toán sang chuyển khoản")
    assert reply["order_summary"]["payment_method"] == "Chuyển khoản QR"


def test_add_second_product(chat):
    chat.say(ONE_LINE)
    assert chat.say("Thêm sản phẩm")["state"] == "CHON_SAN_PHAM"
    reply = chat.say("Nấm kim châm 150g 1 gói")
    assert [line["name"] for line in reply["order_summary"]["lines"]] == ["Nấm rơm", "Nấm kim châm"]


def test_question_in_the_middle_does_not_lose_the_order(chat):
    chat.say("Đặt BN01 500g x2")
    reply = chat.say("Nấm rơm có độc không?")
    assert "Không độc" in reply["text"] and "họ tên" in reply["text"]
    assert reply["state"] == "NHAP_THONG_TIN"


def test_ambiguous_name_and_sold_out(chat):
    reply = chat.say("mua nấm bào ngư")
    assert set(reply["quick_replies"]) == {"Nấm bào ngư trắng", "Nấm bào ngư hồng", "Nấm bào ngư xám"}
    chat.say("hủy")
    reply = chat.say("Tôi muốn mua nấm hải sản")
    assert reply["is_error"] and "hết hàng" in reply["text"] and reply["products"]


def test_quantity_limits(chat):
    reply = chat.say("Đặt BN02 200g x99")
    assert reply["is_error"] and "chỉ còn 6" in reply["text"]
    assert chat.say("0")["is_error"]
    assert chat.say("2")["state"] == "NHAP_THONG_TIN"


def test_outside_delivery_area(chat):
    chat.say("Đặt BN01 500g x2 giao cho Lan 0901234567")
    reply = chat.say("1 Tràng Tiền, Hà Nội")
    assert reply["is_error"] and "chưa giao tới" in reply["text"]


def test_stock_is_checked_again_when_confirming(chat, uow):
    reply = chat.say(ONE_LINE)
    uow.products.get_by_code("NR01").find_variant(500).stock = 1
    uow.commit()
    reply = chat.press(reply, "Xác nhận")
    assert reply["is_error"] and orders(uow) == []


def test_price_is_checked_again_when_confirming(chat, uow):
    reply = chat.say(ONE_LINE)
    uow.products.get_by_code("NR01").find_variant(500).price = 60_000
    uow.commit()
    reply = chat.press(reply, "Xác nhận")
    assert reply["is_error"] and reply["order_summary"]["subtotal"] == 120_000
    assert chat.press(reply, "Xác nhận")["order"]["subtotal"] == 120_000


def test_cart_is_shared_with_shop(chat, shop):
    shop.add("BN01", 500, 2)
    chat.say("thanh toán giỏ hàng")
    for text in ("Trần Thị Lan", "0901234567", "12 Lê Lợi, Cao Lãnh"):
        chat.say(text)
    assert chat.say("tiền mặt")["order_summary"]["total"] == 125_000


def test_member_info_is_filled_in_and_forgotten_after_logout(client):
    account = {"full_name": "Trần Thị Lan", "phone": "0901234567", "password": "MatKhau123", "address": "12 Lê Lợi, TP. Cao Lãnh"}
    token = client.post("/api/auth/register", json=account).json()["access_token"]
    reply = Chat(client, {"Authorization": f"Bearer {token}"}).say("Đặt BN01 500g x2, tiền mặt")
    assert reply["state"] == "XAC_NHAN" and reply["order_summary"]["receiver_name"] == "Trần Thị Lan"
    assert Chat(client).say("Đặt BN01 500g x1")["state"] == "NHAP_THONG_TIN"


def test_lookup_needs_phone(chat, shop, client):
    shop.add()
    code = shop.order().json()["code"]
    stranger = {"session_id": "phien-nguoi-la-9"}
    ask = client.post("/api/chat", json={**stranger, "message": f"đơn {code} tới đâu rồi"}).json()
    assert "số điện thoại" in ask["text"] and ask["order"] is None
    assert client.post("/api/chat", json={**stranger, "message": "0999999999"}).json()["is_error"]
    client.post("/api/chat", json={**stranger, "message": f"tra cứu đơn {code}"})
    assert client.post("/api/chat", json={**stranger, "message": "0901234567"}).json()["order"]["code"] == code


def test_cancel_placed_order(chat, uow):
    chat.press(chat.say(ONE_LINE), "Xác nhận")
    reply = chat.say("Hủy đơn")
    assert "đã hủy đơn" in chat.press(reply, "Hủy đơn này")["text"]
    assert orders(uow)[0].status.value == "DA_HUY"


@pytest.mark.parametrize("message", ["", "   "])
def test_empty_message(client, message):
    assert client.post("/api/chat", json={"session_id": SESSION, "message": message}).status_code == 400


def test_message_too_long(client):
    assert client.post("/api/chat", json={"session_id": SESSION, "message": "a" * 501}).status_code == 400


def test_hidden_product_does_not_leak_stock(chat, shop, uow, client, admin):
    """Giỏ có hai món, một món vừa bị ẩn: không tạo đơn và không được trừ kho món còn lại"""
    shop.add("BN01", 500, 1)
    reply = chat.say(ONE_LINE)
    assert reply["state"] == "XAC_NHAN", reply["text"]
    before = shop.variant("BN01", 500)["stock"]
    uow.products.get_by_code("NR01").is_active = False
    uow.commit()

    reply = chat.press(reply, "Xác nhận")
    assert reply["is_error"] and "không còn bán" in reply["text"]
    assert orders(uow) == []
    assert shop.variant("BN01", 500)["stock"] == before


def test_switching_account_forgets_previous_receiver(client):
    """Hai tài khoản dùng chung một máy: người sau không được thấy thông tin của người trước"""
    tokens = []
    for name, phone in (("Nguyễn Văn An", "0911111111"), ("Lê Thị Bình", "0922222222")):
        result = client.post("/api/auth/register", json={
            "full_name": name, "phone": phone, "password": "matkhau123", "address": "12 Lý Thường Kiệt, TP. Cao Lãnh"})
        tokens.append({"Authorization": f"Bearer {result.json()['access_token']}"})
    Chat(client, tokens[0]).say("Đặt BN01 500g x1")
    second = Chat(client, tokens[1])
    second.say("Đặt BN01 500g x1")
    summary = second.say("tiền mặt")["order_summary"]
    assert (summary["receiver_name"], summary["phone"]) == ("Lê Thị Bình", "0922222222")


@pytest.mark.parametrize("answer", ["Trần Thị Lan 0901234567", "Trần Thị Lan, 0901 234 567", "0901234567 Trần Thị Lan"])
def test_name_and_phone_in_one_message(chat, answer):
    chat.say("Đặt BN01 500g x1")
    reply = chat.say(answer)
    assert not reply["is_error"], reply["text"]
    assert "địa chỉ" in reply["text"]