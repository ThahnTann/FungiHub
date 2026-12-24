"""API sản phẩm, loại nấm, công thức (ai cũng xem được)"""
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.api.deps import CatalogServiceDep, SettingsDep, UowDep
from app.application.dto.catalog import MushroomOut, ProductDetailOut, ProductOut, RecipeOut, RecipeWithProductsOut, TagOut
from app.application.dto.common import Page
from app.domain.delivery import ZONES
from app.domain.enums import ProductCategory
from app.domain.exceptions import NotFoundError

router = APIRouter(prefix="/api", tags=["Sản phẩm và tư vấn"])


@router.get("/products")
def list_products(
    catalog: CatalogServiceDep,
    search: Annotated[str, Query(max_length=100)] = "",
    tag: Annotated[str, Query(max_length=50)] = "",
    category: ProductCategory | None = None,
    min_price: Annotated[int | None, Query(ge=0)] = None,
    max_price: Annotated[int | None, Query(ge=0)] = None,
    sort: Literal["default", "price_asc", "price_desc", "name", "bestseller"] = "default",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=50)] = 12,
) -> Page[ProductOut]:
    rows = catalog.search(search, tag, category, min_price, max_price, sort)
    start = (page - 1) * page_size
    items = [ProductOut.of(product, sold) for product, sold in rows[start:start + page_size]]
    return Page(items=items, total=len(rows), page=page, page_size=page_size)


@router.get("/products/{id_or_code}")
def get_product(id_or_code: str, catalog: CatalogServiceDep) -> ProductDetailOut:
    product = catalog.get_active(id_or_code)
    return ProductDetailOut.of(product, catalog.sold_counts()[product.id])


@router.get("/mushrooms/{mushroom_id}")
def get_mushroom(mushroom_id: int, uow: UowDep) -> MushroomOut:
    mushroom = uow.mushrooms.get(mushroom_id)
    if mushroom is None:
        raise NotFoundError("Không tìm thấy loại nấm này.")
    return MushroomOut.model_validate(mushroom)


@router.get("/recipes")
def list_recipes(uow: UowDep, catalog: CatalogServiceDep) -> list[RecipeWithProductsOut]:
    return [
        RecipeWithProductsOut(
            **RecipeOut.model_validate(recipe).model_dump(),
            products=[ProductOut.of(p) for p in catalog.products_using(recipe)],
        )
        for recipe in uow.recipes.list_all()
    ]


@router.get("/tags")
def list_tags(uow: UowDep) -> list[TagOut]:
    return [TagOut.model_validate(tag) for tag in uow.tags.list_all()]


@router.get("/shop-info")
def shop_info(settings: SettingsDep) -> dict:
    """Thông tin giao hàng để giao diện hiển thị, lấy từ cấu hình chứ không viết cứng"""
    return {
        "free_ship_from": settings.free_ship_from,
        "qr_expire_minutes": settings.qr_expire_minutes,
        "zones": [{"name": zone.name, "fee": zone.fee} for zone in ZONES],
    }
