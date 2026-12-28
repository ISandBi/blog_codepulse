from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import Invitacion, Usuario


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
    codigo = forms.CharField(label="Código de invitación", max_length=20, help_text="Te lo comparte un administrador.")
    nombre = forms.CharField(max_length=60, widget=forms.TextInput(attrs={"autocomplete": "name"}))
    email = forms.EmailField(label="Correo", widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "minlength": 8}),
        help_text="Mínimo 8 caracteres, que no sean solo números.",
    )

    def clean_codigo(self):
        codigo = self.cleaned_data["codigo"].strip()
        invitacion = Invitacion.objects.filter(codigo=codigo).first()
        if not invitacion or not invitacion.vigente:
            raise ValidationError("El código no es válido o ya expiró. Pide uno nuevo.")
        return codigo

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
