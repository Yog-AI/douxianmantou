from pathlib import Path

import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from app.core.database import get_engine
from app.models.db import ChatMessage, ChatSession


def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_preflight_does_not_allow_credentials(client):
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.headers.get("access-control-allow-credentials") != "true"


def test_health_does_not_create_runtime_database_file(client):
    database_path = Path(__file__).parents[1] / "data" / "app.db"

    response = client.get("/api/health")

    assert response.status_code == 200
    assert not database_path.exists()


def test_create_and_get_session(client):
    create_response = client.post("/api/sessions")

    assert create_response.status_code == 200
    created = create_response.json()
    assert created["session_id"]
    assert created["created_at"]

    get_response = client.get(f"/api/sessions/{created['session_id']}")

    assert get_response.status_code == 200
    body = get_response.json()
    assert body["session_id"] == created["session_id"]
    assert body["slots"] == {}
    assert body["messages"] == []


def test_reset_session_clears_messages_and_slots(client):
    create_response = client.post("/api/sessions")
    session_id = create_response.json()["session_id"]

    with Session(get_engine()) as db:
        chat_session = db.get(ChatSession, session_id)
        chat_session.slots = {"topic": "career", "budget": "low"}
        db.add(ChatMessage(session_id=session_id, role="user", content="hello"))
        db.add(chat_session)
        db.commit()

    reset_response = client.post(f"/api/sessions/{session_id}/reset")

    assert reset_response.status_code == 200
    assert reset_response.json() == {"session_id": session_id, "reset": True}

    get_response = client.get(f"/api/sessions/{session_id}")

    assert get_response.status_code == 200
    body = get_response.json()
    assert body["slots"] == {}
    assert body["messages"] == []


def test_get_missing_session_returns_404(client):
    response = client.get("/api/sessions/not-found")

    assert response.status_code == 404


def test_reset_missing_session_returns_404(client):
    response = client.post("/api/sessions/not-found/reset")

    assert response.status_code == 404


def test_chat_message_session_id_references_chat_session():
    foreign_keys = ChatMessage.__table__.c.session_id.foreign_keys

    assert {foreign_key.target_fullname for foreign_key in foreign_keys} == {"chatsession.id"}


def test_chat_message_requires_existing_session(client):
    with Session(get_engine()) as db:
        db.add(ChatMessage(session_id="missing", role="user", content="hi"))

        with pytest.raises(IntegrityError):
            db.commit()

        db.rollback()


def test_session_slots_track_in_place_mutations(client):
    create_response = client.post("/api/sessions")
    session_id = create_response.json()["session_id"]

    with Session(get_engine()) as db:
        chat_session = db.get(ChatSession, session_id)
        chat_session.slots["goal"] = "就业"
        db.add(chat_session)
        db.commit()

    get_response = client.get(f"/api/sessions/{session_id}")

    assert get_response.status_code == 200
    assert get_response.json()["slots"] == {"goal": "就业"}
