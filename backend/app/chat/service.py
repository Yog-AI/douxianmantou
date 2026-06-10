from datetime import UTC, datetime

from fastapi import HTTPException
from sqlmodel import Session, select

from app.models.db import ChatMessage, ChatSession
from app.models.schemas import MessageDTO, ResetResponse, SessionCreateResponse, SessionDTO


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

        messages = self.db.exec(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at, ChatMessage.id)
        ).all()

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
