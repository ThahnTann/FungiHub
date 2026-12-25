"""Kiểm tra họ tên, số điện thoại, địa chỉ và phí giao hàng (BR04, BR05)"""
import pytest

from app.domain.delivery import shipping_fee
from app.domain.exceptions import ValidationError
from app.domain.receiver import validate_address, validate_name, validate_phone


@pytest.mark.parametrize("raw", ["0901234567", "090 123 4567", "0901.234.567", "+84901234567"])
def test_valid_phone_is_normalized(raw):
    assert validate_phone(raw) == "0901234567"


@pytest.mark.parametrize("raw", ["", "090123456", "09012345678", "0123456789", "abc", None])
def test_invalid_phone(raw):
    with pytest.raises(ValidationError):
        validate_phone(raw)


@pytest.mark.parametrize("raw", ["", "A", "x" * 51, "Lan 123", "<b>Lan</b>"])
def test_invalid_name(raw):
    with pytest.raises(ValidationError):
        validate_name(raw)


@pytest.mark.parametrize("address, fee", [
    ("12 Lê Lợi, TP. Cao Lãnh", 15_000),
    ("Ấp 1, xã Mỹ Xương, huyện Cao Lãnh", 25_000),
    ("88 Hùng Vương, Sa Đéc", 30_000),
    ("Chợ Lấp Vò", 30_000),
    ("12 Lê Lợi", 15_000),
])
def test_shipping_fee_by_zone(address, fee):
    assert shipping_fee(address, 100_000, 300_000) == fee


@pytest.mark.parametrize("address", ["1 Tràng Tiền, Hà Nội", "5 Lê Lợi, Quận 1, TP.HCM", "Ninh Kiều, Cần Thơ"])
def test_outside_area_is_rejected(address):
    with pytest.raises(ValidationError):
        validate_address(address)


def test_street_named_after_a_place_is_accepted():
    assert validate_address("45 Nguyễn Huệ, Phường 2") == "45 Nguyễn Huệ, Phường 2, TP. Cao Lãnh, Đồng Tháp"
