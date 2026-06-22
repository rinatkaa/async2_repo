import uuid
from http import HTTPStatus

from api.v1.schemas import FilmRatingResponse, PersonFilmWorkResponse, PersonRolesResponse
from fastapi import APIRouter, Depends, HTTPException, Query, status
from services.film import FilmService, get_film_service
from services.person import PersonService, get_person_service

router = APIRouter()


# Метод поиска по персонам
# GET /api/v1/persons/search?query=captain&page_number=1&page_size=50
@router.get(
    '/persons/search',
    response_model=list[PersonFilmWorkResponse],
    status_code=status.HTTP_200_OK,
    summary='Получить персон по ключевому слову'
)
async def persons(
    person_service: PersonService = Depends(get_person_service),
    query: str = Query(default='', description='Поиск по персонам'),
    page_size: int = Query(default=50, ge=1, le=100, description='Количество персон на одной странице (макс. 100)'),
    page_number: int = Query(default=1, ge=1, description='Номер запрашиваемой страницы'),
) -> list[PersonFilmWorkResponse]:
    persons = await person_service.get_by_name(query, page_size, page_number)
    if not persons:
        raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail='persons not found')
    return [PersonFilmWorkResponse(
        id=p.id,
        full_name=p.full_name,
        films=[PersonRolesResponse(uuid=f.id, roles=f.roles) for f in p.films]) for p in persons]


# Метод поиска персоны по id
# GET /api/v1/persons/<uuid:UUID>
@router.get(
    '/persons/{person_id}',
    response_model=PersonFilmWorkResponse,
    status_code=status.HTTP_200_OK,
    summary='Получить персонy по идентификатору'
)
async def person_by_id(person_id: uuid.UUID | str, person_service: PersonService = Depends(get_person_service)) -> PersonFilmWorkResponse:
    person = await person_service.get_by_id(person_id)
    if not person:
        raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail='person not found')
    return PersonFilmWorkResponse(
        id=person.id,
        full_name=person.full_name,
        films=[PersonRolesResponse(uuid=f.id, roles=f.roles) for f in person.films]
    )


# Метод получения фильма по персоне (person_id)
@router.get(
    '/persons/{person_id}/film',
    response_model=list[FilmRatingResponse],
    status_code=status.HTTP_200_OK,
    summary='Получить фильм по персонажу'
)
async def film_by_person_id(
        person_id: uuid.UUID | str,
        film_service: FilmService = Depends(get_film_service),
        person_service: PersonService = Depends(get_person_service)
) -> list[FilmRatingResponse]:
    films = await film_service.get_film_by_person(person_id, person_service)
    if not films:
        raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail='films not found')
    return [FilmRatingResponse(id=f.id, title=f.title, imdb_rating=f.imdb_rating) for f in films]

