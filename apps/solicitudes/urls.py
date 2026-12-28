from django.urls import path

from . import views

app_name = "solicitudes"
urlpatterns = [path("", views.ser_autor, name="ser_autor")]
