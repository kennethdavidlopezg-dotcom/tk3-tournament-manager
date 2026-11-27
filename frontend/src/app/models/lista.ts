export type Edicion = '10e';

/** The game's official battle sizes: lists and tournaments pick one instead of typing points. */
export const TAMANOS_BATALLA = [
  { nombre: 'Incursión', puntos: 1000, descripcion: 'Partida rápida' },
  { nombre: 'Fuerza de choque', puntos: 2000, descripcion: 'El estándar de torneo' },
  { nombre: 'Asalto', puntos: 3000, descripcion: 'Batalla épica' },
] as const;

export function nombreBatalla(puntos: number): string {
  return TAMANOS_BATALLA.find((t) => t.puntos === puntos)?.nombre ?? `${puntos} puntos`;
}

/** Points from `miniaturas` models up (BSData gives thresholds, not exact squad sizes). */
export interface Tramo {
  miniaturas: number;
  puntos: number;
}

export interface Unidad {
  id: string;
  edicion: Edicion;
  faccion: string;
  alianza: string;
  nombre: string;
  tipo: string | null;
  puntos: number;
  tamanos: Tramo[];
  atributos: Record<string, string>;
}

/** Weapon profile as the datasheet writes it (OpenHammer): Range, A, BS/WS, S, AP, D, Keywords. */
export type PerfilArma = Partial<Record<string, string>>;

export interface Habilidad {
  nombre: string;
  descripcion: string | null;
}

/** The whole datasheet of a unit, for the army builder. */
export interface Ficha extends Unidad {
  invulnerable: string | null;
  armas: { ranged?: PerfilArma[]; melee?: PerfilArma[] };
  palabras_clave: string[];
  habilidades: Habilidad[];
}

export interface Faccion {
  faccion: string;
  alianza: string;
  unidades: number;
}

export interface EntradaInput {
  unidad_id: string;
  tamano: number;
  cantidad: number;
}

export interface ListaInput {
  nombre: string;
  faccion: string;
  edicion: Edicion;
  limite_puntos: number;
  unidades: EntradaInput[];
}

export interface EntradaVista extends EntradaInput {
  nombre: string;
  miniaturas: number | null;
  heridas: number;
  puntos: number;
}

export interface Lista {
  id: number;
  usuario_id: string;
  nombre: string;
  faccion: string;
  edicion: Edicion;
  limite_puntos: number;
  /** Read-only starter army (1-3 = 1000/2000/3000 points); null = the player's own list. */
  nivel: number | null;
  puntos: number;
  es_valida: boolean;
  errores: string[];
  unidades: EntradaVista[];
  fecha_creacion: string;
  fecha_actualizacion: string;
}
