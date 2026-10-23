-- =========================================================================
-- TK3 Tournament Manager: esquema completo para Supabase (desde cero)
--
-- Ejecutar ENTERO en Supabase > SQL Editor.
-- ATENCIÓN: la sección 0 borra las tablas de la app y TODOS sus datos.
--
-- Después de ejecutarlo, backend/.env debe usar la clave SECRETA
-- (Settings > API Keys > Secret key, empieza por "sb_secret_") en SUPABASE_KEY:
-- la clave pública ya no tiene acceso a las tablas (sección 5).
-- =========================================================================

-- =========================================================================
-- 0. LIMPIEZA (orden inverso a las dependencias)
-- =========================================================================
drop table if exists public.manos cascade;
drop table if exists public.cartas_partida cascade;
drop table if exists public.partidas cascade;
drop table if exists public.personajes cascade;
drop table if exists public.combates cascade;
drop table if exists public.participante_torneo cascade;
drop table if exists public.torneos cascade;
drop table if exists public.participantes cascade;
drop function if exists public.update_modified_column() cascade;
drop type if exists public.estado_mano;
drop type if exists public.estado_partida;
drop type if exists public.modo_juego;
drop type if exists public.estado_combate;
drop type if exists public.estado_torneo;

-- =========================================================================
-- 1. TIPOS ENUM
-- =========================================================================
create type public.estado_torneo as enum ('en_curso', 'finalizado');
create type public.estado_combate as enum ('pendiente', 'finalizado');
create type public.modo_juego as enum ('manual', 'cartas');
create type public.estado_partida as enum ('en_juego', 'finalizada');
create type public.estado_mano as enum ('pendiente', 'resuelta');

-- =========================================================================
-- 2. TORNEO: participantes, torneos, inscripciones y combates
-- =========================================================================

-- Participante = jugador. usuario_id lo vincula a una cuenta (juego online);
-- sin cuenta es un participante "local" que maneja el creador del torneo.
create table public.participantes (
    id bigint generated always as identity primary key,
    nick varchar(100) not null unique,
    logo text, -- data URL Base64 o URL de imagen
    activo boolean not null default true,
    usuario_id uuid unique references auth.users (id) on delete set null,
    fecha_creacion timestamptz not null default now(),
    fecha_actualizacion timestamptz not null default now()
);
create index idx_participantes_activo on public.participantes (activo);

create table public.torneos (
    id bigint generated always as identity primary key,
    nombre varchar(255) not null,
    estado public.estado_torneo not null default 'en_curso',
    modo_juego public.modo_juego not null default 'manual',
    ganador_id bigint references public.participantes (id) on delete set null,
    creador_id uuid references auth.users (id) on delete set null,
    fecha_creacion timestamptz not null default now(),
    fecha_actualizacion timestamptz not null default now()
);
create index idx_torneos_estado on public.torneos (estado);
create index idx_torneos_ganador_id on public.torneos (ganador_id);
create index idx_torneos_creador_id on public.torneos (creador_id);

create table public.participante_torneo (
    id bigint generated always as identity primary key,
    torneo_id bigint not null references public.torneos (id) on delete cascade,
    participante_id bigint not null references public.participantes (id) on delete cascade,
    fecha_inscripcion timestamptz not null default now(),
    constraint unique_participante_torneo unique (torneo_id, participante_id)
);
create index idx_part_torneo_participante_id on public.participante_torneo (participante_id);

create table public.combates (
    id bigint generated always as identity primary key,
    torneo_id bigint not null references public.torneos (id) on delete cascade,
    ronda int not null check (ronda >= 1),
    posicion int not null check (posicion >= 1),
    participante1_id bigint references public.participantes (id) on delete set null,
    participante2_id bigint references public.participantes (id) on delete set null, -- null = BYE
    ganador_id bigint references public.participantes (id) on delete set null,
    estado public.estado_combate not null default 'pendiente',
    fecha_creacion timestamptz not null default now(),
    fecha_actualizacion timestamptz not null default now(),
    constraint unique_combate_posicion unique (torneo_id, ronda, posicion),
    constraint combate_rivales_distintos check (participante2_id is null or participante1_id <> participante2_id),
    constraint combate_ganador_valido check (ganador_id is null or ganador_id in (participante1_id, participante2_id))
);
create index idx_combates_estado on public.combates (estado);
create index idx_combates_participante1_id on public.combates (participante1_id);
create index idx_combates_participante2_id on public.combates (participante2_id);
create index idx_combates_ganador_id on public.combates (ganador_id);

-- =========================================================================
-- 3. JUEGO DE CARTAS DRAGON BALL
-- =========================================================================

