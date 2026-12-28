from django import forms

from .models import SolicitudAutor


class SolicitudForm(forms.ModelForm):
    class Meta:
        model = SolicitudAutor
        fields = ["tipo_contenido", "motivo"]
        widgets = {
            "tipo_contenido": forms.TextInput(attrs={"placeholder": "Tutoriales de Python, noticias del grupo..."}),
            "motivo": forms.Textarea(attrs={"rows": 5}),
        }

    def validate_constraints(self):
        pass  # La duplicada se controla en el servicio.
