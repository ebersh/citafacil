from django.core.management.base import BaseCommand

from apps.citas.models import Especialidad, Profesional


class Command(BaseCommand):
    help = "Carga especialidades y profesionales de ejemplo para probar la aplicación."

    def handle(self, *args, **options):
        datos = {
            ("Medicina general", 20): ["Dra. Ana Rojas", "Dr. Luis Vera"],
            ("Pediatría", 30): ["Dra. Carla Soto"],
            ("Kinesiología", 45): ["Dr. Pablo Núñez"],
        }
        for (nombre, minutos), profesionales in datos.items():
            esp, _ = Especialidad.objects.get_or_create(
                nombre=nombre, defaults={"duracion_minutos": minutos})
            for prof in profesionales:
                Profesional.objects.get_or_create(nombre=prof, defaults={"especialidad": esp})
        self.stdout.write(self.style.SUCCESS("Datos de ejemplo cargados."))
