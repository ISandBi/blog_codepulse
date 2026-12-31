from django.urls import path

from . import views

app_name = "explorar"
urlpatterns = [
    path("", views.explorar, name="inicio"),
    path("sugerencias/", views.sugerencias, name="sugerencias"),
]
