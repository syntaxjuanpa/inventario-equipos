from django.db.models import Count, Q, Sum

from inventario.models import Asignacion, Equipo, EstadoEquipo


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
