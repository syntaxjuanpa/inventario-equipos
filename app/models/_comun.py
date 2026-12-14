from rest_framework.exceptions import NotFound


def bloquear_equipo(pk):
    """SELECT ... FOR UPDATE: nadie mas modifica el equipo hasta terminar la transaccion."""
    from .equipo import Equipo

    try:
        return Equipo.objects.select_for_update().get(pk=pk)
    except Equipo.DoesNotExist:
        raise NotFound("Equipo no encontrado.")


def cambiar_estado(equipo, nuevo_estado, tipo_movimiento, usuario_id, observaciones=None):
    """Cambia el estado del equipo y deja el rastro en MOVIMIENTO (RF-07).
    Debe llamarse dentro de transaction.atomic()."""
    from .movimiento import Movimiento

    anterior = equipo.estado
    equipo.estado = nuevo_estado
    equipo.version += 1
    equipo.save(update_fields=["estado", "version"])
    return Movimiento.objects.create(
        equipo=equipo, tipo_movimiento=tipo_movimiento, estado_anterior=anterior,
        estado_nuevo=nuevo_estado, usuario_id=usuario_id, observaciones=observaciones,
    )
