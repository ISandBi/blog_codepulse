from django.conf import settings
from django.db import models
from django.db.models import Q


def _solo_uno(*campos):
    """Condición: exactamente uno de estos campos tiene valor."""
    condicion = Q()
    for elegido in campos:
        condicion |= Q(**{f"{c}__isnull": c != elegido for c in campos})
    return condicion


class Mencion(models.Model):
    """Relaciona un '@texto' con la persona o el grupo real, por identificador interno."""

    emisor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="menciones_hechas")
    texto = models.CharField(max_length=30)

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="menciones")
    grupo = models.ForeignKey("grupos.Grupo", null=True, blank=True, on_delete=models.CASCADE, related_name="menciones_recibidas")

    revision = models.ForeignKey("publicaciones.Revision", null=True, blank=True, on_delete=models.CASCADE, related_name="menciones")
    discusion = models.ForeignKey("grupos.Discusion", null=True, blank=True, on_delete=models.CASCADE, related_name="menciones")
    respuesta = models.ForeignKey("grupos.Respuesta", null=True, blank=True, on_delete=models.CASCADE, related_name="menciones")

    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=_solo_uno("usuario", "grupo"), name="mencion_con_un_destino"),
            models.CheckConstraint(condition=_solo_uno("revision", "discusion", "respuesta"), name="mencion_con_un_origen"),
        ]
