from django.urls import path

from . import views

app_name = "grupos"
urlpatterns = [
    path("", views.lista, name="lista"),
    path("nuevo/", views.nuevo, name="nuevo"),
    path("discusion/<int:pk>/", views.discusion, name="discusion"),
    path("discusion/<int:pk>/eliminar/", views.ocultar_discusion, name="ocultar_discusion"),
    path("respuesta/<int:pk>/eliminar/", views.ocultar_respuesta, name="ocultar_respuesta"),
    path("ingreso/<int:pk>/", views.resolver_ingreso, name="ingreso"),
    path("miembro/<int:pk>/", views.miembro, name="miembro"),
    path("<slug:slug>/", views.detalle, name="detalle"),
    path("<slug:slug>/unirse/", views.unirse, name="unirse"),
    path("<slug:slug>/abandonar/", views.abandonar, name="abandonar"),
    path("<slug:slug>/archivar/", views.archivar, name="archivar"),
]
