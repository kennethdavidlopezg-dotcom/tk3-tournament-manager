import { Casilla, UnidadBatalla } from '../../models/batalla';
import { centro } from '../batalla/batalla-texto';

export type TipoFigura = 'escuadra' | 'personaje' | 'vehiculo';

/** Wounds from which a single model is drawn as a vehicle or monster hull. */
const HERIDAS_VEHICULO = 8;
/** Figures drawn at most per squad; bigger squads still show their count on the label. */
export const MAX_FIGURAS = 10;

/** World position [x, z] of a hex centre, with the board centred on the origin (hex radius 1). */
export function mundo(casilla: Casilla, ancho: number, alto: number): [number, number] {
  const [x, y] = centro(casilla[0], casilla[1], 1);
  const [cx, cy] = centro(0, 0, 1);
  const anchoTotal = Math.sqrt(3) * (ancho - 0.5);
  const altoTotal = 1.5 * (alto - 1);
  return [x - cx - anchoTotal / 2, y - cy - altoTotal / 2];
}

export function tipoFigura(u: Pick<UnidadBatalla, 'heridas' | 'miniaturas'>): TipoFigura {
  if (u.heridas >= HERIDAS_VEHICULO) {
    return 'vehiculo';
  }
  return u.miniaturas === 1 ? 'personaje' : 'escuadra';
}

/** Bigger, tougher models get bigger figures. */
export function escalaFigura(heridas: number): number {
  return heridas <= 1 ? 1 : heridas <= 3 ? 1.2 : 1.45;
}

/** Spots for `n` figures inside a hex, spread evenly on a sunflower spiral. */
export function formacion(n: number, radio: number): [number, number][] {
  if (n <= 1) {
    return [[0, 0]];
  }
  const aureo = Math.PI * (3 - Math.sqrt(5));
  return Array.from({ length: n }, (_, i) => {
    const r = radio * Math.sqrt((i + 0.5) / n);
    return [r * Math.cos(i * aureo), r * Math.sin(i * aureo)];
  });
}

/** Remaining health of the whole unit, 0 to 1. */
export function vidaRestante(u: UnidadBatalla): number {
  if (!u.miniaturas_vivas) {
    return 0;
  }
  return (u.miniaturas_vivas - 1 + u.herida_actual / u.heridas) / u.miniaturas;
}

/** Number shown next to the name: tells apart two units with the same datasheet. */
export function numeroUnidad(id: string): string {
  return id.split('-')[1] ?? id;
}
