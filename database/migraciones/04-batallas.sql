-- Mesa de Guerra: batallas tácticas online. Aplicar una vez, después de 03.
-- Solo crea tablas nuevas; las del juego de cartas siguen hasta que se autorice borrarlas.
create table tk3tm_batallas (
    id bigint not null auto_increment primary key,
    combate_id bigint unique, -- null = partida de entrenamiento fuera de un torneo
    estado enum('en_juego', 'finalizada', 'interrumpida') not null default 'en_juego',
    semilla bigint not null, -- con la secuencia de cada evento hace reproducibles las tiradas
    version int not null default 0, -- sube con cada acción aplicada (control de concurrencia)
    ronda smallint not null default 1 check (ronda between 1 and 5),
    bando_activo smallint not null default 1 check (bando_activo in (1, 2)),
    puntos1 smallint not null default 0 check (puntos1 between 0 and 100),
    puntos2 smallint not null default 0 check (puntos2 between 0 and 100),
    ganador_bando smallint check (ganador_bando in (1, 2)), -- null en una batalla finalizada = empate
    motivo_fin enum('rondas', 'aniquilacion', 'abandono', 'desconexion'),
    estado_json json not null, -- estado completo del motor tras la última acción
    fecha_creacion timestamp(6) not null default current_timestamp(6),
    fecha_actualizacion timestamp(6) not null default current_timestamp(6) on update current_timestamp(6),
    constraint fk_batallas_combate foreign key (combate_id) references tk3tm_combates (id) on delete cascade
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;
create index idx_batallas_estado on tk3tm_batallas (estado);

-- Quién juega cada bando y con qué lista. usuario_id null = lo maneja la IA de entrenamiento.
create table tk3tm_batalla_bandos (
    id bigint not null auto_increment primary key,
    batalla_id bigint not null,
    bando smallint not null check (bando in (1, 2)),
    participante_id bigint,
    usuario_id char(36),
    lista_id bigint,
    constraint unique_batalla_bando unique (batalla_id, bando),
    constraint fk_batalla_bandos_batalla foreign key (batalla_id) references tk3tm_batallas (id) on delete cascade,
    constraint fk_batalla_bandos_participante foreign key (participante_id) references tk3tm_participantes (id),
    constraint fk_batalla_bandos_usuario foreign key (usuario_id) references tk3tm_usuarios (id) on delete set null,
    constraint fk_batalla_bandos_lista foreign key (lista_id) references tk3tm_listas (id)
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;

-- Unidades desplegadas al empezar: perfil fijo con el que se juega toda la batalla.
-- clave = id de la unidad en el motor; su estado (posición, heridas) va en estado_json.
create table tk3tm_batalla_unidades (
    id bigint not null auto_increment primary key,
    batalla_id bigint not null,
    clave varchar(16) not null,
    bando smallint not null check (bando in (1, 2)),
    unidad_id varchar(48), -- unidad del catálogo de la que sale
    nombre varchar(255) not null,
    perfil json not null,
    constraint unique_batalla_unidad unique (batalla_id, clave),
    constraint fk_batalla_unidades_batalla foreign key (batalla_id) references tk3tm_batallas (id) on delete cascade,
    constraint fk_batalla_unidades_unidad foreign key (unidad_id) references tk3tm_unidades (id)
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;

-- Registro de eventos: permite reconstruir la batalla y preparar repeticiones.
-- accion_id = clave que manda el cliente; repetir el mismo mensaje no aplica la acción dos veces.
create table tk3tm_batalla_eventos (
    id bigint not null auto_increment primary key,
    batalla_id bigint not null,
    secuencia int not null check (secuencia >= 1),
    tipo varchar(32) not null,
    bando smallint check (bando in (1, 2)),
    usuario_id char(36),
    accion_id char(36),
    datos json not null,
    fecha_creacion timestamp(6) not null default current_timestamp(6),
    constraint unique_evento_secuencia unique (batalla_id, secuencia),
    constraint unique_evento_accion unique (batalla_id, accion_id),
    constraint fk_batalla_eventos_batalla foreign key (batalla_id) references tk3tm_batallas (id) on delete cascade,
    constraint fk_batalla_eventos_usuario foreign key (usuario_id) references tk3tm_usuarios (id) on delete set null
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;
