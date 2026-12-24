"""API quản trị sản phẩm và công thức (chỉ ADMIN)"""
from fastapi import APIRouter, Depends, Response

from app.api.deps import CatalogServiceDep, UowDep, require_role
from app.application.dto.catalog import ProductAdminOut, ProductIn, RecipeIn, RecipeOut
from app.domain.enums import Role

router = APIRouter(
    prefix="/api/admin", tags=["Quản trị: sản phẩm"], dependencies=[Depends(require_role(Role.ADMIN))],
)


# --- Sản phẩm ---------------------------------------------------------------------
@router.get("/products")
def list_products(uow: UowDep, catalog: CatalogServiceDep) -> list[ProductAdminOut]:
    sold = catalog.sold_counts()
    return [ProductAdminOut.of(p, sold[p.id]) for p in uow.products.list_all()]


@router.post("/products", status_code=201)
def create_product(data: ProductIn, catalog: CatalogServiceDep) -> ProductAdminOut:
    return ProductAdminOut.of(catalog.save_product(data))


@router.put("/products/{product_id}")
def update_product(product_id: int, data: ProductIn, catalog: CatalogServiceDep) -> ProductAdminOut:
    return ProductAdminOut.of(catalog.save_product(data, product_id))


@router.delete("/products/{product_id}", status_code=204)
def hide_product(product_id: int, catalog: CatalogServiceDep) -> Response:
    """Ẩn sản phẩm khỏi cửa hàng (không xóa hẳn vì đơn cũ còn dùng)"""
    catalog.hide_product(product_id)
    return Response(status_code=204)


# --- Món ăn ------------------------------------------------------------------------------
@router.get("/recipes")
def list_recipes(uow: UowDep) -> list[RecipeOut]:
    return [RecipeOut.model_validate(r) for r in uow.recipes.list_all()]


@router.post("/recipes", status_code=201)
def create_recipe(data: RecipeIn, catalog: CatalogServiceDep) -> RecipeOut:
    return RecipeOut.model_validate(catalog.save_recipe(data))


@router.put("/recipes/{recipe_id}")
def update_recipe(recipe_id: int, data: RecipeIn, catalog: CatalogServiceDep) -> RecipeOut:
    return RecipeOut.model_validate(catalog.save_recipe(data, recipe_id))


@router.delete("/recipes/{recipe_id}", status_code=204)
def delete_recipe(recipe_id: int, catalog: CatalogServiceDep) -> Response:
    catalog.delete_recipe(recipe_id)
    return Response(status_code=204)
