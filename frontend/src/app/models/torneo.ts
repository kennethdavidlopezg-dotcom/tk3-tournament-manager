import { Edicion } from './lista';

export type EstadoTorneo = 'inscripcion' | 'en_curso' | 'finalizado';
/** `reportado`: a player gave the result and the rival or the organizer must confirm it. */
export type EstadoCombate = 'pendiente' | 'reportado' | 'finalizado';
export type Formato = 'eliminacion' | 'suizo';

export interface TorneoResumen {
  id: number;
  nombre: string;
  descripcion: string | null;
  formato: Formato;
  edicion: Edicion;
  limite_puntos: number;
  max_jugadores: number | null;
  /** Swiss rounds; null until the first round is drawn with the default. */
  num_rondas: number | null;
  fecha_inicio: string | null;
  estado: EstadoTorneo;
  creador_id: string | null;
  ganador_id: number | null;
  ganador_nick: string | null;
  num_participantes: number;
  cuadro_generado: boolean;
  fecha_creacion: string;
  fecha_actualizacion: string;
}

export interface ParticipanteInscrito {
  id: number;
  nick: string;
  logo: string | null;
  activo: boolean;
  eliminado: boolean;
  usuario_id: string | null;
  lista_id: number | null;
  lista_nombre: string | null;
  faccion: string | null;
  lista_puntos: number | null;
}

export interface Combate {
  id: number;
  ronda: number;
  posicion: number;
  participante1_id: number | null;
  participante2_id: number | null;
  ganador_id: number | null;
  estado: EstadoCombate;
  puntos_batalla1: number | null;
  puntos_batalla2: number | null;
  notas: string | null;
  reportado_por: string | null;
  es_bye: boolean;
  /** Mesa de Guerra battle that decides this fight, once someone opened it. */
  batalla_id: number | null;
}

/** Swiss standings row: win 3, draw 1, bye 3; ties by Buchholz, then battle point difference. */
export interface FilaClasificacion {
  posicion: number;
  participante_id: number;
  nick: string;
  puntos: number;
  victorias: number;
  empates: number;
  derrotas: number;
  byes: number;
  buchholz: number;
  diferencia: number;
}

export interface TorneoDetalle extends TorneoResumen {
  participantes: ParticipanteInscrito[];
  combates: Combate[];
  total_rondas: number;
  ronda_actual: number | null;
  /** Swiss only, from confirmed fights. */
  clasificacion: FilaClasificacion[];
}

export interface TorneoInput {
  nombre: string;
  descripcion: string | null;
  formato: Formato;
  edicion: Edicion;
  limite_puntos: number;
  max_jugadores: number | null;
  num_rondas: number | null;
  fecha_inicio: string | null;
  participante_ids: number[];
}

export interface ResultadoInput {
  /** null = draw, only in swiss. */
  ganador_id: number | null;
  puntos_batalla1: number | null;
  puntos_batalla2: number | null;
  notas: string | null;
}

/** Smallest power of 2 >= n: the number of slots in the bracket. */
export function tamanoCuadro(n: number): number {
  let tamano = 1;
  while (tamano < n) {
    tamano *= 2;
  }
  return tamano;
}

/** Display name of a round: knockout rounds count from the final backwards. */
export function nombreRonda(ronda: number, total: number, formato: Formato = 'eliminacion'): string {
  if (formato === 'suizo') {
    return `Ronda ${ronda} de ${total}`;
  }
  switch (total - ronda) {
    case 0:
      return 'Final';
    case 1:
      return 'Semifinales';
    case 2:
      return 'Cuartos de final';
    default:
      return `Ronda ${ronda}`;
  }
}

/** Sides (1, 2) a user plays: a linked participant is played by its user, a local one by the creator. */
export function ladosControlados(
  torneo: TorneoDetalle,
  combate: Combate,
  usuarioId: string | null,
): (1 | 2)[] {
  if (!usuarioId) {
    return [];
  }
  const ids = [combate.participante1_id, combate.participante2_id];
  return ([1, 2] as const).filter((lado) => {
    const participante = torneo.participantes.find((p) => p.id === ids[lado - 1]);
    return participante && (participante.usuario_id ?? torneo.creador_id) === usuarioId;
  });
}
