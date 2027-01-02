"""Đơn quá hạn tự hủy và hai khách cùng mua gói cuối"""
from datetime import timedelta

import pytest

from app.config import get_settings
from app.domain.clock import utcnow
from app.domain.enums import OrderStatus
from app.domain.exceptions import ConflictError
from app.infrastructure.database import build_engine, build_session_factory
from app.infrastructure.orm import metadata
from app.infrastructure.unit_of_work import SqlUnitOfWork
from app.main import expire_orders_once
from seed.run import seed_all


def test_overdue_qr_order_is_cancelled(app, shop, uow):
    shop.add(quantity=2)
    shop.order(method="VIETQR")
    order = uow.orders.list_all()[0]
    order.expires_at = utcnow() - timedelta(seconds=1)
    uow.commit()
    expire_orders_once(app)
    uow.session.expire_all()  # đọc lại từ DB
    assert uow.orders.list_all()[0].status is OrderStatus.DA_HUY
    assert uow.products.get_by_code("BN01").find_variant(500).stock == 48


def test_two_buyers_cannot_take_the_same_last_pack(tmp_path):
    """Khóa lạc quan: cả hai cùng đọc thấy còn hàng, người ghi sau bị từ chối"""
    engine = build_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    metadata.create_all(engine)
    factory = build_session_factory(engine)
    with factory() as session:
        seed_all(SqlUnitOfWork(session), get_settings(), with_orders=False)
    with factory() as first, factory() as second:
        uow_1, uow_2 = SqlUnitOfWork(first), SqlUnitOfWork(second)
        pack_1 = uow_1.products.get_by_code("BN02").find_variant(200)
        pack_2 = uow_2.products.get_by_code("BN02").find_variant(200)
        pack_1.reserve(6)
        uow_1.commit()
        pack_2.reserve(6)
        with pytest.raises(ConflictError):
            uow_2.commit()
    engine.dispose()
