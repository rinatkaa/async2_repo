import logging
import uuid
from functools import lru_cache
from typing import Any

from db.cache import RedisCache
from db.cache_decorator import cached
from db.elastic import get_elastic
from db.redis import get_redis
from elastic_transport import ObjectApiResponse
from elasticsearch import AsyncElasticsearch, ConnectionError, TransportError
from fastapi import Depends
from models.person import Person, PersonFilm
from redis.asyncio import Redis

logger = logging.getLogger(__name__)


class PersonService:
    def __init__(self, redis: Redis, elastic: AsyncElasticsearch):
        self.cache = RedisCache(redis)
        self.elastic = elastic

    @cached(prefix="persons:search", model=Person, many=True)
    async def get_by_name(self, query: str, page_size: int, page_number: int) -> list[Person] | None:
        """Метод получения информации о персонаже по ключевому слову."""
        body = await self._make_full_name_search_query(query, page_size, page_number)
        try:
            response = await self.elastic.search(index='persons', body=body)
        except (ConnectionError, TransportError) as exc:
            logger.exception(f'{exc}.')
            raise exc
        except Exception as exc:
            logger.exception(f"ERROR in get person by full_name: {exc}")
            return
        return await self._extract_persons(response)

    @cached(prefix="person", model=Person, many=False)
    async def get_by_id(self, person_id: uuid.UUID | str) -> Person | None:
        """Метод возвращает персонажа по идентификатору. Проверяет наличие в redis кэше,
        при отсутствии получает данные из ES и добавляет в redis кэш."""
        try:
            return await self._get_person_from_elastic(person_id)
        except Exception as exc:
            logger.exception(f"ERROR in get films by person_id: {exc}")
            return

    async def _get_person_from_elastic(self, person_id: uuid.UUID | str) -> Person | None:
        """Метод получения информации о персонаже из ES."""
        try:
            person_id = person_id if isinstance(person_id, str) else str(person_id)
            doc = await self.elastic.get(index='persons', id=person_id)
        except Exception as exc:
            logger.exception(f'ERROR: Failed to get person {person_id} from elasticsearch: {exc}')
            return None
        return Person(**doc['_source'])

    async def _make_full_name_search_query(self, query: str, page_size: int, page_number: int) -> dict[str, Any]:
        """Метод создает тело запроса для поиска персонажей по ключевому слову"""
        body = {'query': {'match_all':  {}}}
        if query:
            body['query'] = {'match': {'full_name': query}}
        if page_number > 0:
            from_element = (page_number - 1) * page_size
            body['from'] = from_element  # С какого элемента начать (пропустить первые N элементов) для пагинации
        if page_size > 0:
            body['size'] = page_size
        return body

    async def _extract_persons(self, response: ObjectApiResponse) -> list[Person] | None:
        """Метод обработки ответа от Elasticsearch"""
        # Структура ответа от ES - https://www.elastic.co/docs/api/doc/elasticsearch/v8/group/endpoint-search
        hits = response.get("hits", {}).get("hits")
        if not hits:
            return

        persons = []
        for hit in hits:
            source = hit["_source"]
            source["id"] = hit["_id"]
            films = source.get('films')
            person = Person(id=source.get('id'), full_name=source.get('full_name'), films=[PersonFilm(**f) for f in films])
            persons.append(person)

        return persons


@lru_cache()
def get_person_service(
        redis: Redis = Depends(get_redis),
        elastic: AsyncElasticsearch = Depends(get_elastic),
) -> PersonService:
    return PersonService(redis, elastic)
