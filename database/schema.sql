-- =========================================================================
-- TK3 Tournament Manager: esquema completo para MariaDB (desde cero)
--
-- La base de datos es compartida con otras aplicaciones: todas las tablas
-- de este proyecto llevan el prefijo "tk3tm_" y este script no borra nada.
-- Si alguna tabla ya existe, CREATE TABLE falla en lugar de sobrescribirla.
--
-- Las fechas son TIMESTAMP: MariaDB las guarda en UTC y el backend abre
-- cada conexión con time_zone = '+00:00'.
-- =========================================================================

-- =========================================================================
-- 1. CUENTAS Y SESIONES
-- =========================================================================
create table tk3tm_usuarios (
    id char(36) not null primary key, -- UUID generado por el backend
    email varchar(255) not null unique,
    password_hash varchar(255) not null, -- bcrypt
    fecha_creacion timestamp(6) not null default current_timestamp(6)
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;

-- Refresh tokens: solo se guarda su hash SHA-256
create table tk3tm_sesiones (
    id bigint not null auto_increment primary key,
    usuario_id char(36) not null,
    token_hash char(64) not null unique,
    expira_en timestamp(6) not null,
    fecha_creacion timestamp(6) not null default current_timestamp(6),
    constraint fk_sesiones_usuario foreign key (usuario_id) references tk3tm_usuarios (id) on delete cascade
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;
create index idx_sesiones_expira_en on tk3tm_sesiones (expira_en);

-- =========================================================================
-- 2. TORNEO: participantes, torneos, inscripciones y combates
-- =========================================================================

-- Participante = jugador. usuario_id lo vincula a una cuenta (juego online);
-- sin cuenta es un participante "local" que maneja el creador del torneo.
create table tk3tm_participantes (
    id bigint not null auto_increment primary key,
    nick varchar(100) collate utf8mb4_bin not null unique, -- distingue mayúsculas, como antes
    logo mediumtext, -- data URL Base64 o URL de imagen
    activo boolean not null default true,
    eliminado boolean not null default false, -- con historial: oculto y descalificado de los torneos en curso
    usuario_id char(36) unique,
    fecha_creacion timestamp(6) not null default current_timestamp(6),
    fecha_actualizacion timestamp(6) not null default current_timestamp(6) on update current_timestamp(6),
    constraint fk_participantes_usuario foreign key (usuario_id) references tk3tm_usuarios (id) on delete set null
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;
create index idx_participantes_activo on tk3tm_participantes (activo);

create table tk3tm_torneos (
    id bigint not null auto_increment primary key,
    nombre varchar(255) not null,
    descripcion text,
    formato enum('eliminacion', 'suizo') not null default 'eliminacion',
    edicion varchar(8) not null default '10e',
    limite_puntos int not null default 2000 check (limite_puntos > 0), -- de las listas inscritas
    max_jugadores int check (max_jugadores >= 2), -- null = sin límite
    num_rondas smallint check (num_rondas between 1 and 20), -- suizo; null = ceil(log2(inscritos))
    fecha_inicio date,
    -- inscripcion: abierto a jugadores; generar el cuadro lo pasa a en_curso
    estado enum('inscripcion', 'en_curso', 'finalizado') not null default 'inscripcion',
    modo_juego enum('manual', 'cartas') not null default 'manual', -- obsoleto: se quitará con el juego de cartas
    ganador_id bigint,
    creador_id char(36),
    fecha_creacion timestamp(6) not null default current_timestamp(6),
    fecha_actualizacion timestamp(6) not null default current_timestamp(6) on update current_timestamp(6),
    constraint fk_torneos_ganador foreign key (ganador_id) references tk3tm_participantes (id) on delete set null,
    constraint fk_torneos_creador foreign key (creador_id) references tk3tm_usuarios (id) on delete set null
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;
create index idx_torneos_estado on tk3tm_torneos (estado);
create index idx_torneos_fecha_creacion on tk3tm_torneos (fecha_creacion);

create table tk3tm_participante_torneo (
    id bigint not null auto_increment primary key,
    torneo_id bigint not null,
    participante_id bigint not null,
    lista_id bigint, -- lista de ejército; null = jugador local inscrito por el organizador
    fecha_inscripcion timestamp(6) not null default current_timestamp(6),
    constraint unique_participante_torneo unique (torneo_id, participante_id),
    constraint fk_part_torneo_torneo foreign key (torneo_id) references tk3tm_torneos (id) on delete cascade,
    constraint fk_part_torneo_participante foreign key (participante_id) references tk3tm_participantes (id) on delete cascade
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;

create table tk3tm_combates (
    id bigint not null auto_increment primary key,
    torneo_id bigint not null,
    ronda int not null check (ronda >= 1),
    posicion int not null check (posicion >= 1),
    participante1_id bigint,
    participante2_id bigint, -- null = BYE
    ganador_id bigint,
    -- ganador_id null en un combate finalizado = empate (solo en suizo); participante2_id null = BYE.
    -- reportado: un jugador ha dado el resultado y falta que lo confirme el rival o el organizador.
    -- finalizado = confirmado; solo entonces avanza el cuadro.
    estado enum('pendiente', 'reportado', 'finalizado') not null default 'pendiente',
    puntos_batalla1 int check (puntos_batalla1 between 0 and 100),
    puntos_batalla2 int check (puntos_batalla2 between 0 and 100),
    notas varchar(1000),
    reportado_por char(36),
    fecha_creacion timestamp(6) not null default current_timestamp(6),
    fecha_actualizacion timestamp(6) not null default current_timestamp(6) on update current_timestamp(6),
    constraint fk_combates_reportado_por foreign key (reportado_por) references tk3tm_usuarios (id) on delete set null,
    constraint unique_combate_posicion unique (torneo_id, ronda, posicion),
    constraint combate_rivales_distintos check (participante2_id is null or participante1_id <> participante2_id),
    constraint combate_ganador_valido check (ganador_id is null or ganador_id in (participante1_id, participante2_id)),
    constraint fk_combates_torneo foreign key (torneo_id) references tk3tm_torneos (id) on delete cascade,
    -- Sin "on delete set null": MariaDB no lo admite en columnas usadas en un CHECK.
    -- El backend ya impide borrar participantes inscritos en torneos.
    constraint fk_combates_participante1 foreign key (participante1_id) references tk3tm_participantes (id),
    constraint fk_combates_participante2 foreign key (participante2_id) references tk3tm_participantes (id),
    constraint fk_combates_ganador foreign key (ganador_id) references tk3tm_participantes (id)
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;
create index idx_combates_estado on tk3tm_combates (estado);

-- =========================================================================
-- 3. JUEGO DE CARTAS DRAGON BALL (obsoleto)
-- =========================================================================
-- La aplicación ya no usa estas tablas. Se mantienen hasta autorizar su borrado
-- (y el de tk3tm_torneos.modo_juego), porque la base es compartida y tiene datos.

-- Catálogo copiado de https://dragonball-api.com (solo personajes con ki numérico).
-- id = id del personaje en la API. nivel 1..5 = quintil de ki (reparto equilibrado).
create table tk3tm_personajes (
    id bigint not null primary key,
    nombre varchar(255) not null,
    imagen text not null,
    raza varchar(255),
    ki double not null check (ki > 0),
    ki_texto varchar(255) not null,
    nivel smallint not null check (nivel between 1 and 5),
    transformacion_nombre varchar(255),
    transformacion_imagen text,
    transformacion_ki double check (transformacion_ki > 0),
    transformacion_ki_texto varchar(255),
    actualizado_en timestamp(6) not null default current_timestamp(6)
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;
create index idx_personajes_nivel on tk3tm_personajes (nivel);

-- Una partida decide un combate de un torneo en modo 'cartas'. Lado 1 = participante1.
create table tk3tm_partidas (
    id bigint not null auto_increment primary key,
    combate_id bigint not null unique,
    estado enum('en_juego', 'finalizada') not null default 'en_juego',
    mano_actual smallint not null default 1 check (mano_actual between 1 and 5),
    puntos1 smallint not null default 0 check (puntos1 between 0 and 5),
    puntos2 smallint not null default 0 check (puntos2 between 0 and 5),
    transformacion_usada1 boolean not null default false,
    transformacion_usada2 boolean not null default false,
    ganador_lado smallint check (ganador_lado in (1, 2)),
    motivo_fin enum('manos', 'desempate', 'abandono'),
    fecha_creacion timestamp(6) not null default current_timestamp(6),
    fecha_actualizacion timestamp(6) not null default current_timestamp(6) on update current_timestamp(6),
    constraint partida_fin_coherente check ((estado = 'finalizada') = (ganador_lado is not null)),
    constraint fk_partidas_combate foreign key (combate_id) references tk3tm_combates (id) on delete cascade
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;

-- Mazo de cada lado: 5 cartas, una por nivel. Un personaje no se repite en la partida.
create table tk3tm_cartas_partida (
    id bigint not null auto_increment primary key,
    partida_id bigint not null,
    lado smallint not null check (lado in (1, 2)),
    personaje_id bigint not null,
    usada boolean not null default false,
    constraint unique_carta_partida unique (partida_id, personaje_id),
    constraint fk_cartas_partida_partida foreign key (partida_id) references tk3tm_partidas (id) on delete cascade,
    constraint fk_cartas_partida_personaje foreign key (personaje_id) references tk3tm_personajes (id)
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;

-- Mano: cada lado elige una carta en secreto; al estar las dos se resuelve.
-- ganador_lado null con estado 'resuelta' = empate.
create table tk3tm_manos (
    id bigint not null auto_increment primary key,
    partida_id bigint not null,
    numero smallint not null check (numero between 1 and 5),
    carta1_id bigint,
    carta2_id bigint,
    transforma1 boolean not null default false,
    transforma2 boolean not null default false,
    ki1 double,
    ki2 double,
    ganador_lado smallint check (ganador_lado in (1, 2)),
    estado enum('pendiente', 'resuelta') not null default 'pendiente',
    fecha_creacion timestamp(6) not null default current_timestamp(6),
    fecha_actualizacion timestamp(6) not null default current_timestamp(6) on update current_timestamp(6),
    constraint unique_mano_numero unique (partida_id, numero),
    constraint fk_manos_partida foreign key (partida_id) references tk3tm_partidas (id) on delete cascade,
    constraint fk_manos_carta1 foreign key (carta1_id) references tk3tm_cartas_partida (id) on delete set null,
    constraint fk_manos_carta2 foreign key (carta2_id) references tk3tm_cartas_partida (id) on delete set null
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;

-- =========================================================================
-- 4. WARHAMMER 40K
-- =========================================================================
-- Catálogo importado del clon de OpenHammer (database/openhammer), datos de BSData.
-- id = "<edicion>-<id BSData>". tamanos = tramos de puntos [{"miniaturas": desde cuántas, "puntos"}],
-- ordenados; el primero es el tamaño mínimo (los datos no traen tamaños exactos de escuadra).
create table tk3tm_unidades (
    id varchar(48) not null primary key,
    edicion varchar(8) not null,
    faccion varchar(100) not null,
    alianza varchar(20) not null,
    nombre varchar(255) not null,
    tipo varchar(20),
    puntos int not null check (puntos > 0),
    tamanos json not null,
    atributos json not null,
    invulnerable varchar(8), -- salvación invulnerable ("4+"), si la tiene
    armas json not null default '{}', -- {"ranged": [...], "melee": [...]} tal como vienen de OpenHammer
    vigente boolean not null default true, -- false = ya no está en los datos pero alguna lista la usa
    actualizado_en timestamp(6) not null default current_timestamp(6)
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;
create index idx_unidades_edicion_faccion on tk3tm_unidades (edicion, faccion);
-- Listas de ejército. Los puntos y la validez se calculan al leer, nunca se guardan.
create table tk3tm_listas (
    id bigint not null auto_increment primary key,
    usuario_id char(36) not null,
    nombre varchar(255) not null,
    faccion varchar(100) not null,
    edicion varchar(8) not null,
    limite_puntos int not null check (limite_puntos > 0),
    nivel tinyint check (nivel between 1 and 3), -- ejército predefinido de solo lectura; null = lista propia
    fecha_creacion timestamp(6) not null default current_timestamp(6),
    fecha_actualizacion timestamp(6) not null default current_timestamp(6) on update current_timestamp(6),
    constraint unique_lista_nivel unique (usuario_id, nivel),
    constraint fk_listas_usuario foreign key (usuario_id) references tk3tm_usuarios (id) on delete cascade
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;
create index idx_listas_usuario on tk3tm_listas (usuario_id);
-- tamano = posición del tramo elegido en tk3tm_unidades.tamanos
create table tk3tm_lista_unidades (
    id bigint not null auto_increment primary key,
    lista_id bigint not null,
    unidad_id varchar(48) not null,
    tamano smallint not null default 0 check (tamano >= 0),
    cantidad smallint not null default 1 check (cantidad between 1 and 6),
    constraint fk_lista_unidades_lista foreign key (lista_id) references tk3tm_listas (id) on delete cascade,
    constraint fk_lista_unidades_unidad foreign key (unidad_id) references tk3tm_unidades (id)
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;
-- La lista inscrita no se puede borrar; tk3tm_listas se crea después de las inscripciones
alter table tk3tm_participante_torneo
    add constraint fk_part_torneo_lista foreign key (lista_id) references tk3tm_listas (id);

-- =========================================================================
-- 5. MESA DE GUERRA: batallas tácticas online
-- =========================================================================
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
