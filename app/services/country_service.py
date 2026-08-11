from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, NotFoundError
from app.core.logging import get_logger
from app.models.country import Country
from app.repositories.country_repository import CountryRepository
from app.schemas.country import CountryCreateSchema, CountryUpdateSchema

logger = get_logger("app.service.country")


class CountryService:
    """Business rules for countries. Owns the transaction boundary; knows nothing about HTTP."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._countries = CountryRepository(session)

    async def list_countries(self, limit: int, offset: int) -> tuple[list[Country], int]:
        countries = await self._countries.list_countries(limit=limit, offset=offset)
        total_count = await self._countries.count_countries()
        return countries, total_count

    async def get_country(self, country_id: int) -> Country:
        country = await self._countries.get_by_id(country_id)
        if country is None:
            logger.info("country not found", extra={"country_id": country_id})
            raise NotFoundError(f"Country {country_id} not found")
        return country

    async def create_country(self, payload: CountryCreateSchema) -> Country:
        await self._ensure_name_is_available(payload.name)

        country = Country(name=payload.name)
        created_country = await self._countries.add(country)
        await self._session.commit()
        logger.info(
            "country created",
            extra={"country_id": created_country.id, "country_name": created_country.name},
        )
        return created_country

    async def update_country(self, country_id: int, payload: CountryUpdateSchema) -> Country:
        country = await self.get_country(country_id)
        changes = payload.model_dump(exclude_unset=True)
        if not changes:
            return country

        new_name = changes.get("name")
        if new_name is not None and new_name != country.name:
            await self._ensure_name_is_available(str(new_name))

        updated_country = await self._countries.update(country, changes)
        await self._session.commit()
        logger.info(
            "country updated",
            extra={"country_id": updated_country.id, "fields": sorted(changes)},
        )
        return updated_country

    async def delete_country(self, country_id: int) -> None:
        country = await self.get_country(country_id)
        await self._countries.delete(country)
        await self._session.commit()
        logger.info("country deleted", extra={"country_id": country_id})

    async def _ensure_name_is_available(self, name: str) -> None:
        if await self._countries.get_by_name(name) is not None:
            logger.warning("duplicate country name rejected", extra={"country_name": name})
            raise ConflictError(f"A country named '{name}' already exists")
