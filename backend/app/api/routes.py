from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.chat.service import ChatService
from app.core.database import get_session
from app.models.schemas import ResetResponse, SessionCreateResponse, SessionDTO

router = APIRouter()


def get_chat_service(db: Session = Depends(get_session)) -> ChatService:
    return ChatService(db)


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/sessions", response_model=SessionCreateResponse)
def create_session(service: ChatService = Depends(get_chat_service)) -> SessionCreateResponse:
    return service.create_session()


@router.get("/sessions/{session_id}", response_model=SessionDTO)
def read_session(session_id: str, service: ChatService = Depends(get_chat_service)) -> SessionDTO:
    return service.get_session(session_id)


@router.post("/sessions/{session_id}/reset", response_model=ResetResponse)
def reset_session(session_id: str, service: ChatService = Depends(get_chat_service)) -> dict[str, bool | str]:
    return service.reset_session(session_id)
