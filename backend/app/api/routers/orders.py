"""API đơn hàng phía khách"""
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response

from app.api.deps import (
    BankDep, CartServiceDep, CurrentCustomer, OptionalCustomer, OrderServiceDep, QrDep, VisitorDep,
)
from app.api.rate_limit import lookup_limit, order_limit
from app.application.dto.sales import OrderIn, OrderOut, PhoneIn
from app.application.order_service import PlaceOrderCommand
from app.domain.enums import OrderChannel, OrderStatus
from app.domain.exceptions import NotFoundError
from app.domain.receiver import Receiver

router = APIRouter(prefix="/api/orders", tags=["Đơn hàng"])


@router.post("", status_code=201, dependencies=[Depends(order_limit)])
def place_order(
    data: OrderIn, response: Response, visitor: VisitorDep, carts: CartServiceDep, orders: OrderServiceDep, bank: BankDep,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=64)],
) -> OrderOut:
    """Đặt các món trong giỏ"""
    cart = carts.get_cart(visitor)
    order, is_new = orders.place_order(PlaceOrderCommand(
        cart=cart, lines=[(item.variant, item.quantity) for item in cart.items],
        receiver=Receiver.create(data.receiver_name, data.phone, data.address),
        payment_method=data.payment_method, channel=OrderChannel.SHOP, idempotency_key=idempotency_key,
        note=data.note, customer_id=visitor.customer_id, expected_total=data.expected_total,
    ))
    if not is_new:
        response.status_code = 200
    return OrderOut.of(order, bank)


@router.get("/mine")
def my_orders(customer: CurrentCustomer, orders: OrderServiceDep, bank: BankDep) -> list[OrderOut]:
    return [OrderOut.of(order, bank) for order in orders.list_of_customer(customer.id)]


@router.get("/{code}", dependencies=[Depends(lookup_limit)])
def get_order(
    code: str, orders: OrderServiceDep, bank: BankDep, customer: OptionalCustomer, phone: str | None = None,
) -> OrderOut:
    return OrderOut.of(orders.get_for_customer(code, phone, customer.id if customer else None), bank)


@router.get("/{code}/qr", dependencies=[Depends(lookup_limit)], response_class=Response)
def get_qr(
    code: str, orders: OrderServiceDep, qr: QrDep, customer: OptionalCustomer, phone: str | None = None,
) -> Response:
    """Ảnh PNG mã VietQR, chỉ có khi đơn đang chờ thanh toán"""
    order = orders.get_for_customer(code, phone, customer.id if customer else None)
    if order.status is not OrderStatus.CHO_THANH_TOAN:
        raise NotFoundError("Đơn này không có mã QR cần thanh toán.")
    image = qr.png(order.payment.amount, order.payment.qr_content)
    return Response(image, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.post("/{code}/cancel", dependencies=[Depends(order_limit)])
def cancel_order(
    code: str, data: PhoneIn, orders: OrderServiceDep, bank: BankDep, customer: OptionalCustomer,
) -> OrderOut:
    return OrderOut.of(orders.cancel_by_customer(code, data.phone, customer.id if customer else None), bank)
