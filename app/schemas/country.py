from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CountryCreateSchema(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class CountryUpdateSchema(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)


class CountryReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime
    updated_at: datetime
