import functools
import inspect

from core import config


def cached(prefix, model, many=False):
    """Декоратор для кэширования и получения из кэша

    prefix - префикс ключа в редисе ("film", "films:popular")
    model - pydantic-модель для сериализации
    many - True для списков (get_list/set_list), False для одного объекта
    Оборачиваемый метод должен только сходить в ES и вернуть результат
    """

    def decorator(func):
        sig = inspect.signature(func)

        @functools.wraps(func)
        async def wrapper(self, *args, **kwargs):
            # собираем параметры метода по именам для работы декоратора и строим ключ
            bound = sig.bind(self, *args, **kwargs)
            bound.apply_defaults()
            params = dict(bound.arguments)
            params.pop("self", None)
            key = self.cache.build_key(prefix, params)

            #  пробуем достать из кеша
            if many:
                cached = await self.cache.get_list(key, model)
            else:
                cached = await self.cache.get_object(key, model)
            if cached:
                return cached

            # не нашли данные в кэше -> вызываем оборачиваемую функцию и идем в ES
            result = await func(self, *args, **kwargs)

            # положить данные в кэш
            if result:
                if many:
                    await self.cache.set_list(key, result, model, config.CACHE_EXPIRE_IN_SECONDS)
                else:
                    await self.cache.set_object(key, result, config.CACHE_EXPIRE_IN_SECONDS)

            return result

        return wrapper

    return decorator
