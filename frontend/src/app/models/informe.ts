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
  derrotas: number;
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
