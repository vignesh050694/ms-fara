from fastapi import APIRouter

from app.api.deps import HealthServiceDep
from app.schemas.common import HealthSchema, ReadinessSchema

router = APIRouter()


@router.get("/health", response_model=HealthSchema)
async def read_health(service: HealthServiceDep) -> HealthSchema:
    return HealthSchema(**service.get_liveness())


@router.get("/ready", response_model=ReadinessSchema)
async def read_readiness(service: HealthServiceDep) -> ReadinessSchema:
    return ReadinessSchema(**await service.get_readiness())
