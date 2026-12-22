"""Các giá trị trạng thái của hệ thống (không dùng chuỗi rải rác trong code)"""
from enum import Enum

class OrderStatus(str,Enum):
    CHO_THANH_TOAN = "CHO_THANH_TOAN"
    CHO_XU_LY = "CHO_XU_LY"
    DA_XAC_NHAN = "DA_XAC_NHAN"
    DANG_GIAO ="DANG_GIAO"
    DA_GIAO = "DA_GIAO"
    DA_HUY = "DA_HUY"

    @property
    def label(self) -> str:
        return{
            "CHO_THANH_TOAN": "Chờ thanh toán",
            "CHO_XU_LY": "Chờ xử lý",
            "DA_XAC_NHAN": "Đã xác nhận",
            "DANG_GIAO": "Đang giao",
            "DA_GIAO": "Đã giao",
            "DA_HUY": "Đã hủy",
        }[self.value]

class PaymentStatus(str,Enum):
    CHUA_THANH_TOAN = "CHUA_THANH_TOAN"
    DA_THANH_TOAN = "DA_THANH_TOAN"
    HOAN_TIEN = "HOAN_TIEN"

    @property
    def label(self) -> str:
        return{
            "CHUA_THANH_TOAN": "Chưa thanh toán",
            "DA_THANH_TOAN": "Đã thanh toán",
            "HOAN_TIEN": "Hoàn tiền",
        }[self.value]

class PaymentMethod(str,Enum):
    COD = "COD"
    VIETQR = "VIETQR"

    @property
    def label(self) -> str:
        return "Chuyển khoản QR" if self is PaymentMethod.VIETQR else "Tiền mặt khi nhận hàng" 

class OrderChannel(str,Enum):
    SHOP = "SHOP"
    CHATBOT = "CHATBOT"

class ProductCategory(str,Enum):
    TUOI = "TUOI"
    KHO = "KHO"
    COMBO = "COMBO"

    @property
    def label(self) -> str:
        return{
            "TUOI": "Nấm tươi",
            "KHO": "Nấm khô",
            "COMBO": "Combo",
        }[self.value]

class ChatState(str,Enum):
    IDLE = "IDLE"
    CHON_SAN_PHAM = "CHON_SAN_PHAM"
    CHON_SO_LUONG = "CHON_SO_LUONG"
    NHAP_THONG_TIN = "NHAP_THONG_TIN"
    CHON_THANH_TOAN = "CHON_THANH_TOAN"
    XAC_NHAN = "XAC_NHAN"
    CHO_THANH_TOAN = "CHO_THANH_TOAN"


class ChatSender(str,Enum):
    USER = "USER"
    BOT = "BOT"

class Role(str,Enum):
    ADMIN = "ADMIN"
    STAFF = "STAFF"
    CUSTOMER = "CUSTOMER"
