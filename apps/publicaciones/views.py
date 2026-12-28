from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.decorators.http import require_POST

from apps.errores import ReglaDeNegocio
from apps.permisos import SoloAutor

from . import selectors, services
from .forms import TextoForm
from .models import Estado


def inicio(request):
    pagina = Paginator(selectors.publicadas(), 10).get_page(request.GET.get("pagina"))
    return render(request, "publicaciones/inicio.html", {"pagina": pagina})


def detalle(request, pk):
    publicacion = get_object_or_404(selectors.publicadas(), pk=pk)
    return render(request, "publicaciones/detalle.html", {"publicacion": publicacion})


class Editor(SoloAutor, View):
    """Crea (sin pk) o edita (con pk) un texto propio."""

    def _publicacion(self):
        if "pk" not in self.kwargs:
            return None
        # Filtrar por autor: cambiar el número en la URL no da acceso a textos ajenos.
        return get_object_or_404(selectors.propias(self.request.user), pk=self.kwargs["pk"])

    def _render(self, form, publicacion):
        revision = publicacion.ultima_revision if publicacion else None
        return render(
            self.request,
            "publicaciones/editor.html",
            {"form": form, "publicacion": publicacion, "revision": revision, "estados": Estado},
        )

    def get(self, request, pk=None):
        publicacion = self._publicacion()
        revision = publicacion.ultima_revision if publicacion else None
        return self._render(TextoForm(instance=revision), publicacion)

    def post(self, request, pk=None):
        publicacion = self._publicacion()
        form = TextoForm(request.POST)
        if form.is_valid():
            enviar = request.POST.get("accion") == "enviar"
            try:
                services.guardar(usuario=request.user, publicacion=publicacion, enviar=enviar, **form.cleaned_data)
            except ReglaDeNegocio as error:
                messages.error(request, str(error))
            else:
                if not enviar:
                    messages.success(request, "Borrador guardado.")
                elif request.user.es_admin:
                    messages.success(request, "Publicado.")
                else:
                    messages.success(request, "Enviado a revisión. Te mostraremos aquí el resultado.")
                return redirect("publicaciones:mis_textos")
        return self._render(form, publicacion)


class MisTextos(SoloAutor, View):
    def get(self, request):
        return render(request, "publicaciones/mis_textos.html", {"publicaciones": selectors.propias(request.user)})


@require_POST
def retirar(request, pk):
    publicacion = get_object_or_404(selectors.propias(request.user), pk=pk)
    try:
        services.retirar(publicacion=publicacion, usuario=request.user)
    except ReglaDeNegocio as error:
        messages.error(request, str(error))
    else:
        messages.success(request, "Retirado de revisión. Ya puedes editarlo.")
    return redirect("publicaciones:editar", pk=pk)
