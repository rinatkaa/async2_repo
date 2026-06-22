import uuid

from api.v1.schemas import GenreResponse, ErrorResponse
from fastapi import APIRouter, Depends, HTTPException, status
from services.genre import GenreService, get_genre_service

router = APIRouter()


# Метод возращает список жанров + добавлены примеры ответов в документацию
@router.get(
    '/genres',
    response_model=list[GenreResponse],
    summary='Получить список всех жанров',
    description='Возвращает массив объектов жанров с полями uuid и name',
    responses={
        200: {
            "description": "Успешный ответ со списком жанров",
            "content": {
                "application/json": {
                    "example": [
                        {"id": "123e4567-e89b-12d3-a456-426614174000", "title": "Comedy"},
                        {"id": "223e4567-e89b-12d3-a456-426614174001", "title": "Drama"}
                    ]
                }
            }
        },
        404: {
            "model": ErrorResponse,
            "description": "Жанры не найдены",
            "content": {
                "application/json": {
                    "example": {"detail": "genres not found", "status_code": 404}
                }
            }
        },
        500: {
            "model": ErrorResponse,
            "description": "Внутренняя ошибка сервера",
            "content": {
                "application/json": {
                    "example": {"detail": "Internal server error", "status_code": 500}
                }
            }
        }
    }
)
async def get_genres(
        genre_service: GenreService = Depends(get_genre_service)
) -> list[GenreResponse]:
    genres = await genre_service.get_all()
    if not genres:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='genres not found'
        )
    return [GenreResponse(id=str(genre.id), title=genre.name) for genre in genres]


# Метод возращает данные по конткретному жанру
@router.get('/genres/{genre_id}',
               response_model=GenreResponse,hr
               summary='Получить жанр по идентификатору',
               description='Возвращает один жанр по его UUID'
               )
async def genre_by_id(
        genre_id: uuid.UUID | str,
        genre_service: GenreService = Depends(get_genre_service)
) -> GenreResponse:
    genre = await genre_service.get_by_id(str(genre_id))
    if not genre:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Genre not found'
        )
    return GenreResponse(id=str(genre.id), title=genre.name)
