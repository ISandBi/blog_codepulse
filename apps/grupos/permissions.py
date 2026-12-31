"""Quién puede hacer qué dentro de un grupo. Todas las vistas y servicios preguntan aquí."""
from .models import Membresia


def membresia(usuario, grupo):
    return Membresia.objects.filter(usuario=usuario, grupo=grupo).first()


def puede_ver_contenido(usuario, grupo):
    if usuario.es_admin:
        return True
    return grupo.activo and (not grupo.es_privado or membresia(usuario, grupo) is not None)


def puede_participar(usuario, grupo):
    return grupo.activo and membresia(usuario, grupo) is not None


def puede_moderar(usuario, grupo):
    if usuario.es_admin:
        return True
    propia = membresia(usuario, grupo)
    return grupo.activo and propia is not None and propia.modera


def puede_administrar(usuario, grupo):
    """Nombrar moderadores y archivar: propietario o administrador global."""
    if usuario.es_admin:
        return True
    propia = membresia(usuario, grupo)
    return propia is not None and propia.rol == Membresia.Rol.PROPIETARIO
