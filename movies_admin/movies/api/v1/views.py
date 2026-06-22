from django.http import HttpResponse
from django.http import JsonResponse
from django.views import View
from django.contrib.postgres.aggregates import ArrayAgg
from django.db.models import Q
from django.http import JsonResponse
from django.views.generic.detail import BaseDetailView
from django.views.generic.list import BaseListView
from django.forms.models import model_to_dict
from ...models import FilmWork, GenreFilmWork, PersonFilmWork
from django.db.models import Prefetch

def api(request):
    return HttpResponse("My best API")


class MoviesApiMixin:
    model = FilmWork
    http_method_names = ['get']

    def get_queryset(self):
        return self.model.objects.all()
        # return self.model.objects.prefetch_related('genres', 'persons').all()
        # return (self.model.objects.prefetch_related(
        #     Prefetch('genres', queryset=GenreFilmWork.objects.select_related('genre')),
        #     Prefetch('persons', queryset=PersonFilmWork.objects.select_related('person')))
        #         .all())


    def render_to_response(self, context, **response_kwargs):
        return JsonResponse(context)


class MoviesApiObjectMixin:
    def get_field_of_person(self, object, filter_field):
        rows = object.persons.filter(personfilmwork__role=filter_field)
        return [person.full_name for person in rows] if rows.exists() else []

    def get_context_of_object(self, object: FilmWork, **kwargs):
        context = {}
        context['id'] = object.id
        context['title'] = object.title
        context['description'] = object.description
        context['creation_date'] = object.creation_date
        context['rating'] = object.rating
        context['type'] = object.type
        context['genres'] = [_.name for _ in object.genres.all()]
        context['actors'] = self.get_field_of_person(object, "actor")
        context['directors'] = self.get_field_of_person(object, "director")
        context['producers'] = self.get_field_of_person(object, "producer")
        return context


class MoviesListApi(MoviesApiMixin, MoviesApiObjectMixin, BaseListView):
    paginate_by = 50

    def get_context_data(self, *args, object_list=None, **kwargs):
        queryset = self.get_queryset()
        paginator, page, queryset, is_paginated = self.paginate_queryset(queryset, self.paginate_by)
        context = {
            'count': paginator.count,
            'total_pages': paginator.num_pages,
            'prev': page.previous_page_number() if page.has_previous() else None,
            'next': page.next_page_number() if page.has_next() else None,
            'results': [self.get_context_of_object(_) for _ in queryset],
        }
        return context


class MoviesDetailApi(MoviesApiMixin, MoviesApiObjectMixin, BaseDetailView):

    def get_context_data(self, object: FilmWork, **kwargs):
        return self.get_context_of_object(object, **kwargs)

