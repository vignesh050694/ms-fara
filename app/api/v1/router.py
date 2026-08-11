from fastapi import APIRouter

from app.api.v1.endpoints import countries, health, items

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(items.router, prefix="/items", tags=["items"])
api_router.include_router(countries.router, prefix="/countries", tags=["countries"])
