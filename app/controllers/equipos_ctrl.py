"""Controlador web de equipos: listado, filtros, registro y detalle."""
from django import forms
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from app.core.exceptions import Conflicto
from app.models import Asignacion, Equipo, EstadoEquipo, Movimiento, TipoEquipo, Ubicacion
from app.models.equipo import crear_equipo, listar_equipos

EQUIPOS_POR_PAGINA = 5


class EquipoRegistrarForm(forms.Form):
    """Formulario para registrar un nuevo equipo en el inventario."""

    codigo_activo = forms.CharField(
        label="Código de activo",
        max_length=255,
        widget=forms.TextInput(attrs={"placeholder": "Ej. ACT-00235"}),
    )
    serial = forms.CharField(
        label="Serial",
        max_length=255,
        widget=forms.TextInput(attrs={"placeholder": "Ej. SN-994120"}),
    )
    marca = forms.CharField(
        label="Marca",
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Ej. Lenovo"}),
    )
    modelo = forms.CharField(
        label="Modelo",
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Ej. ThinkPad T14"}),
    )
    procesador = forms.CharField(
        label="Procesador",
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Ej. Intel Core i7"}),
    )
    ram = forms.CharField(
        label="RAM",
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Ej. 16 GB"}),
    )
    disco = forms.CharField(
        label="Disco",
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Ej. 512 GB SSD"}),
    )
    tipo_equipo = forms.ModelChoiceField(
        label="Tipo",
        queryset=TipoEquipo.objects.order_by("nombre"),
        required=False,
        empty_label="Seleccionar tipo",
    )
    ubicacion = forms.ModelChoiceField(
        label="Ubicación",
        queryset=Ubicacion.objects.order_by("nombre"),
        required=False,
        empty_label="Seleccionar ubicación",
    )
    valor = forms.DecimalField(
        label="Valor",
        max_digits=14,
        decimal_places=2,
        min_value=0,
        required=False,
        widget=forms.NumberInput(attrs={"step": "0.01", "placeholder": "Ej. 4500000"}),
    )
    fecha_adquisicion = forms.DateField(
        label="Fecha de adquisición",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            existing = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{existing} field-control".strip()

    def clean(self):
        cleaned = super().clean()
        for campo in ("codigo_activo", "serial", "marca", "modelo", "procesador", "ram", "disco"):
            valor = cleaned.get(campo)
            if isinstance(valor, str):
                valor = valor.strip()
                cleaned[campo] = valor if (valor or campo in ("codigo_activo", "serial")) else None
        return cleaned


def _entero_positivo(valor):
    try:
        numero = int(valor)
        return numero if numero > 0 else None
    except (TypeError, ValueError):
        return None


def paginar_queryset(request, queryset, por_pagina):
    """Pagina un queryset y conserva los filtros activos para los enlaces."""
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
                crear_equipo(form_registro.cleaned_data)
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

    qs = listar_equipos(filtros)
    paginator, page_obj, query_filtros = paginar_queryset(request, qs, EQUIPOS_POR_PAGINA)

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
    return render(request, "equipos_lista.html", context)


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
        "equipo_detalle.html",
        {
            "nav_activa": "equipos",
            "equipo": equipo,
            "asignacion_activa": asignacion_activa,
            "movimientos": movimientos,
        },
    )
