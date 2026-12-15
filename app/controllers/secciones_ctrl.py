"""Controlador web para secciones del menú lateral (empleados, asignaciones, etc.)."""
from django import forms
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from rest_framework.exceptions import NotFound

from app.core.exceptions import Conflicto
from app.models import (
    Asignacion,
    Equipo,
    EstadoEquipo,
    Mantenimiento,
    Movimiento,
    PerfilUsuario,
    Rol,
)
from app.models.movimiento import asignar_equipo

from .equipos_ctrl import paginar_queryset

ITEMS_POR_PAGINA_SECUNDARIA = 15


class AsignacionForm(forms.Form):
    """Formulario web para registrar la asignación de un equipo disponible."""

    equipo_id = forms.IntegerField(min_value=1, error_messages={"required": "Selecciona un equipo disponible."})
    empleado_id = forms.UUIDField(error_messages={"required": "Selecciona un empleado activo."})
    fecha_asignacion = forms.DateField(required=False)
    observaciones = forms.CharField(required=False)

    def clean_observaciones(self):
        return (self.cleaned_data.get("observaciones") or "").strip()


def _resolver_responsable(request):
    """Obtiene el usuario responsable de la sesión o el operador activo por defecto."""
    usuario_req = getattr(request, "user", None)
    if usuario_req is not None and getattr(usuario_req, "id", None):
        perfil = getattr(usuario_req, "perfil", None)
        if perfil is not None:
            return perfil
        return PerfilUsuario.objects.filter(pk=usuario_req.id, activo=True).first()

    for rol in (Rol.ADMIN, Rol.TECNICO):
        candidato = PerfilUsuario.objects.filter(activo=True, rol=rol).order_by("nombre_completo", "correo").first()
        if candidato is not None:
            return candidato
    return PerfilUsuario.objects.filter(activo=True).order_by("nombre_completo", "correo").first()


def _serializar_equipos(equipos):
    return [
        {
            "id": eq.id,
            "etiqueta": f"{eq.codigo_activo} · {(eq.marca or '')} {(eq.modelo or '')}".strip(" ·"),
            "tipo": eq.tipo_equipo.nombre if eq.tipo_equipo else "—",
            "marca_modelo": f"{eq.marca or ''} {eq.modelo or ''}".strip() or "—",
            "codigo": eq.codigo_activo,
            "procesador": eq.procesador or "—",
            "ram": eq.ram or "—",
            "disco": eq.disco or "—",
            "estado": eq.estado_etiqueta,
            "estado_slug": eq.estado,
        }
        for eq in equipos
    ]


def _serializar_empleados(empleados):
    return [
        {
            "id": str(emp.id),
            "nombre": emp.nombre_completo or emp.correo,
            "area": emp.area.nombre if emp.area else "—",
            "correo": emp.correo,
        }
        for emp in empleados
    ]


def _movimientos_asignaciones():
    """Lista cronológica descendente de asignaciones y devoluciones registradas."""
    asignaciones = Asignacion.objects.select_related("equipo", "empleado", "asignado_por").order_by(
        "-fecha_asignacion", "-id"
    )
    filas = []
    for item in asignaciones:
        empleado_nombre = item.empleado.nombre_completo or item.empleado.correo
        registrado_por = item.asignado_por.nombre_completo or item.asignado_por.correo
        filas.append(
            {
                "fecha": item.fecha_asignacion,
                "equipo_id": item.equipo_id,
                "codigo_equipo": item.equipo.codigo_activo,
                "movimiento": "Asignación",
                "empleado": empleado_nombre,
                "registrado_por": registrado_por,
                "_orden": (item.fecha_asignacion, item.id, 0),
            }
        )
        if item.fecha_devolucion is not None:
            filas.append(
                {
                    "fecha": item.fecha_devolucion,
                    "equipo_id": item.equipo_id,
                    "codigo_equipo": item.equipo.codigo_activo,
                    "movimiento": "Devolución",
                    "empleado": empleado_nombre,
                    "registrado_por": registrado_por,
                    "_orden": (item.fecha_devolucion, item.id, 1),
                }
            )
    filas.sort(key=lambda r: r["_orden"], reverse=True)
    return filas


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
    """Vista de asignación de equipos disponibles a empleados e historial reciente."""
    responsable = _resolver_responsable(request)
    responsable_etiqueta = (
        responsable.nombre_completo
        if getattr(getattr(request, "user", None), "id", None) and responsable and responsable.nombre_completo
        else "Usuario en sesión"
    )
    error_asignacion = None
    fecha_valor = timezone.localdate().isoformat()
    observaciones_valor = ""
    equipo_seleccionado_id = request.GET.get("equipo_id") or ""
    empleado_seleccionado_id = ""

    if request.method == "POST":
        form = AsignacionForm(request.POST)
        equipo_seleccionado_id = (request.POST.get("equipo_id") or "").strip()
        empleado_seleccionado_id = (request.POST.get("empleado_id") or "").strip()
        fecha_valor = (request.POST.get("fecha_asignacion") or fecha_valor).strip()
        observaciones_valor = (request.POST.get("observaciones") or "").strip()

        if form.is_valid():
            if responsable is None:
                error_asignacion = "No hay un usuario activo en el sistema para registrar la asignación."
            else:
                try:
                    d = form.cleaned_data
                    asignar_equipo(
                        d["equipo_id"],
                        d["empleado_id"],
                        d.get("fecha_asignacion"),
                        d.get("observaciones", ""),
                        responsable,
                    )
                    return redirect(f"{reverse('web:asignaciones_lista')}?exito=1")
                except (Conflicto, NotFound) as exc:
                    error_asignacion = str(exc.detail)
        else:
            errores = [msg for lista in form.errors.values() for msg in lista]
            error_asignacion = errores[0] if errores else "Revisa los datos ingresados."

    equipos_qs = (
        Equipo.objects.filter(estado=EstadoEquipo.DISPONIBLE)
        .select_related("tipo_equipo", "ubicacion")
        .order_by("codigo_activo", "id")
    )
    empleados_qs = (
        PerfilUsuario.objects.filter(activo=True)
        .select_related("area")
        .order_by("nombre_completo", "correo")
    )

    equipos_data = _serializar_equipos(equipos_qs)
    empleados_data = _serializar_empleados(empleados_qs)

    equipo_actual = next(
        (e for e in equipos_data if str(e["id"]) == str(equipo_seleccionado_id)),
        equipos_data[0] if equipos_data else None,
    )
    empleado_actual = next(
        (e for e in empleados_data if e["id"] == str(empleado_seleccionado_id)),
        empleados_data[0] if empleados_data else None,
    )

    movimientos = _movimientos_asignaciones()
    paginator, page_obj, query_filtros = paginar_queryset(request, movimientos, ITEMS_POR_PAGINA_SECUNDARIA)

    return render(
        request,
        "asignaciones.html",
        {
            "nav_activa": "asignaciones",
            "equipos_data": equipos_data,
            "empleados_data": empleados_data,
            "equipo_actual": equipo_actual,
            "empleado_actual": empleado_actual,
            "fecha_valor": fecha_valor,
            "responsable_etiqueta": responsable_etiqueta,
            "observaciones_valor": observaciones_valor,
            "error_asignacion": error_asignacion,
            "asignacion_exitosa": request.GET.get("exito") == "1",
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
