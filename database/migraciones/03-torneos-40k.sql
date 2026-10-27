-- Bloques 3 y 4 del plan Warhammer: torneos de 40K, inscripción con lista y resultados
-- reportados por los jugadores. Aplicar una vez, después de 02.
alter table tk3tm_torneos
    add column descripcion text after nombre,
    add column formato enum('eliminacion', 'suizo') not null default 'eliminacion' after descripcion,
    add column edicion varchar(8) not null default '10e' after formato,
    add column limite_puntos int not null default 2000 check (limite_puntos > 0) after edicion,
    add column max_jugadores int check (max_jugadores >= 2) after limite_puntos,
    add column fecha_inicio date after max_jugadores,
    modify column estado enum('inscripcion', 'en_curso', 'finalizado') not null default 'inscripcion';
alter table tk3tm_participante_torneo
    add column lista_id bigint after participante_id,
    add constraint fk_part_torneo_lista foreign key (lista_id) references tk3tm_listas (id);
alter table tk3tm_combates
    modify column estado enum('pendiente', 'reportado', 'finalizado') not null default 'pendiente',
    add column puntos_batalla1 int check (puntos_batalla1 between 0 and 100) after estado,
    add column puntos_batalla2 int check (puntos_batalla2 between 0 and 100) after puntos_batalla1,
    add column notas varchar(1000) after puntos_batalla2,
    add column reportado_por char(36) after notas,
    add constraint fk_combates_reportado_por foreign key (reportado_por) references tk3tm_usuarios (id) on delete set null;
