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

inventario-equipos/
├── app/
│ ├── **init**.py
│ ├── apps.py # Registro de la app Django ("app")
│ ├── wsgi.py # Punto de entrada WSGI
│ ├── core/ # Autenticación JWT Supabase, permisos y excepciones
│ │ ├── **init**.py
│ │ ├── authentication.py
│ │ ├── exceptions.py
│ │ ├── permissions.py
│ │ └── supabase_client.py
│ ├── models/ # MODELO: Tablas ORM (managed=False) y lógica de negocio
│ │ ├── **init**.py
│ │ ├── \_comun.py
│ │ ├── catalogos.py # Enums, Area, Ubicacion, TipoEquipo
│ │ ├── equipo.py # Equipo + CRUD y filtros
│ │ ├── movimiento.py # Movimiento, Mantenimiento, Asignacion + reportes
│ │ └── usuario.py # PerfilUsuario + lógica de empleados
│ ├── views/ # VISTA: Plantillas HTML (Django Templates)
│ │ ├── base.html
│ │ ├── equipos_lista.html
│ │ ├── equipo_detalle.html
│ │ └── seccion_lista.html
│ ├── controllers/ # CONTROLADOR: Rutas, validación y coordinación (Web + API)
│ │ ├── **init**.py
│ │ ├── urls.py # Enrutador raíz (Web + /api/v1/)
│ │ ├── web_urls.py
│ │ ├── equipos_ctrl.py # Controlador web + formulario de equipos
│ │ ├── secciones_ctrl.py # Controlador web del menú lateral
│ │ ├── api_urls.py
│ │ ├── api_ctrl.py # Controlador API REST (DRF)
│ │ ├── serializers.py
│ │ └── pagination.py
│ └── static/ # Archivos estáticos (CSS)
│ └── css/
│ └── styles.css
├── sql/
├── config.py # Variables de entorno, conexión a Supabase y Django settings
├── manage.py # CLI de Django (apunta a DJANGO_SETTINGS_MODULE="config")
├── run.py # Punto de entrada del servidor (python run.py)
└── requirements.txt
