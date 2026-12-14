"""Vistas HTML (MVC) conectadas directamente a la ORM y servicios de inventario."""
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from core.exceptions import Conflicto
from inventario.models import (
    Asignacion,
    Equipo,
    EstadoEquipo,
    Mantenimiento,
    Movimiento,
    PerfilUsuario,
    TipoEquipo,
    Ubicacion,
)
from inventario.services import equipos as servicio_equipos

from .forms import EquipoRegistrarForm

EQUIPOS_POR_PAGINA = 5
ITEMS_POR_PAGINA_SECUNDARIA = 15


def _entero_positivo(valor):
    try:
        numero = int(valor)
        return numero if numero > 0 else None
    except (TypeError, ValueError):
        return None


def _paginar(request, queryset, por_pagina):
    paginator = Paginator(queryset, por_pagina)
    page_obj = paginator.get_page(request.GET.get("pagina"))
    params = request.GET.copy()
    params.pop("pagina", None)
    return paginator, page_obj, params.urlencode()


def equipos_lista(request):
    """Vista principal del inventario de equipos con filtros, paginación y registro."""
    error_registro = None
    abrir_modal = False

    if request.method == "POST":
        form_registro = EquipoRegistrarForm(request.POST)
        if form_registro.is_valid():
            try:
                servicio_equipos.crear_equipo(form_registro.cleaned_data)
                return redirect("web:equipos_lista")
            except Conflicto as exc:
                error_registro = str(exc.detail)
                abrir_modal = True
        else:
            abrir_modal = True
    else:
        form_registro = EquipoRegistrarForm()

    filtros = {
        "marca": (request.GET.get("marca") or "").strip(),
        "codigo": (request.GET.get("codigo") or "").strip(),
        "referencia": (request.GET.get("referencia") or "").strip(),
        "empleado": (request.GET.get("empleado") or "").strip(),
        "estado": (request.GET.get("estado") or "").strip(),
        "tipo_equipo_id": _entero_positivo(request.GET.get("tipo_equipo_id")),
        "ubicacion_id": _entero_positivo(request.GET.get("ubicacion_id")),
    }

    qs = servicio_equipos.listar_equipos(filtros)
    paginator, page_obj, query_filtros = _paginar(request, qs, EQUIPOS_POR_PAGINA)

    marcas = (
        Equipo.objects.exclude(marca__isnull=True)
        .exclude(marca="")
        .values_list("marca", flat=True)
        .distinct()
        .order_by("marca")
    )

    context = {
        "nav_activa": "equipos",
        "page_obj": page_obj,
        "paginator": paginator,
        "query_filtros": query_filtros,
        "filtros": filtros,
        "hay_filtros": any(filtros.values()),
        "marcas": marcas,
        "estados": EstadoEquipo.choices,
        "tipos": TipoEquipo.objects.order_by("nombre"),
        "ubicaciones": Ubicacion.objects.order_by("nombre"),
        "form_registro": form_registro,
        "error_registro": error_registro,
        "abrir_modal": abrir_modal,
    }
    return render(request, "inventario/equipos_lista.html", context)


def equipo_detalle(request, pk):
    """Detalle completo de un equipo, su asignación activa y su historial."""
    equipo = get_object_or_404(
        Equipo.objects.select_related("tipo_equipo", "ubicacion"),
        pk=pk,
    )
    asignacion_activa = (
        Asignacion.objects.filter(equipo_id=pk, fecha_devolucion__isnull=True)
        .select_related("empleado", "asignado_por")
        .first()
    )
    movimientos = (
        Movimiento.objects.filter(equipo_id=pk)
        .select_related("usuario")
        .order_by("-fecha")
    )
    return render(
        request,
        "inventario/equipo_detalle.html",
        {
            "nav_activa": "equipos",
            "equipo": equipo,
            "asignacion_activa": asignacion_activa,
            "movimientos": movimientos,
        },
    )


def empleados_lista(request):
    """Listado de empleados registrados en perfil_usuario."""
    qs = PerfilUsuario.objects.select_related("area").order_by("nombre_completo", "correo")
    paginator, page_obj, query_filtros = _paginar(request, qs, ITEMS_POR_PAGINA_SECUNDARIA)
    return render(
        request,
        "inventario/seccion_lista.html",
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
    paginator, page_obj, query_filtros = _paginar(request, qs, ITEMS_POR_PAGINA_SECUNDARIA)
    return render(
        request,
        "inventario/seccion_lista.html",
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
    paginator, page_obj, query_filtros = _paginar(request, qs, ITEMS_POR_PAGINA_SECUNDARIA)
    return render(
        request,
        "inventario/seccion_lista.html",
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
    paginator, page_obj, query_filtros = _paginar(request, qs, ITEMS_POR_PAGINA_SECUNDARIA)
    return render(
        request,
        "inventario/seccion_lista.html",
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
