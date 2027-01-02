"""API xử lý đơn hàng (ADMIN và STAFF)"""
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import BankDep, CurrentStaff, OrderServiceDep, UowDep
from app.application.dto.sales import OrderAdminOut, StatusIn
from app.domain.enums import OrderStatus

router = APIRouter(prefix="/api/admin/orders", tags=["Quản trị: đơn hàng"])


@router.get("")
def list_orders(
    _staff: CurrentStaff, uow: UowDep, orders: OrderServiceDep, bank: BankDep,
    status: OrderStatus | None = None, search: Annotated[str, Query(max_length=50)] = "",
    page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 20,
) -> dict:
    orders.expire_overdue()
    items, total = uow.orders.search(status, search.strip(), page, page_size)
    counts = uow.orders.count_by_status()
    return {
        "items": [OrderAdminOut.of(order, bank) for order in items],
        "total": total, "page": page, "page_size": page_size,
        "counts": {s.value: counts.get(s, 0) for s in OrderStatus},
    }


@router.get("/{order_id}")
def get_order(order_id: str, _staff: CurrentStaff, orders: OrderServiceDep, bank: BankDep) -> OrderAdminOut:
    return OrderAdminOut.of(orders.get(order_id), bank)


@router.patch("/{order_id}/status")
def change_status(
    order_id: str, data: StatusIn, staff: CurrentStaff, orders: OrderServiceDep, bank: BankDep,
) -> OrderAdminOut:
    return OrderAdminOut.of(orders.change_status(order_id, data.status, staff.username), bank)


@router.post("/{order_id}/confirm-payment")
def confirm_payment(order_id: str, staff: CurrentStaff, orders: OrderServiceDep, bank: BankDep) -> OrderAdminOut:
    return OrderAdminOut.of(orders.confirm_payment(order_id, staff.username), bank)
