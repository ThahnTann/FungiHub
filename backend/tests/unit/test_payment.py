"""Cách thanh toán (Strategy + Factory) và nội dung mã VietQR"""
import pytest

from app.application.payment import CodPayment, PaymentFactory, VietQrPayment
from app.domain.enums import OrderStatus, PaymentMethod
from app.infrastructure.vietqr import VietQrGenerator, crc16
from tests.unit.test_order import make_order

FACTORY = PaymentFactory([CodPayment(), VietQrPayment(15)])


def test_factory_returns_matching_strategy():
    assert isinstance(FACTORY.get(PaymentMethod.COD), CodPayment)
    assert isinstance(FACTORY.get(PaymentMethod.VIETQR), VietQrPayment)


def test_cod_order_is_ready_to_process():
    order = make_order()
    FACTORY.get(PaymentMethod.COD).prepare(order)
    assert order.status is OrderStatus.CHO_XU_LY
    assert order.expires_at is None


def test_qr_order_waits_for_money():
    order = make_order(method=PaymentMethod.VIETQR)
    FACTORY.get(PaymentMethod.VIETQR).prepare(order)
    assert order.status is OrderStatus.CHO_THANH_TOAN
    assert (order.expires_at - order.created_at).total_seconds() == 15 * 60
    assert order.payment.qr_content == order.code.replace("-", "")


def test_crc16_standard_value():
    assert crc16("123456789") == "29B1"


def test_vietqr_payload_contains_amount_and_content():
    payload = VietQrGenerator("970436", "0000000000").payload(125_000, "FH20261127K7M2QX")
    assert payload.startswith("000201010212")
    assert "5406125000" in payload
    assert "FH20261127K7M2QX" in payload
    assert payload[-4:] == crc16(payload[:-4])


def test_vietqr_image_is_png():
    assert VietQrGenerator("970436", "0000000000").png(1000, "FH1").startswith(b"\x89PNG")
