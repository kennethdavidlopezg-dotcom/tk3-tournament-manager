export type Edicion = '10e';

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
  puntos: number;
}

export interface Lista {
  id: number;
  usuario_id: string;
  nombre: string;
  faccion: string;
  edicion: Edicion;
  limite_puntos: number;
  puntos: number;
  es_valida: boolean;
  errores: string[];
  unidades: EntradaVista[];
  fecha_creacion: string;
  fecha_actualizacion: string;
}
