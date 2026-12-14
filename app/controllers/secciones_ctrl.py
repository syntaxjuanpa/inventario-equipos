"""Controlador web para secciones del menú lateral (empleados, asignaciones, etc.)."""
from django.shortcuts import render

from app.models import Asignacion, Mantenimiento, Movimiento, PerfilUsuario

from .equipos_ctrl import paginar_queryset

ITEMS_POR_PAGINA_SECUNDARIA = 15


def empleados_lista(request):
    """Listado de empleados registrados en perfil_usuario."""
    qs = PerfilUsuario.objects.select_related("area").order_by("nombre_completo", "correo")
    paginator, page_obj, query_filtros = paginar_queryset(request, qs, ITEMS_POR_PAGINA_SECUNDARIA)
    return render(
        request,
        "seccion_lista.html",
        {
            "nav_activa": "empleados",
            "titulo": "Empleados",
            "subtitulo": "Directorio de usuarios, áreas y roles del sistema.",
            "columnas": ["Nombre", "Correo", "Área", "Rol", "Estado"],
            "seccion": "empleados",
            "page_obj": page_obj,
            "paginator": paginator,
            "query_filtros": query_filtros,
        },
    )


def asignaciones_lista(request):
    """Listado de asignaciones de equipos."""
    qs = Asignacion.objects.select_related("equipo", "empleado", "asignado_por").order_by(
        "-fecha_asignacion", "-id"
    )
    paginator, page_obj, query_filtros = paginar_queryset(request, qs, ITEMS_POR_PAGINA_SECUNDARIA)
    return render(
        request,
        "seccion_lista.html",
        {
            "nav_activa": "asignaciones",
            "titulo": "Asignaciones",
            "subtitulo": "Control de entregas y devoluciones de equipos.",
            "columnas": ["Código", "Equipo", "Empleado", "Asignado por", "Fecha asignación", "Devolución"],
            "seccion": "asignaciones",
            "page_obj": page_obj,
            "paginator": paginator,
            "query_filtros": query_filtros,
        },
    )


def mantenimientos_lista(request):
    """Listado de mantenimientos registrados."""
    qs = Mantenimiento.objects.select_related("equipo").order_by("-fecha_inicio", "-id")
    paginator, page_obj, query_filtros = paginar_queryset(request, qs, ITEMS_POR_PAGINA_SECUNDARIA)
    return render(
        request,
        "seccion_lista.html",
        {
            "nav_activa": "mantenimiento",
            "titulo": "Mantenimiento",
            "subtitulo": "Seguimiento de fallas, reparaciones y costos.",
            "columnas": ["Código", "Equipo", "Falla", "Inicio", "Cierre", "Costo"],
            "seccion": "mantenimiento",
            "page_obj": page_obj,
            "paginator": paginator,
            "query_filtros": query_filtros,
        },
    )


def historial_lista(request):
    """Bitácora general de movimientos de inventario."""
    qs = Movimiento.objects.select_related("equipo", "usuario").order_by("-fecha", "-id")
    paginator, page_obj, query_filtros = paginar_queryset(request, qs, ITEMS_POR_PAGINA_SECUNDARIA)
    return render(
        request,
        "seccion_lista.html",
        {
            "nav_activa": "historial",
            "titulo": "Historial",
            "subtitulo": "Bitácora cronológica de altas, asignaciones, traslados y bajas.",
            "columnas": ["Fecha", "Código", "Movimiento", "Transición", "Usuario", "Observaciones"],
            "seccion": "historial",
            "page_obj": page_obj,
            "paginator": paginator,
            "query_filtros": query_filtros,
        },
    )
