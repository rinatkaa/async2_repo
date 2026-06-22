from uuid import UUID

from models.base import BaseConfigModel
from pydantic import BaseModel, Field


class GenreNested(BaseModel):
    id: UUID
    name: str


class Genre(BaseConfigModel):
    """Жанры."""

    id: UUID = Field(alias="uuid")
    name: str
