/** Hex in odd-r offset coordinates: [column, row]. */
export type Casilla = [number, number];
export type Terreno = 'ruinas' | 'muro';
export type MotivoFin = 'rondas' | 'aniquilacion' | 'abandono' | 'desconexion';

export interface Arma {
  nombre: string;
  tipo: 'distancia' | 'cuerpo';
  alcance: number;
  ataques: string;
  habilidad: number | null;
  fuerza: number;
  fp: number;
  dano: string;
}

export interface UnidadBatalla {
  id: string;
  bando: 1 | 2;
  nombre: string;
  movimiento: number;
  resistencia: number;
  salvacion: number;
  invulnerable: number | null;
  heridas: number;
  miniaturas: number;
  control: number;
  armas: Arma[];
  posicion: Casilla;
  miniaturas_vivas: number;
  herida_actual: number;
  ha_movido: boolean;
  ha_atacado: boolean;
}

/** The engine state, as the server holds it (docs/reglas-mesa-de-guerra.md). */
export interface EstadoBatalla {
  semilla: number;
  secuencia: number;
  estado: 'en_juego' | 'finalizada';
  ronda: number;
  bando_activo: 1 | 2;
  puntos: [number, number];
  ganador: 1 | 2 | null;
  motivo_fin: MotivoFin | null;
  tablero: { ancho: number; alto: number; terreno: Record<string, Terreno>; objetivos: Casilla[] };
  unidades: UnidadBatalla[];
}

export interface ResumenArma {
  arma: string;
  ataques: number;
  impactos: number;
  heridas: number;
  salvaciones_falladas: number;
  dano: number;
}

export type Evento = { secuencia: number; bando: 1 | 2 | null } & (
  | { tipo: 'movimiento'; unidad: string; desde: Casilla; hasta: Casilla; retirada: boolean }
  | {
      tipo: 'ataque';
      unidad: string;
      objetivo: string;
      cuerpo_a_cuerpo: boolean;
      cobertura: boolean;
      armas: ResumenArma[];
      bajas: number;
      destruida: boolean;
    }
  | { tipo: 'fin_turno'; ronda: number; objetivos: Casilla[]; puntos_obtenidos: number }
  | { tipo: 'fin_batalla'; ganador: 1 | 2 | null; motivo: MotivoFin; puntos: [number, number] }
);

export interface Bando {
  bando: 1 | 2;
  usuario_id: string | null;
  participante_id: number | null;
  nick: string | null;
  lista_nombre: string | null;
  faccion: string | null;
}

export interface Batalla {
  id: number;
  combate_id: number | null;
  version: number;
  bandos: Bando[];
  mis_bandos: (1 | 2)[];
  estado: EstadoBatalla;
  /** The organizer decided the fight by hand: the battle is no longer played. */
  interrumpida: boolean;
  eventos: Evento[];
  /** Only for the player whose turn it is: what each of their units can do. */
  acciones: Record<string, AccionesDisponibles>;
}

export interface BatallaResumen {
  id: number;
  combate_id: number | null;
  estado: 'en_juego' | 'finalizada' | 'interrumpida';
  ronda: number;
  puntos1: number;
  puntos2: number;
  ganador_bando: 1 | 2 | null;
  motivo_fin: MotivoFin | null;
  mi_bando: 1 | 2;
  fecha_actualizacion: string;
}

export interface AccionesDisponibles {
  mover: Casilla[];
  disparar: string[];
  combatir: string[];
}

export type Accion =
  | { tipo: 'mover'; unidad: string; destino: Casilla }
  | { tipo: 'disparar' | 'combatir'; unidad: string; objetivo: string }
  | { tipo: 'terminar_turno' | 'rendirse' };

/** Board after the deployment (secuencia 0) or after one event, replayed by the server. */
export interface Fotograma {
  secuencia: number;
  ronda: number;
  bando_activo: 1 | 2;
  puntos: [number, number];
  unidades: Pick<UnidadBatalla, 'id' | 'posicion' | 'miniaturas_vivas' | 'herida_actual'>[];
}

export interface Repeticion {
  eventos: Evento[];
  fotogramas: Fotograma[];
}
