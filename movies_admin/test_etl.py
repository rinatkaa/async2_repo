import django
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()
from movies.etl.films import EtlFilms
from movies.etl.genres import EtlGenres
from movies.etl.person import EtlPerson

EtlFilms().upload()
EtlGenres().upload()
EtlPerson().upload()