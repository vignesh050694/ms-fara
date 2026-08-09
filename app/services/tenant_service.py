from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, NotFoundError
from app.core.logging import get_logger
from app.models.tenant import Tenant
from app.repositories.tenant_repository import TenantRepository
from app.schemas.tenant import TenantCreateSchema, TenantUpdateSchema

logger = get_logger("app.service.tenant")

SYSTEM_ACTOR = "system"


class TenantService:
    """Business rules for tenants. Owns the transaction boundary; knows nothing about HTTP."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._tenants = TenantRepository(session)

    async def list_tenants(self, limit: int, offset: int) -> tuple[list[Tenant], int]:
        tenants = await self._tenants.list_tenants(limit=limit, offset=offset)
        total_count = await self._tenants.count_tenants()
        return tenants, total_count

    async def get_tenant(self, tenant_id: int) -> Tenant:
        tenant = await self._tenants.get_active_by_id(tenant_id)
        if tenant is None:
            logger.info("tenant not found", extra={"tenant_id": tenant_id})
            raise NotFoundError(f"Tenant {tenant_id} not found")
        return tenant

    async def create_tenant(self, payload: TenantCreateSchema) -> Tenant:
        await self._ensure_code_is_available(payload.code)

        tenant = Tenant(
            code=payload.code,
            name=payload.name,
            tier=payload.tier.value,
            is_active=payload.is_active,
            is_deleted=False,
            created_by=SYSTEM_ACTOR,
            updated_by=SYSTEM_ACTOR,
        )
        created_tenant = await self._tenants.add(tenant)
        await self._session.commit()
        logger.info(
            "tenant created",
            extra={"tenant_id": created_tenant.id, "tenant_code": created_tenant.code},
        )
        return created_tenant

    async def update_tenant(self, tenant_id: int, payload: TenantUpdateSchema) -> Tenant:
        tenant = await self.get_tenant(tenant_id)
        changes = payload.model_dump(exclude_unset=True)
        if not changes:
            return tenant

        if "tier" in changes and changes["tier"] is not None:
            changes["tier"] = changes["tier"].value

        new_code = changes.get("code")
        if new_code is not None and new_code != tenant.code:
            await self._ensure_code_is_available(str(new_code))

        changes["updated_by"] = SYSTEM_ACTOR
        updated_tenant = await self._tenants.update(tenant, changes)
        await self._session.commit()
        logger.info(
            "tenant updated",
            extra={"tenant_id": updated_tenant.id, "fields": sorted(changes)},
        )
        return updated_tenant

    async def delete_tenant(self, tenant_id: int) -> None:
        tenant = await self.get_tenant(tenant_id)
        await self._tenants.soft_delete(tenant, updated_by=SYSTEM_ACTOR)
        await self._session.commit()
        logger.info("tenant soft-deleted", extra={"tenant_id": tenant_id})

    async def _ensure_code_is_available(self, code: str) -> None:
        if await self._tenants.get_by_code(code) is not None:
            logger.warning("duplicate tenant code rejected", extra={"tenant_code": code})
            raise ConflictError(f"A tenant with code '{code}' already exists")
