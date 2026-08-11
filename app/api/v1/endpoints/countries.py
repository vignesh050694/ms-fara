from fastapi import APIRouter, Query, Response, status

from app.api.deps import CountryServiceDep
from app.schemas.country import CountryCreateSchema, CountryReadSchema, CountryUpdateSchema

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200
TOTAL_COUNT_HEADER = "x-total-count"

router = APIRouter()


@router.get("", response_model=list[CountryReadSchema])
async def list_countries(
    service: CountryServiceDep,
    response: Response,
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
) -> list[CountryReadSchema]:
    countries, total_count = await service.list_countries(limit=limit, offset=offset)
    response.headers[TOTAL_COUNT_HEADER] = str(total_count)
    return [CountryReadSchema.model_validate(country) for country in countries]


@router.get("/{country_id}", response_model=CountryReadSchema)
async def read_country(country_id: int, service: CountryServiceDep) -> CountryReadSchema:
    return CountryReadSchema.model_validate(await service.get_country(country_id))


@router.post("", response_model=CountryReadSchema, status_code=status.HTTP_201_CREATED)
async def create_country(
    payload: CountryCreateSchema, service: CountryServiceDep
) -> CountryReadSchema:
    return CountryReadSchema.model_validate(await service.create_country(payload))


@router.patch("/{country_id}", response_model=CountryReadSchema)
async def update_country(
    country_id: int, payload: CountryUpdateSchema, service: CountryServiceDep
) -> CountryReadSchema:
    return CountryReadSchema.model_validate(await service.update_country(country_id, payload))


@router.delete("/{country_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_country(country_id: int, service: CountryServiceDep) -> Response:
    await service.delete_country(country_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
