from django.contrib.auth.views import PasswordResetDoneView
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
    path("recuperar/", views.Recuperar.as_view(), name="recuperar"),
    path("recuperar/enviado/", PasswordResetDoneView.as_view(template_name="usuarios/recuperar_enviado.html"), name="recuperar_enviado"),
    path("restablecer/<uidb64>/<token>/", views.Restablecer.as_view(), name="restablecer"),
    path("confirmar/<str:token>/", views.confirmar_correo, name="confirmar"),
    path("reenviar/", views.reenviar_verificacion, name="reenviar"),
    path("eliminar/", views.eliminar_cuenta, name="eliminar"),
    path("alias/", views.elegir_alias, name="alias"),
    path("contrasena/", views.CambiarPassword.as_view(), name="password"),
]
