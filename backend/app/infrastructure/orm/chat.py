"""Bảng của mảng chatbot"""
from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import relationship

from app.domain.chat import ChatMessage, ChatSession
from app.domain.enums import ChatSender, ChatState
from app.infrastructure.orm.base import enum_column, mapper, metadata

chat_sessions = Table(
    "chat_sessions", metadata,
    Column("id", Integer, primary_key=True),
    Column("session_id", String(64), nullable=False, unique=True),
    Column("customer_id", ForeignKey("customers.id")),
    Column("state", enum_column(ChatState), nullable=False),
    Column("context_product_id", ForeignKey("products.id", ondelete="SET NULL")),
    Column("draft_order", JSON, nullable=False),
    Column("updated_at", DateTime, nullable=False, index=True),
)
chat_messages = Table(
    "chat_messages", metadata,
    Column("id", Integer, primary_key=True),
    Column("chat_session_id", ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("sender", enum_column(ChatSender), nullable=False),
    Column("content", Text, nullable=False),
    Column("intent", String(40), index=True),
    Column("created_at", DateTime, nullable=False, index=True),
)

mapper.map_imperatively(ChatMessage, chat_messages)
mapper.map_imperatively(ChatSession, chat_sessions, properties={
    "draft_data": chat_sessions.c.draft_order,
    "messages": relationship(ChatMessage, order_by=chat_messages.c.id, cascade="all, delete-orphan"),
})
