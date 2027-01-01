"""Envía los correos sin hacer esperar a quien usa el sitio.

Es un grupo de hilos dentro del proceso: si el servidor se reinicia se pierden los
pendientes, y la persona puede volver a pedir su enlace.
"""
import logging
from concurrent.futures import Future, ThreadPoolExecutor

from django.conf import settings
from django.core.mail import send_mail

_hilos = ThreadPoolExecutor(max_workers=2, thread_name_prefix="correo")


def _enviar(asunto, cuerpo, destinatarios):
    try:
        send_mail(asunto, cuerpo, settings.DEFAULT_FROM_EMAIL, destinatarios)
    except Exception:
        logging.getLogger("django.request").exception("No se pudo enviar un correo")
        return False
    return True


def enviar_correo(asunto, cuerpo, destinatarios):
    """Devuelve un Future con True si se envió."""
    if settings.CORREO_EN_SEGUNDO_PLANO:
        return _hilos.submit(_enviar, asunto, cuerpo, destinatarios)
    hecho = Future()
    hecho.set_result(_enviar(asunto, cuerpo, destinatarios))
    return hecho
