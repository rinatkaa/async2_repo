import os
from contextlib import asynccontextmanager

import uvicorn

from api.v1 import films as films_v1
from api.v1 import genres as genres_v1
from api.v1 import persons as persons_v1
from core import config
from db import elastic, redis
from elasticsearch import AsyncElasticsearch, ConnectionError, TransportError
from fastapi import FastAPI
from fastapi.responses import ORJSONResponse
from redis.asyncio import Redis
from starlette.responses import JSONResponse
from fastapi.openapi.utils import get_openapi #для переопределения схемы и документации OpenAPI


# startup() и shutdown() реализованы через lifespan - это более современный подход
@asynccontextmanager
async def lifespan(app: FastAPI):
    redis.redis = Redis(host=config.REDIS_HOST, port=config.REDIS_PORT)
    elastic.es = AsyncElasticsearch(
        # hosts=[f'{config.ELASTIC_SCHEMA}://{config.ELASTIC_HOST}:{config.ELASTIC_PORT}'],
        hosts=[config.ELASTIC_HOST],
    )
    yield

    await redis.redis.close()
    await elastic.es.close()

app = FastAPI(
    # Конфигурируем название проекта. Оно будет отображаться в документации
    title=config.PROJECT_NAME,
    # Адрес документации в красивом интерфейсе Swagger UI
    docs_url='/api/openapi',
    # Адрес документации в формате OpenAPI
    openapi_url='/api/openapi.json',
    redoc_url='/api/doc',
    # Можно сразу сделать небольшую оптимизацию сервиса
    # и заменить стандартный JSON-сериализатор на более шуструю версию, написанную на Rust
    default_response_class=ORJSONResponse,
    # Передаем lifespan для инициализации redis и ES при старте приложения и коректного завершения
    lifespan=lifespan
)

#Эксперименты с кастомной схемой OpenAPI. В документации /api/openapi можно будет увидеть значения переменных + логотип FastAPI
#ReDoc http://localhost:8001/redoc
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=config.PROJECT_NAME,
        version=config.PROJECT_VERSION,
        summary=config.PROJECT_DESCRIPTION,
        description=config.PROJECT_LONG_DESCRIPTION,
        routes=app.routes,
    )
    openapi_schema["info"]["x-logo"] = {
        "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

@app.exception_handler(ConnectionError)
@app.exception_handler(TransportError)
async def es_unavailable_handler(request, exc):
    return JSONResponse(status_code=503, content={'detail': 'Search service unavailable'})

# Подключаем роутер к серверу, указав префикс /v1/films
# Теги указываем для удобства навигации по документации
app.include_router(films_v1.router,   prefix='/api/v1',   tags=['v1 films'])
app.include_router(genres_v1.router,  prefix='/api/v1',  tags=['v1 genres'])
app.include_router(persons_v1.router, prefix='/api/v1', tags=['v1 persons'])

if __name__ == "__main__":
    uvicorn.run("main:app", host="localhost", port=int(os.environ.get("FAPP_PORT") or 8001), reload=False)
