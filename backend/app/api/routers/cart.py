"""API giỏ hàng"""
from fastapi import APIRouter, Response

from app.api.deps import CartServiceDep, OrderServiceDep, SettingsDep, VisitorDep
from app.application.dto.sales import CartItemIn, CartOut, QuantityIn, QuoteIn, QuoteOut
from app.domain.receiver import validate_address

router = APIRouter(prefix="/api/cart", tags=["Giỏ hàng"])


@router.get("")
def view_cart(visitor: VisitorDep, carts: CartServiceDep, settings: SettingsDep) -> CartOut:
    return CartOut.of(carts.get_cart(visitor), settings.free_ship_from)


@router.post("/items", status_code=201)
def add_item(data: CartItemIn, visitor: VisitorDep, carts: CartServiceDep, settings: SettingsDep) -> CartOut:
    return CartOut.of(carts.add_item(visitor, data.variant_id, data.quantity), settings.free_ship_from)


@router.patch("/items/{item_id}")
def update_item(
    item_id: int, data: QuantityIn, visitor: VisitorDep, carts: CartServiceDep, settings: SettingsDep,
) -> CartOut:
    return CartOut.of(carts.update_quantity(visitor, item_id, data.quantity), settings.free_ship_from)


@router.delete("/items/{item_id}", status_code=204)
def remove_item(item_id: int, visitor: VisitorDep, carts: CartServiceDep) -> Response:
    carts.remove_item(visitor, item_id)
    return Response(status_code=204)


@router.post("/quote")
def quote(data: QuoteIn, visitor: VisitorDep, carts: CartServiceDep, orders: OrderServiceDep) -> QuoteOut:
    """Tính thử phí ship và tổng tiền cho địa chỉ khách vừa nhập"""
    address = validate_address(data.address) if data.address else ""
    lines = [(item.variant, item.quantity) for item in carts.get_cart(visitor).items]
    result = orders.quote(lines, address)
    return QuoteOut(subtotal=result.subtotal, shipping_fee=result.shipping_fee, total=result.total, address=address)
