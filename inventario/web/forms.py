"""Formularios HTML de la capa web (MVC)."""
from django import forms

from inventario.models import TipoEquipo, Ubicacion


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
