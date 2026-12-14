from functools import lru_cache

from django.conf import settings
from supabase import create_client


@lru_cache
def get_supabase_admin():
    """Cliente con service_role: solo en el servidor, nunca llega al navegador."""
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
