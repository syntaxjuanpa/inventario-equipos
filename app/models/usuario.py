"""MODELO: Entidad PerfilUsuario y lógica de negocio de empleados."""
from django.db import models, transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound

from app.core.exceptions import Conflicto
from app.core.supabase_client import get_supabase_admin

from .catalogos import Area, Rol, TipoMovimiento


class PerfilUsuario(models.Model):
    id = models.UUIDField(primary_key=True)  # = auth.users.id
    nombre_completo = models.CharField(max_length=255, null=True)
    correo = models.CharField(max_length=255, unique=True)
    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.EMPLEADO)
    area = models.ForeignKey(Area, null=True, on_delete=models.DO_NOTHING, db_column="area_id")
    activo = models.BooleanField(default=True)

    class Meta:
        app_label = "app"
        managed = False
        db_table = "perfil_usuario"


def crear_empleado(datos):
    """1) Crea el usuario en Supabase Auth (envia correo de invitacion).
    2) El trigger on_auth_user_created crea el PERFIL_USUARIO.
    3) Aqui solo completamos rol y area."""
    if PerfilUsuario.objects.filter(correo__iexact=datos["correo"]).exists():
        raise Conflicto("El correo ya existe.")
    try:
        resp = get_supabase_admin().auth.admin.invite_user_by_email(
            datos["correo"], {"data": {"nombre_completo": datos["nombre_completo"]}})
    except Exception as exc:  # error de Supabase Auth
        raise Conflicto(f"No se pudo crear el usuario en Supabase Auth: {exc}")
    PerfilUsuario.objects.filter(pk=resp.user.id).update(
        rol=datos["rol"], area_id=datos.get("area_id"))
    return PerfilUsuario.objects.get(pk=resp.user.id)


def actualizar_empleado(pk, datos, usuario):
    """Edita al empleado. Si activo=False (retiro), devuelve sus equipos (RF-06)
    en la misma transaccion."""
    from ._comun import bloquear_equipo, cambiar_estado
    from .movimiento import Asignacion

    estado_equipos = datos.pop("estado_equipos", "disponible")
    with transaction.atomic():
        perfil = PerfilUsuario.objects.select_for_update().filter(pk=pk).first()
        if perfil is None:
            raise NotFound("Empleado no encontrado.")
        retirando = datos.get("activo") is False and perfil.activo

        for campo, valor in datos.items():
            setattr(perfil, campo, valor)
        perfil.save(update_fields=list(datos.keys()) or None)

        devueltos = 0
        if retirando:
            activas = Asignacion.objects.select_for_update().filter(
                empleado_id=pk, fecha_devolucion__isnull=True)
            for asignacion in activas:
                equipo = bloquear_equipo(asignacion.equipo_id)
                asignacion.fecha_devolucion = timezone.localdate()
                asignacion.save(update_fields=["fecha_devolucion"])
                cambiar_estado(equipo, estado_equipos, TipoMovimiento.DEVOLUCION,
                               usuario.id, "Devolucion por retiro del empleado")
                devueltos += 1
    return perfil, devueltos
