from django.http import JsonResponse
from django.shortcuts import render

from apps.grupos.selectors import recomendados

from .buscador import TIPOS, buscar, como_sugerencia


def explorar(request):
    consulta = request.GET.get("q", "").strip()[:80]
    tipo = request.GET.get("tipo", "")
    tipo = tipo if tipo in TIPOS else ""
    resultados = buscar(consulta, tipo)
    return render(
        request,
        "explorar/explorar.html",
        {
            "consulta": consulta,
            "tipo": tipo,
            "tipos": TIPOS,
            "resultados": resultados,
            "total": sum(map(len, resultados.values())),
            "corta": bool(consulta) and not resultados,
            "sugeridos": recomendados(request.user)[:4],
        },
    )


def sugerencias(request):
    """JSON para el buscador (?q=) y para las menciones (?q=&menciones=1)."""
    menciones = request.GET.get("menciones") == "1"
    resultados = buscar(request.GET.get("q", ""), limite=4)
    if menciones:
        resultados.pop("publicaciones", None)
    return JsonResponse({"resultados": [como_sugerencia(t, e) for t, lista in resultados.items() for e in lista]})
