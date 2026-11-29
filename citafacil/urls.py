from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # Todas las rutas de la aplicación de citas
    path("", include("apps.citas.urls")),
]
