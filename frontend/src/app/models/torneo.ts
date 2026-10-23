export type EstadoTorneo = 'en_curso' | 'finalizado';
export type EstadoCombate = 'pendiente' | 'finalizado';

export interface TorneoResumen {
  id: number;
  nombre: string;
  estado: EstadoTorneo;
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
}

export interface Combate {
  id: number;
  ronda: number;
  posicion: number;
  participante1_id: number | null;
  participante2_id: number | null;
  ganador_id: number | null;
  estado: EstadoCombate;
  es_bye: boolean;
}

export interface TorneoDetalle extends TorneoResumen {
  participantes: ParticipanteInscrito[];
  combates: Combate[];
  total_rondas: number;
  ronda_actual: number | null;
}

export interface TorneoInput {
  nombre: string;
  participante_ids: number[];
}

/** Smallest power of 2 >= n: the number of slots in the bracket. */
export function tamanoCuadro(n: number): number {
  let tamano = 1;
  while (tamano < n) {
    tamano *= 2;
  }
  return tamano;
}

/** Display name of a round counted from the final backwards. */
export function nombreRonda(ronda: number, total: number): string {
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
