from django.contrib import messages
from django.shortcuts import redirect, render

from apps.errores import ReglaDeNegocio

from . import services
from .forms import VerificacionForm


def solicitar(request):
    ultima = request.user.verificaciones.first()
    pendiente = ultima is not None and ultima.estado == "pendiente"
    form = VerificacionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.solicitar(usuario=request.user, **form.cleaned_data)
        except ReglaDeNegocio as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Solicitud de verificación enviada.")
        return redirect("verificacion:solicitar")
    return render(
        request,
        "verificacion/solicitar.html",
        {"form": form, "solicitud": ultima, "puede_enviar": not pendiente and not request.user.verificado},
    )
