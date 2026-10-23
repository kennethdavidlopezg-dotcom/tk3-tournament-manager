-- =========================================================================
-- 1. CREACIÓN DE TIPOS ENUM NATIVOS (Para los estados de torneos y combates)
-- =========================================================================
CREATE TYPE public.estado_torneo AS ENUM ('en_curso', 'finalizado');
CREATE TYPE public.estado_combate AS ENUM ('pendiente', 'finalizado');

-- =========================================================================
-- 2. CREACIÓN DE TABLAS E ÍNDICES EN EL ESQUEMA PUBLIC
-- =========================================================================

-- Tabla: participantes
CREATE TABLE public.participantes (
    id BIGSERIAL PRIMARY KEY,
    nick VARCHAR(100) NOT NULL UNIQUE,
    logo TEXT,  -- Almacena Base64 o URLs de imágenes
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_participantes_activo ON public.participantes (activo);
CREATE INDEX idx_participantes_nick ON public.participantes (nick);

-- Tabla: torneos
CREATE TABLE public.torneos (
    id BIGSERIAL PRIMARY KEY,
    nombre VARCHAR(255) NOT NULL,
    estado public.estado_torneo NOT NULL DEFAULT 'en_curso',
    ganador_id BIGINT,
    fecha_creacion TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_torneos_estado ON public.torneos (estado);
CREATE INDEX idx_torneos_ganador_id ON public.torneos (ganador_id);

-- Tabla: participante_torneo (Relación N:N para inscripciones)
CREATE TABLE public.participante_torneo (
    id BIGSERIAL PRIMARY KEY,
    torneo_id BIGINT NOT NULL,
    participante_id BIGINT NOT NULL,
    fecha_inscripcion TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_torneo FOREIGN KEY (torneo_id) REFERENCES public.torneos(id) ON DELETE CASCADE,
    CONSTRAINT fk_participante FOREIGN KEY (participante_id) REFERENCES public.participantes(id) ON DELETE CASCADE,
    CONSTRAINT unique_participante_torneo UNIQUE (torneo_id, participante_id)
);
CREATE INDEX idx_part_torneo_torneo_id ON public.participante_torneo (torneo_id);
CREATE INDEX idx_part_torneo_participante_id ON public.participante_torneo (participante_id);

-- Tabla: combates
CREATE TABLE public.combates (
    id BIGSERIAL PRIMARY KEY,
    torneo_id BIGINT NOT NULL,
    ronda INT NOT NULL,
    posicion INT NOT NULL,
    participante1_id BIGINT,
    participante2_id BIGINT,
    ganador_id BIGINT,
    estado public.estado_combate NOT NULL DEFAULT 'pendiente',
    fecha_creacion TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_combate_torneo FOREIGN KEY (torneo_id) REFERENCES public.torneos(id) ON DELETE CASCADE,
    CONSTRAINT fk_combate_p1 FOREIGN KEY (participante1_id) REFERENCES public.participantes(id) ON DELETE SET NULL,
    CONSTRAINT fk_combate_p2 FOREIGN KEY (participante2_id) REFERENCES public.participantes(id) ON DELETE SET NULL,
    CONSTRAINT fk_combate_ganador FOREIGN KEY (ganador_id) REFERENCES public.participantes(id) ON DELETE SET NULL,
    CONSTRAINT unique_combate_posicion UNIQUE (torneo_id, ronda, posicion)
);
CREATE INDEX idx_combates_torneo_id ON public.combates (torneo_id);
CREATE INDEX idx_combates_estado ON public.combates (estado);
CREATE INDEX idx_combates_ganador_id ON public.combates (ganador_id);

-- =========================================================================
-- 3. AUTOMATIZACIÓN DE FECHAS DE ACTUALIZACIÓN (Triggers)
-- =========================================================================
CREATE OR REPLACE FUNCTION public.update_modified_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.fecha_actualizacion = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_participantes_modtime BEFORE UPDATE ON public.participantes FOR EACH ROW EXECUTE PROCEDURE public.update_modified_column();
CREATE TRIGGER update_torneos_modtime BEFORE UPDATE ON public.torneos FOR EACH ROW EXECUTE PROCEDURE public.update_modified_column();
CREATE TRIGGER update_combates_modtime BEFORE UPDATE ON public.combates FOR EACH ROW EXECUTE PROCEDURE public.update_modified_column();

-- =========================================================================
-- 4. PERMISOS EXPLICITOS PARA LA API (URL + KEY ANON)
-- =========================================================================

-- Desactivar Row Level Security (RLS) para permitir el acceso directo por API pública
ALTER TABLE public.participantes DISABLE ROW LEVEL SECURITY;
ALTER TABLE public.torneos DISABLE ROW LEVEL SECURITY;
ALTER TABLE public.participante_torneo DISABLE ROW LEVEL SECURITY;
ALTER TABLE public.combates DISABLE ROW LEVEL SECURITY;

-- Conceder acceso al esquema público al rol 'anon' de la API
GRANT USAGE ON SCHEMA public TO anon;

-- Otorgar permisos CRUD completos en las tablas para las peticiones de la API
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO anon;

-- Otorgar permisos en las secuencias numéricas (evita errores al autogenerar IDs desde la API)
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO anon;
