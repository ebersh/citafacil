from django.contrib import admin

from .models import Cita, Especialidad, Profesional


@admin.register(Especialidad)
class EspecialidadAdmin(admin.ModelAdmin):
    list_display = ("nombre", "duracion_minutos")


@admin.register(Profesional)
class ProfesionalAdmin(admin.ModelAdmin):
    list_display = ("nombre", "especialidad", "activo")
    list_filter = ("especialidad", "activo")


@admin.register(Cita)
class CitaAdmin(admin.ModelAdmin):
    list_display = ("paciente", "profesional", "fecha", "hora", "estado")
    list_filter = ("estado", "profesional")
    search_fields = ("paciente",)
