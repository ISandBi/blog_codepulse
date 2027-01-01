from apps.moderacion.models import Foto, Reporte
from apps.publicaciones.selectors import revisiones_pendientes
from apps.solicitudes.models import SolicitudAutor
from apps.usuarios.models import Usuario
from apps.verificacion.models import SolicitudVerificacion


def pendientes(request):
    """Contadores del panel, según lo que cada persona puede revisar."""
    usuario = getattr(request, "user", None)
    if not (usuario and usuario.is_authenticated and usuario.puede_moderar_plataforma):
        return {}
    datos = {
        "fotos_pendientes": Foto.objects.filter(estado="pendiente").count(),
        "reportes_pendientes": Reporte.objects.filter(estado="pendiente").count(),
    }
    if usuario.es_admin:
        datos["textos_pendientes"] = revisiones_pendientes().count()
        datos["permisos_pendientes"] = SolicitudAutor.objects.filter(estado=SolicitudAutor.Estado.PENDIENTE).count()
        datos["cuentas_pendientes"] = Usuario.objects.filter(
            correo_verificado=False, confirmacion_solicitada_en__isnull=False, is_active=True
        ).count()
        datos["verificaciones_pendientes"] = SolicitudVerificacion.objects.filter(estado="pendiente").count()
    datos["total_pendientes"] = sum(datos.values())
    return datos
