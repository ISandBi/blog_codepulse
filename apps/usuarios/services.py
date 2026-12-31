from django.db import IntegrityError, transaction

from apps.errores import ReglaDeNegocio

from .models import Identificador, Rol, Usuario, reservar_identificador


def registrar(*, email, nombre, password, alias="", fecha_nacimiento=None):
    """Registro abierto y gratuito. Toda cuenta nueva empieza como lector."""
    try:
        with transaction.atomic():
            usuario = Usuario.objects.create_user(email=email, nombre=nombre, password=password, alias=alias, fecha_nacimiento=fecha_nacimiento)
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
