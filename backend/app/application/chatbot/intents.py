"""Nhận diện ý định của câu hỏi bằng mẫu câu (Bảng 3.1 trong đề xuất)"""
import re
from enum import Enum

from app.domain.text import normalize


class Intent(str, Enum):
    NAM_HOANG = "nam_hoang_da"
    NGO_DOC = "ngo_doc"
    CHUA_BENH = "hoi_chua_benh"
    AN_DUOC = "hoi_an_duoc"
    DOC = "hoi_doc"
    DINH_DUONG = "hoi_dinh_duong"
    MON_AN = "hoi_mon_an"
    KET_HOP = "hoi_ket_hop"
    BAO_QUAN = "hoi_bao_quan"
    CHE_BIEN = "hoi_che_bien"
    DOI_TUONG = "hoi_doi_tuong"
    GIA = "hoi_gia"
    TON_KHO = "hoi_ton_kho"
    GIOI_THIEU = "gioi_thieu"
    GOI_Y = "goi_y"
    SO_SANH = "so_sanh"
    DAT_HANG = "dat_hang"
    NHAP_LIEU = "nhap_lieu"
    TRA_DON = "tra_don"
    HUY = "huy"
    SUA = "sua"
    FAQ = "hoi_cua_hang"
    CHAO_HOI = "chao_hoi"
    CAM_ON = "cam_on"
    KHONG_HIEU = "khong_hieu"


INTENT_LABELS = {
    "nam_hoang_da": "Nấm ngoài danh mục", "ngo_doc": "Dấu hiệu ngộ độc", "hoi_chua_benh": "Hỏi chữa bệnh",
    "hoi_an_duoc": "Ăn được không", "hoi_doc": "Có độc không", "hoi_dinh_duong": "Dinh dưỡng",
    "hoi_mon_an": "Nấu món gì", "hoi_ket_hop": "Ăn kèm với gì", "hoi_bao_quan": "Bảo quản bao lâu",
    "hoi_che_bien": "Cách sơ chế", "hoi_doi_tuong": "Ai ăn được", "hoi_gia": "Hỏi giá",
    "hoi_ton_kho": "Còn hàng không", "gioi_thieu": "Giới thiệu nấm", "goi_y": "Xin gợi ý",
    "so_sanh": "So sánh hai loại", "dat_hang": "Đặt hàng", "nhap_lieu": "Điền thông tin đơn",
    "tra_don": "Tra cứu đơn", "huy": "Hủy", "sua": "Sửa thông tin", "hoi_cua_hang": "Hỏi về cửa hàng",
    "chao_hoi": "Chào hỏi", "cam_on": "Cảm ơn", "khong_hieu": "Chưa hiểu",
}

# Những câu hỏi về một loại nấm cụ thể
MUSHROOM_INTENTS = {
    Intent.AN_DUOC, Intent.DOC, Intent.DINH_DUONG, Intent.MON_AN, Intent.KET_HOP, Intent.BAO_QUAN,
    Intent.CHE_BIEN, Intent.DOI_TUONG, Intent.GIA, Intent.TON_KHO, Intent.GIOI_THIEU,
}
QUESTION_INTENTS = MUSHROOM_INTENTS | {Intent.GOI_Y, Intent.SO_SANH}

ORDER_VERB = r"\b(mua|dat|order|chot|lay)\b"
QUESTION_WORD = r"\b(khong|gi|nao|sao|bao nhieu|may tien|the nao|bao lau)\b"

