from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.repositories.health_repository import HealthRepository

logger = get_logger("app.service.health")


class HealthService:
    def __init__(self, session: AsyncSession) -> None:
        self._health = HealthRepository(session)

    @staticmethod
    def get_liveness() -> dict[str, str]:
        return {"status": "ok", "env": settings.env}

    async def get_readiness(self) -> dict[str, str]:
        try:
            await self._health.ping()
        except Exception:
            logger.exception("database readiness probe failed")
            return {"status": "degraded", "database": "unreachable"}
        return {"status": "ok", "database": "reachable"}
