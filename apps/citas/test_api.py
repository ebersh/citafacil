from datetime import date, time, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import Cita, Especialidad, Profesional

API = "/api/v1/"


def manana():
    return date.today() + timedelta(days=1)


class ApiBase(TestCase):
    def setUp(self):
        self.esp = Especialidad.objects.create(nombre="Medicina general", duracion_minutos=20)
        self.esp2 = Especialidad.objects.create(nombre="Pediatría", duracion_minutos=30)
        self.prof = Profesional.objects.create(nombre="Dra. Rojas", especialidad=self.esp)
        self.inactivo = Profesional.objects.create(nombre="Dr. Inactivo", especialidad=self.esp, activo=False)
        self.pediatra = Profesional.objects.create(nombre="Dra. Soto", especialidad=self.esp2)
        self.ana = User.objects.create_user("ana@correo.cl", "ana@correo.cl", "ClaveSegura123", first_name="Ana")
        self.beto = User.objects.create_user("beto@correo.cl", "beto@correo.cl", "ClaveSegura123", first_name="Beto")
        self.client = APIClient()

    def como(self, usuario):
        token, _ = Token.objects.get_or_create(user=usuario)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def crear_cita(self, usuario, hora=time(10, 0), fecha=None, estado=Cita.PENDIENTE, profesional=None):
        return Cita.objects.create(
            usuario=usuario, paciente=usuario.first_name, profesional=profesional or self.prof,
            fecha=fecha or manana(), hora=hora, estado=estado)

    def datos_cita(self, **extra):
        datos = {"profesional": self.prof.pk, "fecha": manana().isoformat(), "hora": "10:00", "motivo": "Control"}
        datos.update(extra)
        return datos


