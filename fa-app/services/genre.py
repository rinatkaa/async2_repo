import logging
from functools import lru_cache
from typing import List, Optional

from db.cache import RedisCache
from db.cache_decorator import cached
from db.elastic import get_elastic
from db.redis import get_redis
from elasticsearch import AsyncElasticsearch, ConnectionError, NotFoundError, TransportError
from fastapi import Depends
from models.genre import Genre
from redis.asyncio import Redis

logger = logging.getLogger(__name__)

class GenreService:
    def __init__(self, redis: Redis, elastic: AsyncElasticsearch):
        self.cache = RedisCache(redis)
        self.elastic = elastic

    @cached(prefix="genres:all", model=Genre, many=True)
    async def get_all(self) -> List[Genre]:
        """Возвращает список всех жанров из индекса genres"""
        try:
            response = await self.elastic.search(
                index='genres',
                body={
                    "query": {"match_all": {}},
                    "size": 1000
                }
            )
        except (ConnectionError, TransportError) as exc:
            logger.exception(f'{exc}.')
            raise exc
        except Exception as exc:
            logger.exception(f'Failed to get genres from ES: {exc}.')
            return []

        genres = []
        for hit in response['hits']['hits']:
            source = hit['_source']
            genres.append(Genre(uuid=source['id'], name=source['name']))
        return genres

    @cached(prefix="genre", model=Genre, many=False)
    async def get_by_id(self, genre_id: str) -> Optional[Genre]:
        """Возвращает жанр по его UUID."""
        try:
            doc = await self.elastic.get(index='genres', id=genre_id)
        except NotFoundError:
            return None
        source = doc['_source']
        return Genre(id=source['id'], name=source['name'])

@lru_cache()
def get_genre_service(
        redis: Redis = Depends(get_redis),
        elastic: AsyncElasticsearch = Depends(get_elastic),
) -> GenreService:
    return GenreService(redis, elastic)
