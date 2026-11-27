import { AccionesDisponibles, Casilla, UnidadBatalla } from '../../models/batalla';
import { centro } from '../batalla/batalla-texto';

export type TipoFigura =
  | 'escuadra'
  | 'personaje'
  | 'asalto'
  | 'motorista'
  | 'bestia'
  | 'vehiculo'
  | 'caminante'
  | 'monstruo'
  | 'aeronave'
  | 'titan';

/** Wounds from which a single model is drawn as a vehicle or monster hull. */
const HERIDAS_VEHICULO = 8;
/** Figures drawn at most per squad; bigger squads still show their count on the label. */
export const MAX_FIGURAS = 10;

const GRANDES: TipoFigura[] = ['vehiculo', 'caminante', 'monstruo', 'aeronave', 'titan'];

// Datasheet names (BSData, in English) that tell what a model looks like, checked in this order
const TITAN =
  /titan|\bknight\b(?!s)|armiger|war dog|stompa|gorkanaut|morkanaut|riptide|stormsurge|ta'unar|lord of skulls/i;
const AERONAVE =
  /gunship|fighter|bomber|bommer|blastajet|dakkajet|valkyrie|vendetta|thunderhawk|stormraven|stormhawk|stormtalon|dark talon|scythe|heldrake|archaeopter|lander|nephilim|razorwing|voidraven|crimson hunter|tiger shark|sun shark|barracuda|dropship|lighter|corvus|stormwolf|stormfang|nightwing|wraithfighter/i;
const CAMINANTE =
  /dread|helbrute|walker|defiler|forgefiend|maulerfiend|battlesuit|wraithlord|wraithseer|dunecrawler|venomcrawler|invictor|ironstrider|sentinel|killa kan|meka|lord discordant|soul grinder|telemon/i;
const MONSTRUO =
  /daemon prince|bloodthirster|great unclean|keeper of secrets|lord of change|hive tyrant|swarmlord|trygon|mawloc|carnifex|tyrannofex|exocrine|haruspex|maleceptor|tervigon|toxicrene|norn|harpy|hive crone|squiggoth|squigosaur|knarloc|avatar of khaine|c'tan|angron|mortarion|magnus|fulgrim|be'lakor|skarbrand|rotigus|kairos|shalaxi|mutalith|spined chaos beast|giant chaos spawn/i;
const MOTORISTA =
  /bike|outrider|cavalry|thunderwolf|juggernaut|steed|skyrunner|black knights|shining spears|reavers|tomb blades|vyper|dragoon|wartrakk|wartrike|disc of|serberys|pioneers|hellions|rough riders|death riders|squighog|boarboy|vertus|starfang|dawneagle|agamatus|stormrider/i;
const ASALTO =
  /jump pack|inceptor|seraphim|swooping hawks|zephyrim|interceptor|warp spiders|scourges|skyweavers|vespid|pteraxii|gargoyles|raptors|warp talons|assault|venatari|sanguinary/i;
const BESTIA =
  /gaunt|genestealer|ripper|hound|lictor|von ryan|leaper|tyranid warriors|ravener|squig|wolves|scarab|spyder|canoptek wraiths|chaos spawn|screamers|fiends/i;

/** What a unit is drawn as: its datasheet name first, then its size and toughness. */
export function tipoFigura(
  u: Pick<UnidadBatalla, 'nombre' | 'heridas' | 'miniaturas'>,
): TipoFigura {
  const n = u.nombre;
  if (TITAN.test(n) && u.heridas >= 12) {
    return 'titan';
  }
  for (const [patron, tipo] of [
    [AERONAVE, 'aeronave'],
    [CAMINANTE, 'caminante'],
    [MONSTRUO, 'monstruo'],
  ] as const) {
    if (patron.test(n)) {
      return tipo;
    }
  }
  // Riders, jump troops and beasts are small; a big namesake (a "Hellhound" tank) is a hull
  if (u.heridas < HERIDAS_VEHICULO) {
    for (const [patron, tipo] of [
      [MOTORISTA, 'motorista'],
      [ASALTO, 'asalto'],
      [BESTIA, 'bestia'],
    ] as const) {
      if (patron.test(n)) {
        return tipo;
      }
    }
  }
  if (u.heridas >= 24) {
    return 'titan';
  }
  if (u.heridas >= HERIDAS_VEHICULO) {
    return 'vehiculo';
  }
  return u.miniaturas === 1 ? 'personaje' : 'escuadra';
}

/** Vehicles, walkers, monsters, flyers and titans: one hull per hex, packed tighter. */
export function esGrande(tipo: TipoFigura): boolean {
  return GRANDES.includes(tipo);
}

/** Size of one figure of a unit drawn as `enFormacion` figures. */
export function escalaModelo(tipo: TipoFigura, heridas: number, enFormacion: number): number {
  if (esGrande(tipo)) {
    // Titans and big monsters tower over light vehicles
    return enFormacion > 1 ? 0.6 : (heridas >= 24 ? 1.4 : heridas >= 14 ? 1.2 : 1) * 1.1;
  }
  if (enFormacion === 1) {
    return tipo === 'personaje' ? 2.1 : 1.8;
  }
  return 1.35 * escalaFigura(heridas) * (enFormacion > 6 ? 0.85 : 1);
}

/** World position [x, z] of a hex centre, with the board centred on the origin (hex radius 1). */
export function mundo(casilla: Casilla, ancho: number, alto: number): [number, number] {
  const [x, y] = centro(casilla[0], casilla[1], 1);
  const [cx, cy] = centro(0, 0, 1);
  const anchoTotal = Math.sqrt(3) * (ancho - 0.5);
  const altoTotal = 1.5 * (alto - 1);
  return [x - cx - anchoTotal / 2, y - cy - altoTotal / 2];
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

export type Orden = 'combatir' | 'disparar' | 'cargar' | 'granada';

export const ETIQUETA_ORDEN: Record<Orden, string> = {
  combatir: 'Combatir',
  disparar: 'Disparar',
  cargar: 'Cargar',
  granada: 'Granada',
};

/** What touching an enemy orders the selected unit to do: melee first, then shooting, then a charge. */
export function ordenSobre(acciones: AccionesDisponibles | null, id: string): Orden | null {
  if (!acciones) {
    return null;
  }
  const ordenes: Orden[] = ['combatir', 'disparar', 'cargar', 'granada'];
  return ordenes.find((o) => (acciones[o] ?? []).includes(id)) ?? null;
}

/** The part of a "why not" before the colon, for small labels ("Sin línea de visión"). */
export function motivoCorto(motivo: string): string {
  return motivo.split(':')[0];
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
