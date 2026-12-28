from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.db import IntegrityError
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.debug import sensitive_post_parameters

from apps.errores import ReglaDeNegocio

from . import services
from .forms import EntrarForm, PerfilForm, RegistroForm


class Entrar(LoginView):
    template_name = "usuarios/entrar.html"
    authentication_form = EntrarForm
    redirect_authenticated_user = True


class Salir(LogoutView):
    pass


@login_not_required
@sensitive_post_parameters("password")
def registro(request):
    if request.user.is_authenticated:
        return redirect("publicaciones:inicio")
    form = RegistroForm(request.POST or None, initial={"codigo": request.GET.get("codigo", "")})
    if request.method == "POST" and form.is_valid():
        datos = form.cleaned_data
        try:
            usuario = services.registrar_con_invitacion(**datos)
        except ReglaDeNegocio as error:
            form.add_error("codigo", str(error))
        except IntegrityError:
            form.add_error("email", "Ya hay una cuenta con ese correo.")
        else:
            login(request, usuario, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, f"¡Bienvenido, {usuario.nombre}!")
            return redirect("publicaciones:inicio")
    return render(request, "usuarios/registro.html", {"form": form})


def perfil(request):
    form = PerfilForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Tu perfil se actualizó.")
        return redirect("usuarios:perfil")
    return render(request, "usuarios/perfil.html", {"form": form})


class CambiarPassword(PasswordChangeView):
    template_name = "usuarios/password.html"
    success_url = reverse_lazy("usuarios:perfil")

    def form_valid(self, form):
        messages.success(self.request, "Tu contraseña se cambió.")
        return super().form_valid(form)
