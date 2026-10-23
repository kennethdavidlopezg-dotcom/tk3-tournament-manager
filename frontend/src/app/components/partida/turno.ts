import { Lado, PartidaVista } from '../../models/partida';

/** Side the viewer has to play now: the first of their sides still to choose in the current hand. */
export function ladoEnTurno(vista: PartidaVista): Lado | null {
  if (vista.estado !== 'en_juego') {
    return null;
  }
  return (
    vista.mis_lados.find((lado) => !vista.lados.find((l) => l.lado === lado)?.ha_elegido) ?? null
  );
}
