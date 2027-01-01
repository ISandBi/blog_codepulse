from django.contrib import messages
from django.core.paginator import Paginator
from django.http import Http404
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.errores import ReglaDeNegocio
from apps.moderacion import services as moderacion
from apps.moderacion.forms import FotoForm

from . import permissions, selectors, services
from .forms import DiscusionForm, GrupoForm, RespuestaForm
from .models import Discusion, Grupo, Membresia, Respuesta, SolicitudIngreso


def _grupo(request, slug):
    grupo = get_object_or_404(Grupo, slug=slug)
    if not grupo.activo and not permissions.puede_administrar(request.user, grupo):
        raise Http404
    return grupo


def _discusion(request, pk):
    """404 si no puede verse: no se revela que existe contenido privado."""
    discusion = get_object_or_404(Discusion.objects.select_related("grupo", "autor"), pk=pk, oculta=False)
    if not permissions.puede_ver_contenido(request.user, discusion.grupo):
        raise Http404
    return discusion


def _intentar(request, accion, exito):
    try:
        resultado = accion()
    except ReglaDeNegocio as error:
        messages.error(request, str(error))
        return None
    messages.success(request, exito(resultado) if callable(exito) else exito)
    return resultado


def lista(request):
    return render(
        request,
        "grupos/lista.html",
        {"mios": selectors.de_usuario(request.user), "otros": selectors.recomendados(request.user)[:30]},
    )


def nuevo(request):
    if not request.user.puede_publicar:
        messages.error(request, "Solo autores y administradores pueden crear grupos.")
        return redirect("grupos:lista")
    form = GrupoForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        datos = dict(form.cleaned_data)
        foto = datos.pop("foto")
        grupo = _intentar(request, lambda: services.crear(usuario=request.user, **datos), "Grupo creado.")
        if grupo:
            if foto:
                moderacion.subir_foto(autor=request.user, imagen=foto, grupo=grupo)
                if not request.user.es_admin:
                    messages.success(request, "La foto se verá cuando un administrador la apruebe.")
            return redirect("grupos:detalle", slug=grupo.slug)
    return render(request, "grupos/nuevo.html", {"form": form})


def detalle(request, slug):
    grupo = _grupo(request, slug)
    propia = permissions.membresia(request.user, grupo)
    visible = permissions.puede_ver_contenido(request.user, grupo)
    participa = permissions.puede_participar(request.user, grupo)
    form = DiscusionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        discusion = _intentar(
            request,
            lambda: services.abrir_discusion(usuario=request.user, grupo=grupo, **form.cleaned_data),
            "Discusión publicada.",
        )
        if discusion:
            return redirect("grupos:discusion", pk=discusion.pk)
    miembros = grupo.membresias.select_related("usuario")
    discusiones = grupo.discusiones.filter(oculta=False).select_related("autor") if visible else Discusion.objects.none()
    modera = permissions.puede_moderar(request.user, grupo)
    return render(
        request,
        "grupos/detalle.html",
        {
            "grupo": grupo,
            "propia": propia,
            "visible": visible,
            "participa": participa,
            "modera": modera,
            "administra": permissions.puede_administrar(request.user, grupo),
            "total": miembros.count(),
            "responsables": [m for m in miembros if m.modera],
            "miembros": miembros[:50] if visible else [],
            "ingresos": grupo.solicitudes.filter(estado="pendiente").select_related("usuario") if modera else [],
            "pendiente": grupo.solicitudes.filter(usuario=request.user, estado="pendiente").exists(),
            "pagina": Paginator(discusiones, 15).get_page(request.GET.get("pagina")),
            "form": form,
            "foto_form": FotoForm(),
            "foto_pendiente": grupo.fotos.filter(estado="pendiente").first(),
        },
    )


def discusion(request, pk):
    actual = _discusion(request, pk)
    participa = permissions.puede_participar(request.user, actual.grupo)
    form = RespuestaForm(request.POST or None)
    respuestas = (
        actual.respuestas.filter(oculta=False)
        .select_related("autor")
        .prefetch_related("menciones__usuario", "menciones__grupo")
    )
    pagina = Paginator(respuestas, 30).get_page(request.GET.get("pagina"))
    if request.method == "POST" and form.is_valid():
        if _intentar(
            request,
            lambda: services.responder(usuario=request.user, discusion=actual, **form.cleaned_data),
            "Respuesta publicada.",
        ):
            ultima = Paginator(actual.respuestas.filter(oculta=False), 30).num_pages
            return redirect(f"{reverse('grupos:discusion', args=[pk])}?pagina={ultima}")
    return render(
        request,
        "grupos/discusion.html",
        {
            "discusion": actual,
            "grupo": actual.grupo,
            "respuestas": pagina,
            "pagina": pagina,
            "participa": participa,
            "modera": permissions.puede_moderar(request.user, actual.grupo),
            "form": form,
        },
    )


@require_POST
def unirse(request, slug):
    grupo = _grupo(request, slug)
    _intentar(
        request,
        lambda: services.unirse(usuario=request.user, grupo=grupo),
        lambda dentro: f"Te uniste a {grupo.nombre}." if dentro else "Solicitud enviada.",
    )
    return redirect("grupos:detalle", slug=slug)


@require_POST
def abandonar(request, slug):
    grupo = _grupo(request, slug)
    _intentar(request, lambda: services.abandonar(usuario=request.user, grupo=grupo), "Saliste del grupo.")
    return redirect("grupos:detalle", slug=slug)


@require_POST
def archivar(request, slug):
    grupo = _grupo(request, slug)
    activo = request.POST.get("activo") == "1"
    _intentar(
        request,
        lambda: services.cambiar_archivado(grupo=grupo, actor=request.user, activo=activo),
        "Grupo reactivado." if activo else "Grupo archivado.",
    )
    return redirect("grupos:detalle", slug=slug)


@require_POST
def resolver_ingreso(request, pk):
    solicitud = get_object_or_404(SolicitudIngreso.objects.select_related("grupo", "usuario"), pk=pk)
    decision = request.POST.get("decision")
    if decision not in ("aprobar", "rechazar"):
        messages.error(request, "Elige aprobar o rechazar.")
    else:
        _intentar(
            request,
            lambda: services.resolver_ingreso(solicitud=solicitud, revisor=request.user, aprobar=decision == "aprobar"),
            "Solicitud resuelta.",
        )
    return redirect("grupos:detalle", slug=solicitud.grupo.slug)


@require_POST
def miembro(request, pk):
    objetivo = get_object_or_404(Membresia.objects.select_related("grupo"), pk=pk)
    accion = request.POST.get("accion")
    if accion == "expulsar":
        _intentar(request, lambda: services.expulsar(miembro=objetivo, actor=request.user), "Integrante retirado.")
    else:
        _intentar(request, lambda: services.cambiar_rol(miembro=objetivo, rol=accion, actor=request.user), "Rol actualizado.")
    return redirect("grupos:detalle", slug=objetivo.grupo.slug)


@require_POST
def ocultar_discusion(request, pk):
    actual = _discusion(request, pk)
    _intentar(request, lambda: services.ocultar(elemento=actual, actor=request.user), "Discusión eliminada.")
    return redirect("grupos:detalle", slug=actual.grupo.slug)


@require_POST
def ocultar_respuesta(request, pk):
    respuesta = get_object_or_404(Respuesta.objects.select_related("discusion__grupo"), pk=pk)
    _discusion(request, respuesta.discusion_id)
    _intentar(request, lambda: services.ocultar(elemento=respuesta, actor=request.user), "Respuesta eliminada.")
    return redirect("grupos:discusion", pk=respuesta.discusion_id)
