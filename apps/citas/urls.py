from django.urls import include, path

from apps.citas import views

app_name = "citas"

citas_patterns = [
    path("", views.cita_lista, name="inicio"),
    path("crear/", views.cita_crear, name="cita-crear"),
    path("<int:pk>/", views.cita_detalle, name="cita-detalle"),
    path("<int:pk>/editar/", views.cita_editar, name="cita-editar"),
    path("<int:pk>/eliminar/", views.cita_eliminar, name="cita-eliminar"),
]

profesionales_patterns = [
    path("", views.profesional_lista, name="profesionales"),
    path("crear/", views.profesional_crear, name="profesional-crear"),
    path("<int:pk>/editar/", views.profesional_editar, name="profesional-editar"),
    path("<int:pk>/eliminar/", views.profesional_eliminar, name="profesional-eliminar"),
]

especialidades_patterns = [
    path("", views.especialidad_lista, name="especialidades"),
    path("crear/", views.especialidad_crear, name="especialidad-crear"),
    path("<int:pk>/editar/", views.especialidad_editar, name="especialidad-editar"),
    path("<int:pk>/eliminar/", views.especialidad_eliminar, name="especialidad-eliminar"),
]

urlpatterns = [
    path("", views.log_in, name="log-in"),
    path("salir/", views.log_out, name="log-out"),
    path("citas/", include(citas_patterns)),
    path("profesionales/", include(profesionales_patterns)),
    path("especialidades/", include(especialidades_patterns)),
]
