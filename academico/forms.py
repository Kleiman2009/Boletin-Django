from decimal import Decimal
from django import forms
from django.conf import settings
from .models import Grado, Materia, Estudiante, Calificacion, ObservacionBoletin


INPUT_CSS = (
    "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm "
    "focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
)


class GradoForm(forms.ModelForm):
    class Meta:
        model = Grado
        fields = ["nombre", "descripcion", "activo"]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ej: Décimo (10°)"}),
            "descripcion": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Breve descripción"}),
            "activo": forms.CheckboxInput(attrs={"class": "h-4 w-4 text-indigo-600 rounded"}),
        }


class MateriaForm(forms.ModelForm):
    class Meta:
        model = Materia
        fields = ["nombre", "codigo", "grado", "intensidad_horaria"]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ej: Matemáticas"}),
            "codigo": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ej: MAT-10"}),
            "grado": forms.Select(attrs={"class": INPUT_CSS}),
            "intensidad_horaria": forms.NumberInput(attrs={"class": INPUT_CSS, "min": 1, "max": 20}),
        }


class EstudianteForm(forms.ModelForm):
    class Meta:
        model = Estudiante
        fields = ["nombres", "apellidos", "identificacion", "grado", "grupo", "activo"]
        widgets = {
            "nombres": forms.TextInput(attrs={"class": INPUT_CSS}),
            "apellidos": forms.TextInput(attrs={"class": INPUT_CSS}),
            "identificacion": forms.TextInput(attrs={"class": INPUT_CSS}),
            "grado": forms.Select(attrs={"class": INPUT_CSS}),
            "grupo": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ej: A"}),
            "activo": forms.CheckboxInput(attrs={"class": "h-4 w-4 text-indigo-600 rounded"}),
        }


class CalificacionEditForm(forms.ModelForm):
    motivo = forms.CharField(
        label="Motivo de la modificación",
        required=False,
        widget=forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ej: Corrección de taller"}),
    )

    class Meta:
        model = Calificacion
        fields = ["concepto", "periodo", "valor"]
        widgets = {
            "concepto": forms.TextInput(attrs={"class": INPUT_CSS}),
            "periodo": forms.Select(attrs={"class": INPUT_CSS}),
            "valor": forms.NumberInput(
                attrs={
                    "class": INPUT_CSS,
                    "step": "0.1",
                    "min": settings.NOTA_MINIMA,
                    "max": settings.NOTA_MAXIMA,
                }
            ),
        }

    def clean_valor(self):
        valor = self.cleaned_data["valor"]
        if valor < Decimal(str(settings.NOTA_MINIMA)) or valor > Decimal(str(settings.NOTA_MAXIMA)):
            raise forms.ValidationError(
                f"La nota debe estar entre {settings.NOTA_MINIMA} y {settings.NOTA_MAXIMA}."
            )
        return valor


class ObservacionForm(forms.ModelForm):
    class Meta:
        model = ObservacionBoletin
        fields = ["texto"]
        widgets = {
            "texto": forms.Textarea(
                attrs={
                    "class": INPUT_CSS,
                    "rows": 3,
                    "placeholder": "Escribe observaciones académicas para el boletín...",
                }
            ),
        }
