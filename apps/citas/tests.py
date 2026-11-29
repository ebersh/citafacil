from datetime import date, time, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Cita, Especialidad, Profesional


class BaseTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("usuario", password="clave12345", is_staff=True)
        self.esp = Especialidad.objects.create(nombre="Medicina general", duracion_minutos=20)
        self.prof = Profesional.objects.create(nombre="Dra. Rojas", especialidad=self.esp)
        self.manana = date.today() + timedelta(days=1)

    def login(self):
        self.client.login(username="usuario", password="clave12345")

    def datos_cita(self, **extra):
        datos = {
            "paciente": "Juan Pérez", "telefono": "+56911111111",
            "profesional": self.prof.pk, "fecha": self.manana.isoformat(),
            "hora": "10:00", "motivo": "Control", "estado": Cita.PENDIENTE,
        }
        datos.update(extra)
        return datos


class AccesoTests(BaseTest):
    def test_vistas_requieren_login(self):
        r = self.client.get(reverse("citas:inicio"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/?next=", r["Location"])

    def test_login_correcto_e_incorrecto(self):
        malo = self.client.post(reverse("citas:log-in"), {"username": "usuario", "password": "x"})
        self.assertContains(malo, "Usuario o contraseña incorrecta")
        bueno = self.client.post(reverse("citas:log-in"), {"username": "usuario", "password": "clave12345"})
        self.assertRedirects(bueno, reverse("citas:inicio"))


class RolesTests(BaseTest):
    def test_paciente_no_entra_al_panel_web(self):
        User.objects.create_user("paciente", password="clave12345")  # sin is_staff
        r = self.client.post(reverse("citas:log-in"), {"username": "paciente", "password": "clave12345"})
        self.assertContains(r, "solo para el personal del centro")
        self.assertEqual(self.client.get(reverse("citas:inicio")).status_code, 302)

    def test_paciente_con_sesion_no_ve_el_panel(self):
        paciente = User.objects.create_user("paciente2", password="clave12345")
        self.client.force_login(paciente)
        r = self.client.get(reverse("citas:inicio"))
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith("/?next="))
        # la pantalla de login se muestra sin entrar en un bucle de redirecciones
        self.assertEqual(self.client.get(reverse("citas:log-in")).status_code, 200)


class CitaCrudTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.login()

    def test_crear_listar_detalle(self):
        r = self.client.post(reverse("citas:cita-crear"), self.datos_cita())
        self.assertRedirects(r, reverse("citas:inicio"))
        cita = Cita.objects.get()
        self.assertContains(self.client.get(reverse("citas:inicio")), "Juan Pérez")
        self.assertEqual(self.client.get(cita.get_detail_url()).status_code, 200)

    def test_editar(self):
        cita = Cita.objects.create(paciente="Ana", profesional=self.prof, fecha=self.manana, hora=time(9, 0))
        r = self.client.post(cita.get_edit_url(), self.datos_cita(paciente="Ana María", hora="11:00"))
        self.assertRedirects(r, reverse("citas:inicio"))
        cita.refresh_from_db()
        self.assertEqual((cita.paciente, cita.hora), ("Ana María", time(11, 0)))

    def test_eliminar_requiere_post_y_confirmacion(self):
        cita = Cita.objects.create(paciente="Ana", profesional=self.prof, fecha=self.manana, hora=time(9, 0))
        self.client.get(cita.get_delete_url())          # solo muestra confirmación
        self.assertEqual(Cita.objects.count(), 1)
        self.client.post(cita.get_delete_url())
        self.assertEqual(Cita.objects.count(), 0)

    def test_no_permite_doble_reserva(self):
        self.client.post(reverse("citas:cita-crear"), self.datos_cita())
        r = self.client.post(reverse("citas:cita-crear"), self.datos_cita(paciente="Otra persona"))
        self.assertContains(r, "ya tiene una cita agendada")
        self.assertEqual(Cita.objects.count(), 1)

    def test_hora_de_cita_cancelada_se_puede_reutilizar(self):
        Cita.objects.create(paciente="Ana", profesional=self.prof, fecha=self.manana,
                            hora=time(10, 0), estado=Cita.CANCELADA)
        r = self.client.post(reverse("citas:cita-crear"), self.datos_cita())
        self.assertRedirects(r, reverse("citas:inicio"))

    def test_no_permite_fecha_pasada(self):
        ayer = (date.today() - timedelta(days=1)).isoformat()
        r = self.client.post(reverse("citas:cita-crear"), self.datos_cita(fecha=ayer))
        self.assertContains(r, "no puede estar en el pasado")
        self.assertEqual(Cita.objects.count(), 0)

    def test_busqueda_por_paciente(self):
        Cita.objects.create(paciente="Ana", profesional=self.prof, fecha=self.manana, hora=time(9, 0))
        Cita.objects.create(paciente="Beatriz", profesional=self.prof, fecha=self.manana, hora=time(9, 30))
        r = self.client.get(reverse("citas:inicio"), {"q": "Bea"})
        self.assertContains(r, "Beatriz")
        self.assertNotContains(r, ">Ana<")


class CatalogosTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.login()

    def test_crud_profesional(self):
        r = self.client.post(reverse("citas:profesional-crear"),
                             {"nombre": "Dr. Vera", "especialidad": self.esp.pk, "activo": "on"})
        self.assertRedirects(r, reverse("citas:profesionales"))
        prof = Profesional.objects.get(nombre="Dr. Vera")
        self.client.post(reverse("citas:profesional-editar", args=[prof.pk]),
                         {"nombre": "Dr. Luis Vera", "especialidad": self.esp.pk})
        prof.refresh_from_db()
        self.assertEqual(prof.nombre, "Dr. Luis Vera")
        self.assertFalse(prof.activo)
        self.client.post(reverse("citas:profesional-eliminar", args=[prof.pk]))
        self.assertFalse(Profesional.objects.filter(pk=prof.pk).exists())

    def test_crud_especialidad_y_proteccion(self):
        r = self.client.post(reverse("citas:especialidad-crear"),
                             {"nombre": "Pediatría", "duracion_minutos": 30})
        self.assertRedirects(r, reverse("citas:especialidades"))
        # No se puede borrar una especialidad que tiene profesionales asociados
        self.client.post(reverse("citas:especialidad-eliminar", args=[self.esp.pk]))
        self.assertTrue(Especialidad.objects.filter(pk=self.esp.pk).exists())
