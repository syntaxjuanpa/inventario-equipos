"""MODELO (M de MVC).
Las tablas ya existen en Supabase, por eso managed = False: Django las lee y
escribe, pero NUNCA las crea ni las migra. El esquema se controla con SQL en Supabase.
"""
from django.db import models
from django.utils import timezone


class Rol(models.TextChoices):
    ADMIN = "admin", "Administrador / Mesa de servicio"
    TECNICO = "tecnico", "Tecnico"
    DIRECTIVO = "directivo", "Directivo"
    EMPLEADO = "empleado", "Empleado"


class EstadoEquipo(models.TextChoices):
    DISPONIBLE = "disponible", "Disponible"
    EN_USO = "en_uso", "En uso"
    EN_MANTENIMIENTO = "en_mantenimiento", "En mantenimiento"
    DADO_DE_BAJA = "dado_de_baja", "Dado de baja"
    DONADO = "donado", "Donado"


class TipoMovimiento(models.TextChoices):
    ALTA = "alta", "Alta"
    ASIGNACION = "asignacion", "Asignacion"
    DEVOLUCION = "devolucion", "Devolucion"
    MANTENIMIENTO = "mantenimiento", "Mantenimiento"
    TRASLADO = "traslado", "Traslado"
    BAJA = "baja", "Baja"
    DONACION = "donacion", "Donacion"


class Area(models.Model):
    nombre = models.CharField(max_length=255)

    class Meta:
        managed = False
        db_table = "area"


class Ubicacion(models.Model):
    nombre = models.CharField(max_length=255)

    class Meta:
        managed = False
        db_table = "ubicacion"


class TipoEquipo(models.Model):
    nombre = models.CharField(max_length=255)

    class Meta:
        managed = False
        db_table = "tipo_equipo"


class PerfilUsuario(models.Model):
    id = models.UUIDField(primary_key=True)  # = auth.users.id
    nombre_completo = models.CharField(max_length=255, null=True)
    correo = models.CharField(max_length=255, unique=True)
    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.EMPLEADO)
    area = models.ForeignKey(Area, null=True, on_delete=models.DO_NOTHING, db_column="area_id")
    activo = models.BooleanField(default=True)

    class Meta:
        managed = False
        db_table = "perfil_usuario"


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
        managed = False
        db_table = "equipo"


class Mantenimiento(models.Model):
    equipo = models.ForeignKey(Equipo, on_delete=models.DO_NOTHING, related_name="mantenimientos")
    descripcion_falla = models.TextField(null=True)
    costo = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    fecha_inicio = models.DateField(null=True)
    fecha_fin = models.DateField(null=True)

    class Meta:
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
        managed = False
        db_table = "asignacion"
