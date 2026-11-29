from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # API REST para la aplicación móvil
    path("api/v1/", include("apps.citas.api.urls")),
    # Plataforma web del personal
    path("", include("apps.citas.urls")),
]
