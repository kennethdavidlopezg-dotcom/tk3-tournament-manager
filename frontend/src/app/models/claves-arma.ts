import { ClavesArma } from './batalla';

interface Clave {
  nombre: string;
  descripcion: string;
}

/** Weapon abilities the war table plays, by their engine key; X is the value of the ability. */
const CLAVES: Record<string, Clave & { ingles: string }> = {
  asalto: {
    ingles: 'assault',
    nombre: 'Asalto',
    descripcion: 'Puede disparar después de avanzar.',
  },
  pesada: {
    ingles: 'heavy',
    nombre: 'Pesada',
    descripcion: '+1 para impactar si la unidad no se ha movido.',
  },
  pistola: {
    ingles: 'pistol',
    nombre: 'Pistola',
    descripcion: 'Dispara trabada en combate, contra la unidad adyacente.',
  },
  torrente: { ingles: 'torrent', nombre: 'Torrente', descripcion: 'Impacta automáticamente.' },
  area: {
    ingles: 'blast',
    nombre: 'Área',
    descripcion: '+1 ataque por cada 5 miniaturas del objetivo.',
  },
  impactos_letales: {
    ingles: 'lethal hits',
    nombre: 'Impactos letales',
    descripcion: 'Un 6 para impactar hiere automáticamente.',
  },
  heridas_devastadoras: {
    ingles: 'devastating wounds',
    nombre: 'Heridas devastadoras',
    descripcion:
      'Un crítico para herir causa heridas mortales: sin salvación y pasan de miniatura en miniatura.',
  },
  acoplada: {
    ingles: 'twin-linked',
    nombre: 'Acoplada',
    descripcion: 'Repite las tiradas para herir fallidas.',
  },
  ignora_cobertura: {
    ingles: 'ignores cover',
    nombre: 'Ignora cobertura',
    descripcion: 'El objetivo no gana cobertura.',
  },
  peligrosa: {
    ingles: 'hazardous',
    nombre: 'Peligrosa',
    descripcion: 'Tras usarla tira 1D6: con un 1 la unidad sufre 3 heridas mortales.',
  },
  lanza: {
    ingles: 'lance',
    nombre: 'Lanza',
    descripcion: '+1 para herir si la unidad ha cargado este turno.',
  },
  fuego_indirecto: {
    ingles: 'indirect fire',
    nombre: 'Fuego indirecto',
    descripcion: 'Dispara sin línea de visión, con −1 para impactar y el objetivo en cobertura.',
  },
  fuego_rapido: {
    ingles: 'rapid fire',
    nombre: 'Fuego rápido X',
    descripcion: '+X ataques a media distancia o menos.',
  },
  impactos_sostenidos: {
    ingles: 'sustained hits',
    nombre: 'Impactos sostenidos X',
    descripcion: 'Cada 6 para impactar suma X impactos más.',
  },
  fusion: {
    ingles: 'melta',
    nombre: 'Fusión X',
    descripcion: '+X de daño a media distancia o menos.',
  },
  anti: {
    ingles: 'anti',
    nombre: 'Anti-X Y+',
    descripcion: 'Contra unidades X, un Y+ para herir es crítico.',
  },
};

/** One ability of the datasheet's "Keywords" text, in Spanish; `aplica` = the war table plays it. */
export function describirClave(texto: string): Clave & { aplica: boolean } {
  const limpio = texto.trim();
  const anti = /^anti-(.+?) (\d)\+$/i.exec(limpio);
  if (anti) {
    return {
      nombre: `Anti-${anti[1]} ${anti[2]}+`,
      descripcion: `Contra unidades ${anti[1]}, un ${anti[2]}+ para herir es crítico.`,
      aplica: true,
    };
  }
  const conValor = /^(rapid fire|sustained hits|melta) (\S+)$/i.exec(limpio);
  const base = (conValor?.[1] ?? limpio).toLowerCase();
  const clave = Object.values(CLAVES).find((c) => c.ingles === base);
  if (!clave) {
    return {
      nombre: limpio,
      descripcion: 'Regla de la ficha que la Mesa de Guerra no aplica.',
      aplica: false,
    };
  }
  const x = conValor?.[2] ?? '';
  return {
    nombre: clave.nombre.replace('X', x),
    descripcion: clave.descripcion.replace('X', x),
    aplica: true,
  };
}

/** Short Spanish list of a battle weapon's abilities ("Asalto, Fuego rápido 1"). */
export function textoClaves(claves: ClavesArma | undefined): string {
  return Object.entries(claves ?? {})
    .flatMap(([clave, valor]) => {
      const c = CLAVES[clave];
      if (!c) {
        return [];
      }
      if (clave === 'anti') {
        return (valor as [string, number][]).map(([k, y]) => `Anti-${k} ${y}+`);
      }
      return [typeof valor === 'string' ? c.nombre.replace('X', valor) : c.nombre];
    })
    .join(', ');
}
