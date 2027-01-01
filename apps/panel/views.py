from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from apps.errores import ReglaDeNegocio
from apps.moderacion import services as moderacion
from apps.moderacion.models import Foto, Reporte
from apps.permisos import SoloAdmin, SoloModerador
from apps.publicaciones import selectors
from apps.publicaciones import services as publicaciones
from apps.publicaciones.models import Publicacion, Revision
from apps.solicitudes import services as solicitudes
from apps.solicitudes.models import SolicitudAutor
from apps.usuarios import services as usuarios
from apps.usuarios.models import Rol, Usuario
from apps.verificacion import services as verificacion
from apps.verificacion.models import SolicitudVerificacion


class Accion(SoloAdmin, View):
    """Base para las acciones: solo POST, ejecuta, avisa y regresa."""

    destino = ""
    exito = "Listo."

    def ejecutar(self, pk):
        raise NotImplementedError

    def post(self, request, pk=None):
        try:
            self.ejecutar(pk)
        except ReglaDeNegocio as error:
            messages.error(request, str(error))
        else:
            messages.success(request, self.exito)
        return redirect(self.destino)

    def _decision(self):
        decision = self.request.POST.get("decision")
        if decision not in ("aprobar", "rechazar"):
            raise ReglaDeNegocio("Elige aprobar o rechazar.")
        return decision == "aprobar"


def _paginado(request, nombre, consulta):
    pagina = Paginator(consulta, 20).get_page(request.GET.get("pagina"))
    return {nombre: pagina, "pagina": pagina}


class Textos(SoloAdmin, View):
    def get(self, request):
        return render(request, "panel/textos.html", _paginado(request, "revisiones", selectors.revisiones_pendientes()))


class ResolverTexto(Accion):
    destino = "panel:textos"
    exito = "Envío resuelto."

    def ejecutar(self, pk):
        version = self.request.POST.get("version", "")
        publicaciones.resolver(
            revision=get_object_or_404(Revision, pk=pk),
            admin=self.request.user,
            aprobar=self._decision(),
            version=int(version) if version.isdigit() else 0,
            comentario=self.request.POST.get("comentario", "").strip()[:500],
        )


class Permisos(SoloAdmin, View):
    def get(self, request):
        pendientes = SolicitudAutor.objects.filter(estado="pendiente").select_related("usuario").order_by("creada_en")
        return render(request, "panel/permisos.html", _paginado(request, "solicitudes", pendientes))


class ResolverPermiso(Accion):
    destino = "panel:permisos"
    exito = "Solicitud resuelta."

    def ejecutar(self, pk):
        solicitudes.resolver(
            solicitud=get_object_or_404(SolicitudAutor, pk=pk),
            admin=self.request.user,
            aprobar=self._decision(),
            comentario=self.request.POST.get("comentario", "").strip()[:500],
        )


class Publicaciones(SoloAdmin, View):
    def get(self, request):
        pagina = Paginator(selectors.todas(), 20).get_page(request.GET.get("pagina"))
        return render(request, "panel/publicaciones.html", {"pagina": pagina})


class CambiarEliminada(Accion):
    destino = "panel:publicaciones"

    def ejecutar(self, pk):
        eliminada = self.request.POST.get("eliminada") == "1"
        self.exito = "Publicación eliminada. Puedes restaurarla." if eliminada else "Publicación restaurada."
        publicaciones.cambiar_eliminada(
            publicacion=get_object_or_404(Publicacion, pk=pk), admin=self.request.user, eliminada=eliminada
        )


class Usuarios(SoloAdmin, View):
    def get(self, request):
        pagina = Paginator(Usuario.objects.all(), 20).get_page(request.GET.get("pagina"))
        return render(request, "panel/usuarios.html", {"pagina": pagina, "roles": Rol.choices})


class CambiarRol(Accion):
    destino = "panel:usuarios"
    exito = "Rol actualizado."

    def ejecutar(self, pk):
        usuarios.cambiar_rol(
            usuario=get_object_or_404(Usuario, pk=pk), rol=self.request.POST.get("rol"), admin=self.request.user
        )


