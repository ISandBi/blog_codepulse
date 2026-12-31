from django.db.models import Count, Q
from django.utils import timezone

from .models import Discusion, Grupo


def activos():
    """Grupos con sus cifras reales: integrantes y conversaciones de los últimos 7 días."""
    semana = timezone.now() - timezone.timedelta(days=7)
    return Grupo.objects.filter(activo=True).annotate(
        integrantes=Count("membresias", distinct=True),
        recientes=Count(
            "discusiones",
            filter=Q(discusiones__oculta=False, discusiones__modificada_en__gte=semana),
            distinct=True,
        ),
    )


def de_usuario(usuario):
    # Se filtra con subconsulta para no alterar el conteo de integrantes.
    return activos().filter(pk__in=usuario.membresias.values("grupo"))


def recomendados(usuario):
    return activos().exclude(pk__in=usuario.membresias.values("grupo")).order_by("-recientes", "-integrantes", "-creado_en")


def grupos_visibles_de(persona, observador):
    grupos = de_usuario(persona)
    if observador.es_admin:
        return grupos
    return grupos.filter(Q(acceso=Grupo.Acceso.PUBLICO) | Q(pk__in=observador.membresias.values("grupo")))


def discusiones_de_mis_grupos(usuario):
    return (
        Discusion.objects.filter(oculta=False, grupo__activo=True, grupo__membresias__usuario=usuario)
        .select_related("grupo", "autor")
    )
