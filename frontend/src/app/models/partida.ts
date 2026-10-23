export type Lado = 1 | 2;

export interface CartaVista {
  id: number;
  personaje_id: number;
  nombre: string;
  imagen: string;
  raza: string | null;
  ki: number;
  ki_texto: string;
  nivel: number;
  transformacion_nombre: string | null;
  transformacion_imagen: string | null;
  transformacion_ki_texto: string | null;
  usada: boolean;
}

export interface LadoVista {
  lado: Lado;
  participante_id: number;
  nick: string;
  logo: string | null;
  puntos: number;
  transformacion_usada: boolean;
  cartas_restantes: number;
  ha_elegido: boolean;
  /** Only present for the sides the viewer plays. */
  mazo: CartaVista[] | null;
}

export interface ManoVista {
  numero: number;
  carta1: CartaVista;
  carta2: CartaVista;
  transforma1: boolean;
  transforma2: boolean;
  ki1: number;
  ki2: number;
  ganador_lado: Lado | null;
}

export interface PartidaVista {
  id: number;
  combate_id: number;
  torneo_id: number;
  estado: 'en_juego' | 'finalizada';
  mano_actual: number;
  ganador_lado: Lado | null;
  motivo_fin: 'manos' | 'desempate' | 'abandono' | null;
  mis_lados: Lado[];
  lados: LadoVista[];
  manos: ManoVista[];
}

export interface Jugada {
  lado: Lado;
  carta_id: number;
  transformar: boolean;
}
