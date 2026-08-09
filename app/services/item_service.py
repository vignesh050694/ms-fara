from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, NotFoundError
from app.core.logging import get_logger
from app.models.item import Item
from app.repositories.item_repository import ItemRepository
from app.schemas.item import ItemCreateSchema, ItemUpdateSchema

logger = get_logger("app.service.item")


class ItemService:
    """Business rules for items. Owns the transaction boundary; knows nothing about HTTP."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._items = ItemRepository(session)

    async def list_items(self, limit: int, offset: int) -> tuple[list[Item], int]:
        items = await self._items.list_items(limit=limit, offset=offset)
        total_count = await self._items.count_items()
        return items, total_count

    async def get_item(self, item_id: int) -> Item:
        item = await self._items.get_by_id(item_id)
        if item is None:
            logger.info("item not found", extra={"item_id": item_id})
            raise NotFoundError(f"Item {item_id} not found")
        return item

    async def create_item(self, payload: ItemCreateSchema) -> Item:
        await self._ensure_name_is_available(payload.name)

        item = Item(
            name=payload.name,
            description=payload.description,
            quantity=payload.quantity,
        )
        created_item = await self._items.add(item)
        await self._session.commit()
        logger.info(
            "item created",
            extra={"item_id": created_item.id, "item_name": created_item.name},
        )
        return created_item

    async def update_item(self, item_id: int, payload: ItemUpdateSchema) -> Item:
        item = await self.get_item(item_id)
        changes = payload.model_dump(exclude_unset=True)
        if not changes:
            return item

        new_name = changes.get("name")
        if new_name is not None and new_name != item.name:
            await self._ensure_name_is_available(str(new_name))

        updated_item = await self._items.update(item, changes)
        await self._session.commit()
        logger.info(
            "item updated",
            extra={"item_id": updated_item.id, "fields": sorted(changes)},
        )
        return updated_item

    async def delete_item(self, item_id: int) -> None:
        item = await self.get_item(item_id)
        await self._items.delete(item)
        await self._session.commit()
        logger.info("item deleted", extra={"item_id": item_id})

    async def _ensure_name_is_available(self, name: str) -> None:
        if await self._items.get_by_name(name) is not None:
            logger.warning("duplicate item name rejected", extra={"item_name": name})
            raise ConflictError(f"An item named '{name}' already exists")
