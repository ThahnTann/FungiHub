"""Quy tắc của đơn hàng: tính tiền, trừ kho, chuyển trạng thái (BR03, BR06, BR07)"""
from datetime import timedelta

import pytest

from app.domain.clock import utcnow
from app.domain.enums import OrderChannel, OrderStatus, PaymentMethod, PaymentStatus
from app.domain.exceptions import InvalidTransitionError, ValidationError
from app.domain.order import Order, Payment
from app.domain.receiver import Receiver
from tests.unit.test_catalog import make_variant

LAN = Receiver.create("Trần Thị Lan", "0901234567", "12 Lê Lợi, TP. Cao Lãnh")


def make_order(variant=None, quantity=2, method=PaymentMethod.COD):
    variant = variant or make_variant()
    variant.reserve(quantity)
    order = Order.create([(variant, quantity)], LAN, method, OrderChannel.SHOP, 300_000)
    order.payment = Payment(method, order.total)
    return order


def test_order_calculates_total_and_shipping():
    order = make_order()
    assert (order.subtotal, order.shipping_fee, order.total) == (110_000, 15_000, 125_000)


def test_free_shipping_from_300k():
    assert make_order(make_variant(price=150_000)).shipping_fee == 0


def test_empty_order_is_rejected():
    with pytest.raises(ValidationError):
        Order.create([], LAN, PaymentMethod.COD, OrderChannel.SHOP, 300_000)


def test_price_in_order_does_not_follow_later_changes():
    variant = make_variant()
    order = make_order(variant)
    variant.update(price=99_000, stock=5, expiry_date=variant.expiry_date)
    assert order.items[0].unit_price == 55_000


def test_full_cod_journey():
    order = make_order()
    order.confirm()
    order.ship()
    assert order.payment_status is PaymentStatus.CHUA_THANH_TOAN
    order.complete("nhanvien")
    assert order.status is OrderStatus.DA_GIAO
    assert order.payment_status is PaymentStatus.DA_THANH_TOAN


@pytest.mark.parametrize("action", ["ship", "complete"])
def test_cannot_skip_steps(action):
    order = make_order()
    with pytest.raises(InvalidTransitionError):
        getattr(order, action)(*(["nhanvien"] if action == "complete" else []))


def test_cannot_cancel_while_shipping():
    order = make_order()
    order.confirm()
    order.ship()
    with pytest.raises(InvalidTransitionError):
        order.cancel()


def test_cancel_returns_stock():
    variant = make_variant(stock=10)
    order = make_order(variant, quantity=3)
    assert variant.stock == 7
    order.cancel()
    assert variant.stock == 10


def test_cancel_paid_order_needs_refund():
    order = make_order(method=PaymentMethod.VIETQR)
    order.wait_for_payment(15)
    order.mark_paid("nhanvien")
    order.cancel()
    assert order.payment_status is PaymentStatus.HOAN_TIEN


def test_qr_order_expires_after_15_minutes():
    variant = make_variant(stock=10)
    order = make_order(variant, method=PaymentMethod.VIETQR)
    order.wait_for_payment(15)
    with pytest.raises(InvalidTransitionError):
        order.expire()
    order.expire(now=utcnow() + timedelta(minutes=16))
    assert order.status is OrderStatus.DA_HUY
    assert variant.stock == 10


def test_order_code_is_random():
    codes = {make_order().code for _ in range(50)}
    assert len(codes) == 50
