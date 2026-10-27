export type EstadoTorneo = 'en_curso' | 'finalizado';
export type EstadoCombate = 'pendiente' | 'finalizado';
export type ModoJuego = 'manual' | 'cartas';

export interface TorneoResumen {
  id: number;
  nombre: string;
  estado: EstadoTorneo;
  modo_juego: ModoJuego;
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
  usuario_id: string | null;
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
  partida_id: number | null;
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
  modo_juego: ModoJuego;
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
