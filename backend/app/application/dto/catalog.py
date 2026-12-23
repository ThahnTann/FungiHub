"""DTO của mảng sản phẩm và dữ liệu tư vấn"""
from datetime import date

from pydantic import Field

from app.application.dto.common import Dto, ImagePath
from app.domain.catalog import Product, ProductVariant
from app.domain.enums import ProductCategory
from app.domain.text import format_weight


# --- Trả về cho giao diện ----------------------------------------------------
class VariantOut(Dto):
    id: int
    weight: int
    label: str
    price: int
    old_price: int | None
    stock: int
    expiry_date: date

    @staticmethod
    def of(variant: ProductVariant) -> "VariantOut":
        return VariantOut(
            id=variant.id, weight=variant.weight, label=format_weight(variant.weight), price=variant.price,
            old_price=variant.old_price, stock=variant.available(), expiry_date=variant.expiry_date,
        )


class TagOut(Dto):
    id: int
    name: str
    slug: str


class ProductOut(Dto):
    id: int
    code: str
    name: str
    category: ProductCategory
    category_label: str
    summary: str
    image_url: str
    in_stock: bool
    min_price: int
    sold: int = 0
    tags: list[TagOut]
    variants: list[VariantOut]

    @staticmethod
    def fields_of(product: Product) -> dict:
        return dict(
            id=product.id, code=product.code, name=product.name, category=product.category,
            category_label=product.category.label, summary=product.summary, image_url=product.image_url,
            in_stock=product.in_stock(), min_price=product.min_price(),
            tags=[TagOut.model_validate(t) for t in product.mushroom.tags],
            variants=[VariantOut.of(v) for v in product.variants],
        )

    @staticmethod
    def of(product: Product, sold: int = 0) -> "ProductOut":
        return ProductOut(**ProductOut.fields_of(product), sold=sold)


class NutritionOut(Dto):
    nutrient: str
    amount_per_100g: float
    unit: str


class PairingOut(Dto):
    food_name: str
    note: str


class RecipeOut(Dto):
    id: int
    name: str
    ingredients: str
    steps: str
    cook_time: int
    servings: int
    image_url: str


class RecipeWithProductsOut(RecipeOut):
    products: list[ProductOut]


class MushroomOut(Dto):
    id: int
    name: str
    scientific_name: str
    description: str
    is_edible: bool
    toxicity_note: str
    storage_guide: str
    preparation: str
    caution: str
    aliases: list[str]
    nutrition: list[NutritionOut]
    pairings: list[PairingOut]
    recipes: list[RecipeOut]
    tags: list[TagOut]


class ProductDetailOut(ProductOut):
    gallery: list[str]
    mushroom: MushroomOut

    @staticmethod
    def of(product: Product, sold: int = 0) -> "ProductDetailOut":
        return ProductDetailOut(
            **ProductOut.fields_of(product), sold=sold, gallery=product.gallery,
            mushroom=MushroomOut.model_validate(product.mushroom),
        )


class FaqOut(Dto):
    id: int
    question: str
    answer: str
    keywords: list[str]


# --- Nhận từ trang quản trị ----------------------------------------------------
class VariantIn(Dto):
    id: int | None = None
    weight: int = Field(gt=0, le=20_000)
    price: int = Field(gt=0, le=100_000_000)
    old_price: int | None = Field(None, gt=0)
    stock: int = Field(ge=0, le=100_000)
    expiry_date: date
    known_stock: int | None = None  # tồn kho lúc mở form, dùng để phát hiện có người vừa mua


class ProductIn(Dto):
    code: str = Field(pattern=r"^[A-Za-z]{2}\d{2}$", description="2 chữ cái + 2 số, ví dụ BN01")
    name: str = Field(min_length=2, max_length=100)
    mushroom_id: int
    category: ProductCategory
    summary: str = Field("", max_length=255)
    image_url: ImagePath = Field("", max_length=255)
    gallery: list[ImagePath] = Field(default_factory=list, max_length=8)
    is_active: bool = True
    variants: list[VariantIn] = Field(min_length=1, max_length=10)


class ProductAdminOut(ProductDetailOut):
    """Trang quản trị cần biết sản phẩm có đang ẩn không và tồn kho thật của cả lô đã quá hạn"""
    is_active: bool
    mushroom_id: int
    raw_variants: list[VariantIn]

    @staticmethod
    def of(product: Product, sold: int = 0) -> "ProductAdminOut":
        return ProductAdminOut(
            **ProductOut.fields_of(product), sold=sold, gallery=product.gallery,
            mushroom=MushroomOut.model_validate(product.mushroom), is_active=product.is_active,
            mushroom_id=product.mushroom.id, raw_variants=[VariantIn.model_validate(v) for v in product.variants],
        )


class NutritionIn(Dto):
    nutrient: str = Field(min_length=1, max_length=50)
    amount_per_100g: float = Field(ge=0)
    unit: str = Field(min_length=1, max_length=10)


class PairingIn(Dto):
    food_name: str = Field(min_length=1, max_length=100)
    note: str = Field("", max_length=200)


class MushroomIn(Dto):
    name: str = Field(min_length=2, max_length=100)
    scientific_name: str = Field("", max_length=150)
    description: str = ""
    is_edible: bool = True
    toxicity_note: str = Field(min_length=5)
    storage_guide: str = Field(min_length=5)
    preparation: str = Field(min_length=5)
    caution: str = ""
    aliases: list[str] = Field(default_factory=list)
    nutrition: list[NutritionIn] = Field(default_factory=list)
    pairings: list[PairingIn] = Field(default_factory=list)
    recipe_ids: list[int] = Field(default_factory=list)
    tag_ids: list[int] = Field(default_factory=list)


class RecipeIn(Dto):
    name: str = Field(min_length=2, max_length=150)
    ingredients: str = Field(min_length=2)
    steps: str = Field(min_length=2)
    cook_time: int = Field(gt=0, le=1440)
    servings: int = Field(2, gt=0, le=50)
    image_url: ImagePath = Field("", max_length=255)


class FaqIn(Dto):
    question: str = Field(min_length=3, max_length=255)
    answer: str = Field(min_length=3)
    keywords: list[str] = Field(min_length=1)
