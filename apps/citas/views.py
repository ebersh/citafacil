from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CitaForm, EspecialidadForm, LoginForm, ProfesionalForm
from .models import Cita, Especialidad, Profesional


# El panel web es solo para el personal del centro (is_staff). Los pacientes usan la app móvil.
personal_required = user_passes_test(lambda u: u.is_active and u.is_staff)


# ---------------------------------------------------------------- Autenticación
def log_in(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("citas:inicio")
    form = LoginForm(request.POST or None)
    context = {"message": None, "form": form, "boton": "Entrar"}
    if request.method == "POST" and form.is_valid():
        # authenticate devuelve un User si las credenciales son válidas, o None
        user = authenticate(**form.cleaned_data)
        if user is not None and user.is_active and not user.is_staff:
            context["message"] = "Este panel es solo para el personal del centro."
        elif user is not None and user.is_active:
            login(request, user)
            return redirect("citas:inicio")
        else:
            context["message"] = "Usuario o contraseña incorrecta"
    return render(request, "citas/login.html", context)


@login_required
def log_out(request):
    logout(request)
    return redirect("citas:log-in")


# ------------------------------------------------- Funciones auxiliares (DRY)
def _guardar_formulario(request, form_class, instancia, destino, titulo, mensaje_ok):
    """Crea o edita un registro según 'instancia' (None = crear)."""
    form = form_class(request.POST or None, instance=instancia)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, mensaje_ok)
        return redirect(destino)
    return render(request, "citas/form.html",
                  {"form": form, "titulo": titulo, "boton": "Guardar", "volver": destino})


def _eliminar(request, instancia, destino, titulo):
    """Elimina solo por POST, tras una pantalla de confirmación."""
    if request.method == "POST":
        try:
            instancia.delete()
            messages.success(request, "Registro eliminado correctamente.")
        except ProtectedError:
            messages.error(
                request, "No se puede eliminar: hay registros que dependen de este.")
        return redirect(destino)
    return render(request, "citas/confirmar_eliminar.html",
                  {"objeto": instancia, "titulo": titulo, "volver": destino})


# ------------------------------------------------------------------------ Citas
@personal_required
def cita_lista(request):
    citas = Cita.objects.select_related("profesional", "profesional__especialidad")
    q = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "")
    if q:
        citas = citas.filter(paciente__icontains=q)
    if estado:
        citas = citas.filter(estado=estado)
    return render(request, "citas/lista.html", {
        "citas": citas, "q": q, "estado": estado, "estados": Cita.ESTADOS})


@personal_required
def cita_detalle(request, pk):
    cita = get_object_or_404(Cita, pk=pk)
    return render(request, "citas/detalle.html", {"cita": cita})


@personal_required
def cita_crear(request):
    return _guardar_formulario(request, CitaForm, None, "citas:inicio",
                               "Agendar nueva cita", "Cita agendada correctamente.")


@personal_required
def cita_editar(request, pk):
    cita = get_object_or_404(Cita, pk=pk)
    return _guardar_formulario(request, CitaForm, cita, "citas:inicio",
                               "Editar cita", "Cita actualizada correctamente.")


@personal_required
def cita_eliminar(request, pk):
    cita = get_object_or_404(Cita, pk=pk)
    return _eliminar(request, cita, "citas:inicio", "Eliminar cita")


# ------------------------------------------------------------------ Profesionales
@personal_required
def profesional_lista(request):
    profesionales = Profesional.objects.select_related("especialidad")
    return render(request, "citas/profesionales.html", {"profesionales": profesionales})


@personal_required
def profesional_crear(request):
    return _guardar_formulario(request, ProfesionalForm, None, "citas:profesionales",
                               "Nuevo profesional", "Profesional creado correctamente.")


@personal_required
def profesional_editar(request, pk):
    obj = get_object_or_404(Profesional, pk=pk)
    return _guardar_formulario(request, ProfesionalForm, obj, "citas:profesionales",
                               "Editar profesional", "Profesional actualizado correctamente.")


@personal_required
def profesional_eliminar(request, pk):
    obj = get_object_or_404(Profesional, pk=pk)
    return _eliminar(request, obj, "citas:profesionales", "Eliminar profesional")


# ------------------------------------------------------------------ Especialidades
@personal_required
def especialidad_lista(request):
    return render(request, "citas/especialidades.html",
                  {"especialidades": Especialidad.objects.all()})


@personal_required
def especialidad_crear(request):
    return _guardar_formulario(request, EspecialidadForm, None, "citas:especialidades",
                               "Nueva especialidad", "Especialidad creada correctamente.")


@personal_required
def especialidad_editar(request, pk):
    obj = get_object_or_404(Especialidad, pk=pk)
    return _guardar_formulario(request, EspecialidadForm, obj, "citas:especialidades",
                               "Editar especialidad", "Especialidad actualizada correctamente.")


@personal_required
def especialidad_eliminar(request, pk):
    obj = get_object_or_404(Especialidad, pk=pk)
    return _eliminar(request, obj, "citas:especialidades", "Eliminar especialidad")
