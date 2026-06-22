from django.core.management.base import BaseCommand
from movies.etl.films import EtlFilms
from movies.etl.genres import EtlGenres
from movies.etl.person import EtlPerson


class Command(BaseCommand):
    help = 'Загружает фильмы из PostgreSQL в Elasticsearch порциями.'

    def handle(self, *args, **options):
        EtlFilms().upload()
        EtlGenres().upload()
        EtlPerson().upload()

