"""Truy vấn phiên chat và tin nhắn"""
from datetime import datetime

from sqlalchemy import select

from app.domain.chat import ChatMessage, ChatSession
from app.domain.enums import ChatSender
from app.domain.repositories import ChatRepository
from app.infrastructure.repositories.base import SqlRepository


class SqlChatRepository(SqlRepository, ChatRepository):
    entity = ChatSession

    def get_by_session(self, session_id: str) -> ChatSession | None:
        return self.session.scalar(select(ChatSession).where(ChatSession.session_id == session_id))

    def recent_sessions(self, limit: int) -> list[ChatSession]:
        return list(self.session.scalars(select(ChatSession).order_by(ChatSession.updated_at.desc()).limit(limit)))

    def user_messages_since(self, since: datetime) -> list[ChatMessage]:
        query = select(ChatMessage).where(ChatMessage.sender == ChatSender.USER, ChatMessage.created_at >= since)
        return list(self.session.scalars(query))