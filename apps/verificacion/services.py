from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.errores import ReglaDeNegocio
from apps.notificaciones.services import avisar
from apps.usuarios.models import Usuario

from .models import SolicitudVerificacion

Estado = SolicitudVerificacion.Estado


def solicitar(*, usuario, motivo, descripcion, adicional=""):
    if usuario.verificado:
        raise ReglaDeNegocio("Tu perfil ya está verificado.")
    try:
        with transaction.atomic():
            return SolicitudVerificacion.objects.create(
                usuario=usuario, motivo=motivo, descripcion=descripcion, adicional=adicional
            )
    except IntegrityError:
        raise ReglaDeNegocio("Ya tienes una solicitud pendiente.") from None


@transaction.atomic
def resolver(*, solicitud, admin, aprobar, comentario=""):
    if not admin.es_admin:
        raise ReglaDeNegocio("Solo un administrador puede verificar perfiles.")
    cambiadas = SolicitudVerificacion.objects.filter(pk=solicitud.pk, estado=Estado.PENDIENTE).update(
        estado=Estado.APROBADA if aprobar else Estado.RECHAZADA,
        revisada_por=admin,
        resuelta_en=timezone.now(),
        comentario=comentario,
    )
    if not cambiadas:
        raise ReglaDeNegocio("Esta solicitud ya se resolvió.")
    if aprobar:
        Usuario.objects.filter(pk=solicitud.usuario_id).update(verificado=True)
    avisar([solicitud.usuario], "Tu perfil fue verificado." if aprobar else "Tu solicitud de verificación no fue aprobada.", "verificacion:solicitar")


@transaction.atomic
def revocar(*, usuario, admin, comentario=""):
    if not admin.es_admin:
        raise ReglaDeNegocio("Solo un administrador puede retirar la verificación.")
    if not Usuario.objects.filter(pk=usuario.pk, verificado=True).update(verificado=False):
        raise ReglaDeNegocio("Ese perfil no está verificado.")
    SolicitudVerificacion.objects.create(
        usuario=usuario, motivo="Verificación retirada", descripcion="", estado=Estado.REVOCADA,
        revisada_por=admin, resuelta_en=timezone.now(), comentario=comentario,
    )
