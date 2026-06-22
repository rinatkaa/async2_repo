from __future__ import annotations

import uuid
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _


class StateModel(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1)
    last_film_id = models.UUIDField(
        null=True,
        blank=True,
        help_text="последний id фильма если было исключение. Если пусто, то загрузка прошла успешно")
    started_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="отправная точка даты при перезапуске. Если пусто, то загрузка прошла успешно")
    finished_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="отправная точка даты при перезапуске. Если пусто, то загрузка прошла успешно")
    status = models.BooleanField(default=True)
    failed_ids = models.JSONField(null=True, blank=True, default=dict)

    def get_fail_film_list(self) -> set:
        if not self.failed_ids:
            self.failed_ids = dict()
        if not (fail_films_list := self.failed_ids.get("fail_films_list")):
            self.failed_ids["fail_films_list"] = set()
        else:
            self.failed_ids["fail_films_list"] = set(fail_films_list)
        return self.failed_ids["fail_films_list"]

    def add_fail_film(self, film_id):
        if film_id not in self.get_fail_film_list():
            self.get_fail_film_list().add(film_id)

    # def has
    def remove_film(self, film_id):
        self.get_fail_film_list().remove(film_id)

    def save(
        self, force_insert=False, force_update=False, using=None, update_fields=None
    ):
        if isinstance(self.get_fail_film_list(), set):
            self.failed_ids["fail_films_list"] = list(self.get_fail_film_list())
        super().save()


class TimeStampedMixin(models.Model):
    created = models.DateTimeField(_("created"), auto_now_add=True)
    modified = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class UUIDMixin(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class Genre(UUIDMixin, TimeStampedMixin):
    name = models.CharField(_('genre'), max_length=255)
    description = models.TextField(_('description'), blank=True)

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'content"."genre'
        verbose_name = _('verbose_Genre')
        verbose_name_plural = _('verbose_Genres')
        ordering = ('name',)


class Person(UUIDMixin, TimeStampedMixin):
    full_name = models.CharField(_('name'), max_length=255)

    def __str__(self):
        return self.full_name

    class Meta:
        db_table = 'content"."person'
        verbose_name = _('verbose_Person')
        verbose_name_plural = _('verbose_Persons')


class FilmTypes(models.TextChoices):
    MOVIE = 'movie', _('movie')
    TV_SHOW = 'tv show', _('tv show')


class FilmWork(UUIDMixin, TimeStampedMixin):
    title = models.CharField(_('title'), max_length=255)
    description = models.TextField(_('description'), blank=True)
    creation_date = models.DateField(_('creation_date'), blank=True)
    rating = models.FloatField(
        _('rating'),
        blank=True,
        validators=[
            MinValueValidator(1.0),
            MaxValueValidator(10.0),
        ],
    )
    type = models.CharField(
        _('type'),
        max_length=7,
        choices=FilmTypes.choices,
        default=FilmTypes.MOVIE,
    )
    genres = models.ManyToManyField(
        Genre,
        through='GenreFilmWork',
        verbose_name=_('genres'),
    )
    persons = models.ManyToManyField(Person, through='PersonFilmWork')

    def __str__(self):
        return self.title

    class Meta:
        db_table = 'content"."film_work'
        verbose_name = _('verbose_Film')
        verbose_name_plural = _('verbose_Films')
        ordering = ['-creation_date']
        indexes = [
            models.Index(
                fields=['creation_date', 'rating'],
                name='film_work_creation_rating_idx',
            ),
        ]


class GenreFilmWork(UUIDMixin):
    genre = models.ForeignKey(
        'Genre',
        on_delete=models.CASCADE,
        verbose_name=_('genre'),
    )
    film_work = models.ForeignKey(FilmWork, on_delete=models.CASCADE, related_name='genre_film_work')
    created = models.DateTimeField(_("created"), auto_now_add=True)

    def __str__(self):
        return f"{self.genre.name}_{self.film_work.title}"

    class Meta:
        db_table = 'content"."genre_film_work'
        verbose_name = _('verbose_genre_filework')
        verbose_name_plural = _('verbose_genre_fileworks')
        constraints = [
            models.UniqueConstraint(
                fields=['film_work', 'genre'],
                name='film_work_genre_idx',
            ),
        ]


class Roles(models.TextChoices):
    ACTOR = 'actor', _('actor')
    DIRECTOR = 'director', _('director')
    WRITER = 'writer', _('writer')


class PersonFilmWork(UUIDMixin):
    person = models.ForeignKey(
        'Person',
        on_delete=models.CASCADE,
        verbose_name=_('person'),
    )
    film_work = models.ForeignKey(FilmWork, on_delete=models.CASCADE,  related_name='person_film_work')
    role = models.CharField(
        _('role'),
        max_length=10,
        choices=Roles.choices,
        default=Roles.ACTOR,
    )
    created = models.DateTimeField(_("created"), auto_now_add=True)

    def __str__(self):
        return self.person.full_name

    class Meta:
        db_table = 'content"."person_film_work'
        verbose_name = _('verbose_person_filework')
        verbose_name_plural = _('verbose_person_fileworks')
        constraints = [
            models.UniqueConstraint(
                fields=['film_work', 'person', 'role'],
                name='film_work_person_role_idx',
            ),
        ]
