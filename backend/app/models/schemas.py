from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class SessionCreateResponse(BaseModel):
    session_id: str
    created_at: datetime


class MessageDTO(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str
    created_at: datetime


class SessionDTO(BaseModel):
    session_id: str
    slots: dict[str, Any] = Field(default_factory=dict)
    messages: list[MessageDTO] = Field(default_factory=list)


class ResetResponse(BaseModel):
    session_id: str
    reset: bool


class ChatSendRequest(BaseModel):
    session_id: str
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("content is required")
        return stripped


class ChatSendResponse(BaseModel):
    reply: str
    slots: dict[str, Any] = Field(default_factory=dict)
    missing_slots: list[str] = Field(default_factory=list)
    ready_for_analysis: bool
