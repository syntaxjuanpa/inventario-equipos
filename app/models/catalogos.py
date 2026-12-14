"""MODELO: Enumeraciones y catálogos base (area, ubicacion, tipo_equipo)."""
from django.db import models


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
        app_label = "app"
        managed = False
        db_table = "area"

    def __str__(self):
        return self.nombre


class Ubicacion(models.Model):
    nombre = models.CharField(max_length=255)

    class Meta:
        app_label = "app"
        managed = False
        db_table = "ubicacion"

    def __str__(self):
        return self.nombre


class TipoEquipo(models.Model):
    nombre = models.CharField(max_length=255)

    class Meta:
        app_label = "app"
        managed = False
        db_table = "tipo_equipo"

    def __str__(self):
        return self.nombre
