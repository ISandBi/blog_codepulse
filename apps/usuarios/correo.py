"""Confirmación del correo mediante un enlace firmado."""
from django.core import signing
from django.template.loader import render_to_string
from django.urls import reverse

from .models import Usuario
from .segundo_plano import enviar_correo

SAL = "verificar-correo"
VIGENCIA = 60 * 60 * 24 * 3


def enviar_verificacion(request, usuario):
    """Devuelve False si se sabe que el correo falló; la cuenta se conserva."""
    token = signing.dumps({"u": usuario.pk, "e": usuario.email}, salt=SAL)
    enlace = request.build_absolute_uri(reverse("usuarios:confirmar", args=[token]))
    cuerpo = render_to_string("usuarios/correo_verificar.txt", {"usuario": usuario, "enlace": enlace})
    envio = enviar_correo("Confirma tu correo en CodePulse", cuerpo, [usuario.email])
    # En segundo plano todavía no se sabe el resultado: se asume que saldrá.
    return envio.result() if envio.done() else True


def confirmar(token):
    try:
        datos = signing.loads(token, salt=SAL, max_age=VIGENCIA)
    except signing.BadSignature:
        return False
    return bool(Usuario.objects.filter(pk=datos["u"], email=datos["e"], is_active=True).update(correo_verificado=True))
