# FastAPI + PostgreSQL Service

Backend API service built with FastAPI (async SQLAlchemy 2.x + asyncpg) on PostgreSQL 18.
The connection string is supplied via `DB_URL` in `.env` and validated at startup by
`pydantic-settings` — never hardcoded.

## Layout

```
app/
├── main.py                     # app factory, middleware, lifespan
├── core/
│   ├── config.py               # Settings (DB_URL, ENV, DEBUG, SECRET_KEY, LOG_LEVEL)
│   ├── logging.py              # JSON formatter, request-id context, level→stream split
│   └── errors.py               # domain errors (no HTTP concerns)
├── middleware/request_logging.py   # start/end request logs with duration_ms
├── db/
│   ├── base.py                 # DeclarativeBase + model registry for Alembic
│   └── session.py              # async engine + sessionmaker + get_db dependency
├── models/                     # SQLAlchemy ORM models
├── schemas/                    # Pydantic request/response models
├── repositories/               # DB queries only
├── services/                   # business logic, transaction boundaries
└── api/
    ├── deps.py                 # get_db + service dependencies
    ├── exception_handlers.py   # domain error → HTTP status mapping
    └── v1/{router.py,endpoints/}
alembic/                        # migrations (env.py reads settings.db_url)
tests/
```

### Layering

`endpoint → service → repository`, strictly. Endpoints parse input, call one service
method, and shape the response. Services hold the business rules and own `commit()`.
Repositories only build and run queries. Domain errors raised by services are mapped to
status codes in `app/api/exception_handlers.py`, so no layer below the API knows about HTTP.

## Endpoints

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | liveness |
| GET | `/api/v1/health` | liveness |
| GET | `/api/v1/ready` | readiness — pings the database |
| GET | `/api/v1/items` | `limit` (1–200, default 50), `offset`; total in `x-total-count` |
| POST | `/api/v1/items` | 201; 409 on duplicate name |
| GET | `/api/v1/items/{id}` | 404 if missing |
| PATCH | `/api/v1/items/{id}` | partial update; 409 on duplicate name |
| DELETE | `/api/v1/items/{id}` | 204 |
| GET | `/api/v1/tenants` | `limit` (1–200, default 50), `offset`; total in `x-total-count`; excludes soft-deleted |
| POST | `/api/v1/tenants` | 201; 409 on duplicate code; tier default FREE |
| GET | `/api/v1/tenants/{id}` | 404 if missing or soft-deleted |
| PATCH | `/api/v1/tenants/{id}` | partial update; 409 on duplicate code |
| DELETE | `/api/v1/tenants/{id}` | 204 soft delete (`is_deleted=true`) |

`items` is a reference resource demonstrating the layering. `tenants` is the multi-tenant foundation resource (soft delete; `is_active` remains independently visible).

## Local setup

```bash
python3.14 -m venv .venv          # or python3.13
source .venv/bin/activate
pip install -e ".[dev]"

cp .env.example .env              # then set DB_URL

docker run --name pg18 -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=appdb \
  -p 5432:5432 -d postgres:18

alembic upgrade head
fastapi dev app/main.py           # or: uvicorn app.main:app --reload
```

Or the whole stack: `docker compose up --build`.

## Migrations

Schema changes always go through Alembic — never manual `CREATE TABLE`.

```bash
alembic revision --autogenerate -m "add table"
alembic upgrade head
alembic downgrade -1
```

`alembic/env.py` pulls the URL from `settings.db_url`, so `alembic.ini` holds no
credentials. New models must be imported in `app/db/base.py` or `--autogenerate` won't see them.

## Testing

```bash
pytest -q
```

Tests run against an in-memory SQLite (`aiosqlite`) database with the schema created from
`Base.metadata` and `get_db` overridden per test, so they never touch the dev or prod
database and need no running server. To run them against a real Postgres test database
instead, set `DB_URL` to a dedicated test database before invoking pytest.

## Logging

`RequestLoggingMiddleware` logs one `request started` and one `request completed` line per
request, with `request_id`, `method`, `path`, `status_code` and a monotonic `duration_ms`.
Completion level follows the status: `info` < 400, `warning` for 4xx, `error` for 5xx.

Output is single-line JSON; `info`/`debug` go to stdout and `warning`/`error` to stderr.
`LOG_LEVEL` (default `INFO`) is read from the environment. The request id comes from the
`x-request-id` header when present, is generated otherwise, is attached to every log line
emitted during the request, and is echoed back on the response.

`get_logger()` returns an adapter that prefixes `extra` keys colliding with reserved
`LogRecord` attributes (`name` → `ctx_name`), so a structured field can never crash a request.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DB_URL` | *(required)* | `postgresql+asyncpg://user:pass@host:5432/db` — app fails fast if missing |
| `ENV` | `development` | environment name, surfaced on `/health` |
| `DEBUG` | `false` | FastAPI debug + SQLAlchemy `echo` |
| `SECRET_KEY` | `""` | reserved for signing |
| `LOG_LEVEL` | `INFO` | root log level |

`.env` is gitignored; only `.env.example` is committed.
