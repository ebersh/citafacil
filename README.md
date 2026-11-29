# CitaFácil

Gestión de citas para centros de salud pequeños: una **plataforma web** para el personal del centro,
una **API REST** y una **aplicación móvil** para los pacientes, todas sobre el mismo servidor Django.

Proyecto del curso APTC106 – Taller de Desarrollo Web y Móvil (UNAB Online).

## Estado del proyecto

| Parte | Estado | Cómo se comprobó |
|-------|--------|------------------|
| Plataforma web del personal (citas, profesionales, especialidades) | Funcional | 13 pruebas automáticas |
| API REST v1 para la app móvil (registro, login, catálogos, disponibilidad, citas) | Funcional | 20 pruebas automáticas y recorrido con `curl` |
| Configuración para la nube (gunicorn, WhiteNoise, `DATABASE_URL`) | Lista | Probada localmente con `DEBUG=0` y gunicorn; **aún no desplegada** en un proveedor |
| Mockups de la app móvil | Prototipo navegable | `mockups/prototipo.html` |
| Notificaciones push y recordatorios | Pendiente | Diseñados en `docs/integracion-api.md` |
| App Android y su APK | Pendiente | Ver la sección «Distribución de la app móvil» |

---

## 1. Ejecutar CitaFácil en otro equipo (sistema externo)

Requisitos: **Python 3.10 o superior** y **git**. No hace falta instalar ninguna base de datos (usa SQLite).

**1. Descargar el proyecto**
```bash
git clone https://github.com/<usuario>/citafacil.git
cd citafacil
```

**2. Crear el entorno virtual e instalar las dependencias**
```bash
python -m venv venv
venv\Scripts\activate            # Windows (PowerShell o CMD)
source venv/bin/activate         # Linux o Mac
pip install -r requirements.txt
```

**3. Crear la base de datos**
```bash
python manage.py migrate
```

**4. Crear un usuario del personal** (el panel web solo permite entrar a usuarios con permiso de personal)
```bash
python manage.py createsuperuser
```

**5. Cargar datos de ejemplo** (opcional: especialidades y profesionales)
```bash
python manage.py cargar_demo
```

**6. Iniciar el servidor**
```bash
python manage.py runserver
```

Abrir http://127.0.0.1:8000/ e iniciar sesión con el usuario del paso 4.
Para detener el servidor: `Ctrl + C`.

**7. Comprobar que todo funciona** (opcional)
```bash
python manage.py test
```
Debe terminar con `OK` (33 pruebas).

### Problemas frecuentes
| Síntoma | Solución |
|---------|----------|
| `python` no se reconoce | Usar `python3` (Linux/Mac) o reinstalar Python marcando «Add to PATH» (Windows) |
| «Este panel es solo para el personal del centro» | El usuario no es de personal: crear uno con `createsuperuser` |
| `Error: That port is already in use` | Usar otro puerto: `python manage.py runserver 8080` |

---

## 2. Probar la API móvil

Con el servidor en marcha (los ejemplos usan `curl`; en Windows usar `curl.exe`):

```bash
# 1. Crear una cuenta de paciente: entrega un token
curl -X POST http://127.0.0.1:8000/api/v1/auth/registro/ -H "Content-Type: application/json" \
     -d '{"nombre":"Camila","correo":"camila@correo.cl","clave":"UnaClaveLarga2026"}'

# 2. Usar el token en las demás llamadas
curl http://127.0.0.1:8000/api/v1/especialidades/ -H "Authorization: Token <token>"
curl "http://127.0.0.1:8000/api/v1/profesionales/1/disponibilidad/?fecha=2026-12-01" -H "Authorization: Token <token>"
curl -X POST http://127.0.0.1:8000/api/v1/citas/ -H "Authorization: Token <token>" -H "Content-Type: application/json" \
     -d '{"profesional":1,"fecha":"2026-12-01","hora":"10:00","motivo":"Control"}'
```
La lista completa de endpoints, errores y flujos está en [`docs/integracion-api.md`](docs/integracion-api.md).

---

## 3. Despliegue en la nube

El proyecto ya incluye lo que pide el tutorial de despliegue del curso: `Procfile`, `runtime.txt`,
`requirements.txt` con `gunicorn`, `whitenoise`, `dj-database-url` y `psycopg2-binary`, y un `.gitignore`.
La configuración se controla con variables de entorno:

