from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("", include("apps.publicaciones.urls")),
    path("cuenta/", include("apps.usuarios.urls")),
    path("ser-autor/", include("apps.solicitudes.urls")),
    path("panel/", include("apps.panel.urls")),
    path("grupos/", include("apps.grupos.urls")),
    path("verificacion/", include("apps.verificacion.urls")),
    path("moderacion/", include("apps.moderacion.urls")),
    path("explorar/", include("apps.explorar.urls")),
    # Solo para superusuarios: restablecer contraseñas.
    path("django-admin/", admin.site.urls),
]
