"""Quy tắc của gói hàng: tồn kho và hạn dùng (BR02, BR09)"""
from datetime import timedelta

import pytest

from app.domain.catalog import Mushroom, Product, ProductVariant
from app.domain.clock import today_vn
from app.domain.exceptions import OutOfStockError, ValidationError


def make_variant(price=55_000, stock=10, days=5):
    variant = ProductVariant(500, price, stock, today_vn() + timedelta(days=days))
    Product("BN01", "Nấm bào ngư trắng", Mushroom("Nấm bào ngư"), variants=[variant])
    return variant


@pytest.mark.parametrize("quantity", [0, -1])
def test_reserve_needs_positive_quantity(quantity):
    with pytest.raises(ValidationError):
        make_variant().reserve(quantity)


def test_reserve_more_than_stock():
    with pytest.raises(OutOfStockError):
        make_variant(stock=2).reserve(3)


def test_expired_pack_cannot_be_sold():
    variant = make_variant(stock=10, days=-1)
    assert variant.available() == 0
    with pytest.raises(OutOfStockError):
        variant.reserve(1)


def test_two_packs_cannot_have_the_same_weight():
    product = make_variant().product
    with pytest.raises(ValidationError):
        product.add_variant(ProductVariant(500, 1000, 1, today_vn()))


def test_old_price_is_kept_only_when_higher():
    variant = make_variant(price=55_000)
    variant.update(50_000, 5, variant.expiry_date, old_price=62_000)
    assert variant.old_price == 62_000
    variant.update(50_000, 5, variant.expiry_date, old_price=40_000)
    assert variant.old_price is None
