"""Bảng của mảng sản phẩm và dữ liệu tư vấn"""
from sqlalchemy import JSON, Boolean, CheckConstraint, Column, Date, Float, ForeignKey, Integer, String, Table, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.domain.catalog import Faq, Mushroom, NutritionFact, Pairing, Product, ProductVariant, Recipe, Tag
from app.domain.enums import ProductCategory
from app.infrastructure.orm.base import enum_column, mapper, metadata

mushrooms = Table(
    "mushrooms", metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String(100), nullable=False, unique=True),
    Column("scientific_name", String(150), nullable=False),
    Column("description", Text, nullable=False),
    Column("is_edible", Boolean, nullable=False),
    Column("toxicity_note", Text, nullable=False),
    Column("storage_guide", Text, nullable=False),
    Column("preparation", Text, nullable=False),
    Column("caution", Text, nullable=False),
    Column("aliases", JSON, nullable=False),
)
nutrition_facts = Table(
    "nutrition_facts", metadata,
    Column("id", Integer, primary_key=True),
    Column("mushroom_id", ForeignKey("mushrooms.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("nutrient", String(50), nullable=False),
    Column("amount_per_100g", Float, nullable=False),
    Column("unit", String(10), nullable=False),
)
pairings = Table(
    "pairings", metadata,
    Column("id", Integer, primary_key=True),
    Column("mushroom_id", ForeignKey("mushrooms.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("food_name", String(100), nullable=False),
    Column("note", String(200), nullable=False),
)
recipes = Table(
    "recipes", metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String(150), nullable=False, unique=True),
    Column("ingredients", Text, nullable=False),
    Column("steps", Text, nullable=False),
    Column("cook_time", Integer, nullable=False),
    Column("servings", Integer, nullable=False),
    Column("image_url", String(255), nullable=False),
)
mushroom_recipes = Table(
    "mushroom_recipes", metadata,
    Column("mushroom_id", ForeignKey("mushrooms.id", ondelete="CASCADE"), primary_key=True),
    Column("recipe_id", ForeignKey("recipes.id", ondelete="CASCADE"), primary_key=True),
)
tags = Table(
    "tags", metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String(50), nullable=False, unique=True),
    Column("slug", String(50), nullable=False, unique=True),
)
mushroom_tags = Table(
    "mushroom_tags", metadata,
    Column("mushroom_id", ForeignKey("mushrooms.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)
products = Table(
    "products", metadata,
    Column("id", Integer, primary_key=True),
    Column("mushroom_id", ForeignKey("mushrooms.id"), nullable=False, index=True),
    Column("code", String(10), nullable=False, unique=True),
    Column("name", String(100), nullable=False),
    Column("category", enum_column(ProductCategory), nullable=False),
    Column("summary", String(255), nullable=False),
    Column("image_url", String(255), nullable=False),
    Column("gallery", JSON, nullable=False),
    Column("is_active", Boolean, nullable=False),
)
product_variants = Table(
    "product_variants", metadata,
    Column("id", Integer, primary_key=True),
    Column("product_id", ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("weight", Integer, nullable=False),
    Column("price", Integer, nullable=False),
    Column("old_price", Integer),
    Column("stock", Integer, nullable=False),
    Column("expiry_date", Date, nullable=False),
    # Khóa lạc quan: hai người cùng mua gói cuối thì chỉ một người lưu được
    Column("version", Integer, nullable=False),
    UniqueConstraint("product_id", "weight", name="uq_variant_weight"),
    CheckConstraint("stock >= 0", name="stock"),
    CheckConstraint("price > 0", name="price"),
)
faqs = Table(
    "faqs", metadata,
    Column("id", Integer, primary_key=True),
    Column("question", String(255), nullable=False),
    Column("answer", Text, nullable=False),
    Column("keywords", JSON, nullable=False),
)

CHILD = {"cascade": "all, delete-orphan", "lazy": "selectin"}

mapper.map_imperatively(NutritionFact, nutrition_facts)
mapper.map_imperatively(Pairing, pairings)
mapper.map_imperatively(Tag, tags)
mapper.map_imperatively(Faq, faqs)
mapper.map_imperatively(Recipe, recipes)
mapper.map_imperatively(Mushroom, mushrooms, properties={
    "nutrition": relationship(NutritionFact, order_by=nutrition_facts.c.id, **CHILD),
    "pairings": relationship(Pairing, order_by=pairings.c.id, **CHILD),
    "recipes": relationship(Recipe, secondary=mushroom_recipes, order_by=recipes.c.id, lazy="selectin"),
    "tags": relationship(Tag, secondary=mushroom_tags, order_by=tags.c.id, lazy="selectin"),
})
# version_id_col (khóa lạc quan): mỗi lần sửa, SQLAlchemy chạy UPDATE ... WHERE version = <số lúc đọc>
# Có người sửa trước thì không dòng nào khớp, sinh StaleDataError và unit_of_work.py đổi thành lỗi 409
mapper.map_imperatively(
    ProductVariant, product_variants,
    version_id_col=product_variants.c.version,
    properties={"product": relationship(Product, back_populates="variants", lazy="selectin")},
)
mapper.map_imperatively(Product, products, properties={
    "mushroom": relationship(Mushroom, lazy="selectin"),
    "variants": relationship(ProductVariant, back_populates="product", order_by=product_variants.c.weight, **CHILD),
})
