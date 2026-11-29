from datetime import date

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import serializers, status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.citas import servicios
from apps.citas.models import Cita, Especialidad, Profesional

from .errores import error_api
from .serializers import (CitaActualizarSerializer, CitaCrearSerializer, CitaSerializer,
                          EspecialidadSerializer, ProfesionalSerializer)

User = get_user_model()


def _datos_paciente(usuario, token):
    return {"token": token.key,
            "paciente": {"id": usuario.pk, "nombre": usuario.get_full_name() or usuario.username,
                         "correo": usuario.email}}


# ---------------------------------------------------------------- Autenticación
class RegistroSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=150)
    correo = serializers.EmailField()
    clave = serializers.CharField(write_only=True)


class Registro(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        s = RegistroSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        correo = s.validated_data["correo"].lower()
        if User.objects.filter(username=correo).exists():
            raise serializers.ValidationError({"correo": ["Ya existe una cuenta con este correo."]})
        usuario = User(username=correo, email=correo, first_name=s.validated_data["nombre"])
        try:
            validate_password(s.validated_data["clave"], user=usuario)
        except DjangoValidationError as e:
            raise serializers.ValidationError({"clave": list(e.messages)})
        usuario.set_password(s.validated_data["clave"])
        usuario.save()
        token, _ = Token.objects.get_or_create(user=usuario)
        return Response(_datos_paciente(usuario, token), status=status.HTTP_201_CREATED)


class LoginSerializer(serializers.Serializer):
    correo = serializers.CharField()
    clave = serializers.CharField()


class Login(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        s = LoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        usuario = authenticate(username=s.validated_data["correo"].lower(), password=s.validated_data["clave"])
        if usuario is None or not usuario.is_active:
            raise error_api(401, "credenciales_incorrectas", "Correo o contraseña incorrectos.")
        token, _ = Token.objects.get_or_create(user=usuario)
        return Response(_datos_paciente(usuario, token))


# ------------------------------------------------------------------- Catálogos
class EspecialidadLista(APIView):
    def get(self, request):
        return Response(EspecialidadSerializer(Especialidad.objects.all(), many=True).data)


class ProfesionalLista(APIView):
    def get(self, request):
        profesionales = Profesional.objects.filter(activo=True).select_related("especialidad")
        especialidad = request.query_params.get("especialidad")
        if especialidad:
            if not especialidad.isdigit():
                raise error_api(400, "parametro_invalido", "El parámetro especialidad debe ser un número.")
            profesionales = profesionales.filter(especialidad_id=int(especialidad))
        return Response(ProfesionalSerializer(profesionales, many=True).data)


class Disponibilidad(APIView):
    def get(self, request, pk):
        try:
            profesional = Profesional.objects.select_related("especialidad").get(pk=pk)
        except Profesional.DoesNotExist:
            raise error_api(404, "no_encontrado", "El profesional no existe.")
        try:
            fecha = date.fromisoformat(request.query_params.get("fecha", ""))
        except ValueError:
            raise error_api(400, "fecha_invalida", "Indica la fecha en formato AAAA-MM-DD.")
        return Response({"fecha": fecha.isoformat(), "profesional": profesional.pk,
                         "horas": servicios.horas_disponibles(profesional, fecha)})


# ----------------------------------------------------------------------- Citas
def _citas_del_usuario(request):
    return Cita.objects.filter(usuario=request.user).select_related("profesional__especialidad")


class CitaListaCrear(APIView):
    def get(self, request):
        citas = _citas_del_usuario(request)
        filtro = request.query_params.get("estado")
        activas = [Cita.PENDIENTE, Cita.CONFIRMADA]
        if filtro == "proximas":
            citas = citas.filter(fecha__gte=date.today(), estado__in=activas)
        elif filtro == "historial":
            citas = citas.exclude(fecha__gte=date.today(), estado__in=activas)
        elif filtro:
            raise error_api(400, "parametro_invalido", "El parámetro estado debe ser proximas o historial.")
        return Response(CitaSerializer(citas, many=True).data)

    def post(self, request):
        s = CitaCrearSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        datos = s.validated_data
        try:
            cita = Cita.objects.create(
                usuario=request.user, paciente=request.user.get_full_name() or request.user.username,
                profesional=datos["profesional"], fecha=datos["fecha"], hora=datos["hora"],
                motivo=datos["motivo"], estado=Cita.PENDIENTE)
        except IntegrityError:
            # Dos personas reservaron a la vez: gana la primera, la restricción de la base de datos lo garantiza
            raise error_api(409, "hora_ocupada", "El profesional ya tiene una cita agendada en esa fecha y hora.")
        return Response(CitaSerializer(cita).data, status=status.HTTP_201_CREATED)


class CitaDetalle(APIView):
    def _cita(self, request, pk):
        try:
            return _citas_del_usuario(request).get(pk=pk)
        except Cita.DoesNotExist:
            raise error_api(404, "no_encontrado", "La cita no existe.")

    def get(self, request, pk):
        return Response(CitaSerializer(self._cita(request, pk)).data)

    def patch(self, request, pk):
        cita = self._cita(request, pk)
        s = CitaActualizarSerializer(cita, data=request.data)
        s.is_valid(raise_exception=True)
        datos = s.validated_data
        if datos.get("estado") == Cita.CANCELADA:
            cita.estado = Cita.CANCELADA
        else:
            cita.fecha, cita.hora, cita.estado = datos["fecha"], datos["hora"], Cita.PENDIENTE
        try:
            cita.save()
        except IntegrityError:
            raise error_api(409, "hora_ocupada", "El profesional ya tiene una cita agendada en esa fecha y hora.")
        return Response(CitaSerializer(cita).data)
