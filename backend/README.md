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
