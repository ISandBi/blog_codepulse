from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.errores import ReglaDeNegocio
from apps.menciones.services import registrar
from apps.usuarios.models import reservar_identificador

from . import permissions
from .models import Discusion, Grupo, Membresia, Respuesta, SolicitudIngreso

Rol = Membresia.Rol


def _exigir(condicion, mensaje="No tienes permiso para hacer eso."):
    if not condicion:
        raise ReglaDeNegocio(mensaje)


@transaction.atomic
def crear(*, usuario, nombre, slug, descripcion, acceso, color):
    _exigir(usuario.puede_publicar, "Solo autores y administradores pueden crear grupos.")
    try:
        reservar_identificador(slug)
    except IntegrityError:
        raise ReglaDeNegocio("Ese identificador ya está en uso.") from None
    grupo = Grupo.objects.create(
        nombre=nombre, slug=slug, descripcion=descripcion, acceso=acceso, color=color, creador=usuario
    )
    Membresia.objects.create(usuario=usuario, grupo=grupo, rol=Rol.PROPIETARIO)
    return grupo


def unirse(*, usuario, grupo):
    """Devuelve True si ya es integrante, False si quedó como solicitud."""
    _exigir(grupo.activo, "Este grupo está archivado.")
    _exigir(permissions.membresia(usuario, grupo) is None, "Ya perteneces a este grupo.")
    try:
        with transaction.atomic():
            if grupo.es_privado:
                SolicitudIngreso.objects.create(usuario=usuario, grupo=grupo)
                return False
            Membresia.objects.create(usuario=usuario, grupo=grupo)
            return True
    except IntegrityError:
        raise ReglaDeNegocio("Ya tienes una solicitud o pertenencia en este grupo.") from None


def abandonar(*, usuario, grupo):
    propia = permissions.membresia(usuario, grupo)
    _exigir(propia is not None, "No perteneces a este grupo.")
    _exigir(propia.rol != Rol.PROPIETARIO, "Eres el propietario: puedes archivar el grupo, no abandonarlo.")
    propia.delete()


@transaction.atomic
def resolver_ingreso(*, solicitud, revisor, aprobar):
    _exigir(permissions.puede_moderar(revisor, solicitud.grupo))
    cambiadas = SolicitudIngreso.objects.filter(pk=solicitud.pk, estado="pendiente").update(
        estado="aprobada" if aprobar else "rechazada", revisada_por=revisor, resuelta_en=timezone.now()
    )
    _exigir(cambiadas, "Esta solicitud ya se resolvió.")
    if aprobar:
        Membresia.objects.get_or_create(usuario=solicitud.usuario, grupo=solicitud.grupo)


def cambiar_rol(*, miembro, rol, actor):
    _exigir(permissions.puede_administrar(actor, miembro.grupo))
    _exigir(miembro.rol != Rol.PROPIETARIO and rol in (Rol.MODERADOR, Rol.INTEGRANTE))
    miembro.rol = rol
    miembro.save(update_fields=["rol"])


def expulsar(*, miembro, actor):
    _exigir(permissions.puede_moderar(actor, miembro.grupo))
    _exigir(miembro.rol != Rol.PROPIETARIO, "No se puede expulsar al propietario.")
    if miembro.rol == Rol.MODERADOR:
        _exigir(permissions.puede_administrar(actor, miembro.grupo), "Solo el propietario quita moderadores.")
    miembro.delete()


def cambiar_archivado(*, grupo, actor, activo):
    _exigir(permissions.puede_administrar(actor, grupo))
    grupo.activo = activo
    grupo.save(update_fields=["activo"])


@transaction.atomic
def abrir_discusion(*, usuario, grupo, titulo, contenido):
    _exigir(permissions.puede_participar(usuario, grupo), "Únete al grupo para participar.")
    discusion = Discusion.objects.create(grupo=grupo, autor=usuario, titulo=titulo, contenido=contenido)
    registrar(emisor=usuario, texto=contenido, discusion=discusion)
    return discusion


@transaction.atomic
def responder(*, usuario, discusion, contenido):
    _exigir(not discusion.oculta and permissions.puede_participar(usuario, discusion.grupo), "Únete al grupo para participar.")
    respuesta = Respuesta.objects.create(discusion=discusion, autor=usuario, contenido=contenido)
    registrar(emisor=usuario, texto=contenido, respuesta=respuesta)
    discusion.save(update_fields=["modificada_en"])
    return respuesta


def ocultar(*, elemento, actor):
    """Oculta una discusión o respuesta: su autor o quien modera."""
    grupo = elemento.grupo if isinstance(elemento, Discusion) else elemento.discusion.grupo
    propio = elemento.autor_id == actor.pk and permissions.puede_participar(actor, grupo)
    _exigir(propio or permissions.puede_moderar(actor, grupo))
    elemento.oculta = True
    elemento.save(update_fields=["oculta"])
