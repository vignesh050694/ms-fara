from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.exception_handlers import register_exception_handlers
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.db.session import dispose_engine
from app.middleware.request_logging import RequestLoggingMiddleware

API_V1_PREFIX = "/api/v1"

logger = get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("application starting", extra={"env": settings.env, "debug": settings.debug})
    yield
    await dispose_engine()
    logger.info("application stopped")


def create_app() -> FastAPI:
    configure_logging(settings.log_level)

    app = FastAPI(
        title="FastAPI + PostgreSQL Service",
        version="0.1.0",
        debug=settings.debug,
        lifespan=lifespan,
    )
    app.add_middleware(RequestLoggingMiddleware)
    register_exception_handlers(app)
    app.include_router(api_router, prefix=API_V1_PREFIX)

    @app.get("/health", tags=["health"])
    async def read_root_health() -> dict[str, str]:
        return {"status": "ok", "env": settings.env}

    return app


app = create_app()
