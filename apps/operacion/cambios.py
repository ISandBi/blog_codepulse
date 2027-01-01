"""Un número que sube cada vez que alguien modifica algo.

El navegador lo consulta cada pocos segundos, que es muy barato, y solo vuelve a pedir
la página cuando cambió.
"""
import time

from django.core.cache import cache

CLAVE = "version-del-contenido"


def version():
    valor = cache.get(CLAVE)
    if valor is None:
        cache.add(CLAVE, int(time.time()), None)
        valor = cache.get(CLAVE)
    return valor


def avanzar():
    version()
    try:
        cache.incr(CLAVE)
    except ValueError:  # Se vació la caché justo ahora.
        version()


class MarcarCambios:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        respuesta = self.get_response(request)
        if request.method == "POST" and respuesta.status_code < 400:
            avanzar()
        return respuesta


def contexto(request):
    usuario = getattr(request, "user", None)
    if not (usuario and usuario.is_authenticated):
        return {}
    return {"version_contenido": version(), "es_actualizacion": "X-Actualizacion" in request.headers}
