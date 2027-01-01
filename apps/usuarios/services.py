from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.errores import ReglaDeNegocio
from apps.notificaciones.services import avisar

from .models import Identificador, Rol, Usuario, reservar_identificador


def registrar(*, email, nombre, password, alias="", fecha_nacimiento=None):
    """Registro abierto y gratuito. Toda cuenta nueva empieza como lector."""
    try:
        with transaction.atomic():
            usuario = Usuario.objects.create_user(email=email, nombre=nombre, password=password, alias=alias, fecha_nacimiento=fecha_nacimiento,
                correo_verificado=False, confirmacion_solicitada_en=timezone.now(),
                acepto_privacidad_en=timezone.now(),
            )
    except IntegrityError:
        raise ReglaDeNegocio("Ese correo o nombre de usuario ya está en uso.") from None
    return usuario


def _exigir_otro_admin(usuario):
    otros = Usuario.objects.select_for_update().filter(rol=Rol.ADMIN, is_active=True)
    if not list(otros.exclude(pk=usuario.pk)):
        raise ReglaDeNegocio("Debe quedar al menos un administrador activo.")


@transaction.atomic
def cambiar_rol(*, usuario, rol, admin):
    from apps.publicaciones.services import retirar_pendientes_de
    from apps.solicitudes.services import cerrar_pendientes_de

    if rol not in Rol.values:
        raise ReglaDeNegocio("Rol desconocido.")
    if usuario.es_admin and rol != Rol.ADMIN:
        _exigir_otro_admin(usuario)
        usuario.is_staff = usuario.is_superuser = False
    usuario.rol = rol
    usuario.save(update_fields=["rol", "is_staff", "is_superuser"])
    if rol == Rol.LECTOR:
        retirar_pendientes_de(usuario)
    else:
        cerrar_pendientes_de(usuario, admin=admin)


@transaction.atomic
def cambiar_estado_de_cuenta(*, usuario, activo, admin):
    if usuario.pk == admin.pk and not activo:
        raise ReglaDeNegocio("No puedes desactivar tu propia cuenta.")
    if usuario.es_admin and not activo:
        _exigir_otro_admin(usuario)
    usuario.is_active = activo
    usuario.save(update_fields=["is_active"])


@transaction.atomic
def elegir_alias(*, usuario, alias):
    """Solo para cuentas cuyo nombre de usuario se asignó automáticamente."""
    if usuario.alias_fijado:
        raise ReglaDeNegocio("Tu nombre de usuario ya no se puede cambiar.")
    if alias != usuario.alias:
        try:
            reservar_identificador(alias)
        except IntegrityError:
            raise ReglaDeNegocio("Ese nombre ya está en uso.") from None
        Identificador.objects.filter(nombre=usuario.alias).delete()
        usuario.alias = alias
    usuario.alias_fijado = True
    usuario.save(update_fields=["alias", "alias_fijado"])


def _heredar_grupos(usuario):
    """Cada grupo propio pasa a un moderador (o al integrante más antiguo); vacío, se archiva."""
    from apps.grupos.models import Membresia

    Rol_ = Membresia.Rol
    for propia in usuario.membresias.filter(rol=Rol_.PROPIETARIO).select_related("grupo"):
        otros = propia.grupo.membresias.exclude(pk=propia.pk).filter(usuario__is_active=True)
        heredero = otros.filter(rol=Rol_.MODERADOR).first() or otros.first()
        grupo = propia.grupo
        propia.delete()
        if heredero:
            heredero.rol = Rol_.PROPIETARIO
            heredero.save(update_fields=["rol"])
        else:
            grupo.activo = False
            grupo.save(update_fields=["activo"])


@transaction.atomic
def eliminar_cuenta(usuario):
    """Borra los datos personales. Lo ya publicado queda firmado como «Cuenta eliminada»."""
    from axes.models import AccessAttempt, AccessLog

    from apps.menciones.models import Mencion
    from apps.moderacion.services import borrar_fotos_de
    from apps.publicaciones.models import Publicacion, Revision

    if usuario.es_admin:
        _exigir_otro_admin(usuario)
    correo = usuario.email
    _heredar_grupos(usuario)
    borrar_fotos_de(usuario)
    usuario.membresias.all().delete()
    usuario.solicitudes_ingreso.all().delete()
    usuario.solicitudes.all().delete()
    usuario.verificaciones.all().delete()
    Mencion.objects.filter(usuario=usuario).delete()
    # Borradores y textos sin aprobar nunca fueron públicos.
    Revision.objects.filter(publicacion__autor=usuario).exclude(estado="publicada").delete()
    Publicacion.objects.filter(autor=usuario, revision_publicada__isnull=True).delete()
    AccessAttempt.objects.filter(username=correo).delete()
    AccessLog.objects.filter(username=correo).delete()

    # El antiguo @alias queda reservado para que nadie suplante a la persona.
    alias = f"eliminada-{usuario.pk}"
    reservar_identificador(alias)
    usuario.alias, usuario.alias_fijado = alias, True
    usuario.nombre = "Cuenta eliminada"
    usuario.email = f"eliminada-{usuario.pk}@eliminada.invalid"
    usuario.fecha_nacimiento = None
    usuario.confirmacion_solicitada_en = None
    usuario.foto = None
    usuario.rol = Rol.LECTOR
    usuario.verificado = usuario.es_moderador = usuario.is_staff = usuario.is_superuser = usuario.is_active = False
    usuario.last_login = None
    usuario.set_unusable_password()
    usuario.save()
    usuario.groups.clear()
    usuario.user_permissions.clear()


def cambiar_moderador(*, usuario, admin, es_moderador):
    if not admin.es_admin:
        raise ReglaDeNegocio("Solo un administrador nombra moderadores.")
    usuario.es_moderador = es_moderador
    usuario.save(update_fields=["es_moderador"])
    texto = "Ahora eres moderador de la plataforma." if es_moderador else "Ya no eres moderador de la plataforma."
    avisar([usuario], texto, "usuarios:perfil")


def solicitar_confirmacion(usuario):
    if usuario.correo_verificado:
        raise ReglaDeNegocio("Tu cuenta ya está confirmada.")
    if usuario.confirmacion_solicitada_en:
        raise ReglaDeNegocio("Ya enviaste la solicitud. Un administrador la revisará.")
    usuario.confirmacion_solicitada_en = timezone.now()
    usuario.save(update_fields=["confirmacion_solicitada_en"])


@transaction.atomic
def resolver_confirmacion(*, usuario, admin, aprobar):
    if not admin.es_admin:
        raise ReglaDeNegocio("Solo un administrador confirma cuentas.")
    cambiadas = Usuario.objects.filter(
        pk=usuario.pk, correo_verificado=False, confirmacion_solicitada_en__isnull=False
    ).update(correo_verificado=aprobar, confirmacion_solicitada_en=None)
    if not cambiadas:
        raise ReglaDeNegocio("Esta solicitud ya se resolvió.")
    texto = "Tu cuenta fue confirmada. Ya puedes participar." if aprobar else "No se confirmó tu cuenta. Revisa tus datos y vuelve a enviar la solicitud."
    avisar([usuario], texto, "usuarios:perfil")
