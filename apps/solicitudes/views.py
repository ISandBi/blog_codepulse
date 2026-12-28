from django.contrib import messages
from django.shortcuts import redirect, render

from apps.errores import ReglaDeNegocio

from . import services
from .forms import SolicitudForm


def ser_autor(request):
    ultima = request.user.solicitudes.first()
    pendiente = ultima is not None and ultima.estado == ultima.Estado.PENDIENTE
    puede_enviar = request.user.es_lector and not pendiente
    form = SolicitudForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.solicitar(usuario=request.user, **form.cleaned_data)
        except ReglaDeNegocio as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Solicitud enviada. Aquí verás la respuesta.")
        return redirect("solicitudes:ser_autor")
    return render(
        request,
        "solicitudes/ser_autor.html",
        {"form": form, "solicitud": ultima, "puede_enviar": puede_enviar},
    )
