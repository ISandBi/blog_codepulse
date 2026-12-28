from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("", include("apps.publicaciones.urls")),
    path("cuenta/", include("apps.usuarios.urls")),
    path("ser-autor/", include("apps.solicitudes.urls")),
    path("panel/", include("apps.panel.urls")),
    # Solo para superusuarios: restablecer contraseñas.
    path("django-admin/", admin.site.urls),
]
