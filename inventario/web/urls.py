from django.urls import path

from . import views as v

app_name = "web"

urlpatterns = [
    path("", v.equipos_lista, name="inicio"),
    path("equipos", v.equipos_lista, name="equipos_lista"),
    path("equipos/<int:pk>", v.equipo_detalle, name="equipo_detalle"),
    path("empleados", v.empleados_lista, name="empleados_lista"),
    path("asignaciones", v.asignaciones_lista, name="asignaciones_lista"),
    path("mantenimiento", v.mantenimientos_lista, name="mantenimientos_lista"),
    path("historial", v.historial_lista, name="historial_lista"),
]
