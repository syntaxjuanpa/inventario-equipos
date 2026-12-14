"""CONTROLADOR de la API REST: recibe peticiones JSON, valida y coordina modelos."""
from rest_framework.response import Response
from rest_framework.views import APIView

from app.models import Asignacion, Movimiento, Rol
from app.models import equipo as modelo_equipo
from app.models import movimiento as modelo_movimiento
from app.models import usuario as modelo_usuario

from . import serializers as s
from .pagination import PaginacionEquipos

ADMIN = [Rol.ADMIN]
ADMIN_DIRECTIVO = [Rol.ADMIN, Rol.DIRECTIVO]


def _validar(serializer_class, request):
    ser = serializer_class(data=request.data)
    ser.is_valid(raise_exception=True)  # -> 422 via manejador_excepciones
    return dict(ser.validated_data)


# 1 y 3
class EquiposView(APIView):
    roles_por_metodo = {"GET": ADMIN_DIRECTIVO, "POST": ADMIN}

    def get(self, request):
        qs = modelo_equipo.listar_equipos(request.query_params)
        paginador = PaginacionEquipos()
        pagina = paginador.paginate_queryset(qs, request)
        return paginador.get_paginated_response(s.EquipoListaSerializer(pagina, many=True).data)

    def post(self, request):
        equipo = modelo_equipo.crear_equipo(_validar(s.EquipoCrearSerializer, request), request.user)
        return Response({"id": equipo.id, "codigo_activo": equipo.codigo_activo,
                         "estado": equipo.estado,
                         "mensaje": "Equipo registrado correctamente"}, status=201)


# 2 y 4
class EquipoDetalleView(APIView):
    roles_por_metodo = {"GET": ADMIN_DIRECTIVO, "PUT": ADMIN}

    def get(self, request, pk):
        return Response(s.EquipoDetalleSerializer(modelo_equipo.obtener_equipo(pk)).data)

    def put(self, request, pk):
        datos = _validar(s.EquipoActualizarSerializer, request)
        version = datos.pop("version")
        equipo = modelo_equipo.actualizar_equipo(pk, version, datos)
        return Response({"id": equipo.id, "version": equipo.version,
                         "mensaje": "Equipo actualizado correctamente"})


# 5
class EquipoBajaView(APIView):
    roles_por_metodo = {"POST": ADMIN}

    def post(self, request, pk):
        d = _validar(s.BajaSerializer, request)
        equipo, mov = modelo_equipo.dar_de_baja(pk, d["motivo"], d["observaciones"], request.user)
        return Response({"id": equipo.id, "estado": equipo.estado, "movimiento_id": mov.id})


# 6
class EquipoMovimientosView(APIView):
    roles_por_metodo = {"GET": ADMIN_DIRECTIVO}

    def get(self, request, pk):
        modelo_equipo.obtener_equipo(pk)  # 404 si no existe
        qs = Movimiento.objects.filter(equipo_id=pk).select_related("usuario").order_by("fecha")
        return Response(s.MovimientoSerializer(qs, many=True).data)


# 7
class EmpleadosView(APIView):
    roles_por_metodo = {"POST": ADMIN}

    def post(self, request):
        perfil = modelo_usuario.crear_empleado(_validar(s.EmpleadoCrearSerializer, request))
        return Response({"id": str(perfil.id), "activo": perfil.activo,
                         "mensaje": "Empleado registrado correctamente"}, status=201)


# 8
class EmpleadoDetalleView(APIView):
    roles_por_metodo = {"PUT": ADMIN}

    def put(self, request, pk):
        perfil, devueltos = modelo_usuario.actualizar_empleado(
            pk, _validar(s.EmpleadoActualizarSerializer, request), request.user)
        return Response({"id": str(perfil.id), "activo": perfil.activo,
                         "equipos_devueltos": devueltos})


# 9
class AsignacionesView(APIView):
    roles_por_metodo = {"POST": ADMIN}

    def post(self, request):
        d = _validar(s.AsignacionCrearSerializer, request)
        asignacion, equipo, mov = modelo_movimiento.asignar_equipo(
            d["equipo_id"], d["empleado_id"], d.get("fecha_asignacion"),
            d["observaciones"], request.user)
        return Response({"asignacion_id": asignacion.id, "equipo_id": equipo.id,
                         "estado_equipo": equipo.estado, "movimiento_id": mov.id,
                         "mensaje": "Equipo asignado exitosamente"}, status=201)


# 10
class DevolucionView(APIView):
    roles_por_metodo = {"PUT": ADMIN}

    def put(self, request, pk):
        d = _validar(s.DevolucionSerializer, request)
        asignacion, equipo, mov = modelo_movimiento.registrar_devolucion(
            pk, d.get("fecha_devolucion"), d["observaciones"], request.user)
        return Response({"asignacion_id": asignacion.id, "estado_equipo": equipo.estado,
                         "movimiento_id": mov.id})


# 11
class MantenimientosView(APIView):
    roles_por_metodo = {"POST": ADMIN}

    def post(self, request):
        d = _validar(s.MantenimientoCrearSerializer, request)
        mant, equipo = modelo_movimiento.enviar_a_mantenimiento(
            d["equipo_id"], d["descripcion_falla"], d["fecha_inicio"], request.user)
        return Response({"mantenimiento_id": mant.id, "estado_equipo": equipo.estado}, status=201)


# 12
class CierreMantenimientoView(APIView):
    roles_por_metodo = {"PUT": ADMIN}

    def put(self, request, pk):
        d = _validar(s.CierreMantenimientoSerializer, request)
        mant, equipo = modelo_movimiento.cerrar_mantenimiento(
            pk, d["fecha_fin"], d["costo"], request.user)
        return Response({"mantenimiento_id": mant.id, "estado_equipo": equipo.estado})


# 13
class MisEquiposView(APIView):
    roles_por_metodo = {"GET": [Rol.EMPLEADO]}

    def get(self, request):
        qs = (Asignacion.objects.filter(empleado_id=request.user.id, fecha_devolucion__isnull=True)
              .select_related("equipo"))
        return Response(s.MisEquiposSerializer(qs, many=True).data)


# 14
class ReporteInventarioView(APIView):
    roles_por_metodo = {"GET": ADMIN_DIRECTIVO}

    def get(self, request):
        return Response(modelo_movimiento.reporte_inventario(
            request.query_params.get("area_id"), request.query_params.get("tipo_equipo_id")))
