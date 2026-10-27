-- Mesa de Guerra: armas e invulnerable de cada unidad para el motor de batalla.
-- Aplicar una vez, después de 04, y reimportar: python -m app.scripts.importar_unidades
alter table tk3tm_unidades
    add column invulnerable varchar(8) after atributos,
    add column armas json not null default '{}' after invulnerable;
