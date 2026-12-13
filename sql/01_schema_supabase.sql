-- =====================================================
-- Esquema: inventario de equipos (Supabase / PostgreSQL)
-- Pegar completo en: Dashboard > SQL Editor > New query > Run
-- =====================================================

-- ---------- ENUMS (ajusta los valores a tu negocio) ----------
create type public.estado_equipo as enum
  ('disponible', 'asignado', 'en_mantenimiento', 'dado_de_baja');

create type public.tipo_movimiento as enum
  ('alta', 'asignacion', 'devolucion', 'mantenimiento', 'traslado', 'baja');

create type public.rol_usuario as enum
  ('admin', 'tecnico', 'empleado');

-- ---------- CATALOGOS ----------
create table public.area (
  id     int generated always as identity primary key,
  nombre varchar not null
);

create table public.ubicacion (
  id     int generated always as identity primary key,
  nombre varchar not null
);

create table public.tipo_equipo (
  id     int generated always as identity primary key,
  nombre varchar not null
);

-- ---------- PERFIL_USUARIO (extiende auth.users) ----------
create table public.perfil_usuario (
  id              uuid primary key references auth.users(id) on delete cascade,
  nombre_completo varchar,
  correo          varchar not null unique,
  rol             public.rol_usuario not null default 'empleado',
  area_id         int references public.area(id),
  activo          boolean not null default true
);

-- Crea el perfil automáticamente cuando alguien se registra
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
begin
  insert into public.perfil_usuario (id, correo, nombre_completo)
  values (new.id, new.email, new.raw_user_meta_data->>'nombre_completo');
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- ---------- EQUIPO ----------
create table public.equipo (
  id               bigint generated always as identity primary key,
  codigo_activo    varchar not null unique,
  serial           varchar not null unique,
  marca            varchar,
  modelo           varchar,
  procesador       varchar,
  ram              varchar,
  disco            varchar,
  tipo_equipo_id   int references public.tipo_equipo(id),
  ubicacion_id     int references public.ubicacion(id),
  valor            numeric,
  fecha_adquisicion date,
  estado           public.estado_equipo not null default 'disponible',
  version          int not null default 1   -- control de concurrencia optimista
);

-- ---------- MANTENIMIENTO ----------
create table public.mantenimiento (
  id                bigint generated always as identity primary key,
  equipo_id         bigint not null references public.equipo(id) on delete cascade,
  descripcion_falla text,
  costo             numeric,
  fecha_inicio      date,
  fecha_fin         date
);

-- ---------- MOVIMIENTO ----------
create table public.movimiento (
  id              bigint generated always as identity primary key,
  equipo_id       bigint not null references public.equipo(id) on delete cascade,
  tipo_movimiento public.tipo_movimiento not null,
  estado_anterior public.estado_equipo,
  estado_nuevo    public.estado_equipo,
  usuario_id      uuid references public.perfil_usuario(id),
  fecha           timestamptz not null default now(),
  observaciones   text
);

-- ---------- ASIGNACION ----------
create table public.asignacion (
  id                bigint generated always as identity primary key,
  equipo_id         bigint not null references public.equipo(id) on delete cascade,
  empleado_id       uuid not null references public.perfil_usuario(id),
  asignado_por      uuid not null references public.perfil_usuario(id),
  fecha_asignacion  date not null default current_date,
  fecha_devolucion  date,
  observaciones     text
);

-- ---------- INDICES en llaves foráneas ----------
create index on public.perfil_usuario (area_id);
create index on public.equipo (tipo_equipo_id);
create index on public.equipo (ubicacion_id);
create index on public.mantenimiento (equipo_id);
create index on public.movimiento (equipo_id);
create index on public.movimiento (usuario_id);
create index on public.asignacion (equipo_id);
create index on public.asignacion (empleado_id);
create index on public.asignacion (asignado_por);

-- ---------- SEGURIDAD (RLS) ----------
-- Política básica: usuarios autenticados pueden leer/escribir todo.
-- Refínala luego según el rol (admin/tecnico/empleado).
do $$
declare t text;
begin
  foreach t in array array[
    'area','ubicacion','tipo_equipo','perfil_usuario','equipo',
    'mantenimiento','movimiento','asignacion'
  ] loop
    execute format('alter table public.%I enable row level security', t);
    execute format(
      'create policy "authenticated_all" on public.%I
         for all to authenticated using (true) with check (true)', t);
  end loop;
end $$;
