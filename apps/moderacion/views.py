from django.conf import settings
from django.contrib import messages
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.errores import ReglaDeNegocio
from apps.grupos.models import Grupo

from . import services
from .forms import FotoForm, ReporteForm
from .models import Foto, Reporte


def ver_foto(request, pk):
    """Las fotos no son archivos públicos: se entregan según quién las pide."""
    foto = get_object_or_404(Foto, pk=pk)
    propia = foto.subida_por_id == request.user.pk
    if foto.estado == "rechazada" or (foto.estado == "pendiente" and not (propia or request.user.puede_moderar_plataforma)):
        raise Http404
    if settings.FOTOS_X_ACCEL:
        respuesta = HttpResponse(content_type="image/webp")
        respuesta["X-Accel-Redirect"] = settings.FOTOS_X_ACCEL + foto.archivo.name
    else:
        try:
            respuesta = FileResponse(foto.archivo.open("rb"), content_type="image/webp")
        except FileNotFoundError:
            raise Http404 from None
    # Cada foto nueva tiene otra dirección: el navegador puede guardar las aprobadas.
    respuesta["Cache-Control"] = f"private, max-age={86400 if foto.estado == 'aprobada' else 0}"
    return respuesta


def _cambiar(request, destino, argumento, volver):
    if request.POST.get("accion") == "quitar":
        try:
            services.quitar_foto(destino=destino, actor=request.user)
        except ReglaDeNegocio as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Foto eliminada.")
        return redirect(volver)
    form = FotoForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, " ".join(form.errors["foto"]))
    else:
        try:
            foto = services.subir_foto(autor=request.user, imagen=form.cleaned_data["foto"], **{argumento: destino})
        except ReglaDeNegocio as error:
            messages.error(request, str(error))
        else:
            messages.success(
                request,
                "Foto actualizada." if foto.estado == "aprobada" else "Foto enviada. Se verá cuando un administrador la apruebe.",
            )
    return redirect(volver)


@require_POST
def foto_perfil(request):
    return _cambiar(request, request.user, "usuario", "usuarios:perfil")


@require_POST
def foto_grupo(request, slug):
    grupo = get_object_or_404(Grupo, slug=slug)
    return _cambiar(request, grupo, "grupo", grupo_url(grupo))


def grupo_url(grupo):
    from django.urls import reverse

    return reverse("grupos:detalle", args=[grupo.slug])


def reportar(request, tipo, pk):
    if tipo not in Reporte.Tipo.values or services.objeto_reportable(tipo, pk, request.user) is None:
        raise Http404
    form = ReporteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.reportar(autor=request.user, tipo=tipo, objeto_id=pk, **form.cleaned_data)
        except ReglaDeNegocio as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Gracias. Un administrador revisará tu reporte.")
        return redirect("publicaciones:inicio")
    return render(request, "moderacion/reportar.html", {"form": form, "tipo": Reporte.Tipo(tipo).label})
