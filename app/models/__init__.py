"""MODELO (M de MVC): Exporta entidades ORM (managed=False) y lógica de dominio."""
from .catalogos import Area, EstadoEquipo, Rol, TipoEquipo, TipoMovimiento, Ubicacion
from .equipo import Equipo
from .movimiento import Asignacion, Mantenimiento, Movimiento
from .usuario import PerfilUsuario

__all__ = [
    "Area",
    "Asignacion",
    "Equipo",
    "EstadoEquipo",
    "Mantenimiento",
    "Movimiento",
    "PerfilUsuario",
    "Rol",
    "TipoEquipo",
    "TipoMovimiento",
    "Ubicacion",
]
