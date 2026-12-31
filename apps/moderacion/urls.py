from django.urls import path

from . import views

app_name = "moderacion"
urlpatterns = [
    path("foto/<int:pk>/", views.ver_foto, name="foto"),
    path("mi-foto/", views.foto_perfil, name="foto_perfil"),
    path("grupo/<slug:slug>/foto/", views.foto_grupo, name="foto_grupo"),
    path("reportar/<str:tipo>/<int:pk>/", views.reportar, name="reportar"),
]
