from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlmodel import Session, select

from app.chat.llm_client import LLMClient
from app.chat.prompt_builder import build_chat_messages
from app.chat.slot_extractor import extract_slots, merge_slots, missing_slots, ready_for_analysis
from app.models.db import ChatMessage, ChatSession
from app.models.schemas import (
    ChatSendRequest,
    ChatSendResponse,
    MessageDTO,
    ResetResponse,
    SessionCreateResponse,
    SessionDTO,
)


class ChatService:
    def __init__(self, db: Session):
        self.db = db

    def create_session(self) -> SessionCreateResponse:
        chat_session = ChatSession()
        self.db.add(chat_session)
        self.db.commit()
        self.db.refresh(chat_session)
        return SessionCreateResponse(session_id=chat_session.id, created_at=chat_session.created_at)

    def get_session(self, session_id: str) -> SessionDTO:
        chat_session = self.db.get(ChatSession, session_id)
        if chat_session is None:
            raise HTTPException(status_code=404, detail="Session not found")

        messages = self._load_messages(session_id)

        return SessionDTO(
            session_id=chat_session.id,
            slots=chat_session.slots or {},
            messages=[
                MessageDTO(role=message.role, content=message.content, created_at=message.created_at)
                for message in messages
            ],
        )

    def reset_session(self, session_id: str) -> ResetResponse:
        chat_session = self.db.get(ChatSession, session_id)
        if chat_session is None:
            raise HTTPException(status_code=404, detail="Session not found")

        messages = self.db.exec(select(ChatMessage).where(ChatMessage.session_id == session_id)).all()
        for message in messages:
            self.db.delete(message)

        chat_session.slots = {}
        chat_session.updated_at = datetime.now(UTC)
        self.db.add(chat_session)
        self.db.commit()
        return ResetResponse(session_id=session_id, reset=True)

    def send_message(self, request: ChatSendRequest) -> ChatSendResponse:
        chat_session = self.db.get(ChatSession, request.session_id)
        if chat_session is None:
            raise HTTPException(status_code=404, detail="Session not found")

        history = [
            {"role": message.role, "content": message.content}
            for message in self._load_messages(request.session_id)
        ]
        extracted_slots = extract_slots(request.content)
        merged_slots = merge_slots(chat_session.slots or {}, extracted_slots)
        current_missing = missing_slots(merged_slots)
        is_ready = ready_for_analysis(merged_slots)

        user_message = ChatMessage(
            session_id=request.session_id,
            role="user",
            content=request.content,
            meta={"extracted_slots": extracted_slots},
        )
        self.db.add(user_message)

        prompt_messages = build_chat_messages(
            slots=merged_slots,
            missing=current_missing,
            history=history,
            user_content=request.content,
        )
        reply = LLMClient().complete(prompt_messages)
        assistant_message = ChatMessage(
            session_id=request.session_id,
            role="assistant",
            content=reply,
            meta={"missing_slots": current_missing, "ready_for_analysis": is_ready},
            created_at=user_message.created_at + timedelta(microseconds=1),
        )
        self.db.add(assistant_message)

        chat_session.slots = merged_slots
        chat_session.updated_at = datetime.now(UTC)
        self.db.add(chat_session)
        self.db.commit()

        return ChatSendResponse(
            reply=reply,
            slots=merged_slots,
            missing_slots=current_missing,
            ready_for_analysis=is_ready,
        )

    def _load_messages(self, session_id: str) -> list[ChatMessage]:
        return list(
            self.db.exec(
                select(ChatMessage)
                .where(ChatMessage.session_id == session_id)
                .order_by(ChatMessage.created_at, ChatMessage.id)
            ).all()
        )
