import jwt
from django.conf import settings
from jwt import PyJWKClient
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

_jwks_client = None


def _get_jwks_client():
    global _jwks_client
    if _jwks_client is None:
        _jwks_client = PyJWKClient(f"{settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json")
    return _jwks_client


class UsuarioSupabase:
    """Objeto que DRF deja en request.user."""
    is_authenticated = True

    def __init__(self, perfil):
        self.perfil = perfil
        self.id = perfil.id
        self.rol = perfil.rol


class SupabaseJWTAuthentication(BaseAuthentication):
    """Valida el JWT emitido por Supabase Auth y carga el perfil (rol) de la BD."""

    def authenticate_header(self, request):
        return "Bearer"  # hace que DRF responda 401 y no 403

    def authenticate(self, request):
        partes = get_authorization_header(request).split()
        if not partes or partes[0].lower() != b"bearer":
            return None
        if len(partes) != 2:
            raise AuthenticationFailed("Encabezado Authorization invalido.")
        claims = self._decodificar(partes[1].decode())
        from app.models import PerfilUsuario

        try:
            perfil = PerfilUsuario.objects.get(pk=claims["sub"], activo=True)
        except PerfilUsuario.DoesNotExist:
            raise AuthenticationFailed("Usuario sin perfil o inactivo.")
        return (UsuarioSupabase(perfil), claims)

    def _decodificar(self, token):
        try:
            alg = jwt.get_unverified_header(token).get("alg")
            if alg == "HS256":  # proyectos con secreto JWT legacy
                clave = settings.SUPABASE_JWT_SECRET
            else:               # claves asimetricas (ES256/RS256) via JWKS
                clave = _get_jwks_client().get_signing_key_from_jwt(token).key
            return jwt.decode(token, clave, algorithms=[alg], audience="authenticated")
        except jwt.PyJWTError as exc:
            raise AuthenticationFailed(f"Token invalido: {exc}")
