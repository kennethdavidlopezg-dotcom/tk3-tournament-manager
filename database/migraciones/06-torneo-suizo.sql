-- Sistema suizo: número de rondas del torneo (null = ceil(log2(inscritos)) al generar la primera).
-- Aplicar una vez, después de 05.
alter table tk3tm_torneos
    add column num_rondas smallint check (num_rondas between 1 and 20) after max_jugadores;
