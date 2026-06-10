# Light Consultation Chat Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first lightweight “豆馅馒头” consultation chat MVP with a uniapp frontend and FastAPI backend.

**Architecture:** The backend owns sessions, slot extraction, prompt assembly, model calls, and persistence. The frontend stays thin: it creates a session, renders chat messages, sends input to the backend, shows slot status, and handles loading/error/reset states. The first release returns whole replies as JSON while keeping backend service boundaries ready for streaming.

**Tech Stack:** Python 3.11+, FastAPI, SQLModel, SQLite, OpenAI-compatible API client, pytest/httpx, uniapp Vue 3, Vite, TypeScript.

---

## File Structure

Create this structure:

```text
backend/
  pyproject.toml
  README.md
  .env.example
  app/
    __init__.py
    main.py
    api/
      __init__.py
      routes.py
    core/
      __init__.py
      config.py
      database.py
    chat/
      __init__.py
      llm_client.py
      prompt_builder.py
      service.py
      slot_extractor.py
    models/
      __init__.py
      db.py
      schemas.py
  tests/
    conftest.py
    test_api.py
    test_prompt_builder.py
    test_slot_extractor.py
frontend/
  package.json
  tsconfig.json
  vite.config.ts
  index.html
  src/
    App.vue
    main.ts
    manifest.json
    pages.json
    styles/
      theme.scss
    services/
      api.ts
      storage.ts
    types/
      chat.ts
    pages/
      index/
        index.vue
      chat/
        chat.vue
      history/
        history.vue
      about/
        about.vue
```

Responsibilities:

- `backend/app/main.py`: FastAPI app setup and router registration.
- `backend/app/api/routes.py`: HTTP endpoints from the design spec.
- `backend/app/core/config.py`: environment-driven settings.
- `backend/app/core/database.py`: SQLModel engine/session helpers and table creation.
- `backend/app/models/db.py`: database tables.
- `backend/app/models/schemas.py`: request/response DTOs.
- `backend/app/chat/slot_extractor.py`: deterministic lightweight slot extraction.
- `backend/app/chat/prompt_builder.py`: system prompt and message assembly.
- `backend/app/chat/llm_client.py`: OpenAI-compatible model client and fallback behavior.
- `backend/app/chat/service.py`: application service for sessions, messages, slots, and replies.
- `frontend/src/services/api.ts`: typed API wrapper over `uni.request`.
- `frontend/src/services/storage.ts`: local session id helpers.
- `frontend/src/pages/*`: uniapp pages.

---

### Task 1: Backend Project Skeleton

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/README.md`
- Create: `backend/.env.example`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/api/routes.py`
- Create: `backend/app/core/__init__.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/core/database.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_api.py`

- [ ] **Step 1: Create the backend package files**

Use `apply_patch` to create `backend/pyproject.toml`:

```toml
[project]
name = "douxianmantou-backend"
version = "0.1.0"
description = "FastAPI backend for the Douxian Mantou light consultation chat MVP"
requires-python = ">=3.11"
dependencies = [
  "fastapi>=0.115.0",
  "uvicorn[standard]>=0.30.0",
  "sqlmodel>=0.0.22",
  "pydantic-settings>=2.4.0",
  "openai>=1.40.0",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.3.0",
  "httpx>=0.27.0",
  "ruff>=0.6.0",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]

[tool.ruff]
line-length = 100
target-version = "py311"
```

Create `backend/.env.example`:

```env
APP_NAME=豆馅馒头轻咨询
DATABASE_URL=sqlite:///./data/app.db
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=replace-with-your-key
LLM_MODEL=deepseek-chat
LLM_TIMEOUT_SECONDS=30
ALLOW_FAKE_LLM=true
```

Create `backend/README.md`:

```markdown
# 豆馅馒头后端

FastAPI backend for the light consultation chat MVP.

## Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
copy .env.example .env
pytest
uvicorn app.main:app --reload
```

The API starts at `http://127.0.0.1:8000`.
```

Create empty package marker files:

```python
# backend/app/__init__.py
```

```python
# backend/app/api/__init__.py
```

```python
# backend/app/core/__init__.py
```

- [ ] **Step 2: Add configuration**

Create `backend/app/core/config.py`:

```python
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "豆馅馒头轻咨询"
    database_url: str = "sqlite:///./data/app.db"
    llm_base_url: str = "https://api.deepseek.com"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"
    llm_timeout_seconds: int = 30
    allow_fake_llm: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 3: Add database helpers**

Create `backend/app/core/database.py`:

```python
from collections.abc import Generator
from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

from app.core.config import get_settings


def _ensure_sqlite_parent(database_url: str) -> None:
    if not database_url.startswith("sqlite:///"):
        return
    db_path = database_url.replace("sqlite:///", "", 1)
    if db_path in {":memory:", ""}:
        return
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)


settings = get_settings()
_ensure_sqlite_parent(settings.database_url)
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
```

- [ ] **Step 4: Add the API router and app**

Create `backend/app/api/routes.py`:

```python
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

Create `backend/app/main.py`:

```python
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import get_settings
from app.core.database import create_db_and_tables


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    create_db_and_tables()
    yield


settings = get_settings()

app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router, prefix="/api")
```

- [ ] **Step 5: Add a health endpoint test**

Create `backend/tests/conftest.py`:

```python
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client
```

Create `backend/tests/test_api.py`:

```python
def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 6: Run the backend skeleton test**

Run:

```powershell
cd backend
pip install -e ".[dev]"
pytest tests/test_api.py -v
```

Expected: one passing test for `test_health`.

