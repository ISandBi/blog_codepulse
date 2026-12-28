from django.urls import path

from . import views

app_name = "panel"
urlpatterns = [
    path("", views.Textos.as_view(), name="textos"),
    path("textos/<int:pk>/", views.ResolverTexto.as_view(), name="resolver_texto"),
    path("permisos/", views.Permisos.as_view(), name="permisos"),
    path("permisos/<int:pk>/", views.ResolverPermiso.as_view(), name="resolver_permiso"),
    path("publicaciones/", views.Publicaciones.as_view(), name="publicaciones"),
    path("publicaciones/<int:pk>/", views.CambiarEliminada.as_view(), name="eliminar"),
    path("usuarios/", views.Usuarios.as_view(), name="usuarios"),
    path("usuarios/<int:pk>/rol/", views.CambiarRol.as_view(), name="rol"),
    path("usuarios/<int:pk>/cuenta/", views.CambiarCuenta.as_view(), name="cuenta"),
    path("invitaciones/", views.Invitaciones.as_view(), name="invitaciones"),
]
