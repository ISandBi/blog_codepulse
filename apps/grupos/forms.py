from django import forms

from apps.moderacion.filtro import SinGroserias
from apps.moderacion.forms import CampoFoto
from apps.usuarios.models import Identificador, validar_identificador

from .models import Discusion, Grupo, Respuesta


class GrupoForm(SinGroserias, forms.ModelForm):
    foto = CampoFoto(label="Foto del grupo (opcional)")

    class Meta:
        model = Grupo
        fields = ["nombre", "slug", "descripcion", "acceso", "color"]
        widgets = {"descripcion": forms.Textarea(attrs={"rows": 3})}
        help_texts = {"slug": "Para mencionarlo con @. Por ejemplo: club-python. No se puede cambiar."}

    def clean_slug(self):
        slug = self.cleaned_data["slug"]
        validar_identificador(slug)
        if slug == "nuevo" or Identificador.objects.filter(nombre=slug).exists():
            raise forms.ValidationError("Ese identificador ya está en uso.")
        return slug

    def validate_unique(self):
        pass  # Lo garantiza la reserva del identificador.


class DiscusionForm(SinGroserias, forms.ModelForm):
    class Meta:
        model = Discusion
        fields = ["titulo", "contenido"]
        widgets = {"contenido": forms.Textarea(attrs={"rows": 5, "data-menciones": True})}


class RespuestaForm(SinGroserias, forms.ModelForm):
    class Meta:
        model = Respuesta
        fields = ["contenido"]
        widgets = {"contenido": forms.Textarea(attrs={"rows": 3, "data-menciones": True})}
