from django import forms

from .imagenes import procesar
from .models import Reporte


class CampoFoto(forms.FileField):
    widget = forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"})

    def __init__(self, **kwargs):
        kwargs.setdefault("label", "Foto")
        kwargs.setdefault("required", False)
        kwargs.setdefault("help_text", "JPG, PNG o WEBP de hasta 5 MB. Se muestra cuando un administrador la aprueba.")
        super().__init__(**kwargs)

    def clean(self, data, initial=None):
        archivo = super().clean(data, initial)
        return procesar(archivo) if archivo else None


class FotoForm(forms.Form):
    foto = CampoFoto(label="Nueva foto", required=True)


class ReporteForm(forms.ModelForm):
    class Meta:
        model = Reporte
        fields = ["motivo", "detalle"]

    def validate_constraints(self):
        pass  # El duplicado se controla en el servicio.
