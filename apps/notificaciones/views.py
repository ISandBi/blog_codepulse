from django.core.paginator import Paginator
from django.shortcuts import render


def lista(request):
    pagina = Paginator(request.user.notificaciones.all(), 20).get_page(request.GET.get("pagina"))
    pagina.object_list = list(pagina.object_list)  # Se muestran con su estado anterior.
    if "X-Actualizacion" not in request.headers:  # El refresco automático no cuenta como verlos.
        request.user.notificaciones.filter(leida=False).update(leida=True)
    return render(request, "notificaciones/lista.html", {"pagina": pagina})
