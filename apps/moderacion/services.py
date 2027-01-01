from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.errores import ReglaDeNegocio
from apps.grupos import permissions
from apps.grupos.models import Discusion, Grupo, Respuesta
from apps.notificaciones.services import avisar
from apps.publicaciones.selectors import publicadas
from apps.usuarios.models import Usuario

from .models import Foto, Reporte


def _borrar(foto):
    archivo = foto.archivo
    foto.delete()
    transaction.on_commit(lambda: archivo.delete(save=False))


def _aplicar(foto, admin):
    """Pone la foto aprobada en su destino y elimina la anterior."""
    destino = foto.destino
    anterior = destino.foto
    foto.estado, foto.revisada_por, foto.resuelta_en = Foto.Estado.APROBADA, admin, timezone.now()
    foto.save()
    destino.foto = foto
    destino.save(update_fields=["foto"])
    if anterior:
        _borrar(anterior)


@transaction.atomic
def subir_foto(*, autor, imagen, usuario=None, grupo=None):
    """`imagen` ya viene procesada. Devuelve la Foto; las de un admin se publican directo."""
    if usuario is not None and usuario.pk != autor.pk:
        raise ReglaDeNegocio("Solo puedes cambiar tu propia foto.")
    if grupo is not None and not permissions.puede_administrar(autor, grupo):
        raise ReglaDeNegocio("Solo el propietario puede cambiar la foto del grupo.")
    for anterior in Foto.objects.filter(para_usuario=usuario, para_grupo=grupo, estado=Foto.Estado.PENDIENTE):
        _borrar(anterior)
    foto = Foto.objects.create(archivo=imagen, subida_por=autor, para_usuario=usuario, para_grupo=grupo)
    if autor.es_admin:
        _aplicar(foto, autor)
    return foto


@transaction.atomic
def resolver_foto(*, foto, admin, aprobar):
    if not admin.puede_moderar_plataforma:
        raise ReglaDeNegocio("No puedes revisar fotos.")
    foto = Foto.objects.select_for_update().filter(pk=foto.pk, estado=Foto.Estado.PENDIENTE).first()
    if foto is None:
        raise ReglaDeNegocio("Esta foto ya se resolvió o fue reemplazada.")
    if foto.subida_por_id == admin.pk and not admin.es_admin:
        raise ReglaDeNegocio("Otra persona debe revisar tu foto.")
    if aprobar:
        _aplicar(foto, admin)
    else:
        foto.estado, foto.revisada_por, foto.resuelta_en = Foto.Estado.RECHAZADA, admin, timezone.now()
        archivo = foto.archivo.name
        foto.archivo.storage.delete(archivo)  # El archivo rechazado no se conserva.
        foto.save()
    resultado = "aprobada" if aprobar else "rechazada"
    avisar([foto.subida_por], f"Tu foto fue {resultado}.", "usuarios:perfil", actor=admin)


@transaction.atomic
def quitar_foto(*, destino, actor, moderando=False):
    """Vuelve al ícono predeterminado."""
    es_persona = isinstance(destino, Usuario)
    permitido = moderando or actor.es_admin or (
        destino.pk == actor.pk if es_persona else permissions.puede_administrar(actor, destino)
    )
    if not permitido:
        raise ReglaDeNegocio("No puedes quitar esa foto.")
    for foto in destino.fotos.exclude(estado=Foto.Estado.RECHAZADA):
        _borrar(foto)
    destino.foto = None


def borrar_fotos_de(usuario):
    for foto in Foto.objects.filter(para_usuario=usuario):
        _borrar(foto)


def _autor_de(tipo, objeto):
    if tipo == "persona":
        return objeto
    return objeto.creador if tipo == "grupo" else objeto.autor


def objeto_reportado(tipo, objeto_id):
    """Para quien revisa un reporte: ve solo lo reportado, aunque sea de un grupo privado."""
    consultas = {
        "publicacion": publicadas(),
        "discusion": Discusion.objects.filter(oculta=False),
        "respuesta": Respuesta.objects.filter(oculta=False, discusion__oculta=False),
        "persona": Usuario.objects.filter(is_active=True),
        "grupo": Grupo.objects.filter(activo=True),
    }
    return consultas[tipo].filter(pk=objeto_id).first()


def objeto_reportable(tipo, objeto_id, usuario):
    """El objeto, solo si esta persona puede verlo; si no, None."""
    if tipo == "publicacion":
        return publicadas().filter(pk=objeto_id).first()
    if tipo == "discusion":
        d = Discusion.objects.filter(pk=objeto_id, oculta=False).select_related("grupo").first()
        return d if d and permissions.puede_ver_contenido(usuario, d.grupo) else None
    if tipo == "respuesta":
        r = Respuesta.objects.filter(pk=objeto_id, oculta=False, discusion__oculta=False).select_related("discusion__grupo").first()
        return r if r and permissions.puede_ver_contenido(usuario, r.discusion.grupo) else None
    if tipo == "persona":
        return Usuario.objects.filter(pk=objeto_id, is_active=True).first()
    if tipo == "grupo":
        return Grupo.objects.filter(pk=objeto_id, activo=True).first()
    return None


def reportar(*, autor, tipo, objeto_id, motivo, detalle=""):
    try:
        with transaction.atomic():
            Reporte.objects.create(autor=autor, tipo=tipo, objeto_id=objeto_id, motivo=motivo, detalle=detalle)
    except IntegrityError:
        raise ReglaDeNegocio("Ya reportaste esto. Un administrador lo revisará.") from None


@transaction.atomic
def resolver_reporte(*, reporte, admin, retirar):
    """retirar=True oculta el contenido (o quita la foto de un perfil o grupo)."""
    if not admin.puede_moderar_plataforma:
        raise ReglaDeNegocio("No puedes resolver reportes.")
    objeto = objeto_reportado(reporte.tipo, reporte.objeto_id)
    if objeto is not None and not admin.es_admin:
        autor = _autor_de(reporte.tipo, objeto)
        if autor.es_admin or autor.pk == admin.pk:
            raise ReglaDeNegocio("Este reporte lo debe resolver un administrador.")
    cambiados = Reporte.objects.filter(
        tipo=reporte.tipo, objeto_id=reporte.objeto_id, estado=Reporte.Estado.PENDIENTE
    ).update(
        estado=Reporte.Estado.ATENDIDO if retirar else Reporte.Estado.DESCARTADO,
        revisado_por=admin,
        resuelto_en=timezone.now(),
    )
    if not cambiados:
        raise ReglaDeNegocio("Este reporte ya se resolvió.")
    if not retirar or objeto is None:
        return
    if reporte.tipo == "publicacion":
        objeto.eliminada_en = timezone.now()
        objeto.save(update_fields=["eliminada_en", "modificada_en"])
    elif reporte.tipo in ("discusion", "respuesta"):
        objeto.oculta = True
        objeto.save(update_fields=["oculta"])
    else:
        quitar_foto(destino=objeto, actor=admin, moderando=True)
