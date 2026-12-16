# Inventario EC (`inventario-equipos`)

Sistema integral de **gestión e inventario de equipos y dispositivos tecnológicos**, compuesto por una interfaz web administrativa y una API REST segura sobre **Django**, **Django REST Framework** y **Supabase (PostgreSQL + Auth)**.

---

## 1. Descripción del sistema

**Inventario EC** centraliza el ciclo de vida completo de los activos tecnológicos de una organización, garantizando trazabilidad desde el registro inicial hasta su asignación, mantenimiento, devolución o baja/donación.

### Funcionalidades principales
- **Gestión de equipos:** registro, consulta con paginación y filtros avanzados (código de activo, marca, referencia/serial, empleado asignado, estado, tipo de equipo y ubicación), edición con **control de concurrencia optimista** (`version`) y baja o donación.
- **Asignaciones y devoluciones:** entrega de equipos disponibles a empleados activos y registro de devoluciones, manteniendo actualizado el estado del activo.
- **Mantenimientos:** apertura y cierre de órdenes de mantenimiento con descripción de fallas, costos y fechas.
- **Historial y trazabilidad:** registro automático de cada movimiento (`alta`, `asignacion`, `devolucion`, `mantenimiento`, `traslado`, `baja`, `donacion`) en transacciones atómicas.
- **Gestión de empleados y consulta personal:** listado de empleados por rol/área y endpoint dedicado (`/api/v1/mis-equipos`) para que cada colaborador consulte los equipos a su cargo.
- **Reportes de inventario:** resumen consolidado del estado y valoración de los equipos.
- **Seguridad basada en roles:** autenticación mediante tokens JWT de Supabase Auth y permisos por rol (`admin`, `tecnico`, `directivo`, `empleado`).

---

## 2. Arquitectura general

El proyecto sigue una arquitectura **MVC (Modelo–Vista–Controlador)** dentro de una aplicación Django unificada que expone tanto el **Frontend Web** (`/` con Django Templates) como el **Backend API REST** (`/api/v1/` con DRF), conectados a **Supabase** como plataforma de base de datos y autenticación.

```text
+-------------------------------------------------------------------------+
|                         Cliente / Navegador                             |
|       Frontend Web (HTML/CSS)        |     Consumidor API (JWT)         |
+--------------------+-----------------+------------------+---------------+
                     |                                    |
                     v                                    v
+-------------------------------------------------------------------------+
|                       Django (config.py / run.py)                       |
|                                                                         |
|  app/controllers/web_urls.py          app/controllers/api_urls.py       |
|  ├─ equipos_ctrl.py                   ├─ api_ctrl.py + serializers.py   |
|  └─ secciones_ctrl.py                 └─ app/core/ (JWT JWKS + Roles)   |
|           |                                       |                     |
|           v                                       v                     |
|  app/views/ (Django Templates)        app/models/ (ORM managed=False)   |
+---------------------------------------------------+---------------------+
                                                    |
                                                    v
+-------------------------------------------------------------------------+
|                       Supabase (Cloud / PostgreSQL)                     |
|  ├─ PostgreSQL (public.equipo, asignacion, mantenimiento, movimiento…)  |
|  └─ Supabase Auth (emisión JWT / JWKS + trigger perfil_usuario)         |
+-------------------------------------------------------------------------+
```

### Características arquitectónicas clave
- **Base de datos gestionada en Supabase (`managed = False`):** los modelos ORM en `app/models/` mapean directamente las tablas e índices creados mediante scripts SQL en `sql/`, sin usar migraciones automáticas de Django.
- **Consistencia transaccional:** operaciones críticas como altas, asignaciones, mantenimientos y bajas se ejecutan con `transaction.atomic()` y bloqueo de fila (`select_for_update()`), evitando estados inconsistentes.
- **Autenticación desacoplada:** `SupabaseJWTAuthentication` valida JWT emitidos por Supabase (tanto claves asimétricas `ES256`/`RS256` vía **JWKS** como secreto legacy `HS256`) y autoriza por método HTTP mediante `TieneRol`.

### Estructura del proyecto

