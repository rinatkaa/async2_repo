import json
import logging
from typing import Optional, Type, TypeVar

from pydantic import BaseModel, TypeAdapter
from redis import RedisError
from redis.asyncio import Redis

logger = logging.getLogger(__name__)


# любая модель pydantic, для подсказок
M = TypeVar("M", bound=BaseModel)


class RedisCache:
    """Класс для кэширования
    """

    def __init__(self, redis: Redis):
        self.redis = redis

    @staticmethod
    def build_key(prefix: str, params: dict) -> str:
        """Собираем стабильный ключ, поскольку для ручек с сортировками могут прийти разные параметры
        -> нельзя использовать кэш только по ключу, может вернуться другой набор параметров.
        Сортируем параметры и складываем их в строку для формирования стабильного ключа.
        """
        result = json.dumps(params, sort_keys=True)
        return f"{prefix}:{result}"

    async def get_object(self, key: str, model: Type[M]) -> Optional[M]:
        """Достаем один объект из кеша по ключу.
        Валидируем под pydantic model
        """
        try:
            raw =  await self.redis.get(key)
            if raw:
                return model.model_validate_json(raw)
            else:
                return None
        except RedisError:
            logger.warning("cache get failed for %s", key, exc_info=True)

    async def set_object(self, key: str, value: M, ttl: int) -> None:
        """Кладем один объект в кеш по ключу с временем жизни ttl в секундах """
        try:
            raw = value.model_dump_json()
            await self.redis.set(key, raw, ex=ttl)
        except RedisError:
            logger.warning("cache set failed for %s", key, exc_info=True)

    async def get_list(self, key: str, model: Type[M]) -> Optional[list[M]]:
        """Достаем список объектов из кеша по ключу, валидируем под pydantic-модель"""
        try:
            raw = await self.redis.get(key)
            if raw:
                return TypeAdapter(list[model]).validate_json(raw)
            else:
                return None
        except RedisError:
            logger.warning("cache get failed for %s", key, exc_info=True)

    async def set_list(self, key: str, values: list[M], model: Type[M], ttl: int) -> None:
          """Кладем список объектов в кеш с временем жизни ttl в секундах"""
          try:
              raw = TypeAdapter(list[model]).dump_json(values)
              await self.redis.set(key, raw, ex=ttl)
          except RedisError:
              logger.warning("cache set failed for %s", key, exc_info=True)
