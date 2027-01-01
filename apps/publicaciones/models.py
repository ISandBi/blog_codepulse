from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.texto import normalizar


class Estado(models.TextChoices):
    BORRADOR = "borrador", "Borrador"
    PENDIENTE = "pendiente", "Pendiente de revisión"
    PUBLICADA = "publicada", "Publicada"
    RECHAZADA = "rechazada", "Rechazada"


class Publicacion(models.Model):
    """La identidad de un texto. Lo que dice vive en sus revisiones."""

    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="publicaciones")
    revision_publicada = models.ForeignKey(
        "Revision", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    creada_en = models.DateTimeField(auto_now_add=True)
    modificada_en = models.DateTimeField(auto_now=True)
    publicada_en = models.DateTimeField(null=True, blank=True)
    eliminada_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-modificada_en"]
        indexes = [
            # La portada pide siempre lo publicado más reciente.
            models.Index(
                fields=["-publicada_en"],
                condition=Q(eliminada_en__isnull=True, revision_publicada__isnull=False),
                name="publicadas_recientes",
            )
        ]

    def __str__(self):
        return f"Publicación {self.pk}"

    @property
    def ultima_revision(self):
        # Usa la caché de prefetch_related("revisiones"), ordenadas de nueva a vieja.
        revisiones = list(self.revisiones.all())
        return revisiones[0] if revisiones else None


class Revision(models.Model):
    ABIERTAS = [Estado.BORRADOR, Estado.PENDIENTE]

    publicacion = models.ForeignKey(Publicacion, on_delete=models.CASCADE, related_name="revisiones")
    titulo = models.CharField("título", max_length=120)
    contenido = models.TextField(max_length=20000)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.BORRADOR)
    # Sube con cada guardado: impide aprobar un texto distinto al que se leyó.
    version = models.PositiveIntegerField(default=1)
    revisada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    comentario = models.CharField("comentario de revisión", max_length=500, blank=True)
    creada_en = models.DateTimeField(auto_now_add=True)
    modificada_en = models.DateTimeField(default=timezone.now)
    resuelta_en = models.DateTimeField(null=True, blank=True)
    busqueda = models.TextField(editable=False, blank=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["publicacion"],
                condition=Q(estado__in=["borrador", "pendiente"]),
                name="una_revision_abierta_por_publicacion",
            )
        ]

    def save(self, *args, **kwargs):
        self.busqueda = normalizar(self.titulo, self.contenido)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.titulo
