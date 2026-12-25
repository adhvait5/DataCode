from django.urls import path

from . import views

urlpatterns = [
    path("csrf/", views.csrf),
    path("submissions/", views.create),
    path("submissions/<uuid:pk>/", views.detail),
    path("progress/", views.progress),
]
