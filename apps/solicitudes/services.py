from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.errores import ReglaDeNegocio
from apps.notificaciones.services import avisar
from apps.usuarios.models import Rol, Usuario

from .models import SolicitudAutor

Estado = SolicitudAutor.Estado


def solicitar(*, usuario, motivo, tipo_contenido):
    if not usuario.es_lector:
        raise ReglaDeNegocio("Tu cuenta ya puede publicar.")
    try:
        with transaction.atomic():
            return SolicitudAutor.objects.create(usuario=usuario, motivo=motivo, tipo_contenido=tipo_contenido)
    except IntegrityError:
        raise ReglaDeNegocio("Ya tienes una solicitud pendiente.") from None


@transaction.atomic
def resolver(*, solicitud, admin, aprobar, comentario=""):
    if not admin.es_admin:
        raise ReglaDeNegocio("Solo un administrador puede resolver solicitudes.")
    # Solo se actualiza si sigue pendiente: dos admins no pueden resolverla a la vez.
    cambiadas = SolicitudAutor.objects.filter(pk=solicitud.pk, estado=Estado.PENDIENTE).update(
        estado=Estado.APROBADA if aprobar else Estado.RECHAZADA,
        revisada_por=admin,
        resuelta_en=timezone.now(),
        comentario=comentario,
    )
    if not cambiadas:
        raise ReglaDeNegocio("Esta solicitud ya se resolvió.")
    if aprobar:
        Usuario.objects.filter(pk=solicitud.usuario_id, rol=Rol.LECTOR).update(rol=Rol.AUTOR)
    avisar([solicitud.usuario], "Ya puedes publicar." if aprobar else "Tu solicitud para ser autor no fue aprobada.", "solicitudes:ser_autor")


def cerrar_pendientes_de(usuario, *, admin):
    """Si el rol se concede a mano, la solicitud abierta queda aprobada."""
    SolicitudAutor.objects.filter(usuario=usuario, estado=Estado.PENDIENTE).update(
        estado=Estado.APROBADA, revisada_por=admin, resuelta_en=timezone.now()
    )
