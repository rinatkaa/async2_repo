from django.db.models import Q, Prefetch
from ..models import FilmWork, PersonFilmWork, Roles, StateModel, GenreFilmWork
from .mapping import FILMS_INDEX_MAPPING
from .sessions import EtlSession


class EtlFilms(EtlSession):
    index_name = "movies"
    index_mapping = FILMS_INDEX_MAPPING
    state, _ = StateModel.objects.get_or_create(id=1)

    def get_queryset(self):
        prefetch_person_film_work = Prefetch(
            'person_film_work',
            queryset=PersonFilmWork.objects.select_related('person')
        )
        prefetch_genre_film_work = Prefetch(
            'genre_film_work',
            queryset=GenreFilmWork.objects.select_related('genre')
        )
        queryset = FilmWork.objects.only(
            'id', 'title', 'description', 'rating'
        ).prefetch_related(
            prefetch_genre_film_work,
            prefetch_person_film_work
        ).distinct().order_by('id')

        return queryset

    def get_modified_queryset(self, queryset, modified_time):
        queryset.filter(
            Q(modified__gt=modified_time) |
            Q(genres__modified__gt=modified_time) |
            Q(persons__modified__gt=modified_time)
        )

    def get_doc(self, obj: FilmWork) -> dict:
        doc = {
            '_id': str(obj.id),  # используем id фильма как идентификатор документа
            '_index': self.index_name,
            '_source': {
                'id': str(obj.id),
                'imdb_rating': obj.rating if obj.rating is not None else None,
                'title': obj.title,
                'description': obj.description or '',
                'genres': " ".join([genre.name for genre in obj.genres.all()]),
            }
        }

        # Обработка персон по ролям
        persons_by_role = {
            Roles.ACTOR: [],
            Roles.DIRECTOR: [],
            Roles.WRITER: [],
        }

        # person_relations = PersonFilmWork.objects.filter(film_work=film).select_related('person')
        # for rel in person_relations:
        for rel in obj.person_film_work.all():
            role = rel.role
            person = rel.person
            person_dict = {'id': str(person.id), 'name': person.full_name}
            if role == Roles.ACTOR:
                persons_by_role[Roles.ACTOR].append(person_dict)
            elif role == Roles.DIRECTOR:
                persons_by_role[Roles.DIRECTOR].append(person_dict)
            elif role == Roles.WRITER:
                persons_by_role[Roles.WRITER].append(person_dict)

        # Заполняем текстовые поля для поиска по именам
        doc['_source']['actors_names'] = ' '.join([p['name'] for p in persons_by_role[Roles.ACTOR]])
        doc['_source']['directors_names'] = ' '.join([p['name'] for p in persons_by_role[Roles.DIRECTOR]])
        doc['_source']['writers_names'] = ' '.join([p['name'] for p in persons_by_role[Roles.WRITER]])

        # Вложенные объекты
        doc['_source']['actors'] = persons_by_role[Roles.ACTOR]
        doc['_source']['directors'] = persons_by_role[Roles.DIRECTOR]
        doc['_source']['writers'] = persons_by_role[Roles.WRITER]
        return doc
