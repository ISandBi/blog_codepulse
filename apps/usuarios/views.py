from axes.utils import reset
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordChangeView,
    PasswordResetConfirmView,
    PasswordResetView,
)
from django.core.cache import cache
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.debug import sensitive_post_parameters

from apps.errores import ReglaDeNegocio
from apps.grupos.selectors import grupos_visibles_de
from apps.moderacion import services as moderacion
from apps.moderacion.forms import FotoForm
from apps.publicaciones.selectors import publicadas

from . import correo, services
from .forms import AliasForm, AliasLimpioForm, EliminarCuentaForm, EntrarForm, NacimientoForm, PerfilForm, RegistroForm
from .forms import RecuperarForm
from .models import Usuario


SESION_RECORDADA = 60 * 60 * 24 * 14  # 14 días


class Entrar(LoginView):
    template_name = "usuarios/entrar.html"
    authentication_form = EntrarForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        # Sin "recordar", la sesión termina al cerrar el navegador.
        self.request.session.set_expiry(SESION_RECORDADA if form.cleaned_data["recordar"] else 0)
        return response


class Salir(LogoutView):
    pass


def _clave_registro(request):
    return f"registro:{request.META.get('REMOTE_ADDR', '')}"


def _demasiados_registros(request):
    """Freno contra cuentas creadas en masa, ya que el registro es abierto."""
    return cache.get(_clave_registro(request), 0) >= settings.REGISTROS_POR_HORA


def _contar_registro(request):
    clave = _clave_registro(request)
    cache.add(clave, 0, 3600)
    cache.incr(clave)


@login_not_required
@sensitive_post_parameters("password")
def registro(request):
    if request.user.is_authenticated:
        return redirect("publicaciones:inicio")
    form = RegistroForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and _demasiados_registros(request):
        form.add_error(None, "Se crearon muchas cuentas desde tu red. Inténtalo en una hora.")
    elif request.method == "POST" and form.is_valid():
        datos = dict(form.cleaned_data)
        foto = datos.pop("foto")
        datos.pop("acepto")
        try:
            usuario = services.registrar(**datos)
        except ReglaDeNegocio as error:
            form.add_error(None, str(error))
        except IntegrityError:
            form.add_error("email", "Ya hay una cuenta con ese correo.")
        else:
            _contar_registro(request)
            if foto:
                moderacion.subir_foto(autor=usuario, imagen=foto, usuario=usuario)
            login(request, usuario, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, f"¡Bienvenido, {usuario.nombre}!")
            if not usuario.correo_verificado and correo.enviar_verificacion(request, usuario):
                messages.success(request, "Te enviamos un enlace para confirmar tu correo.")
            return redirect("publicaciones:inicio")
    return render(request, "usuarios/registro.html", {"form": form})


def perfil(request):
    form = PerfilForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Tu perfil se actualizó.")
        return redirect("usuarios:perfil")
    return render(
        request,
        "usuarios/perfil.html",
        {
            "form": form,
            "alias_form": AliasForm(initial={"alias": request.user.alias}),
            "foto_form": FotoForm(),
            "foto_pendiente": request.user.fotos.filter(estado="pendiente").first(),
            "nacimiento_form": NacimientoForm(),
        },
    )


@require_POST
def guardar_nacimiento(request):
    form = NacimientoForm(request.POST)
    if request.user.fecha_nacimiento:
        messages.error(request, "Tu fecha de nacimiento ya está registrada.")
    elif not form.is_valid():
        messages.error(request, " ".join(form.errors["fecha_nacimiento"]))
    else:
        request.user.fecha_nacimiento = form.cleaned_data["fecha_nacimiento"]
        request.user.save(update_fields=["fecha_nacimiento"])
        messages.success(request, "Fecha guardada.")
    return redirect("usuarios:perfil")


@require_POST
def elegir_alias(request):
    form = AliasLimpioForm(request.POST)
    if not form.is_valid():
        messages.error(request, " ".join(form.errors["alias"]))
    else:
        try:
            services.elegir_alias(usuario=request.user, alias=form.cleaned_data["alias"])
        except ReglaDeNegocio as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Nombre de usuario guardado.")
    return redirect("usuarios:perfil")


def publico(request, alias):
    persona = get_object_or_404(Usuario, alias=alias, is_active=True)
    # Los grupos privados solo se muestran a quien también pertenece a ellos.
    grupos = grupos_visibles_de(persona, request.user)
    return render(
        request,
        "usuarios/publico.html",
        {"persona": persona, "publicaciones": publicadas().filter(autor=persona)[:20], "grupos": grupos},
    )


class CambiarPassword(PasswordChangeView):
    template_name = "usuarios/password.html"
    success_url = reverse_lazy("usuarios:perfil")

    def form_valid(self, form):
        messages.success(self.request, "Tu contraseña se cambió.")
        return super().form_valid(form)


@login_not_required
def confirmar_correo(request, token):
    if correo.confirmar(token):
        messages.success(request, "Correo confirmado.")
    else:
        messages.error(request, "El enlace no es válido o ya venció. Pide uno nuevo desde tu perfil.")
    return redirect("publicaciones:inicio" if request.user.is_authenticated else "usuarios:entrar")


@require_POST
def reenviar_verificacion(request):
    if request.user.correo_verificado:
        messages.success(request, "Tu correo ya está confirmado.")
    elif correo.enviar_verificacion(request, request.user):
        messages.success(request, "Enlace enviado. Revisa tu correo.")
    else:
        messages.error(request, "No pudimos enviar el correo. Inténtalo más tarde.")
    return redirect("usuarios:perfil")


class Recuperar(PasswordResetView):
    form_class = RecuperarForm
    template_name = "usuarios/recuperar.html"
    email_template_name = "usuarios/correo_recuperar.txt"
    subject_template_name = "usuarios/correo_recuperar_asunto.txt"
    success_url = reverse_lazy("usuarios:recuperar_enviado")


class Restablecer(PasswordResetConfirmView):
    template_name = "usuarios/restablecer.html"
    success_url = reverse_lazy("usuarios:entrar")

    def form_valid(self, form):
        response = super().form_valid(form)
        reset(username=self.user.email)  # Quita el bloqueo por intentos fallidos.
        self.user.correo_verificado = True  # Recibió el enlace: el correo es suyo.
        self.user.save(update_fields=["correo_verificado"])
        messages.success(self.request, "Contraseña cambiada. Ya puedes entrar.")
        return response


def eliminar_cuenta(request):
    form = EliminarCuentaForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.eliminar_cuenta(request.user)
        except ReglaDeNegocio as error:
            messages.error(request, str(error))
        else:
            logout(request)
            messages.success(request, "Tu cuenta y tus datos personales se eliminaron.")
            return redirect("usuarios:entrar")
    return render(request, "usuarios/eliminar.html", {"form": form})


@login_not_required
def privacidad(request):
    return render(
        request,
        "legal/privacidad.html",
        {
            "responsable": settings.RESPONSABLE_DATOS,
            "contacto": settings.CORREO_PRIVACIDAD,
            "domicilio": settings.DIRECCION_RESPONSABLE,
        },
    )
