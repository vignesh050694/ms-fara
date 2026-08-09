from fastapi import APIRouter, Query, Response, status

from app.api.deps import TenantServiceDep
from app.schemas.tenant import TenantCreateSchema, TenantReadSchema, TenantUpdateSchema

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200
TOTAL_COUNT_HEADER = "x-total-count"

router = APIRouter()


@router.get("", response_model=list[TenantReadSchema])
async def list_tenants(
    service: TenantServiceDep,
    response: Response,
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
) -> list[TenantReadSchema]:
    tenants, total_count = await service.list_tenants(limit=limit, offset=offset)
    response.headers[TOTAL_COUNT_HEADER] = str(total_count)
    return [TenantReadSchema.model_validate(tenant) for tenant in tenants]


@router.get("/{tenant_id}", response_model=TenantReadSchema)
async def read_tenant(tenant_id: int, service: TenantServiceDep) -> TenantReadSchema:
    return TenantReadSchema.model_validate(await service.get_tenant(tenant_id))


@router.post("", response_model=TenantReadSchema, status_code=status.HTTP_201_CREATED)
async def create_tenant(payload: TenantCreateSchema, service: TenantServiceDep) -> TenantReadSchema:
    return TenantReadSchema.model_validate(await service.create_tenant(payload))


@router.patch("/{tenant_id}", response_model=TenantReadSchema)
async def update_tenant(
    tenant_id: int, payload: TenantUpdateSchema, service: TenantServiceDep
) -> TenantReadSchema:
    return TenantReadSchema.model_validate(await service.update_tenant(tenant_id, payload))


@router.delete("/{tenant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tenant(tenant_id: int, service: TenantServiceDep) -> Response:
    await service.delete_tenant(tenant_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
