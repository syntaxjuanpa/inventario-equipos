from rest_framework.exceptions import APIException, ValidationError


class Conflicto(APIException):
    """HTTP 409: la operacion choca con el estado actual del recurso."""
    status_code = 409
    default_detail = "Conflicto con el estado actual del recurso."
    default_code = "conflicto"


def manejador_excepciones(exc, context):
    from rest_framework.views import exception_handler

    respuesta = exception_handler(exc, context)
    # El documento especifica 422 para datos invalidos (DRF usa 400 por defecto).
    if respuesta is not None and isinstance(exc, ValidationError):
        respuesta.status_code = 422
    return respuesta
