"""Thông tin người nhận: kiểm tra họ tên, số điện thoại, địa chỉ (BR04, BR05)"""
import re
from dataclasses import dataclass

from app.domain.delivery import find_zone
from app.domain.exceptions import ValidationError

PHONE_PATTERN = re.compile(r"^0[35789]\d{8}$")


def validate_name(value: str) -> str:
    name = " ".join((value or "").split())
    if not 2 <= len(name) <= 50:
        raise ValidationError("Họ tên cần từ 2 đến 50 ký tự.")
    if re.search(r"[\d<>@#$%^*=]", name):
        raise ValidationError("Họ tên không được chứa chữ số hoặc ký tự đặc biệt.")
    return name


def clean_phone(value: str) -> str:
    """Đưa về một cách viết: "0901 234 567" và "+84901234567" đều thành "0901234567"."""
    phone = re.sub(r"[\s.\-()]", "", value or "")
    return "0" + phone[3:] if phone.startswith("+84") else phone


def validate_phone(value: str) -> str:
    phone = clean_phone(value)
    if not PHONE_PATTERN.match(phone):
        raise ValidationError(
            "Số điện thoại cần đủ 10 chữ số và bắt đầu bằng 03, 05, 07, 08 hoặc 09."
        )
    return phone


def validate_address(value: str) -> str:
    """Trả về địa chỉ đầy đủ"""
    address = " ".join((value or "").split()).strip(" ,.")
    if len(address) < 5 or not re.search(r"[^\W\d_]{2,}", address):
        raise ValidationError("Địa chỉ chưa rõ. Bạn ghi số nhà, tên đường, phường/xã giúp mình.")
    if len(address) > 200:
        raise ValidationError("Địa chỉ dài quá 200 ký tự.")
    zone, is_explicit = find_zone(address)
    return address if is_explicit else f"{address}, {zone.name}"


@dataclass(frozen=True)
class Receiver:
    name: str
    phone: str
    address: str

    @staticmethod
    def create(name: str, phone: str, address: str) -> "Receiver":
        return Receiver(validate_name(name), validate_phone(phone), validate_address(address))
