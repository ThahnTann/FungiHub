"""Soạn câu trả lời về nấm"""
from app.application.chatbot.context import ChatContext
from app.application.chatbot.intents import Intent
from app.application.chatbot.reply import describe_packs
from app.domain.catalog import Product
from app.domain.text import format_money, format_weight, normalize

NO_DATA = "Cửa hàng chưa có thông tin này. Bạn gọi 1900 6868 để được hỗ trợ nhé."


def edible(product: Product) -> str:
    mushroom = product.mushroom
    if not mushroom.is_edible:
        return f"**{product.name}** không dùng để ăn trực tiếp. {mushroom.toxicity_note}"
    return f"Ăn được bạn nhé. **{product.name}** là nấm nuôi trồng. {mushroom.toxicity_note}"


def toxic(product: Product) -> str:
    mushroom = product.mushroom
    if not mushroom.is_edible:
        return f"**{product.name}** không dùng để ăn trực tiếp. {mushroom.toxicity_note}"
    return f"Không độc bạn nhé. **{product.name}** là nấm nuôi trồng, ăn được. {mushroom.toxicity_note}"


def nutrition(product: Product) -> str:
    facts = product.mushroom.nutrition
    if not facts:
        return NO_DATA
    rows = "\n".join(f"• {f.nutrient}: {f.amount_per_100g:g} {f.unit}".replace(".", ",") for f in facts)
    return f"Trong 100g **{product.name}** có khoảng:\n{rows}\nSố liệu chỉ để tham khảo."


def recipes(product: Product) -> str:
    items = product.mushroom.recipes
    if not items:
        return NO_DATA
    rows = "\n".join(f"• {r.name} ({r.cook_time} phút)" for r in items[:4])
    return f"**{product.name}** hợp với các món:\n{rows}\nCách nấu có ở trang Công thức."


def pairings(product: Product) -> str:
    items = product.mushroom.pairings
    if not items:
        return NO_DATA
    rows = "\n".join(f"• {p.food_name}" + (f": {p.note}" if p.note else "") for p in items)
    return f"**{product.name}** ăn ngon khi kết hợp với:\n{rows}"


def price(product: Product) -> str:
    if not product.in_stock():
        return f"**{product.name}** đang tạm hết hàng."
    return f"**{product.name}** có các gói: {describe_packs(product)}."


def stock(product: Product) -> str:
    if not product.in_stock():
        return f"**{product.name}** đang tạm hết hàng. Bạn hỏi “gợi ý nấm khác” để mình tìm loại thay thế nhé."
    packs = ", ".join(f"gói {format_weight(v.weight)} còn {v.available()}" for v in product.sellable_variants())
    return f"**{product.name}** còn hàng bạn nhé: {packs}."


ANSWERS = {
    Intent.AN_DUOC: edible,
    Intent.DOC: toxic,
    Intent.DINH_DUONG: nutrition,
    Intent.MON_AN: recipes,
    Intent.KET_HOP: pairings,
    Intent.BAO_QUAN: lambda p: f"Bảo quản **{p.name}**: {p.mushroom.storage_guide}",
    Intent.CHE_BIEN: lambda p: f"Sơ chế **{p.name}**: {p.mushroom.preparation}",
    Intent.DOI_TUONG: lambda p: f"Lưu ý khi dùng **{p.name}**: {p.mushroom.caution}" if p.mushroom.caution else NO_DATA,
    Intent.GIA: price,
    Intent.TON_KHO: stock,
    Intent.GIOI_THIEU: lambda p: f"**{p.name}** ({p.code}): {p.mushroom.description}",
    Intent.GOI_Y: lambda p: f"**{p.name}** ({p.code}): {p.mushroom.description}",
}
# Câu hỏi gợi ý kế tiếp, ghi rõ tên nấm để không nhầm với sản phẩm của trang đang xem
FOLLOW_UPS = (
    (Intent.MON_AN, "{} nấu món gì?"), (Intent.BAO_QUAN, "Bảo quản {} bao lâu?"),
    (Intent.DINH_DUONG, "Dinh dưỡng của {}?"), (Intent.DOC, "{} có độc không?"),
)


def answer_about(ctx: ChatContext, product: Product) -> None:
    ctx.reply.text(ANSWERS[ctx.intent](product))
    questions = [text.format(product.name) for intent, text in FOLLOW_UPS if intent is not ctx.intent][:2]
    if product.in_stock():
        questions.append(f"Đặt {product.code}")
    if not ctx.is_ordering:
        ctx.reply.quick(*questions)
        if ctx.intent in (Intent.GIA, Intent.TON_KHO, Intent.GIOI_THIEU):
            ctx.reply.product(product)


def suggest(ctx: ChatContext) -> None:
    """Gợi ý theo nhãn có trong câu: "ăn chay", "nấu lẩu", "giảm cân"..."""
    text = f" {normalize(ctx.message)} "
    available = [p for p in ctx.products if p.in_stock()]
    tag = next((
        t for p in available for t in p.mushroom.tags
        if f" {t.slug.replace('-', ' ')} " in text or f" {_short(t.slug)} " in text
    ), None)
    if tag:
        chosen = [p for p in available if tag.slug in [t.slug for t in p.mushroom.tags]][:4]
        ctx.reply.text(f"Với nhu cầu **{tag.name.lower()}**, bạn tham khảo mấy loại này nhé:")
    else:
        chosen = available[:4]
        ctx.reply.text("Mấy loại này dễ nấu và được nhiều người chọn:")
    for product in chosen:
        ctx.reply.product(product)
    if not ctx.is_ordering:
        ctx.reply.quick(*(f"Đặt {p.code}" for p in chosen))


def _short(slug: str) -> str:
    """"nau-lau" -> "lau", "an-chay" -> "chay". Nhãn khác thì giữ nguyên."""
    first, _, last = slug.partition("-")
    return last.replace("-", " ") if first in ("an", "nau", "lam") and last else slug.replace("-", " ")


def compare(ctx: ChatContext) -> None:
    chosen = [ctx.choose(mention) or mention[0] for mention in ctx.entities.mentions]
    if len(chosen) == 1 and ctx.current_product and ctx.current_product is not chosen[0]:
        chosen.insert(0, ctx.current_product)
    if len(chosen) < 2:
        ctx.reply.text("Bạn muốn so sánh hai loại nào? Ví dụ: “Nấm rơm khác nấm đùi gà chỗ nào?”")
        return
    for product in chosen[:2]:
        dishes = ", ".join(r.name.lower() for r in product.mushroom.recipes[:2])
        ctx.reply.text(
            f"**{product.name}** (từ {format_money(product.min_price())})\n{product.mushroom.description}"
            + (f"\nHợp với: {dishes}." if dishes else "")
        )
    if not ctx.is_ordering:
        ctx.reply.quick(*(f"Đặt {p.code}" for p in chosen[:2]))