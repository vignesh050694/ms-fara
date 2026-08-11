from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.country_service import CountryService
from app.services.health_service import HealthService
from app.services.item_service import ItemService

DbSession = Annotated[AsyncSession, Depends(get_db)]


def get_item_service(session: DbSession) -> ItemService:
    return ItemService(session)


def get_country_service(session: DbSession) -> CountryService:
    return CountryService(session)


def get_health_service(session: DbSession) -> HealthService:
    return HealthService(session)


ItemServiceDep = Annotated[ItemService, Depends(get_item_service)]
CountryServiceDep = Annotated[CountryService, Depends(get_country_service)]
HealthServiceDep = Annotated[HealthService, Depends(get_health_service)]
