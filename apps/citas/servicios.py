"""Lógica de negocio compartida por la plataforma web y la API móvil."""
from datetime import datetime, time, timedelta

from django.conf import settings
from django.utils import timezone

from .models import Cita


def _hora(texto):
    horas, minutos = texto.split(":")
    return time(int(horas), int(minutos))


def horas_disponibles(profesional, fecha, excluir_pk=None):
    """Devuelve la lista de horas del día con su estado: [{"hora": "09:00", "libre": True}, ...].

    Las horas se calculan desde el horario de atención y la duración de la especialidad.
    Una hora no está libre si se cruza con una cita activa (no cancelada) del profesional,
    si ya pasó, o si el profesional no está disponible para agendar.
    Con excluir_pk se ignora esa cita (útil al reprogramar una cita sobre su propia hora).
    """
    duracion = timedelta(minutes=profesional.especialidad.duracion_minutos)
    inicio = datetime.combine(fecha, _hora(settings.CITAS_HORA_INICIO))
    fin = datetime.combine(fecha, _hora(settings.CITAS_HORA_FIN))

    citas = Cita.objects.filter(profesional=profesional, fecha=fecha).exclude(estado=Cita.CANCELADA)
    if excluir_pk:
        citas = citas.exclude(pk=excluir_pk)
    ocupadas = [datetime.combine(fecha, hora) for hora in citas.values_list("hora", flat=True)]
    ahora = timezone.localtime().replace(tzinfo=None)

    resultado = []
    actual = inicio
    while actual + duracion <= fin:
        cruza = any(actual <= o < actual + duracion for o in ocupadas)
        libre = profesional.activo and not cruza and actual > ahora
        resultado.append({"hora": actual.strftime("%H:%M"), "libre": libre})
        actual += duracion
    return resultado


def hora_ocupada(profesional, fecha, hora, excluir_pk=None):
    """True si el profesional ya tiene una cita activa exactamente en esa fecha y hora."""
    consulta = Cita.objects.filter(profesional=profesional, fecha=fecha, hora=hora).exclude(
        estado=Cita.CANCELADA)
    if excluir_pk:
        consulta = consulta.exclude(pk=excluir_pk)
    return consulta.exists()
