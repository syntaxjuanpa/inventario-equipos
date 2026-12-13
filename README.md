# inventario-equipos
Sistema de inventario de equipos y dispositivos.

1. Ejecuta en Supabase (SQL Editor): `sql/01_schema_supabase.sql` y luego `sql/02_ajustes_enums.sql`.
2. `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
3. Copia `.env.example` a `.env` y completa los valores.
4. `python manage.py check` y `python manage.py runserver`
   (NO ejecutes `migrate`: las tablas ya existen y los modelos son managed=False).
5. Prueba con un token de Supabase Auth:
   `curl -H "Authorization: Bearer <access_token>" http://localhost:8000/api/v1/equipos`

Para tener un primer administrador: crea el usuario en Supabase > Authentication > Users
y luego, en SQL Editor: `update perfil_usuario set rol='admin' where correo='tu@correo.com';`

