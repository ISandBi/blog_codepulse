from apps.moderacion.models import Foto, Reporte
from apps.publicaciones.selectors import revisiones_pendientes
from apps.solicitudes.models import SolicitudAutor
from apps.verificacion.models import SolicitudVerificacion


def pendientes(request):
    """Contadores del panel; solo se calculan para administradores."""
    usuario = getattr(request, "user", None)
    if not (usuario and usuario.is_authenticated and usuario.es_admin):
        return {}
    textos = revisiones_pendientes().count()
    permisos = SolicitudAutor.objects.filter(estado=SolicitudAutor.Estado.PENDIENTE).count()
    verificaciones = SolicitudVerificacion.objects.filter(estado="pendiente").count()
    fotos = Foto.objects.filter(estado="pendiente").count()
    reportes = Reporte.objects.filter(estado="pendiente").count()
    return {
        "fotos_pendientes": fotos,
        "reportes_pendientes": reportes,
        "textos_pendientes": textos,
        "permisos_pendientes": permisos,
        "verificaciones_pendientes": verificaciones,
        "total_pendientes": textos + permisos + verificaciones + fotos + reportes,
    }
