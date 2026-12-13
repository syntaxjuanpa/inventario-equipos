from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound

from core.exceptions import Conflicto
from inventario.models import Asignacion, EstadoEquipo, PerfilUsuario, TipoMovimiento

from ._comun import bloquear_equipo, cambiar_estado


def asignar_equipo(equipo_id, empleado_id, fecha, observaciones, usuario):
    """RNF Integridad: asignacion + cambio de estado + movimiento en UNA transaccion."""
    with transaction.atomic():
        equipo = bloquear_equipo(equipo_id)
        if equipo.estado != EstadoEquipo.DISPONIBLE:
            raise Conflicto("El equipo no esta disponible.")
        try:
            empleado = PerfilUsuario.objects.get(pk=empleado_id)
        except PerfilUsuario.DoesNotExist:
            raise NotFound("Empleado no encontrado.")
        if not empleado.activo:
            raise Conflicto("El empleado esta inactivo.")

        asignacion = Asignacion.objects.create(
            equipo=equipo, empleado=empleado, asignado_por_id=usuario.id,
            fecha_asignacion=fecha or timezone.localdate(), observaciones=observaciones,
        )
        mov = cambiar_estado(equipo, EstadoEquipo.EN_USO, TipoMovimiento.ASIGNACION,
                             usuario.id, observaciones)
    return asignacion, equipo, mov


def registrar_devolucion(asignacion_id, fecha, observaciones, usuario):
    with transaction.atomic():
        asignacion = Asignacion.objects.select_for_update().filter(pk=asignacion_id).first()
        if asignacion is None:
            raise NotFound("Asignacion no encontrada.")
        if asignacion.fecha_devolucion is not None:
            raise Conflicto("La asignacion ya tiene devolucion.")
        equipo = bloquear_equipo(asignacion.equipo_id)

        asignacion.fecha_devolucion = fecha or timezone.localdate()
        if observaciones:
            previas = asignacion.observaciones or ""
            asignacion.observaciones = f"{previas} | Devolucion: {observaciones}".strip(" |")
        asignacion.save(update_fields=["fecha_devolucion", "observaciones"])
        mov = cambiar_estado(equipo, EstadoEquipo.DISPONIBLE, TipoMovimiento.DEVOLUCION,
                             usuario.id, observaciones)
    return asignacion, equipo, mov
