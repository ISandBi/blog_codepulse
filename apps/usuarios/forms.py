from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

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


class RegistroForm(forms.Form):
    nombre = forms.CharField(max_length=60, widget=forms.TextInput(attrs={"autocomplete": "name"}))
    alias = forms.CharField(
        label="Nombre de usuario", max_length=30, validators=[validar_identificador],
        widget=forms.TextInput(attrs={"autocomplete": "username", "autocapitalize": "none"}),
        help_text="Así te mencionarán: @tu-nombre. No se puede cambiar después.",
    )
    email = forms.EmailField(label="Correo", widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "minlength": 8}),
        help_text="Mínimo 8 caracteres, que no sean solo números.",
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


class PerfilForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ["nombre"]


class AliasForm(forms.Form):
    alias = forms.CharField(label="Nombre de usuario", max_length=30, validators=[validar_identificador])
