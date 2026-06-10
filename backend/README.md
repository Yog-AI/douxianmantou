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
