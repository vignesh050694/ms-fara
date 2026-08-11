from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base shared by every ORM model."""


# Importing the models here registers them on Base.metadata so Alembic's
# --autogenerate can see the full schema.
from app.models import country as _country_model  # noqa: E402,F401
from app.models import item as _item_model  # noqa: E402,F401