```text
inventario-equipos/
├── app/
│   ├── core/                # Autenticación JWT Supabase, permisos, excepciones y cliente admin
│   ├── models/              # Modelos ORM (managed=False) y lógica de negocio
│   ├── views/               # Plantillas HTML (Django Templates) del frontend web
│   ├── controllers/         # Enrutamiento Web y API, formularios, serializers y paginación
│   └── static/css/          # Hojas de estilo de la interfaz web
├── sql/
│   ├── 01_schema_supabase.sql   # Tablas, enums, índices, triggers y políticas RLS
│   └── 02_ajustes_enums.sql     # Ajuste opcional de enums (en_uso, donado, directivo)
├── config.py                # Configuración central de Django, BD y Supabase
├── manage.py                # CLI de administración de Django
├── run.py                   # Punto de entrada para ejecutar el servidor
├── requirements.txt         # Dependencias de Python
└── .env.example             # Plantilla de variables de entorno
```

### Rutas principales
- **Frontend Web:** `/equipos`, `/equipos/<id>`, `/empleados`, `/asignaciones`, `/mantenimiento`, `/historial`
- **API REST (`/api/v1/`):**
  - `GET / POST /api/v1/equipos`
  - `GET / PUT /api/v1/equipos/<id>`
  - `POST /api/v1/equipos/<id>/baja`
  - `GET /api/v1/equipos/<id>/movimientos`
  - `GET /api/v1/empleados` y `GET /api/v1/empleados/<uuid>`
  - `GET / POST /api/v1/asignaciones` y `POST /api/v1/asignaciones/<id>/devolucion`
  - `GET / POST /api/v1/mantenimientos` y `POST /api/v1/mantenimientos/<id>/cierre`
  - `GET /api/v1/mis-equipos`
  - `GET /api/v1/reportes/inventario`

---

## 3. Tecnologías utilizadas

| Capa | Tecnología | Uso en el proyecto |
| :--- | :--- | :--- |
| **Lenguaje** | Python 3.12+ | Lenguaje principal del servidor |
| **Backend / Web** | Django (`>=5.0, <6.0`) | Motor web, ORM, vistas HTML y configuración |
| **API REST** | Django REST Framework (`>=3.15`) | Serialización, paginación, manejo de errores y endpoints |
| **Base de datos** | PostgreSQL (Supabase) + `psycopg[binary]` (`>=3.1`) | Persistencia relacional, enums y control de acceso RLS |
| **Autenticación** | Supabase Auth + `PyJWT[crypto]` (`>=2.8`) | Validación de tokens JWT (JWKS / HS256) |
| **SDK Cloud** | `supabase` (`>=2.0`) | Cliente administrativo de Supabase en servidor |
| **Frontend Web** | Django Templates + HTML5 + CSS3 | Interfaz administrativa de inventario |
| **Configuración** | `python-dotenv` (`>=1.0`) | Carga de variables de entorno desde `.env` |

---

## 4. Instrucciones para ejecutar backend y frontend

En este proyecto, **el backend (API REST) y el frontend web se ejecutan de forma unificada** desde el servidor de Django (`http://localhost:8000`).

### Prerrequisitos
- **Python 3.12 o superior** instalado.
- Un proyecto activo en **Supabase**.

### Paso 1: Configurar la base de datos en Supabase
1. Abre **Supabase → SQL Editor → New query**, pega y ejecuta `sql/01_schema_supabase.sql`.
2. *(Opcional, si deseas usar `en_uso`, `donado` y el rol `directivo`)* ejecuta en una consulta aparte `sql/02_ajustes_enums.sql`.
3. Crea un primer usuario administrador en **Supabase → Authentication → Users** y asígnale el rol en SQL Editor:
   ```sql
   UPDATE public.perfil_usuario
   SET rol = 'admin'
   WHERE correo = 'tu@correo.com';
   ```

### Paso 2: Clonar el repositorio e instalar dependencias

En **Windows (PowerShell)**:
```powershell
git clone <URL_DEL_REPOSITORIO>
cd inventario-equipos
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

En **Linux / macOS**:
```bash
git clone <URL_DEL_REPOSITORIO>
cd inventario-equipos
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Paso 3: Configurar variables de entorno
Copia `.env.example` a `.env` y completa los valores de tu proyecto de Supabase:

```env
DJANGO_SECRET_KEY="clave-secreta-django"
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

# Supabase > Connect / Project Settings > Database > Session pooler (puerto 5432)
DB_HOST=aws-X-us-east-1.pooler.supabase.com
DB_PORT=5432
DB_NAME=postgres
DB_USER=postgres.<tu_project_ref>
DB_PASSWORD=<tu_password_bd>

# Supabase > Project Settings > API
SUPABASE_URL=https://<tu_project_ref>.supabase.co
SUPABASE_SERVICE_ROLE_KEY=<tu_service_role_key>
SUPABASE_JWT_SECRET=
```

