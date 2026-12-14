from django.urls import path

from . import api_ctrl as v

urlpatterns = [
    path("equipos", v.EquiposView.as_view()),                                    # 1, 3
    path("equipos/<int:pk>", v.EquipoDetalleView.as_view()),                     # 2, 4
    path("equipos/<int:pk>/baja", v.EquipoBajaView.as_view()),                   # 5
    path("equipos/<int:pk>/movimientos", v.EquipoMovimientosView.as_view()),     # 6
    path("empleados", v.EmpleadosView.as_view()),                                # 7
    path("empleados/<uuid:pk>", v.EmpleadoDetalleView.as_view()),                # 8
    path("asignaciones", v.AsignacionesView.as_view()),                          # 9
    path("asignaciones/<int:pk>/devolucion", v.DevolucionView.as_view()),        # 10
    path("mantenimientos", v.MantenimientosView.as_view()),                      # 11
    path("mantenimientos/<int:pk>/cierre", v.CierreMantenimientoView.as_view()), # 12
    path("mis-equipos", v.MisEquiposView.as_view()),                             # 13
    path("reportes/inventario", v.ReporteInventarioView.as_view()),              # 14
]