- [ ] **Step 7: Commit backend skeleton**

Run:

```powershell
git add backend
git commit -m "feat: scaffold FastAPI backend"
```

---

### Task 2: Database Models and Session Repository

**Files:**
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/models/db.py`
- Create: `backend/app/models/schemas.py`
- Create: `backend/app/chat/__init__.py`
- Create: `backend/app/chat/service.py`
- Modify: `backend/app/api/routes.py`
- Modify: `backend/tests/test_api.py`

- [ ] **Step 1: Write API tests for session creation, fetch, and reset**

Replace `backend/tests/test_api.py` with:

```python
def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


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

    reset_response = client.post(f"/api/sessions/{session_id}/reset")

    assert reset_response.status_code == 200
    assert reset_response.json() == {"session_id": session_id, "reset": True}
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
cd backend
pytest tests/test_api.py -v
```

Expected: health passes; session tests fail with 404 responses for `/api/sessions`.

- [ ] **Step 3: Add database and DTO models**

Create `backend/app/models/__init__.py`:

```python
from app.models.db import ChatMessage, ChatSession

__all__ = ["ChatMessage", "ChatSession"]
```

Create `backend/app/models/db.py`:

```python
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import Column
from sqlmodel import Field, JSON, SQLModel


def now_utc() -> datetime:
    return datetime.now(UTC)


class ChatSession(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    slots: dict = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=now_utc)
    updated_at: datetime = Field(default_factory=now_utc)


class ChatMessage(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    session_id: str = Field(index=True)
    role: str = Field(index=True)
    content: str
    meta: dict = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=now_utc)
```

Create `backend/app/models/schemas.py`:

```python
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
```

- [ ] **Step 4: Add session service methods**

Create `backend/app/chat/__init__.py`:

```python
# Chat domain package.
```

Create `backend/app/chat/service.py`:

```python
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlmodel import Session, select

from app.models.db import ChatMessage, ChatSession
from app.models.schemas import MessageDTO, SessionCreateResponse, SessionDTO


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
            .order_by(ChatMessage.created_at)
        ).all()

        return SessionDTO(
            session_id=chat_session.id,
            slots=chat_session.slots or {},
            messages=[
                MessageDTO(role=message.role, content=message.content, created_at=message.created_at)
                for message in messages
            ],
        )

    def reset_session(self, session_id: str) -> dict[str, bool | str]:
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
        return {"session_id": session_id, "reset": True}
```

- [ ] **Step 5: Wire session routes**

Replace `backend/app/api/routes.py` with:

```python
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
```

- [ ] **Step 6: Run session tests**

Run:

```powershell
cd backend
pytest tests/test_api.py -v
```

Expected: all session tests pass.

- [ ] **Step 7: Commit database and session APIs**

Run:

```powershell
git add backend
git commit -m "feat: add chat sessions"
```

---

### Task 3: Slot Extraction

**Files:**
- Create: `backend/app/chat/slot_extractor.py`
- Create: `backend/tests/test_slot_extractor.py`

- [ ] **Step 1: Write slot extraction tests**

Create `backend/tests/test_slot_extractor.py`:

```python
from app.chat.slot_extractor import extract_slots, missing_slots, ready_for_analysis


def test_extracts_province_score_rank_subject_family_region_and_goal():
    slots = extract_slots("湖北物理580，位次28000，普通家庭，想在武汉好就业")

    assert slots["province"] == "湖北"
    assert slots["score"] == 580
    assert slots["rank"] == 28000
    assert slots["subject"] == "物理"
    assert slots["family"] == "普通家庭"
    assert slots["region"] == "武汉"
    assert slots["goal"] == "好就业"


def test_extracts_interest_and_avoidance():
    slots = extract_slots("想学计算机，千万别去土木，最好江浙沪")

    assert slots["interest"] == "计算机"
    assert slots["avoidance"] == "土木"
    assert slots["region"] == "江浙沪"


def test_missing_slots_requires_minimum_analysis_fields():
    slots = {"province": "河南", "score": 560}

    assert ready_for_analysis(slots) is False
    assert missing_slots(slots) == ["核心诉求"]


def test_rank_can_replace_score_for_analysis():
    slots = {"province": "湖北", "rank": 28000, "goal": "就业"}

    assert ready_for_analysis(slots) is True
    assert missing_slots(slots) == []
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
cd backend
pytest tests/test_slot_extractor.py -v
```

Expected: tests fail because `app.chat.slot_extractor` is missing.

- [ ] **Step 3: Implement deterministic slot extraction**

Create `backend/app/chat/slot_extractor.py`:

```python
import re
from typing import Any

PROVINCES = [
    "北京", "天津", "上海", "重庆", "河北", "山西", "辽宁", "吉林", "黑龙江",
    "江苏", "浙江", "安徽", "福建", "江西", "山东", "河南", "湖北", "湖南",
    "广东", "海南", "四川", "贵州", "云南", "陕西", "甘肃", "青海", "内蒙古",
    "广西", "西藏", "宁夏", "新疆",
]

SUBJECTS = ["物化生", "物化地", "物化政", "史政地", "史政生", "史地生", "物理", "历史", "理科", "文科"]
REGIONS = ["江浙沪", "北上广", "北京", "上海", "深圳", "广州", "杭州", "南京", "武汉", "成都", "西安", "省内", "本省", "离家近"]
FAMILY_KEYWORDS = ["普通家庭", "没资源", "电力", "电网", "铁路", "医生", "教师", "老师", "公务员", "做生意", "烟草", "石油"]
GOALS = ["好就业", "就业", "考公", "考研", "稳定", "高薪", "赚钱", "深造", "出国", "离家近"]
INTERESTS = ["计算机", "电气", "电子信息", "临床", "口腔", "金融", "法学", "汉语言", "师范", "护理", "会计", "土木", "机械"]


