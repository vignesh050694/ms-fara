from pydantic import BaseModel


class HealthSchema(BaseModel):
    status: str
    env: str


class ReadinessSchema(BaseModel):
    status: str
    database: str


class ErrorSchema(BaseModel):
    detail: str
