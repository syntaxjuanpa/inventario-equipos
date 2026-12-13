"""Serializers: validan lo que ENTRA (JSON -> datos) y dan forma a lo que SALE."""
from rest_framework import serializers

from inventario.models import Asignacion, Equipo, Movimiento, Rol


# ---------- SALIDA ----------
class EquipoListaSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    codigo_activo = serializers.CharField()
    marca = serializers.CharField()
    modelo = serializers.CharField()
    procesador = serializers.CharField()
    ram = serializers.CharField()
    disco = serializers.CharField()
    tipo = serializers.CharField(source="tipo_equipo.nombre", default=None)
    ubicacion = serializers.CharField(source="ubicacion.nombre", default=None)
    estado = serializers.CharField()
    empleado_asignado = serializers.CharField(default=None)


class EquipoDetalleSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    codigo_activo = serializers.CharField()
    serial = serializers.CharField()
    marca = serializers.CharField()
    modelo = serializers.CharField()
    procesador = serializers.CharField()
    ram = serializers.CharField()
    disco = serializers.CharField()
    valor = serializers.DecimalField(max_digits=14, decimal_places=2, coerce_to_string=False)
    fecha_adquisicion = serializers.DateField()
    estado = serializers.CharField()
    version = serializers.IntegerField()
    asignacion_activa = serializers.SerializerMethodField()

    def get_asignacion_activa(self, equipo):
        a = (Asignacion.objects.filter(equipo_id=equipo.id, fecha_devolucion__isnull=True)
             .select_related("empleado").first())
        if a is None:
            return None
        return {"asignacion_id": a.id, "empleado": a.empleado.nombre_completo,
                "fecha_asignacion": a.fecha_asignacion}


class MovimientoSerializer(serializers.ModelSerializer):
    usuario = serializers.CharField(source="usuario.nombre_completo", default=None)

    class Meta:
        model = Movimiento
        fields = ["id", "tipo_movimiento", "estado_anterior", "estado_nuevo",
                  "usuario", "fecha", "observaciones"]


class MisEquiposSerializer(serializers.Serializer):
    id = serializers.IntegerField(source="equipo.id")
    codigo_activo = serializers.CharField(source="equipo.codigo_activo")
    marca = serializers.CharField(source="equipo.marca")
    modelo = serializers.CharField(source="equipo.modelo")
    procesador = serializers.CharField(source="equipo.procesador")
    ram = serializers.CharField(source="equipo.ram")
    disco = serializers.CharField(source="equipo.disco")
    valor = serializers.DecimalField(source="equipo.valor", max_digits=14, decimal_places=2,
                                     coerce_to_string=False)
    fecha_adquisicion = serializers.DateField(source="equipo.fecha_adquisicion")
    fecha_asignacion = serializers.DateField()
    estado = serializers.CharField(source="equipo.estado")


# ---------- ENTRADA ----------
class _EquipoCampos(serializers.Serializer):
    marca = serializers.CharField(required=False)
    modelo = serializers.CharField(required=False)
    procesador = serializers.CharField(required=False)
    ram = serializers.CharField(required=False)
    disco = serializers.CharField(required=False)
    tipo_equipo_id = serializers.IntegerField(required=False)
    ubicacion_id = serializers.IntegerField(required=False)
    valor = serializers.DecimalField(max_digits=14, decimal_places=2, required=False)
    fecha_adquisicion = serializers.DateField(required=False)


class EquipoCrearSerializer(_EquipoCampos):
    codigo_activo = serializers.CharField()
    serial = serializers.CharField()


class EquipoActualizarSerializer(_EquipoCampos):
    version = serializers.IntegerField()  # la version que el cliente leyo

    def validate(self, attrs):
        if len(attrs) <= 1:
            raise serializers.ValidationError("No hay campos para actualizar.")
        return attrs


class BajaSerializer(serializers.Serializer):
    motivo = serializers.ChoiceField(choices=["baja", "donacion"])
    observaciones = serializers.CharField(required=False, allow_blank=True, default="")


class EmpleadoCrearSerializer(serializers.Serializer):
    nombre_completo = serializers.CharField()
    correo = serializers.EmailField()
    area_id = serializers.IntegerField(required=False, allow_null=True)
    rol = serializers.ChoiceField(choices=Rol.choices, default=Rol.EMPLEADO)


class EmpleadoActualizarSerializer(serializers.Serializer):
    nombre_completo = serializers.CharField(required=False)
    area_id = serializers.IntegerField(required=False, allow_null=True)
    rol = serializers.ChoiceField(choices=Rol.choices, required=False)
    activo = serializers.BooleanField(required=False)
    estado_equipos = serializers.ChoiceField(
        choices=["disponible", "en_mantenimiento"], default="disponible")


class AsignacionCrearSerializer(serializers.Serializer):
    equipo_id = serializers.IntegerField()
    empleado_id = serializers.UUIDField()
    fecha_asignacion = serializers.DateField(required=False)
    observaciones = serializers.CharField(required=False, allow_blank=True, default="")


class DevolucionSerializer(serializers.Serializer):
    fecha_devolucion = serializers.DateField(required=False)
    observaciones = serializers.CharField(required=False, allow_blank=True, default="")


class MantenimientoCrearSerializer(serializers.Serializer):
    equipo_id = serializers.IntegerField()
    descripcion_falla = serializers.CharField()
    fecha_inicio = serializers.DateField()


class CierreMantenimientoSerializer(serializers.Serializer):
    fecha_fin = serializers.DateField()
    costo = serializers.DecimalField(max_digits=14, decimal_places=2)
