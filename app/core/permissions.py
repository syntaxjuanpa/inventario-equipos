from rest_framework.permissions import BasePermission


class TieneRol(BasePermission):
    """Cada vista declara roles_por_metodo = {"GET": [...], "POST": [...]}.
    Si no declara nada para el metodo, se niega (seguro por defecto)."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        roles = getattr(view, "roles_por_metodo", {}).get(request.method)
        return roles is not None and request.user.rol in roles
