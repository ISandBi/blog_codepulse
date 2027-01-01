from django.contrib import admin
from django.urls import include, path

from apps.operacion.views import cambios, salud
from apps.usuarios.views import privacidad

urlpatterns = [
    path("", include("apps.publicaciones.urls")),
    path("cambios/", cambios, name="cambios"),
    path("salud/", salud, name="salud"),
    path("privacidad/", privacidad, name="privacidad"),
    path("cuenta/", include("apps.usuarios.urls")),
    path("ser-autor/", include("apps.solicitudes.urls")),
    path("panel/", include("apps.panel.urls")),
    path("grupos/", include("apps.grupos.urls")),
    path("verificacion/", include("apps.verificacion.urls")),
    path("moderacion/", include("apps.moderacion.urls")),
    path("avisos/", include("apps.notificaciones.urls")),
    path("explorar/", include("apps.explorar.urls")),
    # Solo para superusuarios: restablecer contraseñas.
    path("django-admin/", admin.site.urls),
]
