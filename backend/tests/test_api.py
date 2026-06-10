from datetime import UTC, datetime
import os
from pathlib import Path
import subprocess
import sys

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


def test_create_db_and_tables_registers_models_without_routes_or_service(tmp_path):
    database_path = tmp_path / "direct-init.db"
    backend_path = Path(__file__).parents[1]
    code = """
import sys

from sqlalchemy import inspect

from app.core.database import create_db_and_tables, get_engine

assert "app.api.routes" not in sys.modules
assert "app.chat.service" not in sys.modules

create_db_and_tables()

assert "app.api.routes" not in sys.modules
assert "app.chat.service" not in sys.modules

tables = set(inspect(get_engine()).get_table_names())
missing = {"chatsession", "chatmessage"} - tables
if missing:
    raise SystemExit(f"missing tables: {sorted(missing)}")
"""
    env = os.environ | {"DATABASE_URL": f"sqlite:///{database_path.as_posix()}"}

    subprocess.run(
        [sys.executable, "-c", code],
        cwd=backend_path,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )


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


def test_chat_message_meta_tracks_in_place_mutations(client):
    create_response = client.post("/api/sessions")
    session_id = create_response.json()["session_id"]

    with Session(get_engine()) as db:
        message = ChatMessage(session_id=session_id, role="user", content="hello")
        db.add(message)
        db.commit()
        message_id = message.id

    with Session(get_engine()) as db:
        message = db.get(ChatMessage, message_id)
        message.meta["ready_for_analysis"] = True
        db.add(message)
        db.commit()

    with Session(get_engine()) as db:
        message = db.get(ChatMessage, message_id)

        assert message.meta["ready_for_analysis"] is True


def test_session_messages_are_ordered_by_created_at_then_id(client):
    create_response = client.post("/api/sessions")
    session_id = create_response.json()["session_id"]
    created_at = datetime(2026, 1, 1, tzinfo=UTC)

    with Session(get_engine()) as db:
        db.add_all(
            [
                ChatMessage(
                    id="message-c",
                    session_id=session_id,
                    role="user",
                    content="third",
                    created_at=created_at,
                ),
                ChatMessage(
                    id="message-a",
                    session_id=session_id,
                    role="user",
                    content="first",
                    created_at=created_at,
                ),
                ChatMessage(
                    id="message-b",
                    session_id=session_id,
                    role="assistant",
                    content="second",
                    created_at=created_at,
                ),
            ]
        )
        db.commit()

    get_response = client.get(f"/api/sessions/{session_id}")

    assert get_response.status_code == 200
    assert [message["content"] for message in get_response.json()["messages"]] == [
        "first",
        "second",
        "third",
    ]


def test_send_chat_message_updates_slots_persists_messages_and_returns_reply(client):
    create_response = client.post("/api/sessions")
    session_id = create_response.json()["session_id"]

    response = client.post(
        "/api/chat/send",
        json={
            "session_id": session_id,
            "content": "湖北物理580，普通家庭，想在武汉好就业",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert "先别急" in body["reply"]
    assert body["slots"]["province"] == "湖北"
    assert body["slots"]["score"] == 580
    assert body["ready_for_analysis"] is True
    assert body["missing_slots"] == []

    get_response = client.get(f"/api/sessions/{session_id}")

    assert get_response.status_code == 200
    messages = get_response.json()["messages"]
    assert [message["role"] for message in messages] == ["user", "assistant"]
    assert messages[0]["content"] == "湖北物理580，普通家庭，想在武汉好就业"
    assert messages[1]["content"] == body["reply"]


def test_send_chat_message_returns_missing_slots_until_ready(client):
    create_response = client.post("/api/sessions")
    session_id = create_response.json()["session_id"]

    response = client.post(
        "/api/chat/send",
        json={"session_id": session_id, "content": "湖北物理580"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["slots"]["province"] == "湖北"
    assert body["slots"]["score"] == 580
    assert body["ready_for_analysis"] is False
    assert body["missing_slots"] == ["核心诉求"]
    assert "核心诉求" in body["reply"]


def test_send_chat_message_rejects_missing_session(client):
    response = client.post(
        "/api/chat/send",
        json={"session_id": "not-found", "content": "湖北物理580"},
    )

    assert response.status_code == 404


def test_send_chat_message_rejects_blank_content(client):
    create_response = client.post("/api/sessions")
    session_id = create_response.json()["session_id"]

    response = client.post(
        "/api/chat/send",
        json={"session_id": session_id, "content": "   "},
    )

    assert response.status_code == 422
