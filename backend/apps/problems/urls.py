from django.urls import path

from . import views

base = "problems/<slug:slug>/dataset/"
urlpatterns = [
    path("categories/", views.categories),
    path("problems/", views.problems),
    path("problems/<slug:slug>/", views.detail),
    path(base, views.dataset),
    path(base + "dictionary/", views.dataset, {"section": "dictionary"}),
    path(base + "preview/", views.dataset, {"section": "preview"}),
    path(base + "files/<str:name>/", views.dataset, {"section": "files"}),
]
