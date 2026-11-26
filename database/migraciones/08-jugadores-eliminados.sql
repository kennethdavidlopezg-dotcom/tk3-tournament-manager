-- Jugadores eliminados con historial: la fila se queda para no romper cuadros ni batallas,
-- pero desaparece de la lista y se le descalifica de los torneos en curso. Aplicar una vez, después de 07.
alter table tk3tm_participantes
    add column eliminado boolean not null default false after activo;
