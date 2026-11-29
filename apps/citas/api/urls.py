from django.urls import path

from . import views

urlpatterns = [
    path("auth/registro/", views.Registro.as_view()),
    path("auth/login/", views.Login.as_view()),
    path("especialidades/", views.EspecialidadLista.as_view()),
    path("profesionales/", views.ProfesionalLista.as_view()),
    path("profesionales/<int:pk>/disponibilidad/", views.Disponibilidad.as_view()),
    path("citas/", views.CitaListaCrear.as_view()),
    path("citas/<int:pk>/", views.CitaDetalle.as_view()),
]
