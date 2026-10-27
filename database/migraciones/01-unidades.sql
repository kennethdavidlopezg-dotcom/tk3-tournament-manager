-- Bloque 1 del plan Warhammer: catálogo de unidades. Aplicar una vez sobre la BD existente.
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
    actualizado_en timestamp(6) not null default current_timestamp(6)
) engine = InnoDB default charset = utf8mb4 collate = utf8mb4_unicode_ci;
create index idx_unidades_edicion_faccion on tk3tm_unidades (edicion, faccion);
