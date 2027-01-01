from django.conf import settings
from django.core.cache import cache
from django.shortcuts import render


class IPDelProxy:
    """Detrás de un proxy de confianza, la IP real es la última que este añadió."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        reenviada = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if settings.DETRAS_DE_PROXY and reenviada:
            request.META["REMOTE_ADDR"] = reenviada.split(",")[-1].strip()
        return self.get_response(request)


# vista: (máximo de envíos, segundos, exige cuenta confirmada)
LIMITES = {
    "grupos:detalle": (10, 3600, True),
    "grupos:discusion": (30, 600, True),
    "grupos:nuevo": (5, 86400, True),
    "grupos:unirse": (20, 3600, True),
    "publicaciones:escribir": (10, 3600, True),
    "publicaciones:editar": (60, 3600, True),
    "moderacion:reportar": (20, 3600, True),
    "moderacion:foto_perfil": (10, 3600, False),
    "moderacion:foto_grupo": (10, 3600, True),
    "solicitudes:ser_autor": (5, 86400, True),
    "verificacion:solicitar": (5, 86400, True),
    "usuarios:recuperar": (5, 3600, False),
    "usuarios:solicitar_confirmacion": (3, 3600, False),
}


class LimitesDeUso:
    """Un solo lugar para frenar envíos repetidos y cuentas sin confirmar."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        regla = LIMITES.get(request.resolver_match.view_name)
        if request.method != "POST" or regla is None:
            return None
        maximo, segundos, exige_confirmada = regla
        usuario = request.user
        if usuario.is_authenticated:
            if exige_confirmada and not usuario.correo_verificado and not usuario.es_admin:
                return render(request, "usuarios/falta_confirmar.html", status=403)
            if usuario.es_admin:
                return None
            quien = usuario.pk
        else:
            quien = request.META.get("REMOTE_ADDR", "")
        clave = f"limite:{request.resolver_match.view_name}:{quien}"
        cache.add(clave, 0, segundos)
        if cache.incr(clave) > maximo:
            return render(request, "429.html", status=429)
        return None


class PoliticaDeContenido:
    """Solo se cargan recursos propios: limita el daño de un posible XSS."""

    POLITICA = (
        "default-src 'self'; object-src 'none'; base-uri 'self'; "
        "form-action 'self'; frame-ancestors 'none'"
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("Content-Security-Policy", self.POLITICA)
        return response