# Thứ tự là độ ưu tiên: luật đứng trước thắng luật đứng sau
RULES: list[tuple[Intent, str]] = [
    # An toàn luôn đứng đầu
    (Intent.NGO_DOC, r"\b(bi|co dau hieu|trieu chung|nghi) ngo doc|an nam .*\b(dau bung|buon non|non oi|chong mat)"),
    (Intent.CHUA_BENH, r"\b(chua|tri|dieu tri)\b.*\b(benh|ung thu|tieu duong|gan|da day|khoi)\b|thay thuoc"),
    (Intent.TRA_DON, r"\bfh \d{8}|\bdon\b.*\b(toi dau|den dau|dau roi|the nao|sao roi|tinh trang|trang thai|chua giao|bao gio|khi nao)\b"
                     r"|\b(tra cuu|kiem tra|theo doi|xem) (don|lai don)\b|^tra cuu$"),
    (Intent.SO_SANH, r"so sanh|\bkhac (gi|nhau|cho nao|the nao|biet)\b|\bkhac\b.*\b(cho nao|gi|the nao)\b|\b(hay|hoac)\b.*\bhon\b"),
    (Intent.DOI_TUONG, r"ba bau|mang thai|co thai|cho con bu|tre (em|nho|con)|em be|cho be\b|be (an|may)|nguoi (gia|lon tuoi|cao tuoi|benh)"
                       r"|tieu duong|huyet ap|\bgout\b|benh gut|di ung|da day"),
    (Intent.DOC, r"\bdoc\b|co hai|an toan|nguy hiem|co sao khong"),
    (Intent.TON_KHO, r"\b(con|het) hang|con khong|\bcon (bao nhieu|may) (goi|hop|bich|cai)|co san|ton kho"),
    (Intent.GIA, r"(?<!danh )\bgia\b(?! (tri|dinh|vi|do))|bao nhieu (tien|mot|1)|may tien|nhieu tien|bao nhieu$"),
    (Intent.GOI_Y, r"goi y|tu van|nen (mua|an|chon|dung|lay)|mua (gi|nam gi|nam nao|loai nao)|ban chay|\ban chay\b|giam can|giau dam"
                   r"|\b(nam|loai) (nao|gi)\b.*\b(ngon|hop|tot|nau|lau|nuong|xao|canh|giau|it|de|re|chay)\b"),
    (Intent.BAO_QUAN, r"bao quan|de duoc|de (duoc )?bao lau|de lau|giu (tuoi|duoc)|tu lanh|ngan (mat|dong|da)|han (dung|su dung)|de ngoai"),
    (Intent.CHE_BIEN, r"so che|lam sach|\brua\b|\bngam\b|cat goc|truoc khi nau|nau chin"),
    (Intent.KET_HOP, r"\ban (voi|kem|cung|chung)\b|ket hop|(di|hop|nau|xao) (voi|cung|chung)\b|\bky (voi|gi)\b"),
    (Intent.DINH_DUONG, r"dinh duong|co chat|chat (gi|dam|xo|beo)|vitamin|\bcalo|kcal|protein|\bdam\b|bo khong|tac dung|loi ich|tot khong"),
    (Intent.MON_AN, r"\bmon\b|\bnau\b|cong thuc|lam gi|che bien|\b(xao|chien|nuong|lau|canh|chao|kho|hap)\b.*\b(khong|ngon|sao|the nao)\b"),
    (Intent.AN_DUOC, r"\ban (duoc|song)\b|co an"),
    (Intent.DAT_HANG, ORDER_VERB + r"|^thanh toan|thanh toan gio"),
    (Intent.CHAO_HOI, r"^(xin )?(chao|hello|hi|helo|alo|hey)\b"),
    (Intent.CAM_ON, r"\b(cam on|cam un|thanks|thank|tks)\b"),
    (Intent.GIOI_THIEU, r"gioi thieu|la (nam )?gi|nhu the nao|thong tin|co gi dac biet|mui vi"),
]
COMPILED = [(intent, re.compile(pattern)) for intent, pattern in RULES]
SAFETY_INTENTS = {Intent.NGO_DOC, Intent.CHUA_BENH, Intent.TRA_DON}


class IntentClassifier:
    def classify(self, message: str) -> Intent:
        text = normalize(message)
        # "Đặt 2 gói nấm rơm, giao cho Gia Bảo..." là câu đặt hàng, đừng bắt nhầm chữ "gia"
        is_order = bool(re.search(ORDER_VERB, text)) and not re.search(QUESTION_WORD, text) and "?" not in message
        for intent, pattern in COMPILED:
            if is_order and intent not in SAFETY_INTENTS and intent is not Intent.DAT_HANG:
                continue
            if pattern.search(text):
                return intent
        return Intent.KHONG_HIEU


def looks_like_question(message: str) -> bool:
    """Khi bot đang chờ họ tên/địa chỉ, chỉ câu hỏi rõ ràng mới được coi là câu hỏi"""
    return "?" in message or bool(re.search(QUESTION_WORD + r"( (a|vay|shop|ban|nhi|the|ha))*$", normalize(message)))