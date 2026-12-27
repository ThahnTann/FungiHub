"""Khu vực giao hàng và phí ship (BR05, BR06)"""
import re
from dataclasses import dataclass

from app.domain.exceptions import ValidationError
from app.domain.text import normalize


@dataclass(frozen=True)
class DeliveryZone:
    name: str
    fee: int
    keywords: tuple[str, ...]


# Thứ tự quan trọng: cụm dài và cụ thể đặt trước ("huyện Cao Lãnh" trước "Cao Lãnh")
ZONES = (
    DeliveryZone("Huyện Cao Lãnh, Đồng Tháp", 25_000, ("huyen cao lanh",)),
    DeliveryZone("TP. Cao Lãnh, Đồng Tháp", 15_000, ("cao lanh",)),
    DeliveryZone("Sa Đéc, Đồng Tháp", 30_000, ("sa dec",)),
    DeliveryZone("Lấp Vò, Đồng Tháp", 30_000, ("lap vo",)),
)
DEFAULT_ZONE = ZONES[1]

# Những nơi chắc chắn nằm ngoài khu vực giao. Bỏ bớt tên trùng với tên đường/tên người
# phổ biến (Nguyễn Huệ, Điện Biên Phủ, Hòa Bình...) để không từ chối nhầm
OUTSIDE = (
    "ha noi", "ho chi minh", "hcm", "tphcm", "sai gon", "thu duc", "da nang", "hai phong",
    "can tho", "an giang", "long xuyen", "chau doc", "kien giang", "rach gia", "phu quoc",
    "vinh long", "tra vinh", "ben tre", "tien giang", "long an", "tay ninh", "binh duong",
    "dong nai", "bien hoa", "vung tau", "ca mau", "bac lieu", "soc trang", "hau giang",
    "lam dong", "da lat", "khanh hoa", "nha trang", "binh thuan", "ninh thuan", "dak lak",
    "gia lai", "quang nam", "quang ngai", "quang ninh", "nghe an", "thanh hoa", "hai duong",
    "nam dinh", "thai nguyen", "tp hue", "thanh pho hue", "thua thien hue",
    "hong ngu", "tan hong", "tam nong", "thap muoi", "lai vung",
    "huyen thanh binh", "huyen chau thanh",
)


def find_zone(address: str) -> tuple[DeliveryZone, bool]:
    """Trả về (khu vực, khách có ghi rõ khu vực hay không)"""
    text = f" {normalize(address)} "
    for zone in ZONES:
        if any(f" {keyword} " in text for keyword in zone.keywords):
            return zone, True
    if any(f" {place} " in text for place in OUTSIDE) or re.search(r" (quan|q) \d+ ", text):
        names = ", ".join(zone.name.split(",")[0] for zone in ZONES)
        raise ValidationError(f"FungiHub chưa giao tới khu vực này. Hiện cửa hàng giao tại: {names}.")
    return DEFAULT_ZONE, False


def shipping_fee(address: str, subtotal: int, free_ship_from: int) -> int:
    if subtotal >= free_ship_from:
        return 0
    return find_zone(address)[0].fee
