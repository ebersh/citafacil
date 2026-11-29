# Integración móvil/web de CitaFácil

La plataforma web (personal del centro) y la app móvil (pacientes) usan **el mismo servidor Django,
las mismas reglas de negocio y la misma base de datos**. La web usa vistas y plantillas; la app móvil
consume la **API REST v1** en JSON. La API ya está implementada y probada; la app Android que la consumirá aún no.

![Arquitectura](arquitectura.png)

## Roles

| Rol | Cómo se crea | Qué puede hacer |
|-----|--------------|-----------------|
| Personal del centro | `createsuperuser` o el panel `/admin/` marcando «Es staff» | Entrar al panel web y administrar todas las citas, profesionales y especialidades |
| Paciente | Se registra desde la app (`POST /auth/registro/`) | Usar la API: reservar, reprogramar y cancelar **sus** citas. No puede entrar al panel web |

## Convenciones

- Prefijo `/api/v1/`, cuerpo en JSON UTF-8. En producción, solo sobre HTTPS.
- Fechas `AAAA-MM-DD` y horas `HH:MM`, zona horaria `America/Santiago`.
- Autenticación por token: cabecera `Authorization: Token <token>` (excepto registro e inicio de sesión).
- Errores con una estructura común: `{"codigo": "hora_ocupada", "detalle": "El profesional ya tiene una cita agendada en esa fecha y hora."}`
- Estados de una cita (los mismos de la web): `PEN` pendiente, `CON` confirmada, `ATE` atendida, `CAN` cancelada.
- Horario de atención: de 09:00 a 18:00, configurable en `CITAS_HORA_INICIO` y `CITAS_HORA_FIN`. Las horas se generan según la duración de la especialidad.

## Endpoints implementados

| Método y ruta | Pantalla | Cuerpo / parámetros | Respuesta |
|---------------|----------|---------------------|-----------|
| `POST /auth/registro/` | 1 Inicio de sesión | `nombre`, `correo`, `clave` | 201 con `token` y datos del paciente; 400 si el correo existe o la clave es débil |
| `POST /auth/login/` | 1 Inicio de sesión | `correo`, `clave` | 200 con `token`; 401 `credenciales_incorrectas` |
| `GET /especialidades/` | 3 Elegir profesional | – | Lista con `id`, `nombre`, `duracion_minutos` |
| `GET /profesionales/?especialidad=ID` | 3 Elegir profesional | `especialidad` (opcional) | Solo profesionales activos, con `especialidad_nombre` |
| `GET /profesionales/{id}/disponibilidad/?fecha=AAAA-MM-DD` | 4 Fecha y hora | `fecha` | `horas`: lista de `hora` y `libre`; 400 `fecha_invalida`; 404 |
| `POST /citas/` | 5 Confirmación | `profesional`, `fecha`, `hora`, `motivo` (opcional) | 201 con la cita (estado `PEN`) |
| `GET /citas/?estado=proximas\|historial` | 2 Inicio y 6 Mis citas | `estado` (opcional) | Citas del paciente autenticado |
| `GET /citas/{id}/` | – | – | La cita; 404 si no es del paciente |
| `PATCH /citas/{id}/` | 2 y 6 | `{"fecha","hora"}` para reprogramar, o `{"estado":"CAN"}` para cancelar | La cita actualizada; reprogramar la deja en `PEN` |

Errores de reserva (`POST /citas/` y `PATCH /citas/{id}/`):

| HTTP | `codigo` | Cuándo |
|------|----------|--------|
| 400 | `fecha_pasada` | La fecha ya pasó |
| 400 | `hora_invalida` | Fuera del horario de atención o no coincide con las horas de la especialidad |
| 400 | `hora_no_disponible` | La hora de hoy ya pasó |
| 400 | `profesional_no_disponible` | El profesional está marcado como no disponible |
| 400 | `cita_no_modificable` | La cita ya está cancelada o atendida |
| 409 | `hora_ocupada` | El profesional ya tiene una cita activa en esa fecha y hora |

Ejemplo de cita en las respuestas:

```json
{
  "id": 1, "profesional": 1, "profesional_nombre": "Dra. Ana Rojas", "especialidad": "Medicina general",
  "fecha": "2026-12-01", "hora": "10:00", "motivo": "Control", "estado": "PEN", "estado_texto": "Pendiente"
}
```

## Flujos principales

**Reserva desde el celular que aparece en la web**
1. La app pide especialidades, profesionales y disponibilidad (pantallas 3 y 4).
2. El paciente confirma y la app envía `POST /citas/`.
3. El servidor aplica las mismas reglas que la web y guarda la cita.
4. Si dos personas intentan la misma hora a la vez, la restricción única de la base de datos (`profesional + fecha + hora`, ignorando canceladas) deja pasar solo a la primera; la segunda recibe 409 y la app propone otra hora.
5. La cita aparece de inmediato en la agenda del panel web.

**Cambio desde la web que debe llegar al celular** (pendiente)
1. El personal cancela o cambia una cita en el panel web.
2. El servidor enviaría una notificación push con Firebase Cloud Messaging y la app actualizaría «Mis citas».
3. Una tarea programada enviaría un recordatorio 24 horas antes. *Mientras tanto, la app verá el cambio la próxima vez que consulte `GET /citas/`.*

## Pendiente

1. `POST /dispositivos/`, el modelo de dispositivos y el envío de notificaciones (Firebase).
2. Horario de atención propio de cada profesional (hoy es uno solo para todos).
3. Construir la aplicación Android que consume esta API.
4. Desplegar en un proveedor de nube con PostgreSQL y HTTPS (la configuración ya está lista, ver el README).

## Seguridad y datos personales

- Un paciente solo ve y modifica sus propias citas; las citas de otros devuelven 404.
- El panel web rechaza a los usuarios que no son del personal.
- En producción: HTTPS, `DJANGO_SECRET_KEY` propia y `DJANGO_DEBUG=0`; el token se guardará en el almacenamiento seguro de Android.
- Los datos de salud están sujetos a la normativa chilena de protección de datos personales; debe revisarse antes de un uso real.
- La API no limita aún la cantidad de intentos de inicio de sesión; conviene agregarlo antes de publicar.
