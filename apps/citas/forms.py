from datetime import date

from django import forms

from .models import Cita, Especialidad, Profesional

SELECT = {"class": "browser-default"}


class CitaForm(forms.ModelForm):
    class Meta:
        model = Cita
        fields = ["paciente", "telefono", "profesional", "fecha", "hora", "motivo", "estado"]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}),
            "hora": forms.TimeInput(attrs={"type": "time"}),
            "profesional": forms.Select(attrs=SELECT),
            "estado": forms.Select(attrs=SELECT),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo se pueden agendar profesionales disponibles
        self.fields["profesional"].queryset = Profesional.objects.filter(activo=True)

    def clean_fecha(self):
        fecha = self.cleaned_data["fecha"]
        # Las citas nuevas no pueden quedar en el pasado
        if self.instance.pk is None and fecha < date.today():
            raise forms.ValidationError("La fecha no puede estar en el pasado.")
        return fecha


class ProfesionalForm(forms.ModelForm):
    class Meta:
        model = Profesional
        fields = ["nombre", "especialidad", "activo"]
        widgets = {"especialidad": forms.Select(attrs=SELECT)}


class EspecialidadForm(forms.ModelForm):
    class Meta:
        model = Especialidad
        fields = ["nombre", "duracion_minutos"]


class LoginForm(forms.Form):
    username = forms.CharField(label="Usuario")
    password = forms.CharField(widget=forms.PasswordInput, label="Contraseña")
