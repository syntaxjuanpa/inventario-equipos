from django.db import transaction
from rest_framework.exceptions import NotFound

from core.exceptions import Conflicto
from inventario.models import EstadoEquipo, Mantenimiento, TipoMovimiento

from ._comun import bloquear_equipo, cambiar_estado


def enviar_a_mantenimiento(equipo_id, descripcion_falla, fecha_inicio, usuario):
    with transaction.atomic():
        equipo = bloquear_equipo(equipo_id)
        if equipo.estado != EstadoEquipo.DISPONIBLE:
            raise Conflicto("El equipo no esta disponible.")
        mant = Mantenimiento.objects.create(
            equipo=equipo, descripcion_falla=descripcion_falla, fecha_inicio=fecha_inicio)
        cambiar_estado(equipo, EstadoEquipo.EN_MANTENIMIENTO, TipoMovimiento.MANTENIMIENTO,
                       usuario.id, descripcion_falla)
    return mant, equipo


def cerrar_mantenimiento(mantenimiento_id, fecha_fin, costo, usuario):
    with transaction.atomic():
        mant = Mantenimiento.objects.select_for_update().filter(pk=mantenimiento_id).first()
        if mant is None:
            raise NotFound("Mantenimiento no encontrado.")
        if mant.fecha_fin is not None:
            raise Conflicto("El mantenimiento ya estaba cerrado.")
        equipo = bloquear_equipo(mant.equipo_id)
        mant.fecha_fin, mant.costo = fecha_fin, costo
        mant.save(update_fields=["fecha_fin", "costo"])
        cambiar_estado(equipo, EstadoEquipo.DISPONIBLE, TipoMovimiento.MANTENIMIENTO,
                       usuario.id, "Fin de mantenimiento")
    return mant, equipo
