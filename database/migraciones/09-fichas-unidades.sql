-- Ficha completa de cada unidad: palabras clave (Infantry, Vehicle, Grenades...) para la ficha del
-- creador de ejércitos y para las reglas que dependen de ellas (Anti-X, granadas, moral), y sus
-- habilidades y reglas de facción. Aplicar una vez, después de 08, y reimportar:
-- python -m app.scripts.importar_unidades
alter table tk3tm_unidades
    add column palabras_clave json not null default '[]' after armas,
    add column habilidades json not null default '[]' after palabras_clave;
