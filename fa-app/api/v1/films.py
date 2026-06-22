from http import HTTPStatus

from api.v1.schemas import FilmRatingResponse, FilmResponseFull, GenreOutput, PersonOutput
from fastapi import APIRouter, Depends, HTTPException, Query, status
from services.film import FilmService, get_film_service

router = APIRouter()


# Метод получения списка фильмов, отфильтрованных по популярности (imdb_rating)
# /api/v1/films?sort=-imdb_rating
@router.get(
    '/films',
    response_model=list[FilmRatingResponse],
    status_code=status.HTTP_200_OK,
    summary='Получить список популярных фильмов с пагинацией'
)
async def popular_films(
        film_service: FilmService = Depends(get_film_service),
        sort: str | None = Query(
            default='-imdb_rating',
            description='Поле для сортировки. Знак "-" означает сортировку по убыванию.'
        ),
        page_size: int = Query(default=50, ge=1, le=100,
                               description='Количество фильмов на одной странице (макс. 100)'),
        page_number: int = Query(default=1, ge=1, description='Номер запрашиваемой страницы'),
        genre: str | None = Query(default=None, description='UUID жанра для фильтрации')
) -> list[FilmRatingResponse]:
    films = await film_service.get_popular(sort, page_size, page_number, genre)
    if not films:
        raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail='films not found')
    return [FilmRatingResponse(id=f.id, title=f.title, imdb_rating=f.imdb_rating) for f in films]


# Метод поиска фильма по ключевому слову
# GET /api/v1/films/search?query=star&page_number=1&page_size=50
@router.get(
    '/films/search',
    response_model=list[FilmRatingResponse],
    status_code=status.HTTP_200_OK,
    summary='Получить фильм по ключевому слову'
)
async def films_by_title(
        film_service: FilmService = Depends(get_film_service),
        query: str = Query(default='', description='Поиск по фильмам'),
        page_size: int = Query(default=50, ge=1, le=100,
                               description='Количество фильмов на одной странице (макс. 100)'),
        page_number: int = Query(default=1, ge=1, description='Номер запрашиваемой страницы'),
) -> list[FilmRatingResponse]:
    films = await film_service.get_by_title(query, page_size, page_number)
    if not films:
        raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail='films not found')
    return [FilmRatingResponse(id=f.id, title=f.title, imdb_rating=f.imdb_rating) for f in films]


# Внедряем FilmService с помощью Depends(get_film_service)
@router.get(
    '/films/{film_id}',
    response_model=FilmResponseFull,
    status_code=status.HTTP_200_OK,
    summary='Получить фильм по индентификатору'
)
async def film_details(film_id: str, film_service: FilmService = Depends(get_film_service)) -> FilmResponseFull:
    film = await film_service.get_by_id(film_id)
    if not film:
        # Если фильм не найден, отдаём 404 статус
        # Желательно пользоваться уже определёнными HTTP-статусами, которые содержат enum    # Такой код будет более поддерживаемым
        raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail='film not found')

    js = film.model_dump(mode='json')
    return FilmResponseFull(**js)

    # genres = [
    #     GenreOutput(uuid=str(g.id), name=g.name)
    #     for g in film.genres
    # ]
    # actors = [
    #     PersonOutput(uuid=str(p.id), full_name=p.name)
    #     for p in film.actors
    # ]
    # writers = [
    #     PersonOutput(uuid=str(p.id), full_name=p.name)
    #     for p in film.writers
    # ]
    # directors = [
    #     PersonOutput(uuid=str(p.id), full_name=p.name)
    #     for p in film.directors
    # ]
    #
    # return FilmResponseFull(
    #     id=str(film.id),
    #     title=film.title,
    #     imdb_rating=film.imdb_rating,
    #     description=film.description or "",
    #     genre=genres,
    #     actors=actors,
    #     writers=writers,
    #     directors=directors
    # )

