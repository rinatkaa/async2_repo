from typing import List, Dict, Any
from django.db import models
from elasticsearch import Elasticsearch, helpers
from elasticsearch.exceptions import ConnectionError, BadRequestError
from rest_framework.serializers import ModelSerializer
from ..models import StateModel
from ..logers import etl_logger
from pydantic import BaseModel
from django.db.models import Q, QuerySet
from datetime import datetime
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)


class StatusBulkSchema(BaseModel):
    """
    {'index': {'_id': '00af52ec-9345-4d66-adbe-50eb917f463a', '_index': 'movies',
    'error': {'reason': 'mapping set to strict, dynamic introduction of [writers] within [_doc] is not allowed',
    'type': 'strict_dynamic_mapping_exception'}, 'status': 400}}
    """
    id: str
    reason: str | None = None

    def __init__(self, /, **data):
        js = dict()
        js['id'] = data['index']['_id']
        if error := data['index'].get('error'):
            js['reason'] = error['reason']
        super().__init__(**js)


class Etl:
    """Загружает фильмы из PostgreSQL в Elasticsearch порциями.
    Etl(
        host=http://localhost:9200,
        index_name=movies,
        chunck_size=500,
        bulk_size=200
    )
    """
    host = None
    chunk_size = 100
    bulk_size = 10
    loger = etl_logger
    index_name = None
    index_mapping = None
    queryset = None
    state = None
    total = None
    serializer: ModelSerializer = None

    def __init__(self, chunk_size: int = 100, bulk_size: int = 10):
        self.loger = self.loger or etl_logger
        self.es = Elasticsearch(self.host, request_timeout=30, max_retries=3)
        self.loger.info(f"подключение к {self.host}")
        self.chunk_size = int(chunk_size or self.chunk_size)
        self.bulk_size = int(bulk_size or self.bulk_size)
        self.has_connect()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=30),
        retry=retry_if_exception_type((
                ConnectionError,
                BadRequestError,  # может быть из-за версии, но у вас должно быть решено
        )),
    )
    def has_connect(self):
        if not self.es.ping():
            raise Exception(f"Не удалось подключиться к Elasticsearch {self.host}")

    def _iter_run(self, queryset):
        chunk = []
        processed = 0
        for row in queryset.iterator(chunk_size=self.chunk_size):
            doc = self._get_doc(row)
            doc = self._source(doc)
            chunk.append(doc)
            processed += 1
            # Наполняем чанк необходимым количеством doc. Как только это будет превышено, загружаем
            if len(chunk) >= self.bulk_size or processed == self.total:
                self._bulk_index(chunk, self.state)
                self.loger.info(f" Загружено {processed} из {self.total} {self.index_name}")
                chunk = []
        self.loger.info("Процесс завершён ")

    def create_index(self):
        """ Создаёт индекс с нужным mapping, если его нет."""
        # self.index_name = self.index_name if not self.index_name else None
        try:
            if not self.es.indices.exists(index=self.index_name):
                self.es.indices.create(index=self.index_name, body=self.index_mapping)
                self.loger.info(f"Индекс '{self.index_name}' создан")
            else:
                self.loger.info(f"Индекс '{self.index_name}' уже существует")
        except Exception as e:
            self.loger.error(f"Ошибка создания индекса: {e}")
            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=30),
        retry=retry_if_exception_type((
                ConnectionError,
                BadRequestError,  # может быть из-за версии, но у вас должно быть решено
        )), reraise=True)
    def _bulk_index(self, docs: List[Dict[str, Any]], stat: StateModel):
        """Пакетная загрузка документов в ES."""
        if not docs:
            return
        try:
            for success, result in helpers.streaming_bulk(self.es, docs, raise_on_error=False):
                fbf = StatusBulkSchema(**result)
                if not success:
                    stat.add_fail_film(fbf.id)
                    self.loger.error(f"Не удалось загрузить {fbf.id} документов")
                elif fbf.id in stat.get_fail_film_list():
                    stat.remove_film(fbf.id)
            self.loger.info(f"Загружено {len(docs)} документов")
        except Exception as e:
            self.loger.error(f"Ошибка bulk-загрузки: {e}")
            raise e

    def _get_queryset(self):
        qs = self.get_queryset() or self.queryset
        if not qs:
            raise Exception("queryset не указан")
        return qs

    def get_queryset(self) -> QuerySet:
        ...

    def get_modified_queryset(self, queryset: QuerySet, modified_time: datetime) -> QuerySet:
        return queryset.filter(
            Q(modified__gt=modified_time)
        )

    def _source(self, doc: dict) -> dict:
        if doc.get("_source"):
            return doc
        return {'_id': doc['id'],
                '_index': self.index_name,
                '_source': doc}

    def _get_doc(self, obj: models.Model) -> dict:
        if self.serializer:
            return self.serializer(obj).data
        return self.get_doc(obj)

    def get_doc(self, obj: models.Model) -> dict:
        raise Exception("метод get_doc не описан или укажите serializer")

    def upload(self):
        self.create_index()
        queryset = self._get_queryset()

        if self.state.started_at and not self.state.status:
            modified_time = self.state.started_at
        elif self.state.finished_at:
            modified_time = self.state.finished_at
        else:
            modified_time = None

        if modified_time:
            self.loger.debug(f"{modified_time=}")
            qs = self.get_modified_queryset(queryset, modified_time)

            qs_fail = queryset.none()  # заглушка.
            if fails := self.state.get_fail_film_list():
                qs_fail = queryset.filter(id__in=fails)

            queryset = qs or queryset.none() | qs_fail
        self.total = queryset.count()
        self.loger.debug(f"Всего {self.index_name} для загрузки: {self.total}")
        try:
            self._iter_run(queryset)
            self.state.finished_at = datetime.now()
        except Exception as e:
            # TODO подумать
            raise e
            # state.started_at = modified_time or datetime.now()
            # state.status = False
        finally:
            self.state.save()
