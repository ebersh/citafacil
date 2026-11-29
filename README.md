# CitaFácil – CRUD web de gestión de citas (Django)

Adaptación del CRUD de ejemplo `simple-crud-django` (películas y categorías) a una
aplicación de gestión de citas para centros de salud pequeños.

## Requisitos
- Python 3.10 o superior
- Django 4.2 y django-widget-tweaks (ver `requirements.txt`)

## Puesta en marcha local
```
python -m venv venv
venv\Scripts\activate          # en Windows (en Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py cargar_demo   # opcional: datos de ejemplo
python manage.py runserver
```
Abrir http://127.0.0.1:8000/ e iniciar sesión con el usuario creado.

## Pruebas automáticas
```
python manage.py test
```

## Estructura
- `citafacil/`: configuración del proyecto (settings, urls).
- `apps/citas/models.py`: modelos Especialidad, Profesional y Cita (con reglas de negocio).
- `apps/citas/forms.py`: formularios (ModelForm) y validaciones.
- `apps/citas/views.py`: vistas basadas en funciones, protegidas con `@login_required`.
- `apps/citas/urls.py`: rutas con nombre.
- `apps/citas/templates/citas/`: plantillas (herencia de `base.html` y formulario reutilizable).
- `apps/citas/tests.py`: pruebas automáticas.

## Equivalencias con el CRUD base
| CRUD base | CitaFácil |
|-----------|-----------|
| Movies (película) | Cita |
| Categories | Especialidad y Profesional |
| `BaseName` (abstracta) | `Trazable` y `BaseNombre` (abstractas) |
