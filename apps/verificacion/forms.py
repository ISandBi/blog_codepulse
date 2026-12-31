from django import forms

from .models import SolicitudVerificacion


class VerificacionForm(forms.ModelForm):
    class Meta:
        model = SolicitudVerificacion
        fields = ["motivo", "descripcion", "adicional"]
        widgets = {c: forms.Textarea(attrs={"rows": 3}) for c in ["motivo", "descripcion", "adicional"]}

    def validate_constraints(self):
        pass  # La duplicada se controla en el servicio.
