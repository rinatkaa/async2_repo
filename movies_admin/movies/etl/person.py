from django.db.models import QuerySet
from ..models import StateModel, Person
from .mapping import PERSON_INDEX_MAPPING
from .sessions import EtlSession
from ..serializers import PersonSerializer


class EtlPerson(EtlSession):
    index_name = "persons"
    index_mapping = PERSON_INDEX_MAPPING
    state, _ = StateModel.objects.get_or_create(id=3)
    serializer = PersonSerializer

    def get_queryset(self) -> QuerySet:
        return Person.objects.filter(filmwork__isnull=False).distinct()

