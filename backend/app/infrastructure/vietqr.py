"""Sinh mã VietQR theo chuẩn EMVCo/NAPAS, không cần gọi dịch vụ bên ngoài"""
import io

import qrcode

from app.application.ports import QrGenerator


def field(field_id: str, value: str) -> str:
    return f"{field_id}{len(value):02d}{value}"


def crc16(data: str) -> str:
    """CRC-16/CCITT-FALSE: mã kiểm tra lỗi ở cuối chuỗi QR"""
    crc = 0xFFFF
    for byte in data.encode("ascii"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else crc << 1
            crc &= 0xFFFF
    return f"{crc:04X}"


class VietQrGenerator(QrGenerator):
    def __init__(self, bank_bin: str, account: str):
        self.bank_bin = bank_bin
        self.account = account

    def payload(self, amount: int, content: str) -> str:
        receiver = field("00", self.bank_bin) + field("01", self.account)
        merchant = field("00", "A000000727") + field("01", receiver) + field("02", "QRIBFTTA")
        data = (
            field("00", "01")            # phiên bản
            + field("01", "12")          # 12 = QR động (dùng cho một lần trả)
            + field("38", merchant)      # ngân hàng và số tài khoản
            + field("53", "704")         # VND
            + field("54", str(amount))   # số tiền
            + field("58", "VN")
            + field("62", field("08", content))  # nội dung chuyển khoản
            + "6304"
        )
        return data + crc16(data)

    def png(self, amount: int, content: str) -> bytes:
        code = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=3)
        code.add_data(self.payload(amount, content))
        buffer = io.BytesIO()
        code.make_image().save(buffer, "PNG")
        return buffer.getvalue()
