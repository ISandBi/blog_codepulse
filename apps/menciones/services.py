import re

from apps.grupos.models import Grupo
from apps.usuarios.models import Usuario

from .models import Mencion

# No coincide con correos (algo@dominio) porque exige que antes no haya letra ni punto.
PATRON = re.compile(r"(?<![\w.@/])@([a-z0-9][a-z0-9_-]{1,28}[a-z0-9])(?![\w-])")
MAXIMO = 20


def registrar(*, emisor, texto, **origen):
    """Sustituye las menciones de un texto. Solo guarda las que existen.

    Devuelve las personas mencionadas, para poder avisarles.
    """
    Mencion.objects.filter(**origen).delete()
    nombres = list(dict.fromkeys(PATRON.findall(texto)))[:MAXIMO]
    if not nombres:
        return []
    personas = {u.alias: u for u in Usuario.objects.filter(alias__in=nombres, is_active=True)}
    grupos = {g.slug: g for g in Grupo.objects.filter(slug__in=nombres, activo=True)}
    Mencion.objects.bulk_create(
        Mencion(emisor=emisor, texto=n, usuario=personas.get(n), grupo=None if n in personas else grupos.get(n), **origen)
        for n in nombres
        if n in personas or n in grupos
    )
    return list(personas.values())
