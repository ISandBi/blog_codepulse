from django.urls import reverse
from django.utils.text import Truncator

from .models import Notificacion


def avisar(destinatarios, texto, vista, *args, actor=None):
    """Aviso dentro del sitio. Nadie se avisa a sí mismo ni recibe dos veces el mismo."""
    url = reverse(vista, args=args)
    texto = Truncator(texto).chars(200)
    unicos = {d.pk: d for d in destinatarios if d.is_active and (actor is None or d.pk != actor.pk)}
    Notificacion.objects.bulk_create(Notificacion(destinatario=d, texto=texto, url=url) for d in unicos.values())
