from fastapi import APIRouter, Query, Response, status

from app.api.deps import ItemServiceDep
from app.schemas.item import ItemCreateSchema, ItemReadSchema, ItemUpdateSchema

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200
TOTAL_COUNT_HEADER = "x-total-count"

router = APIRouter()


@router.get("", response_model=list[ItemReadSchema])
async def list_items(
    service: ItemServiceDep,
    response: Response,
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
) -> list[ItemReadSchema]:
    items, total_count = await service.list_items(limit=limit, offset=offset)
    response.headers[TOTAL_COUNT_HEADER] = str(total_count)
    return [ItemReadSchema.model_validate(item) for item in items]


@router.get("/{item_id}", response_model=ItemReadSchema)
async def read_item(item_id: int, service: ItemServiceDep) -> ItemReadSchema:
    return ItemReadSchema.model_validate(await service.get_item(item_id))


@router.post("", response_model=ItemReadSchema, status_code=status.HTTP_201_CREATED)
async def create_item(payload: ItemCreateSchema, service: ItemServiceDep) -> ItemReadSchema:
    return ItemReadSchema.model_validate(await service.create_item(payload))


@router.patch("/{item_id}", response_model=ItemReadSchema)
async def update_item(
    item_id: int, payload: ItemUpdateSchema, service: ItemServiceDep
) -> ItemReadSchema:
    return ItemReadSchema.model_validate(await service.update_item(item_id, payload))


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(item_id: int, service: ItemServiceDep) -> Response:
    await service.delete_item(item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
