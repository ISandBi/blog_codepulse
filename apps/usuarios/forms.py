from datetime import date

from django import forms
from django.contrib.auth.forms import PasswordResetForm
from django.template.loader import render_to_string
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from apps.moderacion.filtro import SinGroserias
from apps.moderacion.forms import CampoFoto

from .segundo_plano import enviar_correo
from .models import Identificador, Usuario, validar_identificador


class EntrarForm(AuthenticationForm):
    username = forms.EmailField(label="Correo", widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}))

    recordar = forms.BooleanField(label="Recordar mi sesión", required=False)

    error_messages = {
        "invalid_login": "El correo o la contraseña no coinciden. Revisa e inténtalo de nuevo.",
        "inactive": "Esta cuenta está desactivada. Habla con un administrador.",
    }

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


EDAD_MINIMA = 13


def validar_nacimiento(fecha):
    hoy = date.today()
    edad = hoy.year - fecha.year - ((hoy.month, hoy.day) < (fecha.month, fecha.day))
    if fecha > hoy or edad > 120:
        raise ValidationError("Revisa la fecha de nacimiento.")
    if edad < EDAD_MINIMA:
        raise ValidationError(f"Debes tener al menos {EDAD_MINIMA} años para registrarte.")


class CampoNacimiento(forms.DateField):
    def __init__(self, **kwargs):
        super().__init__(
            label="Fecha de nacimiento",
            widget=forms.DateInput(attrs={"type": "date", "autocomplete": "bday"}, format="%Y-%m-%d"),
            validators=[validar_nacimiento],
            help_text="Es privada: no se muestra a nadie.",
            **kwargs,
        )


class RegistroForm(SinGroserias, forms.Form):
    nombre = forms.CharField(max_length=60, widget=forms.TextInput(attrs={"autocomplete": "name"}))
    alias = forms.CharField(
        label="Nombre de usuario", max_length=30, validators=[validar_identificador],
        widget=forms.TextInput(attrs={"autocomplete": "username", "autocapitalize": "none"}),
        help_text="Así te mencionarán: @tu-nombre. No se puede cambiar después.",
    )
    email = forms.EmailField(label="Correo", widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    fecha_nacimiento = CampoNacimiento()
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "minlength": 8}),
        help_text="Mínimo 8 caracteres, que no sean solo números.",
    )
    foto = CampoFoto(label="Foto de perfil (opcional)")
    acepto = forms.BooleanField(
        label="Acepto el aviso de privacidad. Si soy menor de edad, tengo permiso de mi madre, padre o tutor."
    )

    def clean_alias(self):
        alias = self.cleaned_data["alias"]
        if Identificador.objects.filter(nombre=alias).exists():
            raise ValidationError("Ese nombre ya está en uso. Prueba con otro.")
        return alias

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if Usuario.objects.filter(email=email).exists():
            raise ValidationError("Ya hay una cuenta con ese correo. Prueba iniciar sesión.")
        return email

    def clean(self):
        datos = super().clean()
        if datos.get("password"):
            try:
                validate_password(datos["password"], Usuario(email=datos.get("email", ""), nombre=datos.get("nombre", "")))
            except ValidationError as error:
                self.add_error("password", error)
        return datos


class PerfilForm(SinGroserias, forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ["nombre"]


class AliasForm(forms.Form):
    alias = forms.CharField(label="Nombre de usuario", max_length=30, validators=[validar_identificador])


class NacimientoForm(forms.Form):
    """Para cuentas anteriores: se registra una sola vez."""

    fecha_nacimiento = CampoNacimiento()


class AliasLimpioForm(SinGroserias, AliasForm):
    pass


class EliminarCuentaForm(forms.Form):
    password = forms.CharField(label="Escribe tu contraseña para confirmar", widget=forms.PasswordInput)

    def __init__(self, usuario, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = usuario

    def clean_password(self):
        if not self.usuario.check_password(self.cleaned_data["password"]):
            raise ValidationError("La contraseña no es correcta.")
        return self.cleaned_data["password"]


class RecuperarForm(PasswordResetForm):
    def send_mail(self, subject_template_name, email_template_name, context, from_email, to_email, html_email_template_name=None):
        asunto = "".join(render_to_string(subject_template_name, context).splitlines())
        enviar_correo(asunto, render_to_string(email_template_name, context), [to_email])