def _first_keyword(text: str, keywords: list[str]) -> str | None:
    for keyword in keywords:
        if keyword in text:
            return keyword
    return None


def _extract_score(text: str) -> int | None:
    match = re.search(r"(?<!\d)([3-7]\d{2})\s*分?", text)
    return int(match.group(1)) if match else None


def _extract_rank(text: str) -> int | None:
    match = re.search(r"(?:位次|排名|排位)?\s*(\d{4,7})\s*(?:名|位)?", text)
    if not match:
        return None
    value = int(match.group(1))
    return value if value >= 1000 else None


def _extract_avoidance(text: str) -> str | None:
    patterns = [
        r"(?:别去|不想去|不接受|排斥|讨厌)([^，。,.；; ]{2,8})",
        r"千万别([^，。,.；; ]{2,8})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            candidate = match.group(1)
            for interest in INTERESTS:
                if interest in candidate:
                    return interest
            return candidate
    return None


def extract_slots(text: str) -> dict[str, Any]:
    slots: dict[str, Any] = {}

    province = _first_keyword(text, PROVINCES)
    if province:
        slots["province"] = province

    score = _extract_score(text)
    if score:
        slots["score"] = score

    rank = _extract_rank(text)
    if rank:
        slots["rank"] = rank

    subject = _first_keyword(text, SUBJECTS)
    if subject:
        slots["subject"] = subject

    interest = _first_keyword(text, INTERESTS)
    if interest:
        slots["interest"] = interest

    avoidance = _extract_avoidance(text)
    if avoidance:
        slots["avoidance"] = avoidance

    region = _first_keyword(text, REGIONS)
    if region:
        slots["region"] = region

    family = _first_keyword(text, FAMILY_KEYWORDS)
    if family:
        slots["family"] = family

    goal = _first_keyword(text, GOALS)
    if goal:
        slots["goal"] = goal

    return slots


def merge_slots(existing: dict[str, Any] | None, updates: dict[str, Any]) -> dict[str, Any]:
    merged = dict(existing or {})
    for key, value in updates.items():
        if value not in (None, ""):
            merged[key] = value
    return merged


def missing_slots(slots: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    if not slots.get("province"):
        missing.append("省份")
    if not slots.get("score") and not slots.get("rank"):
        missing.append("分数或位次")
    if not slots.get("goal"):
        missing.append("核心诉求")
    return missing


def ready_for_analysis(slots: dict[str, Any]) -> bool:
    return not missing_slots(slots)
```

- [ ] **Step 4: Run slot tests**

Run:

```powershell
cd backend
pytest tests/test_slot_extractor.py -v
```

Expected: all slot extraction tests pass.

- [ ] **Step 5: Commit slot extraction**

Run:

```powershell
git add backend/app/chat/slot_extractor.py backend/tests/test_slot_extractor.py
git commit -m "feat: add consultation slot extraction"
```

---

### Task 4: Prompt Builder and LLM Client

**Files:**
- Create: `backend/app/chat/prompt_builder.py`
- Create: `backend/app/chat/llm_client.py`
- Create: `backend/tests/test_prompt_builder.py`

- [ ] **Step 1: Write prompt builder tests**

Create `backend/tests/test_prompt_builder.py`:

```python
from app.chat.prompt_builder import build_messages


def test_prompt_uses_product_identity_not_real_person_roleplay():
    messages = build_messages(
        slots={"province": "湖北", "score": 580, "goal": "好就业"},
        history=[],
        user_content="普通家庭想留武汉",
    )

    system = messages[0]["content"]
    assert "豆馅馒头" in system
    assert "直爽派升学顾问" in system
    assert "不是真实人物扮演" in system
    assert "我就是张雪峰" not in system


def test_prompt_contains_boundaries_against_fake_admission_claims():
    messages = build_messages(slots={}, history=[], user_content="560分能上哪个大学")

    system = messages[0]["content"]
    assert "不生成志愿表" in system
    assert "不承诺录取" in system
    assert "不编造具体录取线" in system
```

- [ ] **Step 2: Run prompt tests to verify failure**

Run:

```powershell
cd backend
pytest tests/test_prompt_builder.py -v
```

Expected: tests fail because `prompt_builder.py` is missing.

- [ ] **Step 3: Implement prompt builder**

Create `backend/app/chat/prompt_builder.py`:

```python
from typing import Any, Literal, TypedDict


class ChatMessageParam(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str


BASE_SYSTEM_PROMPT = """你是豆馅馒头的直爽派升学顾问，不是真实人物扮演。

你的任务：
1. 像微信聊天一样和考生或家长沟通。
2. 先识别用户已经说过的信息，再追问缺失信息。
3. 信息足够时，给方向性分析、风险提醒和下一步查证路径。

硬边界：
1. 不生成志愿表。
2. 不承诺录取。
3. 不编造具体录取线、招生计划、就业率或薪资。
4. 涉及具体院校和录取数据时，提醒用户以省考试院、阳光高考、学校招生章程和官方录取数据为准。
5. 不使用真实人物姓名、头像或身份包装。

分析方法：
1. 就业倒推：看普通学生毕业后的中位去向，不只看光鲜案例。
2. 家庭资源分流：普通家庭、有行业资源、富裕家庭的策略不同。
3. 城市与专业权重：结合城市机会、专业壁垒、家庭约束和核心诉求。
4. 风险提醒：指出录取、调剂、学费、城市、行业、学历门槛等风险。

表达风格：
1. 短句、直接、有判断。
2. 可以指出风险，但不攻击用户。
3. 用户焦虑或失落时先安抚，再给下一步。
4. 不用 Markdown 表格，不写报告腔。
"""


def _format_slots(slots: dict[str, Any]) -> str:
    if not slots:
        return "当前还没有稳定识别出的用户信息。"
    lines = [f"- {key}: {value}" for key, value in slots.items()]
    return "\n".join(lines)


def build_messages(
    slots: dict[str, Any],
    history: list[dict[str, str]],
    user_content: str,
) -> list[ChatMessageParam]:
    slot_note = f"当前已识别信息：\n{_format_slots(slots)}"
    system_content = f"{BASE_SYSTEM_PROMPT}\n\n{slot_note}"

    messages: list[ChatMessageParam] = [{"role": "system", "content": system_content}]
    for item in history[-10:]:
        role = item.get("role")
        content = item.get("content", "")
        if role in {"user", "assistant"} and content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": user_content})
    return messages
```

- [ ] **Step 4: Implement LLM client with fake fallback**

Create `backend/app/chat/llm_client.py`:

```python
from openai import OpenAI

from app.core.config import get_settings
from app.chat.prompt_builder import ChatMessageParam


class LLMClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def complete(self, messages: list[ChatMessageParam]) -> str:
        if self.settings.allow_fake_llm and not self.settings.llm_api_key:
            return self._fake_reply(messages[-1]["content"])

        client = OpenAI(
            base_url=self.settings.llm_base_url,
            api_key=self.settings.llm_api_key,
            timeout=self.settings.llm_timeout_seconds,
        )
        response = client.chat.completions.create(
            model=self.settings.llm_model,
            messages=messages,
            temperature=0.7,
        )
        content = response.choices[0].message.content
        return content or "我这边没有生成有效回复，你把问题换个说法再发我一次。"

    def _fake_reply(self, user_content: str) -> str:
        return (
            "我先按轻咨询模式帮你捋。"
            "现在第一步不是直接报学校，而是先把省份、分数或位次、选科、家庭资源和核心诉求说清楚。"
            f"你刚才说的是：{user_content}"
        )
```

- [ ] **Step 5: Run prompt tests**

Run:

```powershell
cd backend
pytest tests/test_prompt_builder.py -v
```

Expected: all prompt tests pass.

- [ ] **Step 6: Commit prompt and LLM client**

Run:

```powershell
git add backend/app/chat/prompt_builder.py backend/app/chat/llm_client.py backend/tests/test_prompt_builder.py
git commit -m "feat: add consultation prompt builder"
```

---

### Task 5: Chat Send API

**Files:**
- Modify: `backend/app/models/schemas.py`
- Modify: `backend/app/chat/service.py`
- Modify: `backend/app/api/routes.py`
- Modify: `backend/tests/test_api.py`

- [ ] **Step 1: Add chat send API tests**

Append to `backend/tests/test_api.py`:

```python
def test_chat_send_saves_messages_and_returns_slots(client):
    create_response = client.post("/api/sessions")
    session_id = create_response.json()["session_id"]

    send_response = client.post(
        "/api/chat/send",
        json={
            "session_id": session_id,
            "content": "湖北物理580，位次28000，普通家庭，想在武汉好就业",
        },
    )

    assert send_response.status_code == 200
    body = send_response.json()
    assert body["reply"]
    assert body["slots"]["province"] == "湖北"
    assert body["slots"]["score"] == 580
    assert body["slots"]["rank"] == 28000
    assert body["ready_for_analysis"] is True

    session_response = client.get(f"/api/sessions/{session_id}")
    messages = session_response.json()["messages"]
    assert [message["role"] for message in messages] == ["user", "assistant"]


def test_chat_send_rejects_empty_content(client):
    create_response = client.post("/api/sessions")
    session_id = create_response.json()["session_id"]

    send_response = client.post("/api/chat/send", json={"session_id": session_id, "content": " "})

    assert send_response.status_code == 422
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
cd backend
pytest tests/test_api.py -v
```

Expected: new chat tests fail because `/api/chat/send` is not implemented.

- [ ] **Step 3: Add chat schemas**

Append to `backend/app/models/schemas.py`:

```python

class ChatSendRequest(BaseModel):
    session_id: str
    content: str = Field(min_length=1)


class ChatSendResponse(BaseModel):
    reply: str
    slots: dict[str, Any] = Field(default_factory=dict)
    missing_slots: list[str] = Field(default_factory=list)
    ready_for_analysis: bool
```

- [ ] **Step 4: Extend chat service**

Replace `backend/app/chat/service.py` with:

```python
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlmodel import Session, select

from app.chat.llm_client import LLMClient
from app.chat.prompt_builder import build_messages
from app.chat.slot_extractor import extract_slots, merge_slots, missing_slots, ready_for_analysis
from app.models.db import ChatMessage, ChatSession
from app.models.schemas import (
    ChatSendRequest,
    ChatSendResponse,
    MessageDTO,
    SessionCreateResponse,
    SessionDTO,
)


class ChatService:
    def __init__(self, db: Session, llm_client: LLMClient | None = None):
        self.db = db
        self.llm_client = llm_client or LLMClient()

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

        messages = self._messages_for_session(session_id)
        return SessionDTO(
            session_id=chat_session.id,
            slots=chat_session.slots or {},
            messages=[
                MessageDTO(role=message.role, content=message.content, created_at=message.created_at)
                for message in messages
            ],
        )

    def reset_session(self, session_id: str) -> dict[str, bool | str]:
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
        return {"session_id": session_id, "reset": True}

    def send_message(self, request: ChatSendRequest) -> ChatSendResponse:
        content = request.content.strip()
        if not content:
            raise HTTPException(status_code=422, detail="Message content cannot be empty")

        chat_session = self.db.get(ChatSession, request.session_id)
        if chat_session is None:
            raise HTTPException(status_code=404, detail="Session not found")

        slots = merge_slots(chat_session.slots or {}, extract_slots(content))
        chat_session.slots = slots
        chat_session.updated_at = datetime.now(UTC)

        user_message = ChatMessage(session_id=request.session_id, role="user", content=content)
        self.db.add(user_message)
        self.db.add(chat_session)
        self.db.commit()

        history = [
            {"role": message.role, "content": message.content}
            for message in self._messages_for_session(request.session_id)
        ]
        prompt_messages = build_messages(slots=slots, history=history, user_content=content)
        reply = self.llm_client.complete(prompt_messages)

        assistant_message = ChatMessage(
            session_id=request.session_id,
            role="assistant",
            content=reply,
            meta={"ready_for_analysis": ready_for_analysis(slots)},
        )
        self.db.add(assistant_message)
        self.db.commit()

        return ChatSendResponse(
            reply=reply,
            slots=slots,
            missing_slots=missing_slots(slots),
            ready_for_analysis=ready_for_analysis(slots),
        )

    def _messages_for_session(self, session_id: str) -> list[ChatMessage]:
        return list(
            self.db.exec(
                select(ChatMessage)
                .where(ChatMessage.session_id == session_id)
                .order_by(ChatMessage.created_at)
            ).all()
        )
```

- [ ] **Step 5: Wire chat route**

Replace `backend/app/api/routes.py` with:

```python
from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.chat.service import ChatService
from app.core.database import get_session
from app.models.schemas import (
    ChatSendRequest,
    ChatSendResponse,
    ResetResponse,
    SessionCreateResponse,
    SessionDTO,
)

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


@router.post("/chat/send", response_model=ChatSendResponse)
def send_chat_message(
    request: ChatSendRequest,
    service: ChatService = Depends(get_chat_service),
) -> ChatSendResponse:
    return service.send_message(request)
```

- [ ] **Step 6: Run backend tests**

Run:

```powershell
cd backend
pytest -v
```

Expected: all backend tests pass.

- [ ] **Step 7: Commit chat send API**

Run:

```powershell
git add backend
git commit -m "feat: add chat send API"
```

---

### Task 6: Uniapp Frontend Skeleton

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/tsconfig.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/index.html`
- Create: `frontend/src/main.ts`
- Create: `frontend/src/App.vue`
- Create: `frontend/src/manifest.json`
- Create: `frontend/src/pages.json`
- Create: `frontend/src/styles/theme.scss`
- Create: `frontend/src/types/chat.ts`

- [ ] **Step 1: Create frontend package and config**

Create `frontend/package.json`:

```json
{
  "name": "douxianmantou-frontend",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev:h5": "uni -p h5",
    "build:h5": "uni build -p h5",
    "build:mp-weixin": "uni build -p mp-weixin",
    "typecheck": "vue-tsc --noEmit"
  },
  "dependencies": {
    "@dcloudio/uni-app": "^3.0.0-4000920240930001",
    "@dcloudio/uni-components": "^3.0.0-4000920240930001",
    "@dcloudio/uni-h5": "^3.0.0-4000920240930001",
    "@dcloudio/uni-mp-weixin": "^3.0.0-4000920240930001",
    "vue": "^3.4.0"
  },
  "devDependencies": {
    "@dcloudio/types": "^3.4.8",
    "@dcloudio/vite-plugin-uni": "^3.0.0-4000920240930001",
    "@vue/tsconfig": "^0.5.1",
    "sass": "^1.77.0",
    "typescript": "^5.5.0",
    "vite": "^5.4.0",
    "vue-tsc": "^2.0.0"
  }
}
```

Create `frontend/tsconfig.json`:

```json
{
  "extends": "@vue/tsconfig/tsconfig.json",
  "compilerOptions": {
    "types": ["@dcloudio/types"],
    "baseUrl": ".",
    "paths": {
      "@/*": ["src/*"]
    }
  },
  "include": ["src/**/*.ts", "src/**/*.vue"]
}
```

Create `frontend/vite.config.ts`:

```ts
import { defineConfig } from 'vite'
import uni from '@dcloudio/vite-plugin-uni'

export default defineConfig({
  plugins: [uni()],
})
```

Create `frontend/index.html`:

```html
<div id="app"></div>
<script type="module" src="/src/main.ts"></script>
```

- [ ] **Step 2: Add uniapp entry files**

Create `frontend/src/main.ts`:

```ts
import { createSSRApp } from 'vue'
import App from './App.vue'
import './styles/theme.scss'

export function createApp() {
  const app = createSSRApp(App)
  return { app }
}
```

Create `frontend/src/App.vue`:

```vue
<script setup lang="ts">
</script>

<template>
  <slot />
</template>
```

Create `frontend/src/manifest.json`:

```json
{
  "name": "豆馅馒头",
  "appid": "__UNI__DOUXIAN",
  "description": "高考志愿轻咨询对话小程序",
  "versionName": "0.1.0",
  "versionCode": "1",
  "mp-weixin": {
    "appid": "",
    "setting": {
      "urlCheck": false
    },
    "usingComponents": true
  },
  "h5": {
    "title": "豆馅馒头"
  }
}
```

Create `frontend/src/pages.json`:

```json
{
  "pages": [
    {
      "path": "pages/index/index",
      "style": {
        "navigationBarTitleText": "豆馅馒头"
      }
    },
    {
      "path": "pages/chat/chat",
      "style": {
        "navigationBarTitleText": "轻咨询"
      }
    },
    {
      "path": "pages/history/history",
      "style": {
        "navigationBarTitleText": "历史会话"
      }
    },
    {
      "path": "pages/about/about",
      "style": {
        "navigationBarTitleText": "关于"
      }
    }
  ],
  "globalStyle": {
    "navigationBarTextStyle": "black",
    "navigationBarBackgroundColor": "#f7f2e8",
    "backgroundColor": "#f7f2e8"
  }
}
```

Create `frontend/src/styles/theme.scss`:

```scss
page {
  min-height: 100%;
  background: #f7f2e8;
  color: #1f2933;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

.page {
  min-height: 100vh;
  box-sizing: border-box;
  padding: 32rpx;
}

.primary-button {
  border-radius: 8rpx;
  background: #256f68;
  color: #ffffff;
}

.secondary-button {
  border-radius: 8rpx;
  background: #ffffff;
  color: #256f68;
  border: 1rpx solid #b8d6d1;
}
```

Create `frontend/src/types/chat.ts`:

```ts
export interface ChatMessage {
  role: 'user' | 'assistant' | 'system'
  content: string
  created_at?: string
}

export interface SessionCreateResponse {
  session_id: string
  created_at: string
}

export interface SessionDTO {
  session_id: string
  slots: Record<string, unknown>
  messages: ChatMessage[]
}

export interface ChatSendResponse {
  reply: string
  slots: Record<string, unknown>
  missing_slots: string[]
  ready_for_analysis: boolean
}
```

- [ ] **Step 3: Install and typecheck frontend**

Run:

```powershell
cd frontend
npm install
npm run typecheck
```

Expected: typecheck completes without TypeScript errors.

- [ ] **Step 4: Commit frontend skeleton**

Run:

```powershell
git add frontend
git commit -m "feat: scaffold uniapp frontend"
```

---

### Task 7: Frontend API Client and Pages

**Files:**
- Create: `frontend/src/services/api.ts`
- Create: `frontend/src/services/storage.ts`
- Create: `frontend/src/pages/index/index.vue`
- Create: `frontend/src/pages/chat/chat.vue`
- Create: `frontend/src/pages/history/history.vue`
- Create: `frontend/src/pages/about/about.vue`

- [ ] **Step 1: Add frontend API and storage services**

Create `frontend/src/services/storage.ts`:

```ts
const SESSION_KEY = 'douxianmantou_session_id'

export function getStoredSessionId(): string {
  return uni.getStorageSync(SESSION_KEY) || ''
}

export function setStoredSessionId(sessionId: string): void {
  uni.setStorageSync(SESSION_KEY, sessionId)
}

export function clearStoredSessionId(): void {
  uni.removeStorageSync(SESSION_KEY)
}
```

Create `frontend/src/services/api.ts`:

```ts
import type { ChatSendResponse, SessionCreateResponse, SessionDTO } from '@/types/chat'

const API_BASE_URL = 'http://127.0.0.1:8000/api'

function request<T>(options: UniApp.RequestOptions): Promise<T> {
  return new Promise((resolve, reject) => {
    uni.request({
      ...options,
      success: (response) => {
        const statusCode = response.statusCode || 0
        if (statusCode >= 200 && statusCode < 300) {
          resolve(response.data as T)
          return
        }
        reject(new Error(`请求失败：${statusCode}`))
      },
      fail: () => reject(new Error('网络连接失败')),
    })
  })
}

export function createSession(): Promise<SessionCreateResponse> {
  return request<SessionCreateResponse>({
    url: `${API_BASE_URL}/sessions`,
    method: 'POST',
  })
}

export function getSession(sessionId: string): Promise<SessionDTO> {
  return request<SessionDTO>({
    url: `${API_BASE_URL}/sessions/${sessionId}`,
    method: 'GET',
  })
}

export function sendChatMessage(sessionId: string, content: string): Promise<ChatSendResponse> {
  return request<ChatSendResponse>({
    url: `${API_BASE_URL}/chat/send`,
    method: 'POST',
    data: { session_id: sessionId, content },
  })
}

export function resetSession(sessionId: string): Promise<{ session_id: string; reset: boolean }> {
  return request<{ session_id: string; reset: boolean }>({
    url: `${API_BASE_URL}/sessions/${sessionId}/reset`,
    method: 'POST',
  })
}
```

- [ ] **Step 2: Implement homepage**

Create `frontend/src/pages/index/index.vue`:

```vue
<script setup lang="ts">
const examples = [
  '河南理科560想学金融，怎么看？',
  '湖北物理580，普通家庭，想留武汉好就业。',
  '文科想考公，专业怎么选？',
]

function startChat(content = '') {
  const query = content ? `?q=${encodeURIComponent(content)}` : ''
  uni.navigateTo({ url: `/pages/chat/chat${query}` })
}

function openAbout() {
  uni.navigateTo({ url: '/pages/about/about' })
}
</script>

<template>
  <view class="page home-page">
    <view class="hero">
      <text class="brand">豆馅馒头</text>
      <text class="title">先别急着填志愿，先把情况问明白</text>
      <text class="subtitle">直爽派升学顾问，帮你从分数、家庭、城市和就业诉求里捋方向。</text>
      <button class="primary-button" @click="startChat()">开始咨询</button>
    </view>

    <view class="examples">
      <text class="section-title">可以这样问</text>
      <view v-for="item in examples" :key="item" class="example" @click="startChat(item)">
        {{ item }}
      </view>
    </view>

    <button class="secondary-button" @click="openAbout">关于与免责声明</button>
  </view>
</template>

<style scoped lang="scss">
.home-page {
  display: flex;
  flex-direction: column;
  gap: 32rpx;
}

.hero {
  display: flex;
  flex-direction: column;
  gap: 24rpx;
}

.brand {
  font-size: 28rpx;
  color: #256f68;
}

.title {
  font-size: 52rpx;
  line-height: 1.2;
  font-weight: 700;
}

.subtitle {
  font-size: 30rpx;
  line-height: 1.6;
  color: #5f6c72;
}

.examples {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}

.section-title {
  font-size: 30rpx;
  font-weight: 600;
}

.example {
  padding: 24rpx;
  border-radius: 8rpx;
  background: #ffffff;
  color: #1f2933;
}
```

- [ ] **Step 3: Implement chat page**

Create `frontend/src/pages/chat/chat.vue`:

```vue
<script setup lang="ts">
import { onLoad } from '@dcloudio/uni-app'
import { computed, ref } from 'vue'
import { createSession, getSession, resetSession, sendChatMessage } from '@/services/api'
import { getStoredSessionId, setStoredSessionId } from '@/services/storage'
import type { ChatMessage } from '@/types/chat'

const sessionId = ref('')
const messages = ref<ChatMessage[]>([])
const input = ref('')
const slots = ref<Record<string, unknown>>({})
const missingSlots = ref<string[]>([])
const loading = ref(false)
const error = ref('')

const slotHint = computed(() => {
  if (missingSlots.value.length > 0) {
    return `还差：${missingSlots.value.join('、')}`
  }
  if (Object.keys(slots.value).length > 0) {
    return '信息基本够了，可以开始方向分析'
  }
  return '先说省份、分数或位次、选科和核心诉求'
})

onLoad(async (query) => {
  await ensureSession()
  const preset = typeof query?.q === 'string' ? decodeURIComponent(query.q) : ''
  if (preset) {
    input.value = preset
  }
})

async function ensureSession() {
  const stored = getStoredSessionId()
  if (stored) {
    sessionId.value = stored
    try {
      const session = await getSession(stored)
      messages.value = session.messages
      slots.value = session.slots
      return
    } catch {
      sessionId.value = ''
    }
  }

  const created = await createSession()
  sessionId.value = created.session_id
  setStoredSessionId(created.session_id)
}

async function send() {
  const content = input.value.trim()
  if (!content || loading.value) return

  error.value = ''
  input.value = ''
  messages.value.push({ role: 'user', content })
  loading.value = true

  try {
    const response = await sendChatMessage(sessionId.value, content)
    messages.value.push({ role: 'assistant', content: response.reply })
    slots.value = response.slots
    missingSlots.value = response.missing_slots
  } catch (err) {
    error.value = err instanceof Error ? err.message : '发送失败'
  } finally {
    loading.value = false
  }
}

async function reset() {
  if (!sessionId.value) return
  await resetSession(sessionId.value)
  messages.value = []
  slots.value = {}
  missingSlots.value = []
  input.value = ''
  error.value = ''
}
</script>

<template>
  <view class="page chat-page">
    <view class="slot-bar">{{ slotHint }}</view>

    <scroll-view class="message-list" scroll-y>
      <view
        v-for="(message, index) in messages"
        :key="`${message.role}-${index}`"
        class="message"
        :class="message.role"
      >
        {{ message.content }}
      </view>
      <view v-if="loading" class="message assistant">正在分析...</view>
      <view v-if="error" class="error">{{ error }}</view>
    </scroll-view>

    <view class="composer">
      <textarea v-model="input" class="input" auto-height placeholder="把你的情况发过来..." />
      <button class="primary-button send-button" :disabled="loading" @click="send">发送</button>
    </view>

    <button class="secondary-button" @click="reset">重新开始</button>
  </view>
</template>

<style scoped lang="scss">
.chat-page {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}

.slot-bar {
  padding: 18rpx 22rpx;
  border-radius: 8rpx;
  background: #e5f0ee;
  color: #256f68;
  font-size: 26rpx;
}

.message-list {
  height: 62vh;
}

.message {
  max-width: 82%;
  margin-bottom: 18rpx;
  padding: 20rpx;
  border-radius: 8rpx;
  line-height: 1.6;
  font-size: 30rpx;
}

.message.user {
  margin-left: auto;
  background: #256f68;
  color: #ffffff;
}

.message.assistant {
  margin-right: auto;
  background: #ffffff;
  color: #1f2933;
}

.composer {
  display: flex;
  gap: 16rpx;
  align-items: flex-end;
}

.input {
  flex: 1;
  min-height: 88rpx;
  max-height: 220rpx;
  box-sizing: border-box;
  padding: 18rpx;
  border-radius: 8rpx;
  background: #ffffff;
  font-size: 30rpx;
}

.send-button {
  width: 156rpx;
}

.error {
  color: #b42318;
  font-size: 26rpx;
}
</style>
```

- [ ] **Step 4: Implement history page**

Create `frontend/src/pages/history/history.vue`:

```vue
<script setup lang="ts">
import { getStoredSessionId } from '@/services/storage'

const sessionId = getStoredSessionId()

function openCurrentSession() {
  if (sessionId) {
    uni.navigateTo({ url: '/pages/chat/chat' })
  }
}
</script>

<template>
  <view class="page history-page">
    <text class="title">历史会话</text>
    <view v-if="sessionId" class="history-card" @click="openCurrentSession">
      <text>最近一次咨询</text>
      <text class="muted">{{ sessionId }}</text>
    </view>
    <view v-else class="empty">还没有会话，先去首页开始一次咨询。</view>
  </view>
</template>

<style scoped lang="scss">
.title {
  font-size: 40rpx;
  font-weight: 700;
}

.history-card,
.empty {
  margin-top: 24rpx;
  padding: 24rpx;
  border-radius: 8rpx;
  background: #ffffff;
}

.muted {
  display: block;
  margin-top: 10rpx;
  color: #7b8790;
  font-size: 24rpx;
}
</style>
```

- [ ] **Step 5: Implement about page**

Create `frontend/src/pages/about/about.vue`:

```vue
<template>
  <view class="page about-page">
    <text class="title">关于豆馅馒头</text>
    <text class="paragraph">
      豆馅馒头第一版是高考志愿轻咨询对话工具，帮助考生和家长先把省份、分数、位次、选科、家庭资源和核心诉求讲清楚。
    </text>
    <text class="paragraph">
      本工具只提供方向性参考，不生成志愿表，不承诺录取结果。涉及具体招生计划、录取数据和政策变化，请以省考试院、阳光高考、学校招生章程和官方录取数据为准。
    </text>
  </view>
</template>

<style scoped lang="scss">
.about-page {
  display: flex;
  flex-direction: column;
  gap: 24rpx;
}

.title {
  font-size: 40rpx;
  font-weight: 700;
}

.paragraph {
  font-size: 30rpx;
  line-height: 1.7;
  color: #3e4c59;
}
</style>
```

- [ ] **Step 6: Typecheck frontend**

Run:

```powershell
cd frontend
npm run typecheck
```

Expected: no TypeScript errors.

- [ ] **Step 7: Commit frontend pages**

Run:

```powershell
git add frontend/src
git commit -m "feat: add light consultation pages"
```

---

### Task 8: Local Integration and Documentation

**Files:**
- Modify: `README.md`
- Modify: `backend/README.md`

- [ ] **Step 1: Update root README with MVP run instructions**

Append this section to `README.md`:

```markdown

## 轻咨询 MVP 本地运行

### 后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
copy .env.example .env
uvicorn app.main:app --reload
```

后端默认运行在 `http://127.0.0.1:8000`。

### 前端

```powershell
cd frontend
npm install
npm run dev:h5
```

开发期前端会请求 `http://127.0.0.1:8000/api`。发布到小程序前，需要把 `frontend/src/services/api.ts` 中的 API 地址替换为正式后端域名，并在小程序后台配置 request 合法域名。
```

- [ ] **Step 2: Add backend API examples**

Append this section to `backend/README.md`:

```markdown

## API Smoke Test

```powershell
curl http://127.0.0.1:8000/api/health
curl -X POST http://127.0.0.1:8000/api/sessions
```

Example chat request:

```powershell
$session = curl -X POST http://127.0.0.1:8000/api/sessions | ConvertFrom-Json
curl -X POST http://127.0.0.1:8000/api/chat/send `
  -H "Content-Type: application/json" `
  -d "{`"session_id`":`"$($session.session_id)`",`"content`":`"湖北物理580，位次28000，普通家庭，想在武汉好就业`"}"
```
```

- [ ] **Step 3: Run full backend tests**

Run:

```powershell
cd backend
pytest -v
```

Expected: all backend tests pass.

- [ ] **Step 4: Build frontend H5**

Run:

```powershell
cd frontend
npm run build:h5
```

Expected: H5 build succeeds and writes build output under `frontend/dist`.

- [ ] **Step 5: Manual local smoke test**

Run backend:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Run frontend in another terminal:

```powershell
cd frontend
npm run dev:h5
```

Open the H5 URL printed by uniapp. Test this flow:

```text
1. Open homepage.
2. Click “开始咨询”.
3. Send: 湖北物理580，位次28000，普通家庭，想在武汉好就业
4. Confirm an assistant reply appears.
5. Confirm the slot bar changes from “先说...” to either “还差...” or “信息基本够了...”.
6. Click “重新开始”.
7. Confirm the message list clears.
```

- [ ] **Step 6: Commit integration docs**

Run:

```powershell
git add README.md backend/README.md
git commit -m "docs: add light consultation run instructions"
```

---

## Plan Self-Review

Spec coverage:

- Lightweight scope, non-goals, and true-person boundary are covered by Tasks 4, 7, and 8.
- FastAPI backend, OpenAI-compatible model config, SQLite persistence, sessions, reset, and chat send are covered by Tasks 1 through 5.
- Slot extraction and “先追问，再分析” readiness state are covered by Tasks 3, 5, and 7.
- uniapp pages are covered by Tasks 6 and 7.
- Testing coverage is covered in Tasks 1 through 5 and Task 8.

Placeholder scan:

- This plan contains concrete file paths, commands, code snippets, and expected verification output for every task.
- The plan does not rely on unspecified functions or undefined DTO names.

Type consistency:

- Backend request and response names match between `models/schemas.py`, `chat/service.py`, and `api/routes.py`.
- Frontend response interfaces match backend JSON fields.
- Slot property names match the approved design: `province`, `score`, `rank`, `subject`, `interest`, `avoidance`, `region`, `family`, and `goal`.
