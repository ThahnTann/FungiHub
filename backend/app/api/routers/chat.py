"""API chatbot"""
from fastapi import APIRouter, Depends

from app.api.deps import ChatbotDep, OptionalCustomer
from app.api.rate_limit import chat_limit
from app.application.dto.chat import ChatIn, ChatOut

router = APIRouter(prefix="/api/chat", tags=["Chatbot"])


@router.post("", dependencies=[Depends(chat_limit)])
def chat(data: ChatIn, chatbot: ChatbotDep, customer: OptionalCustomer) -> ChatOut:
    return chatbot.reply(data, customer)