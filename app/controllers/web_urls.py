from django.urls import path

from . import equipos_ctrl, secciones_ctrl

app_name = "web"

urlpatterns = [
    path("", equipos_ctrl.equipos_lista, name="inicio"),
    path("equipos", equipos_ctrl.equipos_lista, name="equipos_lista"),
    path("equipos/<int:pk>", equipos_ctrl.equipo_detalle, name="equipo_detalle"),
    path("empleados", secciones_ctrl.empleados_lista, name="empleados_lista"),
    path("asignaciones", secciones_ctrl.asignaciones_lista, name="asignaciones_lista"),
    path("mantenimiento", secciones_ctrl.mantenimientos_lista, name="mantenimientos_lista"),
    path("historial", secciones_ctrl.historial_lista, name="historial_lista"),
]
