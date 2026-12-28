from django.conf import settings
from django.db import models
from django.db.models import Q


class SolicitudAutor(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        APROBADA = "aprobada", "Aprobada"
        RECHAZADA = "rechazada", "Rechazada"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="solicitudes")
    motivo = models.TextField("¿Por qué quieres publicar?", max_length=1000)
    tipo_contenido = models.CharField("¿Qué quieres compartir?", max_length=200)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PENDIENTE)
    creada_en = models.DateTimeField(auto_now_add=True)
    revisada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    resuelta_en = models.DateTimeField(null=True, blank=True)
    comentario = models.CharField("comentario", max_length=500, blank=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["usuario"], condition=Q(estado="pendiente"), name="una_solicitud_pendiente_por_usuario"
            )
        ]
