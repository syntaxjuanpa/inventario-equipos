from rest_framework.exceptions import NotFound

_estado_en_uso_cache = None


def estado_en_uso_bd():
    """Devuelve 'en_uso' o 'asignado' según el enum estado_equipo vigente en PostgreSQL."""
    global _estado_en_uso_cache
    if _estado_en_uso_cache is not None:
        return _estado_en_uso_cache

    from django.db import connection
    from .catalogos import EstadoEquipo

    try:
        with connection.cursor() as cur:
            cur.execute(
                """
                SELECT e.enumlabel
                FROM pg_type t
                JOIN pg_enum e ON t.oid = e.enumtypid
                WHERE t.typname = 'estado_equipo'
                  AND e.enumlabel IN ('en_uso', 'asignado')
                """
            )
            labels = {row[0] for row in cur.fetchall()}
            _estado_en_uso_cache = (
                EstadoEquipo.EN_USO if EstadoEquipo.EN_USO in labels else "asignado"
            )
    except Exception:
        _estado_en_uso_cache = EstadoEquipo.EN_USO
    return _estado_en_uso_cache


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
