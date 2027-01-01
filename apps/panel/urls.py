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
    path("usuarios/<int:pk>/moderador/", views.CambiarModerador.as_view(), name="moderador"),
    path("cuentas/", views.Cuentas.as_view(), name="cuentas"),
    path("cuentas/<int:pk>/", views.ResolverConfirmacion.as_view(), name="resolver_confirmacion"),
    path("fotos/", views.Fotos.as_view(), name="fotos"),
    path("fotos/<int:pk>/", views.ResolverFoto.as_view(), name="resolver_foto"),
    path("reportes/", views.Reportes.as_view(), name="reportes"),
    path("reportes/<int:pk>/", views.ResolverReporte.as_view(), name="resolver_reporte"),
    path("verificaciones/", views.Verificaciones.as_view(), name="verificaciones"),
    path("verificaciones/<int:pk>/", views.ResolverVerificacion.as_view(), name="resolver_verificacion"),
    path("verificaciones/<int:pk>/retirar/", views.RevocarVerificacion.as_view(), name="revocar"),
]
