from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.country import Country

logger = get_logger("app.repository.country")


class CountryRepository:
    """Data access for `countries`. Queries only — no business rules."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_countries(self, limit: int, offset: int) -> list[Country]:
        statement = select(Country).order_by(Country.id).limit(limit).offset(offset)
        logger.debug("listing countries", extra={"limit": limit, "offset": offset})
        result = await self._session.execute(statement)
        return list(result.scalars().all())

    async def count_countries(self) -> int:
        result = await self._session.execute(select(func.count()).select_from(Country))
        return int(result.scalar_one())

    async def get_by_id(self, country_id: int) -> Country | None:
        return await self._session.get(Country, country_id)

    async def get_by_name(self, name: str) -> Country | None:
        result = await self._session.execute(select(Country).where(Country.name == name))
        return result.scalar_one_or_none()

    async def add(self, country: Country) -> Country:
        self._session.add(country)
        await self._session.flush()
        await self._session.refresh(country)
        return country

    async def update(self, country: Country, changes: dict[str, object]) -> Country:
        for field_name, value in changes.items():
            setattr(country, field_name, value)
        await self._session.flush()
        await self._session.refresh(country)
        return country

    async def delete(self, country: Country) -> None:
        await self._session.delete(country)
        await self._session.flush()
