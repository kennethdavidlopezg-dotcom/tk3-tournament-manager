-- Ejércitos predefinidos: cada jugador tiene uno por nivel (1 = 1000, 2 = 2000, 3 = 3000 puntos),
-- de solo lectura. null = lista propia del jugador. Aplicar una vez, después de 06.
alter table tk3tm_listas
    add column nivel tinyint check (nivel between 1 and 3) after limite_puntos;
create unique index unique_lista_nivel on tk3tm_listas (usuario_id, nivel);
