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
  /** Weapon abilities the engine plays (rules 2): true, a dice expression or Anti-X pairs. */
  claves?: ClavesArma;
}

export interface ClavesArma {
  asalto?: boolean;
  pesada?: boolean;
  pistola?: boolean;
  torrente?: boolean;
  area?: boolean;
  impactos_letales?: boolean;
  heridas_devastadoras?: boolean;
  acoplada?: boolean;
  ignora_cobertura?: boolean;
  peligrosa?: boolean;
  lanza?: boolean;
  fuego_indirecto?: boolean;
  fuego_rapido?: string;
  impactos_sostenidos?: string;
  fusion?: string;
  anti?: [string, number][];
}

export type Estratagema = 'fuego_defensivo' | 'cuerpo_a_tierra';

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
  // Rules 2
  liderazgo?: number;
  palabras_clave?: string[];
  ha_disparado?: boolean;
  ha_cargado?: boolean;
  ha_combatido?: boolean;
  avance?: number;
  acobardada?: boolean;
  en_guardia?: boolean;
  cuerpo_a_tierra?: boolean;
}

/** The engine state, as the server holds it (docs/reglas-mesa-de-guerra.md). */
export interface EstadoBatalla {
  version_reglas?: number;
  /** Secret while the battle is on: it only comes once it is over. */
  semilla?: number;
  secuencia: number;
  estado: 'en_juego' | 'finalizada';
  ronda: number;
  bando_activo: 1 | 2;
  puntos: [number, number];
  /** Command points of each side (rules 2). */
  puntos_mando?: [number, number];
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
  /** Rules 2: every die rolled, for the dice tray. */
  dados?: DadosArma;
  efectos?: string[];
  peligrosa?: number;
  autoinfligidas?: number;
}

export interface DadosArma {
  impactar: number[];
  /** null = hits automatically (torrent). */
  necesaria_impactar: number | null;
  modificador_impactar: number;
  herir: number[];
  necesaria_herir: number;
  modificador_herir: number;
  critico_herir: number;
  salvar: number[];
  /** 7 = no save. */
  necesaria_salvar: number;
}

export interface PruebaMoral {
  unidad: string;
  dados: number[];
  necesaria: number;
  superada: boolean;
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
      /** The defender striking back in melee. */
      respuesta?: boolean;
      /** Shots at a charging unit. */
      fuego_defensivo?: boolean;
    }
  | { tipo: 'avance'; unidad: string; dados: number[]; hexes: number; repetida: boolean }
  | {
      tipo: 'carga';
      unidad: string;
      objetivo: string;
      dados: number[];
      necesaria: number;
      exito: boolean;
      repetida: boolean;
      desde: Casilla;
      hasta: Casilla;
    }
  | {
      tipo: 'granada';
      unidad: string;
      objetivo: string;
      dados: number[];
      mortales: number;
      bajas: number;
      destruida: boolean;
      puntos_mando: number;
    }
  | { tipo: 'estratagema'; nombre: Estratagema; unidad: string; puntos_mando: number }
  | { tipo: 'mando'; ronda: number; puntos_mando: number; pruebas: PruebaMoral[] }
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
  // Rules 2 (absent or empty under rules 1)
  cargar?: string[];
  granada?: string[];
  /** Rules 3: why each other enemy cannot be shot (range, line of sight...). */
  sin_disparo?: Record<string, string>;
  avanzar?: boolean;
  estratagemas?: Estratagema[];
  /** A command point is left for re-rolling a failed charge or advance. */
  repetir?: boolean;
}

export type Accion =
  | { tipo: 'mover'; unidad: string; destino: Casilla }
  | { tipo: 'avanzar'; unidad: string; repetir?: boolean; lanzamiento?: string }
  | { tipo: 'cargar'; unidad: string; objetivo: string; repetir?: boolean; lanzamiento?: string }
  | {
      tipo: 'disparar' | 'combatir' | 'granada';
      unidad: string;
      objetivo: string;
      /** Entropy of the player's dice throw, mixed into the server's roll. */
      lanzamiento?: string;
    }
  | { tipo: 'estratagema'; unidad: string; nombre: Estratagema }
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
