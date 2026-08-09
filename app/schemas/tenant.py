from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.tenant import TenantTier


class TenantCreateSchema(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    tier: TenantTier = TenantTier.FREE
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()


class TenantUpdateSchema(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=64)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    tier: TenantTier | None = None
    is_active: bool | None = None

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip().upper()


class TenantReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    tier: TenantTier
    is_active: bool
    is_deleted: bool
    created_by: str
    updated_by: str
    created_at: datetime
    updated_at: datetime
