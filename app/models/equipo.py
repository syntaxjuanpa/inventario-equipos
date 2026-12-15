"""MODELO: Entidad Equipo y lógica de negocio del inventario."""
from django.db import IntegrityError, models, transaction
from django.db.models import F, OuterRef, Q, Subquery
from rest_framework.exceptions import NotFound

from app.core.exceptions import Conflicto

from .catalogos import EstadoEquipo, TipoEquipo, TipoMovimiento, Ubicacion


class Equipo(models.Model):
    codigo_activo = models.CharField(max_length=255, unique=True)
    serial = models.CharField(max_length=255, unique=True)
    marca = models.CharField(max_length=255, null=True)
    modelo = models.CharField(max_length=255, null=True)
    procesador = models.CharField(max_length=255, null=True)
    ram = models.CharField(max_length=255, null=True)
    disco = models.CharField(max_length=255, null=True)
    tipo_equipo = models.ForeignKey(TipoEquipo, null=True, on_delete=models.DO_NOTHING)
    ubicacion = models.ForeignKey(Ubicacion, null=True, on_delete=models.DO_NOTHING)
    valor = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    fecha_adquisicion = models.DateField(null=True)
    estado = models.CharField(max_length=30, choices=EstadoEquipo.choices,
                              default=EstadoEquipo.DISPONIBLE)
    version = models.IntegerField(default=1)  # control de concurrencia optimista

    class Meta:
        app_label = "app"
        managed = False
        db_table = "equipo"

    @property
    def estado_etiqueta(self):
        if self.estado == "asignado":
            return "En uso"
        return self.get_estado_display()


def listar_equipos(filtros):
    from .movimiento import Asignacion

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
        estado_filtro = filtros["estado"]
        if estado_filtro == EstadoEquipo.EN_USO:
            from ._comun import estado_en_uso_bd
            estado_filtro = estado_en_uso_bd()
        qs = qs.filter(estado=estado_filtro)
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
    from .movimiento import Movimiento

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
    from ._comun import bloquear_equipo, cambiar_estado

    with transaction.atomic():
        equipo = bloquear_equipo(pk)
        if equipo.estado in (EstadoEquipo.EN_USO, "asignado"):
            raise Conflicto("El equipo esta en uso: registra primero la devolucion.")
        if equipo.estado in (EstadoEquipo.DADO_DE_BAJA, EstadoEquipo.DONADO):
            raise Conflicto("El equipo ya fue dado de baja o donado.")
        if motivo == "baja":
            estado, tipo = EstadoEquipo.DADO_DE_BAJA, TipoMovimiento.BAJA
        else:
            estado, tipo = EstadoEquipo.DONADO, TipoMovimiento.DONACION
        mov = cambiar_estado(equipo, estado, tipo, usuario.id, observaciones)
    return equipo, mov
