from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import Column
from sqlalchemy.ext.mutable import MutableDict
from sqlmodel import Field, JSON, SQLModel


def now_utc() -> datetime:
    return datetime.now(UTC)


class ChatSession(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    slots: dict = Field(default_factory=dict, sa_column=Column(MutableDict.as_mutable(JSON)))
    created_at: datetime = Field(default_factory=now_utc)
    updated_at: datetime = Field(default_factory=now_utc)


class ChatMessage(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    session_id: str = Field(foreign_key="chatsession.id", index=True)
    role: str = Field(index=True)
    content: str
    meta: dict = Field(default_factory=dict, sa_column=Column(MutableDict.as_mutable(JSON)))
    created_at: datetime = Field(default_factory=now_utc)