> **Importante:**
> - Utiliza el **Session pooler** (`*.pooler.supabase.com`) en `DB_HOST` para asegurar compatibilidad con redes IPv4.
> - `SUPABASE_URL` debe ir sin `/rest/v1/` al final.

### Paso 4: Validar y ejecutar el servidor
Verifica la configuración (sin ejecutar `migrate`, ya que las tablas existen en Supabase y los modelos usan `managed = False`):

```bash
python manage.py check
```

Inicia el servidor (Backend API + Frontend Web):

```bash
python run.py
# o alternativamente:
python manage.py runserver
```

### Acceso a la aplicación
- **Frontend Web:** `http://localhost:8000/` (o `http://localhost:8000/equipos`)
- **Backend API REST:** `http://localhost:8000/api/v1/equipos`

Ejemplo de prueba rápida contra la API autenticada:
```bash
curl -H "Authorization: Bearer <access_token>" http://localhost:8000/api/v1/equipos
```

---

## 5. Capturas de pantalla del funcionamiento

> **Nota:** Agrega tus capturas dentro de una carpeta `docs/capturas/` y actualiza las rutas si es necesario.

| Módulo | Vista |
| :--- | :--- |
| **Listado de equipos y filtros** | `![Listado de equipos](docs/capturas/01_equipos_lista.png)` |
| **Detalle e historial del equipo** | `![Detalle del equipo](docs/capturas/02_equipo_detalle.png)` |
| **Gestión de asignaciones** | `![Asignaciones](docs/capturas/03_asignaciones.png)` |
| **Mantenimientos e historial** | `![Mantenimiento e historial](docs/capturas/04_mantenimiento_historial.png)` |
| **Respuesta de la API REST** | `![API REST](docs/capturas/05_api_respuesta.png)` |

---

## 6. Enlaces al despliegue del backend y frontend

| Servicio | Entorno | URL | Estado |
| :--- | :--- | :--- | :--- |
| **Frontend Web (Django Templates)** | Producción | *Pendiente de despliegue* | 🔄 Por configurar |
| **Backend API REST (`/api/v1/`)** | Producción | *Pendiente de despliegue* | 🔄 Por configurar |
| **Base de datos y Auth** | Supabase Cloud | `https://supabase.com` | ✅ Activo |

> Cuando publiques el proyecto (por ejemplo en Render, Railway, Fly.io o un VPS con Gunicorn), reemplaza las celdas anteriores con las URLs públicas correspondientes.

---

## 7. Retos, mejoras futuras y aprendizajes

### Retos encontrados
- **Sincronización entre Django ORM y Supabase:** trabajar con modelos `managed = False` exigió alinear exactamente tipos de datos, enums de PostgreSQL (`estado_equipo`, `tipo_movimiento`, `rol_usuario`) y restricciones `UNIQUE` / llaves foráneas entre el código Python y los scripts SQL.
- **Conectividad con PostgreSQL en Supabase:** en entornos locales sin IPv6, el host directo de Supabase falla en la conexión; fue necesario configurar el **Session Pooler** y manejar SSL obligatorio (`sslmode=require`).
- **Autenticación JWT sin `django.contrib.auth`:** implementar validación híbrida para tokens `HS256` y claves asimétricas (`ES256`/`RS256` mediante JWKS) integradas con la tabla `perfil_usuario`.
- **Concurrencia en actualizaciones:** evitar sobrescrituras simultáneas sobre el estado de un mismo equipo implementando bloqueo de filas (`select_for_update`) y control optimista por campo `version`.

### Mejoras futuras
- Integrar un flujo completo de **inicio y cierre de sesión con Supabase Auth** directamente en el frontend web (actualmente la autenticación JWT aplica sobre la API REST).
- Incorporar **pruebas automatizadas** (unitarias y de integración para endpoints DRF y reglas de negocio).
- Añadir **exportación de reportes** de inventario y mantenimientos a CSV/Excel o PDF.
- Preparar la configuración de **despliegue en producción** (`Gunicorn`, `WhiteNoise` para archivos estáticos y `Dockerfile`).
- Afinar las políticas **RLS (Row Level Security)** en Supabase por cada rol específico.

### Aprendizajes
- Diseño de sistemas transaccionales seguros donde cada cambio de estado genera automáticamente una pista de auditoría (`movimiento`).
- Uso de **concurrencia optimista** y transacciones atómicas en Django para proteger operaciones de inventario.
- Integración limpia de **Supabase Auth + PostgreSQL** como backend de identidad y datos para aplicaciones Django/DRF.
