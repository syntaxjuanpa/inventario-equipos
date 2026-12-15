"""MODELO: Entidades de trazabilidad (Mantenimiento, Movimiento, Asignacion) y su lógica."""
from django.db import models, transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework.exceptions import NotFound

from app.core.exceptions import Conflicto

from ._comun import bloquear_equipo, cambiar_estado, estado_en_uso_bd
from .catalogos import EstadoEquipo, TipoMovimiento
from .equipo import Equipo
from .usuario import PerfilUsuario


class Mantenimiento(models.Model):
    equipo = models.ForeignKey(Equipo, on_delete=models.DO_NOTHING, related_name="mantenimientos")
    descripcion_falla = models.TextField(null=True)
    costo = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    fecha_inicio = models.DateField(null=True)
    fecha_fin = models.DateField(null=True)

    class Meta:
        app_label = "app"
        managed = False
        db_table = "mantenimiento"


class Movimiento(models.Model):
    equipo = models.ForeignKey(Equipo, on_delete=models.DO_NOTHING, related_name="movimientos")
    tipo_movimiento = models.CharField(max_length=30, choices=TipoMovimiento.choices)
    estado_anterior = models.CharField(max_length=30, null=True)
    estado_nuevo = models.CharField(max_length=30, null=True)
    usuario = models.ForeignKey(PerfilUsuario, null=True, on_delete=models.DO_NOTHING)
    fecha = models.DateTimeField(default=timezone.now)
    observaciones = models.TextField(null=True)

    class Meta:
        app_label = "app"
        managed = False
        db_table = "movimiento"


class Asignacion(models.Model):
    equipo = models.ForeignKey(Equipo, on_delete=models.DO_NOTHING, related_name="asignaciones")
    empleado = models.ForeignKey(PerfilUsuario, on_delete=models.DO_NOTHING,
                                 related_name="asignaciones_recibidas")
    asignado_por = models.ForeignKey(PerfilUsuario, on_delete=models.DO_NOTHING,
                                     related_name="asignaciones_hechas", db_column="asignado_por")
    fecha_asignacion = models.DateField(default=timezone.localdate)
    fecha_devolucion = models.DateField(null=True)
    observaciones = models.TextField(null=True)

    class Meta:
        app_label = "app"
        managed = False
        db_table = "asignacion"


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
        mov = cambiar_estado(equipo, estado_en_uso_bd(), TipoMovimiento.ASIGNACION,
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


def reporte_inventario(area_id=None, tipo_equipo_id=None):
    qs = Equipo.objects.all()
    if tipo_equipo_id:
        qs = qs.filter(tipo_equipo_id=tipo_equipo_id)
    if area_id:  # equipos con asignacion activa a empleados de esa area
        activos = Asignacion.objects.filter(
            fecha_devolucion__isnull=True, empleado__area_id=area_id).values("equipo_id")
        qs = qs.filter(id__in=activos)

    totales = qs.aggregate(
        total=Count("id"),
        valor_total=Sum("valor"),
        valor_disponible=Sum("valor", filter=Q(estado=EstadoEquipo.DISPONIBLE)),
    )
    por_estado = {estado: 0 for estado in EstadoEquipo.values}
    for fila in qs.values("estado").annotate(n=Count("id")):
        por_estado[fila["estado"]] = fila["n"]

    return {
        "total_equipos": totales["total"],
        "valor_total": int(totales["valor_total"] or 0),
        "valor_disponible": int(totales["valor_disponible"] or 0),
        "por_estado": por_estado,
    }
