from django.db.models import Count, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import Discusion, Grupo, Membresia


def _cuantos(consulta):
    """Cuenta por grupo en una subconsulta: unir las dos tablas multiplicaría las filas."""
    por_grupo = consulta.filter(grupo=OuterRef("pk")).order_by().values("grupo").annotate(n=Count("pk"))
    return Coalesce(Subquery(por_grupo.values("n")), 0)


def activos():
    """Grupos con sus cifras reales: integrantes y conversaciones de los últimos 7 días."""
    semana = timezone.now() - timezone.timedelta(days=7)
    return Grupo.objects.filter(activo=True).annotate(
        integrantes=_cuantos(Membresia.objects.all()),
        recientes=_cuantos(Discusion.objects.filter(oculta=False, modificada_en__gte=semana)),
    ).order_by("nombre")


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
