from django import template
from django.urls import reverse
from django.utils.html import escape, format_html
from django.utils.safestring import mark_safe

from ..services import PATRON

register = template.Library()


@register.filter
def con_menciones(texto, menciones):
    """Escapa el texto y convierte en enlace solo las menciones registradas."""
    destinos = {m.texto: m for m in menciones.all()}

    def enlazar(coincidencia):
        mencion = destinos.get(coincidencia.group(1))
        if mencion is None:
            return coincidencia.group(0)
        if mencion.usuario_id:
            url, clase = reverse("usuarios:publico", args=[mencion.usuario.alias]), "persona"
        else:
            url, clase = reverse("grupos:detalle", args=[mencion.grupo.slug]), "grupo"
        return format_html('<a class="mencion mencion--{}" href="{}">@{}</a>', clase, url, mencion.texto)

    # Se escapa primero: los nombres solo admiten a-z, 0-9, guion y guion bajo.
    return mark_safe(PATRON.sub(enlazar, str(escape(texto))))
