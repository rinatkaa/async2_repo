from django.urls import path

# from movies.api.v1 import views
from . import views
from .views import MoviesListApi, MoviesDetailApi

urlpatterns = [
    # path('movies/', views.api),
    path('movies/', MoviesListApi.as_view()),
    path('movies/<uuid:pk>/', MoviesDetailApi.as_view()),
]
