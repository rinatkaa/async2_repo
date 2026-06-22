from django.db.models import QuerySet
from ..models import StateModel, Genre
from .mapping import GENRE_INDEX_MAPPING
from .sessions import EtlSession

from ..serializers import GenreSerializer


class EtlGenres(EtlSession):
    index_name = "genres"
    index_mapping = GENRE_INDEX_MAPPING
    state, _ = StateModel.objects.get_or_create(id=2)
    serializer = GenreSerializer

    def get_queryset(self) -> QuerySet:
        return Genre.objects.filter(filmwork__isnull=False).distinct()
