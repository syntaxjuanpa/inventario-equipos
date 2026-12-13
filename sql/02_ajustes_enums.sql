-- Ajusta los enums al documento (estados "en_uso" y "donado", rol "directivo").
-- Ejecutar DESPUES de schema_supabase.sql, en una consulta aparte.
alter type public.estado_equipo rename value 'asignado' to 'en_uso';
alter type public.estado_equipo add value if not exists 'donado';
alter type public.tipo_movimiento add value if not exists 'donacion';
alter type public.rol_usuario add value if not exists 'directivo';
