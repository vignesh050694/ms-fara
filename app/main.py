from fastapi import FastAPI

from app.api.v1.endpoints.health import router as health_router
from app.api.v1.router import api_router
from app.core.config import settings

app = FastAPI(title="FastAPI + PostgreSQL Service", debug=settings.debug)
app.include_router(api_router, prefix="/api/v1")
app.include_router(health_router)
