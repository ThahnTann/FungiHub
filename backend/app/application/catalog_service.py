"""Nghiệp vụ sản phẩm và công thức: khách xem, quản trị thêm/sửa/ẩn"""
from collections import Counter
from datetime import timedelta

from app.application.crud import CrudService
from app.application.dto.catalog import ProductIn, RecipeIn
from app.domain.catalog import Product, ProductVariant, Recipe
from app.domain.clock import utcnow
from app.domain.enums import OrderStatus, ProductCategory
from app.domain.exceptions import ConflictError, NotFoundError, ValidationError
from app.domain.text import normalize

BESTSELLER_DAYS = 7


class CatalogService(CrudService):
    # --- Khách xem -----------------------------------------------------------
    def search(
        self, keyword: str = "", tag: str = "", category: ProductCategory | None = None,
        min_price: int | None = None, max_price: int | None = None, sort: str = "default",
    ) -> list[tuple[Product, int]]:
        """Trả về (sản phẩm, số gói bán trong 7 ngày)"""
        sold = self.sold_counts()
        result = [
            (product, sold[product.id]) for product in self.uow.products.list_active()
            if self._matches(product, normalize(keyword))
            and (not tag or tag in [t.slug for t in product.mushroom.tags])
            and (category is None or product.category is category)
            and (min_price is None or product.min_price() >= min_price)
            and (max_price is None or product.min_price() <= max_price)
        ]
        orders = {
            "price_asc": lambda row: row[0].min_price(),
            "price_desc": lambda row: -row[0].min_price(),
            "name": lambda row: normalize(row[0].name),
            "bestseller": lambda row: -row[1],
        }
        if sort in orders:
            result.sort(key=orders[sort])
        return result

    @staticmethod
    def _matches(product: Product, keyword: str) -> bool:
        if not keyword:
            return True
        mushroom = product.mushroom
        words = [product.name, product.code, mushroom.name, *mushroom.aliases, *(r.name for r in mushroom.recipes)]
        return any(keyword in normalize(word) for word in words)

    def sold_counts(self) -> Counter:
        counts: Counter = Counter()
        for order in self.uow.orders.list_since(utcnow() - timedelta(days=BESTSELLER_DAYS)):
            if order.status is not OrderStatus.DA_HUY:
                for item in order.items:
                    counts[item.variant.product.id] += item.quantity
        return counts

    def get_active(self, id_or_code: str) -> Product:
        """Tìm theo id hoặc theo mã sản phẩm (BN01)"""
        if id_or_code.isdigit():
            product = self.uow.products.get(int(id_or_code))
        else:
            product = self.uow.products.get_by_code(id_or_code)
        if product is None or not product.is_active:
            raise NotFoundError("Không tìm thấy sản phẩm này.")
        return product

    def products_using(self, recipe: Recipe) -> list[Product]:
        return [p for p in self.uow.products.list_active() if recipe in p.mushroom.recipes]

    # --- Quản trị sản phẩm ------------------------------------------------------
    def save_product(self, data: ProductIn, product_id: int | None = None) -> Product:
        code = data.code.upper()
        same_code = self.uow.products.get_by_code(code)
        if same_code and same_code.id != product_id:
            raise ConflictError(f"Mã sản phẩm {code} đã được dùng.")
        mushroom = self._get(self.uow.mushrooms, data.mushroom_id, "loại nấm")

        if product_id is None:
            product = Product(code=code, name=data.name, mushroom=mushroom)
            self.uow.products.add(product)
        else:
            product = self._get(self.uow.products, product_id, "sản phẩm")
        product.code, product.name, product.mushroom = code, data.name, mushroom
        product.category, product.summary = data.category, data.summary
        product.image_url, product.gallery = data.image_url, list(data.gallery)
        product.is_active = data.is_active
        self._save_variants(product, data)
        self.uow.commit()
        return product

    def _save_variants(self, product: Product, data: ProductIn) -> None:
        """So danh sách gói gửi lên với gói đang có: có id thì sửa, không id thì thêm, vắng mặt thì xóa"""
        weights = [v.weight for v in data.variants]
        if len(set(weights)) != len(weights):
            raise ValidationError("Mỗi khối lượng chỉ được có một gói.")
        current = {v.id: v for v in product.variants}
        kept = {v.id for v in data.variants if v.id}
        if not kept <= set(current):
            raise ValidationError("Có gói không thuộc sản phẩm này.")
        for variant_id, variant in current.items():
            if variant_id not in kept:
                if self.uow.products.variant_is_used(variant_id):
                    raise ConflictError(
                        f"Gói {variant.weight}g đã có trong đơn hoặc giỏ hàng nên không xóa được. "
                        "Bạn đặt tồn kho về 0 để ngừng bán."
                    )
                product.variants.remove(variant)
        for item in data.variants:
            if item.id:
                variant = current[item.id]
                if variant.weight != item.weight:
                    raise ValidationError("Không đổi khối lượng của gói đã có. Bạn thêm gói mới giúp mình.")
                if item.known_stock is not None and item.known_stock != variant.stock:
                    # Trong lúc quản trị mở form đã có khách đặt hàng: ghi đè là sai số tồn kho
                    raise ConflictError(
                        f"Tồn kho gói {variant.weight}g vừa đổi từ {item.known_stock} thành {variant.stock}. "
                        "Bạn đóng form rồi mở lại để lấy số mới."
                    )
            else:
                variant = ProductVariant(item.weight, item.price, item.stock, item.expiry_date)
                product.add_variant(variant)
            variant.update(item.price, item.stock, item.expiry_date, item.old_price)

    def hide_product(self, product_id: int) -> None:
        """Xóa mềm: ẩn khỏi cửa hàng nhưng giữ lại cho các đơn cũ"""
        self._get(self.uow.products, product_id, "sản phẩm").is_active = False
        self.uow.commit()

    # --- Quản trị công thức ---------------------------------------------------------
    def save_recipe(self, data: RecipeIn, recipe_id: int | None = None) -> Recipe:
        return self._save(self.uow.recipes, Recipe, data.model_dump(), recipe_id, "món ăn")

    def delete_recipe(self, recipe_id: int) -> None:
        self._delete(self.uow.recipes, recipe_id, "món ăn")
