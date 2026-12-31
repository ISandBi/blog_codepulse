from django import forms

from apps.moderacion.filtro import SinGroserias

from .models import Revision


class TextoForm(SinGroserias, forms.ModelForm):
    class Meta:
        model = Revision
        fields = ["titulo", "contenido"]
        widgets = {
            "titulo": forms.TextInput(attrs={"placeholder": "Título"}),
            "contenido": forms.Textarea(attrs={"rows": 14, "data-menciones": True, "placeholder": "Escribe aquí. Deja una línea en blanco entre párrafos."}),
        }

    def validate_constraints(self):
        # La restricción de revisión abierta la controla el servicio.
        pass
