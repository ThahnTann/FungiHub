"""Tách thông tin có trong câu: tên nấm, gói, số lượng, người nhận, mã đơn..."""
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field

from app.domain.catalog import Product
from app.domain.enums import PaymentMethod
from app.domain.text import normalize, strip_accents

NUMBER_WORDS = {"mot": 1, "hai": 2, "ba": 3, "bon": 4, "sau": 6, "bay": 7, "tam": 8, "chin": 9, "muoi": 10}
PACK = r"(?:goi|bich|hop|tui|phan|combo|set)"
WEIGHT = re.compile(r"(\d+(?:[.,]\d+)?)\s*(kg|kilo|ky|ki|can|gram|gam|gr|g)(?![a-wyz])")
QUANTITIES = [
    re.compile(r"(?:\bx|\*|\bsl\b|so luong)\s*:?\s*(-?\d{1,5})\b"),
    re.compile(rf"(-?\d{{1,5}})\s*{PACK}\b"),
    re.compile(r"\b(?:lay|mua|dat|them|order|chot)\s+(-?\d{1,5})\b"),
]
ORDER_CODE = re.compile(r"\bfh[\s-]?(\d{8})[\s-]?([a-z0-9]{6})\b")
PHONES = [
    re.compile(r"(?<!\d)0\d{9}(?!\d)"),
    re.compile(r"(?<![\d])(?:\+84|0)(?:[\s.\-]?\d){9}(?!\d)"),
    re.compile(r"(?<!\d)0\d{6,11}(?!\d)"),  # số nhập thiếu/thừa, để báo lỗi cho khách
]
PAY_COD = re.compile(r"\bcod\b|tien mat|khi nhan|nhan hang (?:roi )?(?:moi )?tra|tra tien sau")
PAY_QR = re.compile(r"\b(?:viet ?)?qr\b|chuyen khoan|\bck\b|\bbank")
PAY_TAIL = re.compile(
    r"[\s,.;]*(?:\bva\s+)?(?:thanh toan|tra (?:bang|tien|sau|khi|qr)|tien mat|chuyen khoan|\bck\b|\bcod\b|\bqr\b|vietqr).*$", re.S)
NAME_START = re.compile(
    r"\b(?:(?:giao|gui|ship)(?: hang)?(?: toi| den)? cho|nguoi nhan(?: la)?|(?:ho )?ten(?: (?:minh|toi|em|nguoi nhan))?(?: la)?)\s*:?\s+")
NAME_END = re.compile(r",|;|\n|\b(?:o|tai|dia chi|sdt|so dien thoai|dt)\b|\d")
ADDRESS_START = re.compile(r"\b(?:giao (?:hang )?(?:den|toi|ve|o|tai)|dia chi(?: (?:la|giao hang|nhan hang))*|ship (?:den|toi|ve))\s*:?\s+")
LEADING_JUNK = re.compile(r"^[\s,;:.\-]*(?:(?:o|tai|den|toi|ve|dia chi(?: la)?|dc)\b\s*:?\s*)?")

# Sau chữ "nấm" mà gặp những từ này thì không phải đang gọi tên một loại nấm
NOT_A_NAME = set(
    "nay nao gi do kia ay la cua co khong an nau lam de cho sach tuoi kho ngon tot re shop minh ban toi em duoc bao gia "
    "het con va voi thi nhu tren trong ben o hom mua dat xao nuong lau chien luoc hap chay loai the qua roi a nha nhe "
    "hay hoac khac duy giau giam it nhieu bo moi cung dang vay thap tong hop bi nuoi trong ve len day thom dai gion".split()
)
WILD = re.compile(
    r"nam .*\b(hoang da|hoang|moc (?:dai|hoang|ngoai|trong|o|tren|sau|tu|duoi)|trong rung|tu nhien|ngoai (?:vuon|rung|dong)|la mat)\b"
    r"|\bnam (?:rung|la$|la (?:an|co|nay))|\b(?:hai|nhat|bat gap|thay) (?:duoc )?.*nam .*(?:rung|vuon|dong|doi|nui)"
    r"|(?:gui|chup|xem|nhan (?:dien|biet)).*(?:anh|hinh).*nam|nam .*(?:trong|qua) (?:anh|hinh)")


@dataclass
class Entities:
    mentions: list[list[Product]] = field(default_factory=list)  # mỗi lần nhắc tên có thể ứng với vài sản phẩm
    unknown_mushroom: bool = False
    weight: int | None = None
    quantity: int | None = None
    bare_number: int | None = None  # khách chỉ gõ một con số
    name: str | None = None
    phone: str | None = None
    address: str | None = None
    payment: PaymentMethod | None = None
    order_code: str | None = None


