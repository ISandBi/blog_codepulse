"""Búsqueda real sobre la base de datos. Solo devuelve lo que cualquiera puede descubrir."""
from django.db.models import Q
from django.urls import reverse

from apps.grupos.selectors import activos
from apps.publicaciones.selectors import publicadas
from apps.texto import normalizar
from apps.usuarios.models import Usuario

TIPOS = {"publicaciones": "Publicaciones", "personas": "Personas", "grupos": "Grupos"}


def _con_palabras(campo, consulta):
    filtro = Q()
    for palabra in consulta.split()[:6]:
        filtro &= Q(**{f"{campo}__contains": palabra})
    return filtro


def buscar(consulta, tipo="", limite=20):
    consulta = normalizar(consulta.strip().lstrip("@"))[:80]
    if len(consulta) < 2:
        return {}
    consultas = {
        "publicaciones": lambda: publicadas().filter(_con_palabras("revision_publicada__busqueda", consulta)),
        "personas": lambda: Usuario.objects.filter(_con_palabras("busqueda", consulta), is_active=True),
        "grupos": lambda: activos().filter(_con_palabras("busqueda", consulta)),
    }
    return {t: list(q()[:limite]) for t, q in consultas.items() if not tipo or t == tipo}


def como_sugerencia(tipo, elemento):
    """Datos mínimos para el menú: nunca correos ni contenido privado."""
    if tipo == "publicaciones":
        return {
            "tipo": "Publicación",
            "titulo": elemento.revision_publicada.titulo,
            "detalle": elemento.autor.nombre,
            "url": reverse("publicaciones:detalle", args=[elemento.pk]),
        }
    if tipo == "personas":
        return {
            "tipo": "Persona",
            "titulo": elemento.nombre,
            "detalle": f"@{elemento.alias}",
            "alias": elemento.alias,
            "verificado": elemento.verificado,
            "url": reverse("usuarios:publico", args=[elemento.alias]),
        }
    return {
        "tipo": "Grupo",
        "titulo": elemento.nombre,
        "detalle": f"@{elemento.slug}",
        "alias": elemento.slug,
        "url": reverse("grupos:detalle", args=[elemento.slug]),
    }
