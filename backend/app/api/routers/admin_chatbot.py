"""API quản trị dữ liệu chatbot: loại nấm, FAQ, hội thoại, thống kê câu hỏi (chỉ ADMIN)"""
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import KnowledgeServiceDep, UowDep, require_role
from app.application.dto.catalog import FaqIn, FaqOut, MushroomIn, MushroomOut
from app.application.dto.chat import ChatSessionOut
from app.domain.enums import Role

router = APIRouter(
    prefix="/api/admin", tags=["Quản trị: chatbot"], dependencies=[Depends(require_role(Role.ADMIN))],
)


# --- Loại nấm: chatbot đọc dữ liệu từ đây ------------------------------------------------
@router.get("/mushrooms")
def list_mushrooms(uow: UowDep) -> list[MushroomOut]:
    return [MushroomOut.model_validate(m) for m in uow.mushrooms.list_all()]


@router.post("/mushrooms", status_code=201)
def create_mushroom(data: MushroomIn, knowledge: KnowledgeServiceDep) -> MushroomOut:
    return MushroomOut.model_validate(knowledge.save_mushroom(data))


@router.put("/mushrooms/{mushroom_id}")
def update_mushroom(mushroom_id: int, data: MushroomIn, knowledge: KnowledgeServiceDep) -> MushroomOut:
    return MushroomOut.model_validate(knowledge.save_mushroom(data, mushroom_id))


@router.delete("/mushrooms/{mushroom_id}", status_code=204)
def delete_mushroom(mushroom_id: int, knowledge: KnowledgeServiceDep) -> Response:
    knowledge.delete_mushroom(mushroom_id)
    return Response(status_code=204)


# --- Câu hỏi thường gặp -----------------------------------------------------------------------
@router.get("/faqs")
def list_faqs(uow: UowDep) -> list[FaqOut]:
    return [FaqOut.model_validate(f) for f in uow.faqs.list_all()]


@router.post("/faqs", status_code=201)
def create_faq(data: FaqIn, knowledge: KnowledgeServiceDep) -> FaqOut:
    return FaqOut.model_validate(knowledge.save_faq(data))


@router.put("/faqs/{faq_id}")
def update_faq(faq_id: int, data: FaqIn, knowledge: KnowledgeServiceDep) -> FaqOut:
    return FaqOut.model_validate(knowledge.save_faq(data, faq_id))


@router.delete("/faqs/{faq_id}", status_code=204)
def delete_faq(faq_id: int, knowledge: KnowledgeServiceDep) -> Response:
    knowledge.delete_faq(faq_id)
    return Response(status_code=204)


# --- Hội thoại và thống kê ----------------------------------------------------------------------
@router.get("/chats")
def recent_chats(uow: UowDep) -> list[ChatSessionOut]:
    return [ChatSessionOut.model_validate(session) for session in uow.chats.recent_sessions(30)]


@router.get("/reports/chat")
def question_report(knowledge: KnowledgeServiceDep, days: Annotated[int, Query(ge=1, le=90)] = 30) -> dict:
    return knowledge.question_report(days)