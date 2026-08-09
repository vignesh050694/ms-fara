from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.tenant import Tenant

logger = get_logger("app.repository.tenant")


class TenantRepository:
    """Data access for `tenants`. Queries only — no business rules."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_tenants(self, limit: int, offset: int) -> list[Tenant]:
        statement = (
            select(Tenant)
            .where(Tenant.is_deleted.is_(False))
            .order_by(Tenant.id)
            .limit(limit)
            .offset(offset)
        )
        logger.debug("listing tenants", extra={"limit": limit, "offset": offset})
        result = await self._session.execute(statement)
        return list(result.scalars().all())

    async def count_tenants(self) -> int:
        result = await self._session.execute(
            select(func.count()).select_from(Tenant).where(Tenant.is_deleted.is_(False))
        )
        return int(result.scalar_one())

    async def get_by_id(self, tenant_id: int) -> Tenant | None:
        return await self._session.get(Tenant, tenant_id)

    async def get_active_by_id(self, tenant_id: int) -> Tenant | None:
        result = await self._session.execute(
            select(Tenant).where(Tenant.id == tenant_id, Tenant.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()

    async def get_by_code(self, code: str) -> Tenant | None:
        result = await self._session.execute(select(Tenant).where(Tenant.code == code))
        return result.scalar_one_or_none()

    async def add(self, tenant: Tenant) -> Tenant:
        self._session.add(tenant)
        await self._session.flush()
        await self._session.refresh(tenant)
        return tenant

    async def update(self, tenant: Tenant, changes: dict[str, object]) -> Tenant:
        for field_name, value in changes.items():
            setattr(tenant, field_name, value)
        await self._session.flush()
        await self._session.refresh(tenant)
        return tenant

    async def soft_delete(self, tenant: Tenant, *, updated_by: str = "system") -> Tenant:
        tenant.is_deleted = True
        tenant.updated_by = updated_by
        await self._session.flush()
        await self._session.refresh(tenant)
        return tenant
