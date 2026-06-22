import os
from logging import config as logging_config
from .logger import LOGGING


# Применяем настройки логирования
logging_config.dictConfig(LOGGING)

# Название проекта. Используется в Swagger-документации
PROJECT_NAME = os.getenv('PROJECT_NAME', 'movies')
PROJECT_DESCRIPTION = os.getenv('PROJECT_DESCRIPTION', 'Лучший кинотеатр для каждого')
PROJECT_VERSION = os.getenv('PROJECT_VERSION', '1.0.0')
PROJECT_LONG_DESCRIPTION = os.getenv('PROJECT_LONG_DESCRIPTION', 'Лучший кинотеатр для каждого. Здесь вы найдете лучшие фильмы и сможете посмотреть их в превосходном качестве. У нас представлен широкий выбор картин: от последних блокбастеров до классики кино. Наш кинотеатр оснащен по последнему слову техники, чтобы обеспечить вам максимальное удовольствие от просмотра. Мы также предлагаем разнообразные закуски и напитки, чтобы ваш поход в кино стал еще приятнее. Приходите и насладитесь лучшим кинотеатром вместе с нами!')


# Настройки Redis
REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
CACHE_EXPIRE_IN_SECONDS = int(os.getenv('CACHE_EXPIRE_IN_SECONDS', 300))

# Настройки Elasticsearch
ELASTIC_HOST = os.getenv('ELASTIC_HOST', 'http://localhost:9200')
# ELASTIC_PORT = int(os.getenv('ELASTIC_PORT', 9200))
# ELASTIC_SCHEMA = os.getenv('ELASTIC_SCHEMA', 'http')

# Корень проекта
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
