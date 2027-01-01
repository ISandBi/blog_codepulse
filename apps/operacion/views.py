from django.contrib.auth.decorators import login_not_required
from django.core.cache import cache
from django.db import connection
from django.http import HttpResponse, JsonResponse

from .cambios import version


@login_not_required
def salud(request):
    """Para el monitor externo: responde 200 solo si la base de datos y la caché funcionan."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        cache.set("salud", 1, 10)
        if cache.get("salud") != 1:
            raise RuntimeError("La caché no responde")
    except Exception:
        return HttpResponse("error", status=503, content_type="text/plain")
    return HttpResponse("ok", content_type="text/plain")


def cambios(request):
    respuesta = JsonResponse({"v": version()})
    respuesta["Cache-Control"] = "no-store"
    return respuesta
