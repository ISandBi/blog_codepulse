"""Todas las reglas que cambian publicaciones. Las vistas no modifican modelos directamente."""
from django.db import transaction
from django.utils import timezone

from apps.errores import ReglaDeNegocio
from apps.menciones.services import registrar

from .models import Estado, Publicacion, Revision


def _exigir_edicion(publicacion, usuario):
    if publicacion.autor_id != usuario.pk or not usuario.puede_publicar:
        raise ReglaDeNegocio("No puedes editar esta publicación.")
    if publicacion.eliminada_en:
        raise ReglaDeNegocio("Esta publicación fue eliminada.")


def _publicar(revision, admin):
    ahora = timezone.now()
    revision.estado = Estado.PUBLICADA
    revision.revisada_por = admin
    revision.resuelta_en = ahora
    revision.save()
    publicacion = revision.publicacion
    publicacion.revision_publicada = revision
    publicacion.publicada_en = publicacion.publicada_en or ahora
    publicacion.save()


@transaction.atomic
def guardar(*, usuario, titulo, contenido, enviar, publicacion=None):
    """Guarda un texto. Con enviar=True va a revisión, o se publica si es de un admin."""
    if publicacion is None:
        if not usuario.puede_publicar:
            raise ReglaDeNegocio("Aún no tienes permiso para publicar.")
        publicacion = Publicacion.objects.create(autor=usuario)
    else:
        publicacion = Publicacion.objects.select_for_update().get(pk=publicacion.pk)
        _exigir_edicion(publicacion, usuario)

    revision = publicacion.revisiones.filter(estado__in=Revision.ABIERTAS).first()
    if revision and revision.estado == Estado.PENDIENTE:
        raise ReglaDeNegocio("El texto está en revisión. Retíralo antes de editarlo.")
    if revision is None:
        revision = Revision(publicacion=publicacion, version=0)

    revision.titulo = titulo
    revision.contenido = contenido
    revision.version += 1
    revision.modificada_en = timezone.now()

    if enviar and usuario.es_admin:
        _publicar(revision, usuario)
    else:
        revision.estado = Estado.PENDIENTE if enviar else Estado.BORRADOR
        revision.save()
        publicacion.save()  # actualiza modificada_en
    registrar(emisor=usuario, texto=contenido, revision=revision)
    return publicacion


def retirar(*, publicacion, usuario):
    _exigir_edicion(publicacion, usuario)
    cambiadas = publicacion.revisiones.filter(estado=Estado.PENDIENTE).update(estado=Estado.BORRADOR)
    if not cambiadas:
        raise ReglaDeNegocio("No hay ningún envío pendiente.")


def retirar_pendientes_de(usuario):
    Revision.objects.filter(publicacion__autor=usuario, estado=Estado.PENDIENTE).update(estado=Estado.BORRADOR)


@transaction.atomic
def resolver(*, revision, admin, aprobar, version, comentario=""):
    if not admin.es_admin:
        raise ReglaDeNegocio("Solo un administrador puede revisar.")
    revision = Revision.objects.select_for_update().select_related("publicacion__autor").get(pk=revision.pk)
    if (
        revision.estado != Estado.PENDIENTE
        or revision.version != version
        or revision.publicacion.eliminada_en
    ):
        raise ReglaDeNegocio("Este envío cambió o ya se resolvió. Revisa la lista actualizada.")
    revision.comentario = comentario
    if aprobar:
        if not revision.publicacion.autor.puede_publicar:
            raise ReglaDeNegocio("El autor ya no tiene permiso para publicar.")
        _publicar(revision, admin)
    else:
        revision.estado = Estado.RECHAZADA
        revision.revisada_por = admin
        revision.resuelta_en = timezone.now()
        revision.save()


def cambiar_eliminada(*, publicacion, admin, eliminada):
    """Borrado lógico: se oculta y se puede restaurar."""
    if not admin.es_admin:
        raise ReglaDeNegocio("Solo un administrador puede eliminar.")
    publicacion.eliminada_en = timezone.now() if eliminada else None
    publicacion.save(update_fields=["eliminada_en", "modificada_en"])
