"""Chatbot tách đúng tên nấm, gói, số lượng, người nhận trong câu"""
import pytest

from app.application.chatbot.entities import EntityExtractor
from app.domain.catalog import Mushroom, Product
from app.domain.enums import PaymentMethod

PRODUCTS = [
    Product("BN01", "Nấm bào ngư trắng", Mushroom("Nấm bào ngư trắng", aliases=["nấm bào ngư", "bào ngư"])),
    Product("BN03", "Nấm bào ngư xám", Mushroom("Nấm bào ngư xám", aliases=["nấm bào ngư", "bào ngư"])),
    Product("NR01", "Nấm rơm", Mushroom("Nấm rơm")),
    Product("KC01", "Nấm kim châm", Mushroom("Nấm kim châm", aliases=["kim châm"])),
]


def extract(message):
    return EntityExtractor(PRODUCTS).extract(message)


def codes(message):
    return [[p.code for p in mention] for mention in extract(message).mentions]


def test_find_by_code_name_and_alias():
    assert codes("Đặt BN01 500g") == [["BN01"]]
    assert codes("cho hỏi nam kim cham") == [["KC01"]]
    assert codes("nấm bào ngư trắng") == [["BN01"]]
    assert codes("nấm bào ngư") == [["BN01", "BN03"]]
    assert codes("nấm rơm và kim châm khác gì") == [["NR01"], ["KC01"]]


@pytest.mark.parametrize("message, weight, quantity", [
    ("Đặt BN01 500g x2", 500, 2),
    ("mua 2 gói nấm rơm 500g", 500, 2),
    ("lấy 3 gói 1kg", 1000, 3),
    ("nửa ký nấm rơm", 500, None),
    ("hai gói 200 gram", 200, 2),
    ("1,5kg", 1500, None),
    ("mua nấm rơm", None, None),
    ("đặt -2 gói", None, -2),
])
def test_amounts(message, weight, quantity):
    result = extract(message)
    assert (result.weight, result.quantity) == (weight, quantity)


def test_full_order_sentence():
    result = extract("Đặt 2 gói nấm rơm 500g, giao cho Lan 0901234567, 12 Lê Lợi, trả tiền mặt")
    assert (result.weight, result.quantity) == (500, 2)
    assert (result.name, result.phone, result.address) == ("Lan", "0901234567", "12 Lê Lợi")
    assert result.payment is PaymentMethod.COD


def test_receiver_with_address_after_o():
    result = extract("giao cho Lan 0901234567 ở 12 Lê Lợi, chuyển khoản")
    assert (result.name, result.phone, result.address) == ("Lan", "0901234567", "12 Lê Lợi")
    assert result.payment is PaymentMethod.VIETQR


def test_order_code():
    assert extract("đơn fh-20261126-k7m2qx tới đâu rồi").order_code == "FH-20261126-K7M2QX"


@pytest.mark.parametrize("message", [
    "Nấm mọc sau vườn nhà tôi ăn được không?", "tôi hái được nấm trong rừng", "nấm lạ này ăn được không",
    "nấm tử thần có độc không", "gửi ảnh cây nấm cho shop xem", "nấm truffle giá bao nhiêu",
])
def test_unknown_mushroom(message):
    assert extract(message).unknown_mushroom


@pytest.mark.parametrize("message", [
    "Nấm này ăn được không", "Nấm rơm nấu món gì", "tôi muốn mua nấm", "Nấm nào nấu lẩu ngon?", "giao cho anh Nam Phương",
    "nấm bào ngư xào sả ớt", "Ăn chay nên mua nấm gì?",
])
def test_not_unknown_mushroom(message):
    assert not extract(message).unknown_mushroom