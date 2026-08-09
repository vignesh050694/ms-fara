# Project Spec — FastAPI + PostgreSQL Service

## 1. Overview

A backend API service built with **FastAPI** on **Python**, backed by a **PostgreSQL** database. The database connection string is supplied via an environment variable (`DATABASE_URL`) loaded from a `.env` file — never hardcoded.

## 2. Tech Stack (latest stable as of Aug 2026)

| Component | Version | Notes |
|---|---|---|
| Python | **3.14.7** | Latest stable release (Aug 5, 2026). Use 3.13.x instead if any dependency lags 3.14 support. |
| FastAPI | **0.141.1** | Installed via `fastapi[standard]` (bundles Uvicorn, python-multipart, etc.) |
| Starlette | pinned by FastAPI | ASGI toolkit FastAPI is built on |
| Pydantic | **2.x** | Data validation / settings management (`pydantic-settings` for env loading) |
| Uvicorn | latest | ASGI server (included via `fastapi[standard]`) |
| PostgreSQL | **18.4** | Latest stable major branch. (PostgreSQL 19 is in beta — not recommended for production yet.) |
| SQLAlchemy | **2.x (async)** | ORM / Core, using the `asyncio` extension |
| asyncpg | latest | Async PostgreSQL driver used by SQLAlchemy's `postgresql+asyncpg` dialect |
| Alembic | latest | Database migrations |
| python-dotenv / pydantic-settings | latest | Loads `.env` into config |

> Pin exact versions in `pyproject.toml` / `requirements.txt` once you've verified compatibility with your other dependencies — "latest" drifts weekly.

## 3. Environment Configuration

`.env` (never committed — add to `.gitignore`):

```env
# PostgreSQL connection string
DB_URL=postgresql+asyncpg://<user>:<password>@<host>:5432/<database>

# App
ENV=development
DEBUG=true
SECRET_KEY=change-me
```

`.env.example` (committed, no real secrets):

```env
DB_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/appdb
ENV=development
DEBUG=true
SECRET_KEY=
```

Settings are loaded once via a `pydantic-settings` `BaseSettings` class (see `app/core/config.py` below) so `DB_URL` is validated and typed, not read ad hoc with `os.environ`.

## 4. Project Structure

```
project-root/
├── .env
├── .env.example
├── .gitignore
├── pyproject.toml
├── alembic.ini
├── README.md
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app factory + startup/shutdown
│   ├── core/
│   │   ├── config.py         # Settings (reads DB_URL etc. from .env)
│   │   └── logging.py
│   ├── db/
│   │   ├── session.py        # async engine + sessionmaker
│   │   └── base.py           # Declarative base, model registry
│   ├── models/                # SQLAlchemy ORM models
│   ├── schemas/                # Pydantic request/response models
│   ├── api/
│   │   ├── deps.py            # shared dependencies (get_db, auth, etc.)
│   │   └── v1/
│   │       ├── router.py
│   │       └── endpoints/
│   └── services/               # business logic layer
├── alembic/
│   ├── env.py
│   └── versions/
└── tests/
```

## 5. Key Files

### `pyproject.toml` (dependency spec)

```toml
[project]
name = "fastapi-postgres-service"
version = "0.1.0"
description = "FastAPI + PostgreSQL backend service"
requires-python = ">=3.13"
dependencies = [
    "fastapi[standard]>=0.141.1",
    "sqlalchemy[asyncio]>=2.0",
    "asyncpg>=0.30",
    "alembic>=1.14",
    "pydantic>=2.9",
    "pydantic-settings>=2.6",
]

[project.optional-dependencies]
dev = [
    "pytest",
    "pytest-asyncio",
    "httpx",
    "ruff",
]
```

### `app/core/config.py`

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    db_url: str
    env: str = "development"
    debug: bool = False
    secret_key: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
```

### `app/db/session.py`

```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.core.config import settings

engine = create_async_engine(settings.db_url, echo=settings.debug, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

### `app/main.py`

```python
from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import settings

app = FastAPI(title="FastAPI + PostgreSQL Service", debug=settings.debug)
app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "env": settings.env}
```

## 6. Database Migrations (Alembic)

- `alembic init alembic` then point `sqlalchemy.url` (or `env.py`) at `settings.db_url`.
- `alembic revision --autogenerate -m "init"`
- `alembic upgrade head`

## 7. Local Setup

```bash
# 1. Create venv (Python 3.14.7 or 3.13.x)
python3.14 -m venv .venv
source .venv/bin/activate

# 2. Install deps
pip install -e ".[dev]"

# 3. Configure environment
cp .env.example .env
# edit .env → set DB_URL

# 4. Start Postgres 18 (example via Docker)
docker run --name pg18 -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=appdb \
  -p 5432:5432 -d postgres:18

# 5. Run migrations
alembic upgrade head

# 6. Run the API
fastapi dev app/main.py   # or: uvicorn app.main:app --reload
```

## 8. Docker (optional)

`docker-compose.yml`:

```yaml
services:
  db:
    image: postgres:18
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: appdb
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

  api:
    build: .
    env_file: .env
    depends_on:
      - db
    ports:
      - "8000:8000"

volumes:
  pgdata:
```

## 9. Testing

- `pytest` + `pytest-asyncio` + `httpx.AsyncClient` against the FastAPI app.
- Use a separate test database (`DB_URL` override via `.env.test` or fixture) — never run tests against the dev/prod DB.

## 10. Non-functional Notes

- **Config validation**: app fails fast at startup if `DB_URL` (or other required settings) is missing, via `pydantic-settings`.
- **Connection pooling**: `pool_pre_ping=True` on the async engine avoids stale-connection errors.
- **Migrations**: schema changes always go through Alembic, never manual `CREATE TABLE`.
- **Secrets**: `.env` stays out of version control; only `.env.example` is committed.
