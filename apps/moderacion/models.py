from django.conf import settings
from django.db import models
from django.db.models import Q


class Foto(models.Model):
    """Una foto de persona o grupo. Solo se muestra a otros cuando un admin la aprueba."""

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente de revisión"
        APROBADA = "aprobada", "Aprobada"
        RECHAZADA = "rechazada", "Rechazada"

    archivo = models.FileField(upload_to="fotos/")
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PENDIENTE)
    subida_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="fotos_subidas")
    para_usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="fotos")
    para_grupo = models.ForeignKey("grupos.Grupo", null=True, blank=True, on_delete=models.CASCADE, related_name="fotos")
    creada_en = models.DateTimeField(auto_now_add=True)
    revisada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    resuelta_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["creada_en"]
        constraints = [
            models.CheckConstraint(
                condition=Q(para_usuario__isnull=True, para_grupo__isnull=False)
                | Q(para_usuario__isnull=False, para_grupo__isnull=True),
                name="foto_con_un_destino",
            )
        ]

    @property
    def destino(self):
        return self.para_usuario or self.para_grupo


class Reporte(models.Model):
    class Tipo(models.TextChoices):
        PUBLICACION = "publicacion", "Publicación"
        DISCUSION = "discusion", "Discusión"
        RESPUESTA = "respuesta", "Respuesta"
        PERSONA = "persona", "Perfil"
        GRUPO = "grupo", "Grupo"

    class Motivo(models.TextChoices):
        IMAGEN = "imagen", "Imagen inapropiada o explícita"
        LENGUAJE = "lenguaje", "Groserías o insultos"
        ACOSO = "acoso", "Acoso o amenazas"
        SPAM = "spam", "Spam o engaño"
        OTRO = "otro", "Otro"

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        ATENDIDO = "atendido", "Atendido"
        DESCARTADO = "descartado", "Descartado"

    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reportes")
    tipo = models.CharField(max_length=12, choices=Tipo.choices)
    objeto_id = models.PositiveBigIntegerField()
    motivo = models.CharField(max_length=10, choices=Motivo.choices)
    detalle = models.CharField("detalles (opcional)", max_length=300, blank=True)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PENDIENTE)
    creado_en = models.DateTimeField(auto_now_add=True)
    revisado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    resuelto_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["creado_en"]
        constraints = [
            models.UniqueConstraint(
                fields=["autor", "tipo", "objeto_id"], condition=Q(estado="pendiente"), name="un_reporte_pendiente"
            )
        ]