class CambiarCuenta(Accion):
    destino = "panel:usuarios"
    exito = "Cuenta actualizada."

    def ejecutar(self, pk):
        usuarios.cambiar_estado_de_cuenta(
            usuario=get_object_or_404(Usuario, pk=pk),
            activo=self.request.POST.get("activo") == "1",
            admin=self.request.user,
        )


class Verificaciones(SoloAdmin, View):
    def get(self, request):
        todas = SolicitudVerificacion.objects.select_related("usuario", "revisada_por")
        return render(
            request,
            "panel/verificaciones.html",
            {
                "solicitudes": todas.filter(estado="pendiente").order_by("creada_en"),
                "historial": todas.exclude(estado="pendiente").order_by("-resuelta_en")[:30],
                "verificados": Usuario.objects.filter(verificado=True),
            },
        )


class ResolverVerificacion(Accion):
    destino = "panel:verificaciones"
    exito = "Solicitud resuelta."

    def ejecutar(self, pk):
        verificacion.resolver(
            solicitud=get_object_or_404(SolicitudVerificacion, pk=pk),
            admin=self.request.user,
            aprobar=self._decision(),
            comentario=self.request.POST.get("comentario", "").strip()[:500],
        )


class RevocarVerificacion(Accion):
    destino = "panel:verificaciones"
    exito = "Verificación retirada."

    def ejecutar(self, pk):
        verificacion.revocar(usuario=get_object_or_404(Usuario, pk=pk), admin=self.request.user)


class Fotos(SoloModerador, View):
    def get(self, request):
        fotos = Foto.objects.filter(estado="pendiente").select_related("subida_por", "para_usuario", "para_grupo")
        return render(request, "panel/fotos.html", _paginado(request, "fotos", fotos))


class ResolverFoto(Accion):
    test_func = SoloModerador.test_func
    destino = "panel:fotos"
    exito = "Foto revisada."

    def ejecutar(self, pk):
        moderacion.resolver_foto(foto=get_object_or_404(Foto, pk=pk), admin=self.request.user, aprobar=self._decision())


class Reportes(SoloModerador, View):
    def get(self, request):
        pendientes = Reporte.objects.filter(estado="pendiente").select_related("autor")
        pagina = Paginator(pendientes, 20).get_page(request.GET.get("pagina"))
        items = [(r, moderacion.objeto_reportado(r.tipo, r.objeto_id)) for r in pagina]
        return render(request, "panel/reportes.html", {"items": items, "pagina": pagina})


class ResolverReporte(Accion):
    test_func = SoloModerador.test_func
    destino = "panel:reportes"
    exito = "Reporte resuelto."

    def ejecutar(self, pk):
        decision = self.request.POST.get("decision")
        if decision not in ("retirar", "descartar"):
            raise ReglaDeNegocio("Elige una acción.")
        moderacion.resolver_reporte(
            reporte=get_object_or_404(Reporte, pk=pk), admin=self.request.user, retirar=decision == "retirar"
        )


class CambiarModerador(Accion):
    destino = "panel:usuarios"
    exito = "Moderación actualizada."

    def ejecutar(self, pk):
        usuarios.cambiar_moderador(
            usuario=get_object_or_404(Usuario, pk=pk, is_active=True),
            admin=self.request.user,
            es_moderador=self.request.POST.get("moderador") == "1",
        )


class Cuentas(SoloAdmin, View):
    def get(self, request):
        pendientes = Usuario.objects.filter(
            correo_verificado=False, confirmacion_solicitada_en__isnull=False, is_active=True
        ).order_by("confirmacion_solicitada_en")
        return render(request, "panel/cuentas.html", _paginado(request, "cuentas", pendientes))


class ResolverConfirmacion(Accion):
    destino = "panel:cuentas"
    exito = "Cuenta revisada."

    def ejecutar(self, pk):
        usuarios.resolver_confirmacion(
            usuario=get_object_or_404(Usuario, pk=pk), admin=self.request.user, aprobar=self._decision()
        )
