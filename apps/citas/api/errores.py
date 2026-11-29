"""Formato común de errores de la API: {"codigo": "...", "detalle": ...}."""
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.views import exception_handler


def error_api(status, codigo, detalle):
    """Crea un error con el código HTTP, un código corto para la app y un mensaje."""
    error = APIException(detail=detalle, code=codigo)
    error.status_code = status
    return error


def manejador_errores(exc, context):
    respuesta = exception_handler(exc, context)
    if respuesta is None:
        return None
    if isinstance(exc, ValidationError):
        respuesta.data = {"codigo": "datos_invalidos", "detalle": respuesta.data}
    else:
        codigos = exc.get_codes()
        codigo = codigos if isinstance(codigos, str) else "error"
        respuesta.data = {"codigo": codigo, "detalle": str(exc.detail)}
    return respuesta
