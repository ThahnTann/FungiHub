"""Quản trị dữ liệu tư vấn (loại nấm, câu hỏi thường gặp) và thống kê câu hỏi của khách"""
from collections import Counter

from app.application.chatbot.intents import INTENT_LABELS, Intent
from app.application.crud import CrudService
from app.application.dto.catalog import FaqIn, MushroomIn
from app.application.report_service import start_of_day_utc
from app.domain.catalog import Faq, Mushroom, NutritionFact, Pairing


class KnowledgeService(CrudService):
    def save_mushroom(self, data: MushroomIn, mushroom_id: int | None = None) -> Mushroom:
        values = data.model_dump(exclude={"recipe_ids", "tag_ids"})
        values.update(
            aliases=[a.strip() for a in data.aliases if a.strip()],
            nutrition=[NutritionFact(n.nutrient, n.amount_per_100g, n.unit) for n in data.nutrition],
            pairings=[Pairing(p.food_name, p.note) for p in data.pairings],
            recipes=[self._get(self.uow.recipes, i, "món ăn") for i in dict.fromkeys(data.recipe_ids)],
            tags=[self._get(self.uow.tags, i, "nhãn") for i in dict.fromkeys(data.tag_ids)],
        )
        return self._save(self.uow.mushrooms, Mushroom, values, mushroom_id, "loại nấm")

    def delete_mushroom(self, mushroom_id: int) -> None:
        self._delete(self.uow.mushrooms, mushroom_id, "loại nấm")

    def save_faq(self, data: FaqIn, faq_id: int | None = None) -> Faq:
        return self._save(self.uow.faqs, Faq, data.model_dump(), faq_id, "câu hỏi")

    def delete_faq(self, faq_id: int) -> None:
        self._delete(self.uow.faqs, faq_id, "câu hỏi")

    def question_report(self, days: int) -> dict:
        """Khách hay hỏi gì, và những câu bot chưa hiểu để bổ sung dữ liệu"""
        messages = self.uow.chats.user_messages_since(start_of_day_utc(days - 1))
        counts = Counter(m.intent for m in messages if m.intent)
        not_understood = counts.get(Intent.KHONG_HIEU.value, 0)
        total = sum(counts.values())
        return {
            "total": total,
            "answered_percent": round(100 * (total - not_understood) / total) if total else None,
            "intents": [
                {"intent": name, "label": INTENT_LABELS.get(name, name), "count": count}
                for name, count in counts.most_common(8)
            ],
            "unanswered": [m.content for m in messages if m.intent == Intent.KHONG_HIEU.value][-20:],
        }