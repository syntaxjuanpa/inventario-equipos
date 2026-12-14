from django.db import IntegrityError, transaction
from django.db.models import F, OuterRef, Q, Subquery
from rest_framework.exceptions import NotFound

from core.exceptions import Conflicto
from inventario.models import Asignacion, Equipo, EstadoEquipo, Movimiento, TipoMovimiento

from ._comun import bloquear_equipo, cambiar_estado


def listar_equipos(filtros):
    activa = Asignacion.objects.filter(equipo=OuterRef("pk"), fecha_devolucion__isnull=True)
    qs = (Equipo.objects.select_related("tipo_equipo", "ubicacion")
          .annotate(empleado_asignado=Subquery(activa.values("empleado__nombre_completo")[:1]))
          .order_by("id"))
    if filtros.get("marca"):
        qs = qs.filter(marca__iexact=filtros["marca"])
    if filtros.get("codigo"):
        qs = qs.filter(codigo_activo__icontains=filtros["codigo"].strip())
    if filtros.get("referencia"):
        ref = filtros["referencia"].strip()
        qs = qs.filter(Q(modelo__icontains=ref) | Q(serial__icontains=ref))
    if filtros.get("empleado"):
        qs = qs.filter(empleado_asignado__icontains=filtros["empleado"].strip())
    if filtros.get("estado"):
        qs = qs.filter(estado=filtros["estado"])
    if filtros.get("tipo_equipo_id"):
        qs = qs.filter(tipo_equipo_id=filtros["tipo_equipo_id"])
    if filtros.get("ubicacion_id"):
        qs = qs.filter(ubicacion_id=filtros["ubicacion_id"])
    if filtros.get("q"):
        q = filtros["q"]
        qs = qs.filter(Q(codigo_activo__icontains=q) | Q(marca__icontains=q) | Q(modelo__icontains=q))
    return qs


def obtener_equipo(pk):
    try:
        return Equipo.objects.select_related("tipo_equipo", "ubicacion").get(pk=pk)
    except Equipo.DoesNotExist:
        raise NotFound("Equipo no encontrado.")


def crear_equipo(datos, usuario=None):
    try:
        with transaction.atomic():
            equipo = Equipo.objects.create(**datos)  # estado inicial: disponible
            Movimiento.objects.create(
                equipo=equipo, tipo_movimiento=TipoMovimiento.ALTA,
                estado_nuevo=EstadoEquipo.DISPONIBLE,
                usuario_id=usuario.id if usuario else None,
                observaciones="Registro inicial del equipo",
            )
    except IntegrityError:
        raise Conflicto("Codigo de activo o serial duplicado, o referencia invalida.")
    return equipo


def actualizar_equipo(pk, version, cambios):
    """Concurrencia optimista: solo actualiza si la version sigue siendo la que el cliente leyo."""
    filas = Equipo.objects.filter(pk=pk, version=version).update(**cambios, version=F("version") + 1)
    if filas == 0:
        if not Equipo.objects.filter(pk=pk).exists():
            raise NotFound("Equipo no encontrado.")
        raise Conflicto("Otro usuario modifico el equipo. Recarga e intenta de nuevo.")
    return Equipo.objects.get(pk=pk)


def dar_de_baja(pk, motivo, observaciones, usuario):
    with transaction.atomic():
        equipo = bloquear_equipo(pk)
        if equipo.estado == EstadoEquipo.EN_USO:
            raise Conflicto("El equipo esta en uso: registra primero la devolucion.")
        if equipo.estado in (EstadoEquipo.DADO_DE_BAJA, EstadoEquipo.DONADO):
            raise Conflicto("El equipo ya fue dado de baja o donado.")
        if motivo == "baja":
            estado, tipo = EstadoEquipo.DADO_DE_BAJA, TipoMovimiento.BAJA
        else:
            estado, tipo = EstadoEquipo.DONADO, TipoMovimiento.DONACION
        mov = cambiar_estado(equipo, estado, tipo, usuario.id, observaciones)
    return equipo, mov
