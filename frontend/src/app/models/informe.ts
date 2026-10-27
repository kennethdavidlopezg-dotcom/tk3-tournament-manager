import { EstadoTorneo } from './torneo';

export interface EstadisticaParticipante {
  id: number;
  nick: string;
  logo: string | null;
  activo: boolean;
  torneos_jugados: number;
  torneos_ganados: number;
  combates: number;
  victorias: number;
  empates: number;
  derrotas: number;
  /** Over fights played; null without fights. */
  porcentaje_victorias: number | null;
  /** Best final place in a finished tournament. */
  mejor_posicion: number | null;
}

export interface CombateHistorial {
  id: number;
  ronda: number;
  posicion: number;
  participante1_nick: string;
  participante2_nick: string;
  /** null = draw (swiss). */
  ganador_nick: string | null;
  fecha: string;
}

export interface HistorialTorneo {
  torneo_id: number;
  nombre: string;
  estado: EstadoTorneo;
  total_rondas: number;
  combates: CombateHistorial[];
}
