"""Loại nấm (dữ liệu tư vấn) và sản phẩm bày bán"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from app.domain.clock import today_vn
from app.domain.enums import ProductCategory
from app.domain.exceptions import OutOfStockError, ValidationError


@dataclass(eq=False)
class NutritionFact:
    nutrient: str
    amount_per_100g: float
    unit: str
    id: int | None = None


@dataclass(eq=False)
class Pairing:
    food_name: str
    note: str = ""
    id: int | None = None


@dataclass(eq=False)
class Tag:
    """Nhãn phân loại"""
    name: str
    slug: str
    id: int | None = None


@dataclass(eq=False)
class Recipe:
    name: str
    ingredients: str
    steps: str
    cook_time: int
    servings: int = 2
    image_url: str = ""
    id: int | None = None


@dataclass(eq=False)
class Faq:
    """Câu hỏi chung của cửa hàng"""
    question: str
    answer: str
    keywords: list[str] = field(default_factory=list)
    id: int | None = None


@dataclass(eq=False)
class Mushroom:
    name: str
    scientific_name: str = ""
    description: str = ""
    is_edible: bool = True
    toxicity_note: str = ""
    storage_guide: str = ""
    preparation: str = ""
    caution: str = ""
    aliases: list[str] = field(default_factory=list)
    nutrition: list[NutritionFact] = field(default_factory=list)
    pairings: list[Pairing] = field(default_factory=list)
    recipes: list[Recipe] = field(default_factory=list)
    tags: list[Tag] = field(default_factory=list)
    id: int | None = None


@dataclass(eq=False)
class ProductVariant:
    """Gói bán theo khối lượng"""
    weight: int
    price: int
    stock: int
    expiry_date: date
    old_price: int | None = None
    id: int | None = None
    product: Product | None = field(default=None, repr=False)

    def is_expired(self) -> bool:
        return self.expiry_date < today_vn()

    def available(self) -> int:
        """Số gói bán được: lô quá hạn coi như không còn hàng (BR09)"""
        return 0 if self.is_expired() else self.stock

    def ensure_can_sell(self, quantity: int) -> None:
        """Nơi duy nhất trả lời "bán được không". Giỏ hàng, đặt hàng và chatbot đều gọi hàm này."""
        if quantity <= 0:
            raise ValidationError("Số lượng phải lớn hơn 0.")
        if self.product and not self.product.is_active:
            raise OutOfStockError("Sản phẩm này hiện không còn bán.")
        if self.available() == 0:
            raise OutOfStockError("Gói này đang hết hàng.")
        if quantity > self.available():
            raise OutOfStockError(f"Gói này chỉ còn {self.available()} gói.")

    def reserve(self, quantity: int) -> None:
        """Giữ hàng ngay khi tạo đơn"""
        self.ensure_can_sell(quantity)
        self.stock -= quantity

    def release(self, quantity: int) -> None:
        """Trả hàng về kho khi đơn bị hủy hoặc quá hạn chuyển khoản"""
        if quantity <= 0:
            raise ValidationError("Số lượng hoàn phải lớn hơn 0.")
        self.stock += quantity

    def update(self, price: int, stock: int, expiry_date: date, old_price: int | None = None) -> None:
        if price <= 0:
            raise ValidationError("Giá bán phải lớn hơn 0.")
        if stock < 0:
            raise ValidationError("Tồn kho không được âm.")
        self.price, self.stock, self.expiry_date = price, stock, expiry_date
        self.old_price = old_price if old_price and old_price > price else None


@dataclass(eq=False)
class Product:
    code: str
    name: str
    mushroom: Mushroom
    category: ProductCategory = ProductCategory.TUOI
    summary: str = ""
    image_url: str = ""
    gallery: list[str] = field(default_factory=list)
    is_active: bool = True
    variants: list[ProductVariant] = field(default_factory=list)
    id: int | None = None

    def __post_init__(self) -> None:
        for variant in self.variants:
            variant.product = self

    def add_variant(self, variant: ProductVariant) -> None:
        if self.find_variant(variant.weight):
            raise ValidationError(f"Gói {variant.weight}g đã có rồi.")
        self.variants.append(variant)
        variant.product = self

    def in_stock(self) -> bool:
        return any(v.available() > 0 for v in self.variants)

    def min_price(self) -> int:
        return min((v.price for v in self.variants), default=0)

    def sellable_variants(self) -> list[ProductVariant]:
        return [v for v in self.variants if v.available() > 0]

    def find_variant(self, weight: int) -> ProductVariant | None:
        return next((v for v in self.variants if v.weight == weight), None)