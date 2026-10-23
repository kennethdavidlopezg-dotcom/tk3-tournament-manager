export interface Participante {
  id: number;
  nick: string;
  logo: string | null;
  activo: boolean;
  usuario_id: string | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
}

export interface ParticipanteInput {
  nick: string;
  logo: string | null;
  activo?: boolean;
}

export type FiltroEstado = 'todos' | 'activos' | 'inactivos';
