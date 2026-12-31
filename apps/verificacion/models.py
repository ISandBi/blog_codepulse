from django.conf import settings
from django.db import models
from django.db.models import Q


class SolicitudVerificacion(models.Model):
    """Cada fila es parte del historial: no se sobrescriben las decisiones."""

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        APROBADA = "aprobada", "Aprobada"
        RECHAZADA = "rechazada", "Rechazada"
        REVOCADA = "revocada", "Revocada"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="verificaciones")
    motivo = models.TextField("¿Por qué pides la verificación?", max_length=600)
    descripcion = models.TextField("¿Qué haces en la comunidad?", max_length=600)
    adicional = models.TextField("Información adicional (opcional)", max_length=600, blank=True)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PENDIENTE)
    creada_en = models.DateTimeField(auto_now_add=True)
    revisada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    resuelta_en = models.DateTimeField(null=True, blank=True)
    comentario = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(fields=["usuario"], condition=Q(estado="pendiente"), name="una_verificacion_pendiente")
        ]
