# from movies.etl import Etl
# from movies.logers import etl_logger
# from movies.models import FilmWork, PersonFilmWork, Roles, StateModel, GenreFilmWork
# from datetime import datetime
# from pydantic import BaseModel
# from django.db.models import Q, Prefetch
# from django.db import connection, transaction
# from typing import List, Dict, Any


# def get_doc_by_film(film: FilmWork, index_name) -> Dict[str, Any]:
#     """
#     Преобразует один FilmWork в документ Elasticsearch.
#     Возвращает словарь с ключами _id и _source.
#     """
#     # Базовые поля
#     doc = {
#         '_id': str(film.id),  # используем id фильма как идентификатор документа
#         '_index': index_name,
#         '_source': {
#             'id': str(film.id),
#             'imdb_rating': film.rating if film.rating is not None else None,
#             'title': film.title,
#             'description': film.description or '',
#             'genres': [genre.name for genre in film.genres.all()],
#         }
#     }
#
#     # Обработка персон по ролям
#     persons_by_role = {
#         Roles.ACTOR: [],
#         Roles.DIRECTOR: [],
#         Roles.WRITER: [],
#     }
#
#     # person_relations = PersonFilmWork.objects.filter(film_work=film).select_related('person')
#     # for rel in person_relations:
#     for rel in film.person_film_work.all():
#         role = rel.role
#         person = rel.person
#         person_dict = {'id': str(person.id), 'name': person.full_name}
#         if role == Roles.ACTOR:
#             persons_by_role[Roles.ACTOR].append(person_dict)
#         elif role == Roles.DIRECTOR:
#             persons_by_role[Roles.DIRECTOR].append(person_dict)
#         elif role == Roles.WRITER:
#             persons_by_role[Roles.WRITER].append(person_dict)
#
#     # Заполняем текстовые поля для поиска по именам
#     doc['_source']['actors_names'] = ' '.join([p['name'] for p in persons_by_role[Roles.ACTOR]])
#     doc['_source']['directors_names'] = ' '.join([p['name'] for p in persons_by_role[Roles.DIRECTOR]])
#     doc['_source']['writers_names'] = ' '.join([p['name'] for p in persons_by_role[Roles.WRITER]])
#
#     # Вложенные объекты
#     doc['_source']['actors'] = persons_by_role[Roles.ACTOR]
#     doc['_source']['directors'] = persons_by_role[Roles.DIRECTOR]
#     doc['_source']['writers'] = persons_by_role[Roles.WRITER]
#     return doc
#
#
# def etl_movie_upload(etl_session):
#     """ Процесс загрузки skip_locked=True """
#
#     prefetch_person_film_work = Prefetch(
#         'person_film_work',
#         queryset=PersonFilmWork.objects.select_related('person')
#     )
#     prefetch_genre_film_work = Prefetch(
#         'genre_film_work',
#         queryset=GenreFilmWork.objects.select_related('genre')
#     )
#     queryset = FilmWork.objects.only(
#         'id', 'title', 'description', 'rating'
#     ).prefetch_related(
#         prefetch_genre_film_work,
#         prefetch_person_film_work
#     ).distinct().order_by('id')
#
#     # queryset = queryset.select_for_update(nowait=True)
#     state, _ = StateModel.objects.get_or_create(id=1)
#
#     if state.started_at and not state.status:
#         modified_time = state.started_at
#     elif state.finished_at:
#         modified_time = state.finished_at
#     else:
#         modified_time = None
#
#     if modified_time:
#         etl_logger.debug(f"{modified_time=}")
#         queryset = queryset.filter(
#             Q(modified__gt=modified_time) |
#             Q(genres__modified__gt=modified_time) |
#             Q(persons__modified__gt=modified_time)
#         )
#
#     qs_fail = queryset.none()
#     if fails := state.get_fail_film_list():
#         qs_fail = queryset.filter(id__in=fails)
#
#     queryset = queryset | qs_fail
#     total = queryset.count()
#     etl_logger.debug(f"Всего фильмов для загрузки: {total}")
#     try:
#         etl_session._iter_run(queryset, state, total, get_doc_by_film)
#         state.finished_at = datetime.now()
#     except Exception as e:
#         ...
#         # state.started_at = modified_time or datetime.now()
#         # state.status = False
#     finally:
#         state.save()
