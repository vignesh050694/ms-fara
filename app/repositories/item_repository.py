from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.item import Item

logger = get_logger("app.repository.item")


class ItemRepository:
    """Data access for `items`. Queries only — no business rules."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_items(self, limit: int, offset: int) -> list[Item]:
        statement = select(Item).order_by(Item.id).limit(limit).offset(offset)
        logger.debug("listing items", extra={"limit": limit, "offset": offset})
        result = await self._session.execute(statement)
        return list(result.scalars().all())

    async def count_items(self) -> int:
        result = await self._session.execute(select(func.count()).select_from(Item))
        return int(result.scalar_one())

    async def get_by_id(self, item_id: int) -> Item | None:
        return await self._session.get(Item, item_id)

    async def get_by_name(self, name: str) -> Item | None:
        result = await self._session.execute(select(Item).where(Item.name == name))
        return result.scalar_one_or_none()

    async def add(self, item: Item) -> Item:
        self._session.add(item)
        await self._session.flush()
        await self._session.refresh(item)
        return item

    async def update(self, item: Item, changes: dict[str, object]) -> Item:
        for field_name, value in changes.items():
            setattr(item, field_name, value)
        await self._session.flush()
        await self._session.refresh(item)
        return item

    async def delete(self, item: Item) -> None:
        await self._session.delete(item)
        await self._session.flush()
