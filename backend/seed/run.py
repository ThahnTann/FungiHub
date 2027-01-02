"""Nạp dữ liệu mẫu của CẢ NHÓM bằng một lệnh: python -m seed.run Mỗi người sửa file data_*.py của mình, file này gom lại"""
from datetime import timedelta

from app.config import Settings, get_settings
from app.domain.catalog import Faq, Mushroom, NutritionFact, Pairing, Product, ProductVariant, Recipe, Tag
from app.domain.clock import today_vn
from app.domain.enums import ProductCategory
from app.domain.repositories import UnitOfWork
from app.domain.users import StaffUser
from app.infrastructure.database import build_engine, build_session_factory
from app.infrastructure.security import Argon2PasswordHasher
from app.infrastructure.unit_of_work import SqlUnitOfWork
from seed.data_faqs import FAQS
from seed.data_mushrooms import MUSHROOMS, TAGS
from seed.data_orders import build_orders
from seed.data_products import PRODUCTS
from seed.data_recipes import RECIPES
from seed.data_users import staff_accounts


def image(name: str) -> str:
    return f"images/{name}" if name else ""


def seed_mushrooms(uow: UnitOfWork) -> dict[str, Mushroom]:
    tags = {slug: Tag(name, slug) for slug, name in TAGS.items()}
    recipes = [
        (Recipe(r["name"], r["ingredients"], r["steps"], r["cook_time"], r["servings"], image(r["image"])), r["mushrooms"])
        for r in RECIPES
    ]
    result = {}
    for data in MUSHROOMS:
        mushroom = Mushroom(**{
            **data,
            "nutrition": [NutritionFact(*row) for row in data["nutrition"]],
            "pairings": [Pairing(*row) for row in data["pairings"]],
            "tags": [tags[slug] for slug in data["tags"]],
            "recipes": [recipe for recipe, names in recipes if data["name"] in names],
        })
        uow.mushrooms.add(mushroom)
        result[mushroom.name] = mushroom
    return result


def seed_products(uow: UnitOfWork, mushrooms: dict[str, Mushroom]) -> list[Product]:
    products = []
    for data in PRODUCTS:
        expiry = today_vn() + timedelta(days=data["days"])
        product = Product(
            code=data["code"], name=data["name"], mushroom=mushrooms[data["mushroom"]],
            category=ProductCategory(data["category"]), summary=data["summary"], image_url=image(data["image"]),
            gallery=[image(name) for name in data["gallery"]],
            variants=[ProductVariant(weight, price, stock, expiry, old) for weight, price, old, stock in data["packs"]],
        )
        uow.products.add(product)
        products.append(product)
    return products


def seed_staff(uow: UnitOfWork, settings: Settings) -> None:
    hasher = Argon2PasswordHasher()
    for username, full_name, role, password in staff_accounts(settings):
        if not password:
            print(f"Bỏ qua tài khoản {username}: chưa đặt mật khẩu trong file .env")
            continue
        uow.staff.add(StaffUser(username, full_name, hasher.hash(password), role))


def seed_all(uow: UnitOfWork, settings: Settings, with_orders: bool = True) -> None:
    products = seed_products(uow, seed_mushrooms(uow))
    for question, answer, keywords in FAQS:
        uow.faqs.add(Faq(question, answer, keywords))
    seed_staff(uow, settings)
    uow.flush()
    if with_orders:
        for order in build_orders(products, settings.free_ship_from):
            uow.orders.add(order)
    uow.commit()


def renew_expired(uow: UnitOfWork) -> None:
    """DEMO_RESTOCK=true: gia hạn các lô mẫu đã quá hạn để lúc nào mở web lên cũng có hàng để thử"""
    days = {data["code"]: data["days"] for data in PRODUCTS}
    for product in uow.products.list_all():
        for variant in product.variants:
            if variant.is_expired() and product.code in days:
                variant.expiry_date = today_vn() + timedelta(days=days[product.code])
    uow.commit()


def main() -> None:
    settings = get_settings()
    engine = build_engine(settings.database_url)
    with build_session_factory(engine)() as session:
        uow = SqlUnitOfWork(session)
        if not uow.products.list_all():
            seed_all(uow, settings)
            print("Đã nạp dữ liệu mẫu.")
        elif settings.demo_restock:
            renew_expired(uow)
    engine.dispose()


if __name__ == "__main__":
    main()