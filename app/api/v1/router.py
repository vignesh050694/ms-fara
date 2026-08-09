from fastapi import APIRouter

from app.api.v1.endpoints import health, items, tenants

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(items.router, prefix="/items", tags=["items"])
api_router.include_router(tenants.router, prefix="/tenants", tags=["tenants"])
