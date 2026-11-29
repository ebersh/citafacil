from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.urls import reverse_lazy


class Trazable(models.Model):
    """Clase abstracta: registra cuándo se creó y se modificó cada registro."""
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class BaseNombre(Trazable):
    """Clase abstracta con un nombre (equivale a BaseName del CRUD base)."""
    nombre = models.CharField(max_length=150, verbose_name="Nombre")

    class Meta:
        abstract = True

    def __str__(self):
        return self.nombre


class Especialidad(BaseNombre):
    duracion_minutos = models.PositiveSmallIntegerField(
        default=30, verbose_name="Duración de la atención (minutos)")

    class Meta:
        verbose_name = "Especialidad"
        verbose_name_plural = "Especialidades"
        ordering = ["nombre"]


class Profesional(BaseNombre):
    especialidad = models.ForeignKey(
        Especialidad, on_delete=models.PROTECT, verbose_name="Especialidad")
    activo = models.BooleanField(default=True, verbose_name="Disponible para agendar")

    class Meta:
        verbose_name = "Profesional"
        verbose_name_plural = "Profesionales"
        ordering = ["nombre"]


class Cita(Trazable):
    PENDIENTE, CONFIRMADA, ATENDIDA, CANCELADA = "PEN", "CON", "ATE", "CAN"
    ESTADOS = [
        (PENDIENTE, "Pendiente"),
        (CONFIRMADA, "Confirmada"),
        (ATENDIDA, "Atendida"),
        (CANCELADA, "Cancelada"),
    ]

    # Usuario de la app móvil que reservó la cita (vacío si la registró el personal desde la web)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="citas", verbose_name="Usuario")
    paciente = models.CharField(max_length=150, verbose_name="Paciente")
    telefono = models.CharField(max_length=20, blank=True, verbose_name="Teléfono")
    profesional = models.ForeignKey(
        Profesional, on_delete=models.PROTECT, verbose_name="Profesional")
    fecha = models.DateField(verbose_name="Fecha")
    hora = models.TimeField(verbose_name="Hora")
    motivo = models.CharField(max_length=256, blank=True, verbose_name="Motivo de la consulta")
    estado = models.CharField(
        max_length=3, choices=ESTADOS, default=PENDIENTE, verbose_name="Estado")

    class Meta:
        verbose_name = "Cita"
        verbose_name_plural = "Citas"
        ordering = ["fecha", "hora"]
        constraints = [
            # Regla de negocio a nivel de base de datos: un profesional no puede
            # tener dos citas activas a la misma fecha y hora.
            models.UniqueConstraint(
                fields=["profesional", "fecha", "hora"],
                condition=~Q(estado="CAN"),
                name="cita_unica_por_profesional_fecha_hora",
            )
        ]

    def __str__(self):
        return f"{self.paciente} - {self.fecha} {self.hora:%H:%M}"

    def clean(self):
        """Misma regla, con un mensaje claro para el usuario."""
        super().clean()
        if self.profesional_id and self.fecha and self.hora and self.estado != self.CANCELADA:
            choque = Cita.objects.filter(
                profesional_id=self.profesional_id, fecha=self.fecha, hora=self.hora
            ).exclude(estado=self.CANCELADA).exclude(pk=self.pk)
            if choque.exists():
                raise ValidationError(
                    "El profesional ya tiene una cita agendada en esa fecha y hora.")

    def get_detail_url(self):
        return reverse_lazy("citas:cita-detalle", kwargs={"pk": self.pk})

    def get_edit_url(self):
        return reverse_lazy("citas:cita-editar", kwargs={"pk": self.pk})

    def get_delete_url(self):
        return reverse_lazy("citas:cita-eliminar", kwargs={"pk": self.pk})
