import logging
import uuid
from functools import lru_cache
from typing import Any

from db.cache import RedisCache
from db.cache_decorator import cached
from db.elastic import get_elastic
from db.redis import get_redis
from elastic_transport import ObjectApiResponse
from elasticsearch import AsyncElasticsearch, ConnectionError, NotFoundError, TransportError
from fastapi import Depends
from models.film import Film as FilmModel
from redis.asyncio import Redis
from services.person import PersonService

logger = logging.getLogger(__name__)


# FilmService содержит бизнес-логику по работе с фильмами.
# Никакой магии тут нет. Обычный класс с обычными методами.
# Этот класс ничего не знает про DI — максимально сильный и независимый.

class FilmService:
    def __init__(self, redis: Redis, elastic: AsyncElasticsearch):
        self.cache = RedisCache(redis)
        self.elastic = elastic

    @cached(prefix="film", model=FilmModel, many=False)
    # get_by_id возвращает объект фильма. Он опционален, так как фильм может отсутствовать в базе
    async def get_by_id(self, film_id: uuid.UUID | str) -> FilmModel | None:
        return await self._get_film_from_elastic(film_id)

    @cached(prefix="films:many", model=FilmModel, many=True)
    async def get_many_by_ids(self, film_ids: list[str]) -> list[FilmModel]:
        """Возвращает список фильмов по списку id одним запросом через mget."""
        try:
            response = await self.elastic.mget(index='movies', body={'ids': film_ids})
        except (ConnectionError, TransportError) as exc:
            logger.exception(f'ERROR in get_many_by_ids: {exc}')
            raise exc
        return [FilmModel(**doc['_source']) for doc in response['docs'] if doc.get('found')]

    @cached(prefix="films:popular", model=FilmModel, many=True)
    async def get_popular(self, sort: str, page_size: int, page_number: int, genre: str | None = None) -> list[FilmModel] | None:
        """Метод возвращает список популярных фильмов с сортировкой по imdb_rating и фильтром по жанру (UUID)."""
        sort_field = sort.lstrip('-')
        sort_order = 'desc' if sort.startswith('-') else 'asc'
        from_ = (page_number - 1) * page_size

        if genre:
            body = {
                "sort": [{sort_field: {"order": sort_order}}],
                "from": from_,
                "size": page_size,
                "query": {
                    "nested": {
                        "path": "genres",
                        "query": {
                            "term": {"genres.id": genre}
                        }
                    }
                }
            }
        else:
            body = {
                "sort": [{sort_field: {"order": sort_order}}],
                "from": from_,
                "size": page_size,
                "query": {"match_all": {}}
            }

        try:
            response = await self.elastic.search(index='movies', body=body)
        except (ConnectionError, TransportError) as exc:
            logger.exception(f'ERROR in get popular films: {exc}')
            raise exc
        except Exception as exc:
            logger.exception(f'Failed to get popular films from ES: {exc}.')
            return []

        films = []
        for hit in response['hits']['hits']:
            film_data = hit['_source']
            films.append(FilmModel(**film_data))
        return films

    @cached(prefix="films:search", model=FilmModel, many=True)
    async def get_by_title(self, query: str, page_size: int, page_number: int) -> list[FilmModel] | None:
        body = await self._make_title_search_query(query, page_size, page_number)
        try:
            response = await self.elastic.search(index='movies', body=body)
        except (ConnectionError, TransportError) as exc:
            logger.exception(f'ERROR in get films by title: {exc}')
            raise exc
        except Exception as exc:
            logger.exception(f'Failed to get film by title from ES: {exc}')
            return
        return await self._extract_films(response)

    async def get_film_by_person(self, person_id: uuid.UUID | str, person_service: PersonService) -> list[FilmModel] | None:
        person = await person_service.get_by_id(person_id)
        if not person or not person.films:
            logger.info(f'Person {person_id} not found or has no films.')
            return

        film_ids = [str(f.id) for f in person.films]
        return await self.get_many_by_ids(film_ids)

    async def _get_film_from_elastic(self, film_id: str) -> FilmModel | None:
        try:
            doc = await self.elastic.get(index='movies', id=film_id)
        except NotFoundError:
            return None
        except (ConnectionError, TransportError) as exc:
            logger.exception(f'ERROR in get_film_from_elastic: {exc}.')
            raise exc
        return FilmModel(**doc['_source'])

    async def _extract_films(self, response: ObjectApiResponse) -> list[FilmModel] | None:
        """Метод обработки ответа от Elasticsearch"""
        # Структура ответа от ES - https://www.elastic.co/docs/api/doc/elasticsearch/v8/group/endpoint-search
        hits = response.get("hits", {}).get("hits")
        if not hits:
            return

        films = []
        for hit in hits:
            source = hit["_source"]
            source["id"] = hit["_id"]
            films.append(FilmModel(**source))

        return films

    async def _make_title_search_query(self, query: str, page_size: int, page_number: int) -> dict[str, Any]:
        """Метод создает тело запроса для поиска фильмов по ключевому слову"""
        body = {'query': {'match_all':  {}}}
        if query:
            body['query'] = {'match': {'title': query}}
        if page_number > 0:
            from_element = (page_number - 1) * page_size
            body['from'] = from_element  # С какого элемента начать (пропустить первые N элементов) для пагинации
        if page_size > 0:
            body['size'] = page_size
        return body

# get_film_service — это провайдер FilmService.
# С помощью Depends он сообщает, что ему необходимы Redis и Elasticsearch
# Для их получения вы ранее создали функции-провайдеры в модуле db
# Используем lru_cache-декоратор, чтобы создать объект сервиса в едином экземпляре (синглтона)


@lru_cache()
def get_film_service(
        redis: Redis = Depends(get_redis),
        elastic: AsyncElasticsearch = Depends(get_elastic),
) -> FilmService:
    return FilmService(redis, elastic)

