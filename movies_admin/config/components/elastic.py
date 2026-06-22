import os

ELASTIC_HOST = os.environ.get('ELASTIC_HOST', "http://localhost:9200")
ELASTIC_ES_CHUNK_SIZE = os.environ['ELASTIC_ES_CHUNK_SIZE']
ELASTIC_ES_BULK_SIZE = os.environ['ELASTIC_ES_BULK_SIZE']
