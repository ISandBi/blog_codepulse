"""Confirmación del correo mediante un enlace firmado."""
import logging

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse

from .models import Usuario

SAL = "verificar-correo"
VIGENCIA = 60 * 60 * 24 * 3


def enviar_verificacion(request, usuario):
    """Devuelve False si el servidor de correo falla; la cuenta se conserva."""
    token = signing.dumps({"u": usuario.pk, "e": usuario.email}, salt=SAL)
    enlace = request.build_absolute_uri(reverse("usuarios:confirmar", args=[token]))
    cuerpo = render_to_string("usuarios/correo_verificar.txt", {"usuario": usuario, "enlace": enlace})
    try:
        send_mail("Confirma tu correo en CodePulse", cuerpo, settings.DEFAULT_FROM_EMAIL, [usuario.email])
    except OSError:
        logging.getLogger("django.request").exception("No se pudo enviar el correo de verificación")
        return False
    return True


def confirmar(token):
    try:
        datos = signing.loads(token, salt=SAL, max_age=VIGENCIA)
    except signing.BadSignature:
        return False
    return bool(Usuario.objects.filter(pk=datos["u"], email=datos["e"], is_active=True).update(correo_verificado=True))
