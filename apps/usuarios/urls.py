from django.urls import path

from . import views

app_name = "usuarios"
urlpatterns = [
    path("entrar/", views.Entrar.as_view(), name="entrar"),
    path("salir/", views.Salir.as_view(), name="salir"),
    path("registro/", views.registro, name="registro"),
    path("perfil/", views.perfil, name="perfil"),
    path("u/<slug:alias>/", views.publico, name="publico"),
    path("nacimiento/", views.guardar_nacimiento, name="nacimiento"),
    path("alias/", views.elegir_alias, name="alias"),
    path("contrasena/", views.CambiarPassword.as_view(), name="password"),
]