class AutenticacionApiTests(ApiBase):
    def test_registro_y_login(self):
        r = self.client.post(API + "auth/registro/", {"nombre": "Carla", "correo": "Carla@Correo.cl", "clave": "OtraClave456"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertIn("token", r.data)
        self.assertEqual(r.data["paciente"]["nombre"], "Carla")
        r = self.client.post(API + "auth/login/", {"correo": "carla@correo.cl", "clave": "OtraClave456"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIn("token", r.data)
        self.assertFalse(User.objects.get(username="carla@correo.cl").is_staff)

    def test_registro_correo_repetido_y_clave_debil(self):
        r = self.client.post(API + "auth/registro/", {"nombre": "X", "correo": "ana@correo.cl", "clave": "OtraClave456"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["codigo"], "datos_invalidos")
        r = self.client.post(API + "auth/registro/", {"nombre": "X", "correo": "nuevo@correo.cl", "clave": "123"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_login_incorrecto(self):
        r = self.client.post(API + "auth/login/", {"correo": "ana@correo.cl", "clave": "mala"}, format="json")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.data["codigo"], "credenciales_incorrectas")

    def test_endpoints_requieren_token(self):
        for ruta in ["especialidades/", "profesionales/", "citas/"]:
            r = self.client.get(API + ruta)
            self.assertEqual(r.status_code, 401, ruta)
            self.assertIn("codigo", r.data)


class CatalogosApiTests(ApiBase):
    def setUp(self):
        super().setUp()
        self.como(self.ana)

    def test_especialidades(self):
        r = self.client.get(API + "especialidades/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual({e["nombre"] for e in r.data}, {"Medicina general", "Pediatría"})

    def test_profesionales_solo_activos_y_filtro(self):
        r = self.client.get(API + "profesionales/")
        self.assertEqual({p["nombre"] for p in r.data}, {"Dra. Rojas", "Dra. Soto"})
        r = self.client.get(API + f"profesionales/?especialidad={self.esp2.pk}")
        self.assertEqual([p["nombre"] for p in r.data], ["Dra. Soto"])
        self.assertEqual(self.client.get(API + "profesionales/?especialidad=abc").status_code, 400)


class DisponibilidadApiTests(ApiBase):
    def setUp(self):
        super().setUp()
        self.como(self.ana)

    def url(self, fecha, pk=None):
        return API + f"profesionales/{pk or self.prof.pk}/disponibilidad/?fecha={fecha}"

    def test_horas_del_dia(self):
        r = self.client.get(self.url(manana().isoformat()))
        self.assertEqual(r.status_code, 200)
        horas = r.data["horas"]
        self.assertEqual((horas[0]["hora"], horas[-1]["hora"], len(horas)), ("09:00", "17:40", 27))
        self.assertTrue(all(h["libre"] for h in horas))

    def test_hora_ocupada_y_cancelada(self):
        cita = self.crear_cita(self.beto, hora=time(10, 0))
        libre = lambda: {h["hora"]: h["libre"] for h in self.client.get(self.url(manana().isoformat())).data["horas"]}["10:00"]
        self.assertFalse(libre())
        cita.estado = Cita.CANCELADA
        cita.save()
        self.assertTrue(libre())

    def test_fecha_pasada_sin_horas_libres(self):
        ayer = (date.today() - timedelta(days=1)).isoformat()
        self.assertFalse(any(h["libre"] for h in self.client.get(self.url(ayer)).data["horas"]))

    def test_errores(self):
        self.assertEqual(self.client.get(self.url("mañana")).status_code, 400)
        self.assertEqual(self.client.get(self.url(manana().isoformat(), pk=9999)).status_code, 404)


class CitasApiTests(ApiBase):
    def setUp(self):
        super().setUp()
        self.como(self.ana)

    def test_crear_cita(self):
        r = self.client.post(API + "citas/", self.datos_cita(), format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual((r.data["estado"], r.data["hora"], r.data["profesional_nombre"]), ("PEN", "10:00", "Dra. Rojas"))
        cita = Cita.objects.get()
        self.assertEqual((cita.usuario, cita.paciente), (self.ana, "Ana"))

    def test_doble_reserva_da_409(self):
        self.crear_cita(self.beto, hora=time(10, 0))
        r = self.client.post(API + "citas/", self.datos_cita(), format="json")
        self.assertEqual((r.status_code, r.data["codigo"]), (409, "hora_ocupada"))

    def test_validaciones_de_reserva(self):
        casos = [
            (self.datos_cita(fecha=(date.today() - timedelta(days=1)).isoformat()), "fecha_pasada"),
            (self.datos_cita(hora="07:00"), "hora_invalida"),
            (self.datos_cita(hora="10:10"), "hora_invalida"),
            (self.datos_cita(profesional=self.inactivo.pk), "profesional_no_disponible"),
        ]
        for datos, codigo in casos:
            r = self.client.post(API + "citas/", datos, format="json")
            self.assertEqual((r.status_code, r.data["codigo"]), (400, codigo), datos)
        self.assertEqual(Cita.objects.count(), 0)

    def test_datos_incompletos(self):
        r = self.client.post(API + "citas/", {"fecha": manana().isoformat()}, format="json")
        self.assertEqual((r.status_code, r.data["codigo"]), (400, "datos_invalidos"))

    def test_listar_solo_las_propias_y_filtrar(self):
        propia = self.crear_cita(self.ana, hora=time(9, 0))
        self.crear_cita(self.beto, hora=time(9, 20))
        vieja = self.crear_cita(self.ana, hora=time(11, 0), fecha=date.today() - timedelta(days=3), estado=Cita.ATENDIDA)
        cancelada = self.crear_cita(self.ana, hora=time(12, 0), estado=Cita.CANCELADA)
        ids = lambda q="": {c["id"] for c in self.client.get(API + "citas/" + q).data}
        self.assertEqual(ids(), {propia.pk, vieja.pk, cancelada.pk})
        self.assertEqual(ids("?estado=proximas"), {propia.pk})
        self.assertEqual(ids("?estado=historial"), {vieja.pk, cancelada.pk})
        self.assertEqual(self.client.get(API + "citas/?estado=otro").status_code, 400)

    def test_reprogramar(self):
        cita = self.crear_cita(self.ana, hora=time(10, 0), estado=Cita.CONFIRMADA)
        r = self.client.patch(API + f"citas/{cita.pk}/", {"fecha": manana().isoformat(), "hora": "11:00"}, format="json")
        self.assertEqual((r.status_code, r.data["hora"], r.data["estado"]), (200, "11:00", "PEN"))

    def test_reprogramar_a_hora_ocupada(self):
        cita = self.crear_cita(self.ana, hora=time(10, 0))
        self.crear_cita(self.beto, hora=time(11, 0))
        r = self.client.patch(API + f"citas/{cita.pk}/", {"fecha": manana().isoformat(), "hora": "11:00"}, format="json")
        self.assertEqual((r.status_code, r.data["codigo"]), (409, "hora_ocupada"))

    def test_reprogramar_a_la_misma_hora_no_choca_consigo_misma(self):
        cita = self.crear_cita(self.ana, hora=time(10, 0))
        r = self.client.patch(API + f"citas/{cita.pk}/", {"fecha": manana().isoformat(), "hora": "10:00"}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_cancelar_y_estados_no_permitidos(self):
        cita = self.crear_cita(self.ana)
        r = self.client.patch(API + f"citas/{cita.pk}/", {"estado": "ATE"}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.patch(API + f"citas/{cita.pk}/", {"estado": "CAN"}, format="json")
        self.assertEqual((r.status_code, r.data["estado"]), (200, "CAN"))
        # una cita cancelada ya no se puede modificar
        r = self.client.patch(API + f"citas/{cita.pk}/", {"estado": "CAN"}, format="json")
        self.assertEqual((r.status_code, r.data["codigo"]), (400, "cita_no_modificable"))

    def test_no_se_puede_ver_ni_modificar_citas_ajenas(self):
        ajena = self.crear_cita(self.beto)
        self.assertEqual(self.client.get(API + f"citas/{ajena.pk}/").status_code, 404)
        self.assertEqual(self.client.patch(API + f"citas/{ajena.pk}/", {"estado": "CAN"}, format="json").status_code, 404)