-- Catálogo copiado de https://dragonball-api.com (solo personajes con ki numérico).
-- id = id del personaje en la API. nivel 1..5 = quintil de ki (reparto equilibrado).
create table public.personajes (
    id bigint primary key,
    nombre text not null,
    imagen text not null,
    raza text,
    ki double precision not null check (ki > 0),
    ki_texto text not null,
    nivel smallint not null check (nivel between 1 and 5),
    transformacion_nombre text,
    transformacion_imagen text,
    transformacion_ki double precision check (transformacion_ki > 0),
    transformacion_ki_texto text,
    actualizado_en timestamptz not null default now()
);
create index idx_personajes_nivel on public.personajes (nivel);

-- Una partida decide un combate de un torneo en modo 'cartas'. Lado 1 = participante1.
create table public.partidas (
    id bigint generated always as identity primary key,
    combate_id bigint not null unique references public.combates (id) on delete cascade,
    estado public.estado_partida not null default 'en_juego',
    mano_actual smallint not null default 1 check (mano_actual between 1 and 5),
    puntos1 smallint not null default 0 check (puntos1 between 0 and 5),
    puntos2 smallint not null default 0 check (puntos2 between 0 and 5),
    transformacion_usada1 boolean not null default false,
    transformacion_usada2 boolean not null default false,
    ganador_lado smallint check (ganador_lado in (1, 2)),
    motivo_fin text check (motivo_fin in ('manos', 'desempate', 'abandono')),
    fecha_creacion timestamptz not null default now(),
    fecha_actualizacion timestamptz not null default now(),
    constraint partida_fin_coherente check ((estado = 'finalizada') = (ganador_lado is not null))
);

-- Mazo de cada lado: 5 cartas, una por nivel. Un personaje no se repite en la partida.
create table public.cartas_partida (
    id bigint generated always as identity primary key,
    partida_id bigint not null references public.partidas (id) on delete cascade,
    lado smallint not null check (lado in (1, 2)),
    personaje_id bigint not null references public.personajes (id),
    usada boolean not null default false,
    constraint unique_carta_partida unique (partida_id, personaje_id)
);
create index idx_cartas_partida_personaje_id on public.cartas_partida (personaje_id);

-- Mano: cada lado elige una carta en secreto; al estar las dos se resuelve.
-- ganador_lado null con estado 'resuelta' = empate.
create table public.manos (
    id bigint generated always as identity primary key,
    partida_id bigint not null references public.partidas (id) on delete cascade,
    numero smallint not null check (numero between 1 and 5),
    carta1_id bigint references public.cartas_partida (id),
    carta2_id bigint references public.cartas_partida (id),
    transforma1 boolean not null default false,
    transforma2 boolean not null default false,
    ki1 double precision,
    ki2 double precision,
    ganador_lado smallint check (ganador_lado in (1, 2)),
    estado public.estado_mano not null default 'pendiente',
    fecha_creacion timestamptz not null default now(),
    fecha_actualizacion timestamptz not null default now(),
    constraint unique_mano_numero unique (partida_id, numero)
);
create index idx_manos_carta1_id on public.manos (carta1_id);
create index idx_manos_carta2_id on public.manos (carta2_id);

-- =========================================================================
-- 4. FECHA DE ACTUALIZACIÓN AUTOMÁTICA
-- =========================================================================
create function public.update_modified_column()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
    new.fecha_actualizacion = now();
    return new;
end;
$$;

create trigger update_participantes_modtime before update on public.participantes
    for each row execute function public.update_modified_column();
create trigger update_torneos_modtime before update on public.torneos
    for each row execute function public.update_modified_column();
create trigger update_combates_modtime before update on public.combates
    for each row execute function public.update_modified_column();
create trigger update_partidas_modtime before update on public.partidas
    for each row execute function public.update_modified_column();
create trigger update_manos_modtime before update on public.manos
    for each row execute function public.update_modified_column();

-- =========================================================================
-- 5. SEGURIDAD
-- Toda la lógica y los permisos viven en el backend (FastAPI), que usa la
-- clave secreta (rol service_role, que salta RLS). La API pública de Supabase
-- (claves anon/publishable y usuarios autenticados) no puede leer ni escribir.
-- =========================================================================
alter table public.participantes enable row level security;
alter table public.torneos enable row level security;
alter table public.participante_torneo enable row level security;
alter table public.combates enable row level security;
alter table public.personajes enable row level security;
alter table public.partidas enable row level security;
alter table public.cartas_partida enable row level security;
alter table public.manos enable row level security;
-- Sin políticas: RLS activo sin políticas = acceso denegado para anon/authenticated.

revoke all on all tables in schema public from anon, authenticated;
revoke all on all sequences in schema public from anon, authenticated;
revoke execute on function public.update_modified_column() from public, anon, authenticated;
alter default privileges in schema public revoke all on tables from anon, authenticated;
alter default privileges in schema public revoke all on sequences from anon, authenticated;

grant usage on schema public to service_role;
grant all on all tables in schema public to service_role;
grant all on all sequences in schema public to service_role;
