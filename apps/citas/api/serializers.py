from datetime import date

from rest_framework import serializers

from apps.citas import servicios
from apps.citas.models import Cita, Especialidad, Profesional

from .errores import error_api


class EspecialidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Especialidad
        fields = ["id", "nombre", "duracion_minutos"]


class ProfesionalSerializer(serializers.ModelSerializer):
    especialidad_nombre = serializers.CharField(source="especialidad.nombre", read_only=True)

    class Meta:
        model = Profesional
        fields = ["id", "nombre", "especialidad", "especialidad_nombre"]


class CitaSerializer(serializers.ModelSerializer):
    """Cómo se muestra una cita a la app móvil."""
    profesional_nombre = serializers.CharField(source="profesional.nombre", read_only=True)
    especialidad = serializers.CharField(source="profesional.especialidad.nombre", read_only=True)
    hora = serializers.TimeField(format="%H:%M")
    estado_texto = serializers.CharField(source="get_estado_display", read_only=True)

    class Meta:
        model = Cita
        fields = ["id", "profesional", "profesional_nombre", "especialidad", "fecha", "hora",
                  "motivo", "estado", "estado_texto"]


def validar_reserva(profesional, fecha, hora, excluir_pk=None):
    """Mismas reglas que la plataforma web: profesional disponible, fecha no pasada, hora válida y libre."""
    if not profesional.activo:
        raise error_api(400, "profesional_no_disponible", "El profesional no está disponible para agendar.")
    if fecha < date.today():
        raise error_api(400, "fecha_pasada", "La fecha no puede estar en el pasado.")
    # Se comprueba primero si la hora ya está tomada, para responder 409 (conflicto)
    if servicios.hora_ocupada(profesional, fecha, hora, excluir_pk):
        raise error_api(409, "hora_ocupada", "El profesional ya tiene una cita agendada en esa fecha y hora.")
    horas = {h["hora"]: h["libre"] for h in servicios.horas_disponibles(profesional, fecha, excluir_pk)}
    clave = hora.strftime("%H:%M")
    if clave not in horas:
        raise error_api(400, "hora_invalida", "La hora está fuera del horario de atención.")
    if not horas[clave]:
        raise error_api(400, "hora_no_disponible", "Esa hora ya no está disponible.")


class CitaCrearSerializer(serializers.Serializer):
    profesional = serializers.PrimaryKeyRelatedField(queryset=Profesional.objects.select_related("especialidad"))
    fecha = serializers.DateField()
    hora = serializers.TimeField(input_formats=["%H:%M", "%H:%M:%S"])
    motivo = serializers.CharField(max_length=256, required=False, allow_blank=True, default="")

    def validate(self, datos):
        validar_reserva(datos["profesional"], datos["fecha"], datos["hora"])
        return datos


class CitaActualizarSerializer(serializers.Serializer):
    """Reprogramar (fecha y hora) o cancelar (estado = CAN)."""
    fecha = serializers.DateField(required=False)
    hora = serializers.TimeField(required=False, input_formats=["%H:%M", "%H:%M:%S"])
    estado = serializers.ChoiceField(choices=[Cita.CANCELADA], required=False)

    def validate(self, datos):
        cita = self.instance
        if cita.estado not in (Cita.PENDIENTE, Cita.CONFIRMADA):
            raise error_api(400, "cita_no_modificable", "Solo se pueden modificar citas pendientes o confirmadas.")
        if not datos:
            raise serializers.ValidationError("Indica fecha y hora, o estado CAN.")
        if "estado" in datos:
            if "fecha" in datos or "hora" in datos:
                raise serializers.ValidationError("No se puede cancelar y reprogramar a la vez.")
            return datos
        if "fecha" not in datos or "hora" not in datos:
            raise serializers.ValidationError("Para reprogramar se necesitan fecha y hora.")
        validar_reserva(cita.profesional, datos["fecha"], datos["hora"], excluir_pk=cita.pk)
        return datos
