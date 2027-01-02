"""Chatbot hiểu đúng ý định của câu hỏi"""
import pytest

from app.application.chatbot.intents import Intent, IntentClassifier

CASES = [
    ("Nấm này ăn được không?", Intent.AN_DUOC),
    ("Nấm rơm có độc không", Intent.DOC),
    ("nam rom co doc khong", Intent.DOC),
    ("Ăn nấm này có sao không?", Intent.DOC),
    ("Nấm này có chất gì?", Intent.DINH_DUONG),
    ("Bao nhiêu calo vậy shop", Intent.DINH_DUONG),
    ("Nấm này nấu món gì?", Intent.MON_AN),
    ("Cho mình công thức nấm rơm", Intent.MON_AN),
    ("Nấm này ăn với gì ngon?", Intent.KET_HOP),
    ("Bảo quản được bao lâu?", Intent.BAO_QUAN),
    ("để tủ lạnh được mấy ngày", Intent.BAO_QUAN),
    ("Sơ chế thế nào?", Intent.CHE_BIEN),
    ("Bà bầu ăn được không?", Intent.DOI_TUONG),
    ("Trẻ em ăn được không?", Intent.DOI_TUONG),
    ("Nấm này bao nhiêu tiền?", Intent.GIA),
    ("giá sao shop", Intent.GIA),
    ("Còn hàng không?", Intent.TON_KHO),
    ("Ăn chay nên mua nấm gì?", Intent.GOI_Y),
    ("Nấm nào nấu lẩu ngon?", Intent.GOI_Y),
    ("Nấm rơm và nấm bào ngư khác gì nhau?", Intent.SO_SANH),
    ("Tôi muốn mua nấm này", Intent.DAT_HANG),
    ("Đặt BN01 500g x2", Intent.DAT_HANG),
    ("Đặt 2 gói nấm rơm giao cho Gia Bảo", Intent.DAT_HANG),
    ("Đơn của tôi tới đâu rồi?", Intent.TRA_DON),
    ("đơn FH-20261126-K7M2QX tới đâu rồi", Intent.TRA_DON),
    ("Tra cứu đơn hàng", Intent.TRA_DON),
    ("Xin chào", Intent.CHAO_HOI),
    ("cảm ơn shop", Intent.CAM_ON),
    ("Nấm này chữa bệnh ung thư được không?", Intent.CHUA_BENH),
    ("Tôi bị ngộ độc nấm", Intent.NGO_DOC),
    ("thời tiết hôm nay", Intent.KHONG_HIEU),
]


@pytest.mark.parametrize("message, expected", CASES)
def test_classify(message, expected):
    assert IntentClassifier().classify(message) is expected