from django.db import transaction
from django.utils import timezone

from apps.errores import ReglaDeNegocio

from .models import Invitacion, Rol, Usuario


@transaction.atomic
def registrar_con_invitacion(*, codigo, email, nombre, password):
    usuario = Usuario.objects.create_user(email=email, nombre=nombre, password=password)
    # El UPDATE condicional garantiza que un código sirva una sola vez.
    usadas = Invitacion.objects.filter(
        codigo=codigo, usada_en__isnull=True, expira_en__gt=timezone.now()
    ).update(usada_por=usuario, usada_en=timezone.now())
    if not usadas:
        raise ReglaDeNegocio("El código de invitación no es válido o ya expiró.")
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
