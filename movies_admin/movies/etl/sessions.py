from django.conf import settings
from .service import Etl


class EtlSession(Etl):
    host = settings.ELASTIC_HOST
    chunk_size = settings.ELASTIC_ES_CHUNK_SIZE
    bulk_size = settings.ELASTIC_ES_BULK_SIZE