class EntityExtractor:
    def __init__(self, products: list[Product], faq_phrases: Iterable[str] = ()):
        # Từ khóa câu hỏi thường gặp, ví dụ "phôi nấm": chữ "nấm" ở đây không phải tên một loại nấm
        self.faq_phrases = [normalize(phrase) for phrase in faq_phrases if phrase.strip()]
        self.aliases: dict[str, list[Product]] = {}
        for product in products:
            names = {product.code, product.name, product.mushroom.name, *product.mushroom.aliases}
            for alias in {normalize(name) for name in names if name.strip()}:
                self.aliases.setdefault(alias, []).append(product)
        # Tên dài so trước: "nấm bào ngư trắng" phải thắng "bào ngư"
        self.sorted_aliases = sorted(self.aliases, key=len, reverse=True)

    def extract(self, message: str) -> Entities:
        """Ví dụ "Đặt BN01 500g x2 cho Lan 0901234567": ra sản phẩm, gói 500g, số lượng 2, tên, số điện thoại"""
        raw = unicodedata.normalize("NFC", message)
        low = strip_accents(raw).lower()  # cùng độ dài với raw nên vị trí tìm được dùng cho cả hai
        result = Entities()
        result.mentions, rest = self._find_products(message)
        result.unknown_mushroom = self._is_unknown_mushroom(raw, normalize(message), rest)
        result.order_code = self._order_code(low)
        result.payment = self._payment(low)
        self._receiver(raw, low, result)
        self._amounts(low, result)
        return result

    # --- Tên nấm -----------------------------------------------------------------
    def _find_products(self, message: str) -> tuple[list[list[Product]], str]:
        """Trả về (các loại nấm được nhắc tới, câu đã che những tên đó)"""
        text = f" {normalize(message)} "
        found: list[tuple[int, list[Product]]] = []
        for alias in self.sorted_aliases:
            position = text.find(f" {alias} ")
            while position >= 0:
                found.append((position, self.aliases[alias]))
                # Che tên vừa tìm được để tên ngắn hơn không khớp lại lần nữa
                text = text[:position + 1] + "#" * len(alias) + text[position + 1 + len(alias):]
                position = text.find(f" {alias} ")
        mentions: list[list[Product]] = []
        for _, products in sorted(found, key=lambda pair: pair[0]):
            if products not in mentions:
                mentions.append(products)
        return mentions, text

    def _is_unknown_mushroom(self, raw: str, text: str, rest: str) -> bool:
        """Khách nhắc tới nấm hoang, hoặc "nấm + tên lạ" mà cửa hàng không bán, thì phải cảnh báo"""
        if WILD.search(text) or re.search(r"nấm (dại|lạ)\b", raw.lower()):
            return True
        # "Nam" có thể là tên người hoặc số năm: nếu câu có dấu thì phải viết đúng "nấm"
        if not raw.isascii() and "nấm" not in raw.lower():
            return False
        for phrase in self.faq_phrases:
            rest = rest.replace(f" {phrase} ", " # ")
        return any(word not in NOT_A_NAME for word in re.findall(r"\bnam ([a-z]+)", rest))

    # --- Gói và số lượng ------------------------------------------------------------
    @staticmethod
    def _amounts(low: str, result: Entities) -> None:
        """Xóa các con số không phải số lượng (mã đơn, điện thoại, số nhà) rồi mới đọc gói và số lượng"""
        text = ORDER_CODE.sub(" ", low)
        for pattern in PHONES:
            text = pattern.sub(" ", text)
        if result.address:  # đừng nhầm số nhà thành số lượng
            text = text.replace(strip_accents(result.address).lower(), " ")
        text = re.sub(r"\b[a-z]{2}\d{2}\b", " ", text)  # mã sản phẩm BN01
        text = re.sub(r"\bnua (kg|ky|ki|can)\b", "500g", text)
        text = re.sub(rf"\b({'|'.join(NUMBER_WORDS)})(?= (?:{PACK}|kg|ky|ki)\b)",
                      lambda m: str(NUMBER_WORDS[m.group(1)]), text)

        weight = WEIGHT.search(text)
        if weight:
            amount = float(weight.group(1).replace(",", "."))
            is_kilo = weight.group(2) in ("kg", "kilo", "ky", "ki", "can")
            result.weight = round(amount * 1000 if is_kilo else amount)
            text = text[:weight.start()] + " " + text[weight.end():]
        for pattern in QUANTITIES:
            quantity = pattern.search(text)
            if quantity:
                result.quantity = int(quantity.group(1))
                break
        if re.fullmatch(r"\s*-?\d{1,5}\s*", text) and result.weight is None:
            result.bare_number = int(text)

    # --- Người nhận và thanh toán ------------------------------------------------------
    @staticmethod
    def _order_code(low: str) -> str | None:
        match = ORDER_CODE.search(low)
        return f"FH-{match.group(1)}-{match.group(2).upper()}" if match else None

    @staticmethod
    def _payment(low: str) -> PaymentMethod | None:
        if PAY_COD.search(low):
            return PaymentMethod.COD
        return PaymentMethod.VIETQR if PAY_QR.search(low) else None

    @staticmethod
    def _receiver(raw: str, low: str, result: Entities) -> None:
        """Tìm số điện thoại trước vì chắc chắn nhất, rồi dựa vào vị trí của nó để cắt ra tên và địa chỉ"""
        phone = next((m for m in (p.search(low) for p in PHONES) if m), None)
        if phone:
            result.phone = raw[phone.start():phone.end()]

        start = NAME_START.search(low)
        if start:
            end = NAME_END.search(low, start.end())
            name = raw[start.end():end.start() if end else len(raw)].strip(" ,.:-")
            if normalize(name) not in ("", "minh", "toi", "em", "anh", "chi"):
                result.name = name

        address_at = None
        marker = ADDRESS_START.search(low)
        if marker:
            address_at = marker.end()
        elif phone:
            address_at = phone.end()
        if address_at is not None:
            end = len(low)
            if phone and phone.start() > address_at:
                end = phone.start()
            tail = PAY_TAIL.sub("", low[address_at:end])
            skip = LEADING_JUNK.match(tail).end()
            address = raw[address_at + skip:address_at + len(tail)].strip(" ,.;:-")
            if len(address) >= 5 and re.search(r"[^\W\d_]{2,}", address):
                result.address = address