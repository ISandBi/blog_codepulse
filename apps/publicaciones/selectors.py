from .models import Estado, Publicacion, Revision


def publicadas():
    return (
        Publicacion.objects.filter(revision_publicada__isnull=False, eliminada_en__isnull=True)
        .select_related("autor", "revision_publicada")
        .prefetch_related("revision_publicada__menciones__usuario", "revision_publicada__menciones__grupo")
        .order_by("-publicada_en")
    )


def propias(usuario):
    return (
        Publicacion.objects.filter(autor=usuario, eliminada_en__isnull=True)
        .select_related("revision_publicada")
        .prefetch_related("revisiones")
    )


def revisiones_pendientes():
    return (
        Revision.objects.filter(estado=Estado.PENDIENTE, publicacion__eliminada_en__isnull=True)
        .select_related("publicacion__autor", "publicacion__revision_publicada")
        .order_by("modificada_en")
    )


def todas():
    return (
        Publicacion.objects.select_related("autor")
        .prefetch_related("revisiones")
        .order_by("-modificada_en")
    )
