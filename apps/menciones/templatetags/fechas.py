from django import template
from django.utils.timesince import timesince

register = template.Library()


@register.filter
def hace(fecha):
    """'hace 2 días', con una sola unidad."""
    return f"hace {timesince(fecha, depth=1)}"
