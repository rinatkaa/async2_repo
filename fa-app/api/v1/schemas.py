import uuid

from pydantic import BaseModel, Field


class GenreResponse(BaseModel):
    id: str = Field(serialization_alias='uuid')
    title: str = Field(serialization_alias='name')


class PersonRolesResponse(BaseModel):
    uuid: uuid.UUID | str
    roles: list[str]


class PersonResponse(BaseModel):
    id: uuid.UUID | str = Field(serialization_alias='uuid')
    full_name: str


class PersonFilmWorkResponse(PersonResponse):
    films: list[PersonRolesResponse]


class FilmResponse(BaseModel):
    # id: uuid.UUID | str = Field(serialization_alias="uuid")
    id: uuid.UUID | str
    title: str


class FilmRatingResponse(FilmResponse):
    imdb_rating: float


class GenreOutput(BaseModel):
    uuid: str
    name: str


class PersonOutput(BaseModel):
    id: str
    name: str


class FilmWorkResponse(FilmRatingResponse):
    description: str
    genre: list[GenreOutput]
    actors: list[PersonOutput]
    writers: list[PersonOutput]
    directors: list[PersonOutput]


class FilmResponseFull(FilmRatingResponse):
    description: str
    # genres: list[GenreOutput]
    genres: str
    actors: list[PersonOutput]
    writers: list[PersonOutput]
    directors: list[PersonOutput]

#Класс для описания ошибок в ответах от сервера. Он будет использоваться в документации и при обработке ошибок в коде
class ErrorResponse(BaseModel):
    detail: str = Field(description="Описание ошибки")
    status_code: int = Field(description="HTTP статус-код")

