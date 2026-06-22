# from functools import lru_cache
# from movies.etl import Etl
# from django.conf import settings
#

# @lru_cache
# def etl_session():
#     return Etl(
#         host=settings.ELASTIC_HOST,
#         # index_name=settings.ELASTIC_ES_INDEX,
#         chunk_size=settings.ELASTIC_ES_CHUNK_SIZE,
#         bulk_size=settings.ELASTIC_ES_BULK_SIZE
#     )