| Variable | Para qué sirve | Ejemplo |
|----------|----------------|---------|
| `DJANGO_SECRET_KEY` | Clave secreta (obligatoria en producción) | una cadena larga y aleatoria |
| `DJANGO_DEBUG` | `0` en producción | `0` |
| `DJANGO_ALLOWED_HOSTS` | Dominios permitidos, separados por coma | `mi-app.herokuapp.com` |
| `CSRF_TRUSTED_ORIGINS` | Orígenes https de confianza | `https://mi-app.herokuapp.com` |
| `DATABASE_URL` | Base de datos (si no existe, usa SQLite) | `postgres://usuario:clave@host:5432/nombre` |
| `DJANGO_HTTPS` | `1` exige HTTPS y cookies seguras | `1` |

Pasos con Heroku (según el tutorial del curso):
```bash
heroku login
heroku create nombre-de-la-app
heroku config:set DJANGO_SECRET_KEY="<cadena aleatoria>" DJANGO_DEBUG=0 DJANGO_HTTPS=1 \
      DJANGO_ALLOWED_HOSTS=nombre-de-la-app.herokuapp.com CSRF_TRUSTED_ORIGINS=https://nombre-de-la-app.herokuapp.com
git push heroku main
heroku run python manage.py migrate
heroku run python manage.py createsuperuser
heroku open
```
**Importante:** Heroku eliminó sus planes gratuitos en noviembre de 2022, por lo que el complemento
`heroku-postgresql:hobby-dev` del tutorial ya no existe; hay que elegir un plan de pago disponible o usar otro proveedor.
Cualquier proveedor que ejecute `gunicorn citafacil.wsgi` y entregue una `DATABASE_URL` funciona con esta misma configuración.

---

## 4. Distribución de la app móvil (APK fuera de una tienda)

> **Estado:** el proyecto Android todavía no está construido, por lo que aún no hay un APK publicado.
> Esta sección documenta el procedimiento que se seguirá, para que cualquiera pueda instalar la app en su celular.

### Instalar el APK en un celular Android (usuario externo)
1. Descargar `citafacil-<versión>.apk` desde la sección **Releases** de este repositorio.
2. Opcional: comprobar que el archivo no fue alterado. Calcular `sha256sum citafacil-<versión>.apk` y comparar con el valor publicado en la Release.
3. Permitir la instalación desde ese origen: **Ajustes → Aplicaciones → Acceso especial → Instalar apps desconocidas** y elegir el navegador o el administrador de archivos usado.
4. Abrir el archivo descargado y pulsar **Instalar**.
5. Abrir CitaFácil e iniciar sesión con la cuenta de paciente.

Google está introduciendo una verificación de desarrolladores para las apps instaladas en dispositivos Android certificados
(desde el 30 de septiembre de 2026 en Indonesia, Singapur y Tailandia, y a nivel global desde 2027). Para pilotos pequeños existe una
**cuenta de distribución limitada** gratuita (hasta 20 dispositivos) y un «flujo avanzado» para instalar apps de desarrolladores no verificados.
Más información: <https://support.google.com/android-developer-console/answer/16561738>

### Generar el APK firmado (desarrolladores)
```bash
# 1. Crear la clave de firma UNA sola vez (guardarla fuera del repositorio; si se pierde no se podrá actualizar la app)
keytool -genkeypair -v -keystore citafacil.jks -alias citafacil -keyalg RSA -keysize 2048 -validity 10000

# 2. Compilar la versión de lanzamiento (la firma se configura en build.gradle con la ruta del .jks)
./gradlew assembleRelease

# 3. Verificar la firma y calcular la huella
apksigner verify --print-certs app/build/outputs/apk/release/app-release.apk
sha256sum app/build/outputs/apk/release/app-release.apk

# 4. Publicar el APK como versión del repositorio
gh release create v0.1.0 app/build/outputs/apk/release/app-release.apk --title "CitaFácil 0.1.0"
```
La clave de firma (`*.jks`) está en `.gitignore` y **nunca debe subirse** al repositorio.

---

## Mockups de la app móvil

Abrir `mockups/prototipo.html` en el navegador: prototipo navegable de 6 pantallas (inicio de sesión, inicio,
elegir profesional, fecha y hora, confirmación y mis citas), sin lógica real.
Imágenes: `mockups/pantallas-cuadricula.png` y `mockups/pantallas-todas.png`.

## Estructura del repositorio

```
citafacil/          configuración de Django (settings, urls, wsgi)
apps/citas/         modelos, vistas web, plantillas, servicios compartidos y pruebas
apps/citas/api/     API REST (serializadores, vistas, errores, rutas)
docs/               arquitectura e integración móvil/web
mockups/            prototipo navegable y capturas de las pantallas
Procfile            comando de arranque en la nube (gunicorn)
runtime.txt         versión de Python para el proveedor
requirements.txt    dependencias
```

## Origen

Adaptación del CRUD de ejemplo `simple-crud-django` (películas y categorías) entregado en clases.
