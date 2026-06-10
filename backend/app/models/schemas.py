from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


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
