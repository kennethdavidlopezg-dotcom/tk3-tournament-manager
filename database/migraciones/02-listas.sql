-- Bloque 2 del plan Warhammer: listas de ejército. Aplicar una vez, después de 01.
alter table tk3tm_unidades add column vigente boolean not null default true;
-- Listas de ejército. Los puntos y la validez se calculan al leer, nunca se guardan.
create table tk3tm_listas (
    id bigint not null auto_increment primary key,
    usuario_id char(36) not null,
    nombre varchar(255) not null,
    faccion varchar(100) not null,
    edicion varchar(8) not null,
    limite_puntos int not null check (limite_puntos > 0),
    fecha_creacion timestamp(6) not null default current_timestamp(6),
    fecha_actualizacion timestamp(6) not null default current_timestamp(6) on update current_timestamp(6),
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
