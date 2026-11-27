import { Component, computed, input } from '@angular/core';
import { DadosArma, Evento } from '../../models/batalla';

export type Resultado = 'exito' | 'fallo' | 'critico';

export interface FilaDados {
  etiqueta: string;
  umbral: string;
  dados: { valor: number; resultado: Resultado }[];
  resumen: string;
}

export interface GrupoDados {
  titulo: string;
  /** One-line outcome: "10 ataques › 7 impactos › 4 heridas › 2 daño". */
  cadena?: string;
  filas: FilaDados[];
  efectos: string[];
}

export interface Tirada {
  titulo: string;
  grupos: GrupoDados[];
}

/** Dice of an event, step by step, or null when the event rolled none. */
export function tiradaDe(evento: Evento, nombre: (id: string) => string): Tirada | null {
  switch (evento.tipo) {
    case 'ataque': {
      const grupos = evento.armas.flatMap((a) =>
        a.dados
          ? [
              {
                titulo: a.arma,
                cadena: `${a.ataques} ataques › ${a.impactos} impactos › ${a.heridas} heridas › ${a.dano} daño`,
                filas: filasArma(a.dados, a.ataques),
                efectos: a.efectos ?? [],
              },
            ]
          : [],
      );
      const modo = evento.fuego_defensivo
        ? 'Fuego defensivo'
        : evento.respuesta
          ? 'Respuesta'
          : evento.cuerpo_a_cuerpo
            ? 'Combate'
            : 'Disparo';
      return grupos.length
        ? { titulo: `${modo}: ${nombre(evento.unidad)} → ${nombre(evento.objetivo)}`, grupos }
        : null;
    }
    case 'carga': {
      const suma = evento.dados[0] + evento.dados[1];
      const resultado: Resultado = evento.exito ? 'exito' : 'fallo';
      return {
        titulo: `Carga: ${nombre(evento.unidad)} → ${nombre(evento.objetivo)}`,
        grupos: [
          {
            titulo: evento.repetida ? 'Tirada repetida con 1 PM' : 'Distancia de carga',
            filas: [
              {
                etiqueta: '2D6',
                umbral: `${evento.necesaria}+`,
                dados: evento.dados.map((valor) => ({ valor, resultado })),
                resumen: `${suma}: ${evento.exito ? 'llega al combate' : 'se queda corta'}`,
              },
            ],
            efectos: [],
          },
        ],
      };
    }
    case 'avance':
      return {
        titulo: `Avance: ${nombre(evento.unidad)}`,
        grupos: [
          {
            titulo: evento.repetida ? 'Tirada repetida con 1 PM' : 'Correr',
            filas: [
              {
                etiqueta: 'D6',
                umbral: '1-3: +1 · 4-6: +2',
                dados: evento.dados.map((valor, i) => ({
                  valor,
                  resultado:
                    i < evento.dados.length - 1 ? 'fallo' : valor >= 4 ? 'critico' : 'exito',
                })),
                resumen: `+${evento.hexes} ${evento.hexes === 1 ? 'casilla' : 'casillas'}`,
              },
            ],
            efectos: [],
          },
        ],
      };
    case 'granada':
      return {
        titulo: `Granadas: ${nombre(evento.unidad)} → ${nombre(evento.objetivo)}`,
        grupos: [
          {
            titulo: 'Seis dados, cada 4+ es una herida mortal',
            filas: [
              {
                etiqueta: '6D6',
                umbral: '4+',
                dados: evento.dados.map((valor) => ({
                  valor,
                  resultado: valor >= 4 ? 'exito' : 'fallo',
                })),
                resumen: `${evento.mortales} ${evento.mortales === 1 ? 'herida mortal' : 'heridas mortales'}`,
              },
            ],
            efectos: [],
          },
        ],
      };
    case 'mando':
      return evento.pruebas.length
        ? {
            titulo: `Moral del bando ${evento.bando}`,
            grupos: [
              {
                titulo: 'Unidades diezmadas: 2D6 contra su Liderazgo',
                filas: evento.pruebas.map((p) => ({
                  etiqueta: nombre(p.unidad),
                  umbral: `${p.necesaria}+`,
                  dados: p.dados.map((valor) => ({
                    valor,
                    resultado: p.superada ? 'exito' : 'fallo',
                  })),
                  resumen: p.superada ? 'aguanta' : 'desmoralizada',
                })),
                efectos: [],
              },
            ],
          }
        : null;
    default:
      return null;
  }
}

function filasArma(d: DadosArma, ataques: number): FilaDados[] {
  const filas: FilaDados[] = [];
  if (d.necesaria_impactar === null) {
    filas.push({
      etiqueta: 'Impactar',
      umbral: 'auto',
      dados: [],
      resumen: `${ataques} impactos automáticos`,
    });
  } else {
    const mod = d.modificador_impactar;
    const dados = d.impactar.map((valor) => ({
      valor,
      resultado: (valor === 6
        ? 'critico'
        : valor !== 1 && valor + mod >= d.necesaria_impactar!
          ? 'exito'
          : 'fallo') as Resultado,
    }));
    filas.push({
      etiqueta: 'Impactar',
      umbral: `${d.necesaria_impactar}+${mod ? (mod > 0 ? ' (+1)' : ' (−1)') : ''}`,
      dados,
      resumen: contar(dados),
    });
  }
  const herir = d.herir.map((valor) => ({
    valor,
    resultado: (valor >= d.critico_herir
      ? 'critico'
      : valor !== 1 && valor + (d.modificador_herir ?? 0) >= d.necesaria_herir
        ? 'exito'
        : 'fallo') as Resultado,
  }));
  if (herir.length) {
    filas.push({
      etiqueta: 'Herir',
      umbral: `${d.necesaria_herir}+${d.critico_herir < 6 ? ` · crítico ${d.critico_herir}+` : ''}`,
      dados: herir,
      resumen: contar(herir),
    });
  }
  if (d.salvar.length) {
    const salvar = d.salvar.map((valor) => ({
      valor,
      resultado: (d.necesaria_salvar < 7 && valor !== 1 && valor >= d.necesaria_salvar
        ? 'exito'
        : 'fallo') as Resultado,
    }));
    const salvadas = salvar.filter((x) => x.resultado === 'exito').length;
    filas.push({
      etiqueta: 'Salvar',
      umbral: d.necesaria_salvar < 7 ? `${d.necesaria_salvar}+` : 'sin salvación',
      dados: salvar,
      resumen: `${salvadas} salvadas, ${salvar.length - salvadas} fallidas`,
    });
  }
  return filas;
}

function contar(dados: { resultado: Resultado }[]): string {
  const exitos = dados.filter((x) => x.resultado !== 'fallo').length;
  const criticos = dados.filter((x) => x.resultado === 'critico').length;
  return `${exitos} de ${dados.length}${criticos ? ` (${criticos} críticos)` : ''}`;
}

/** Dice tray: the dice of the latest roll tumble onto the table, step by step. */
@Component({
  selector: 'app-bandeja-dados',
  templateUrl: './bandeja-dados.html',
  styleUrl: './bandeja-dados.scss',
})
export class BandejaDados {
  readonly tirada = input.required<Tirada>();

  /** How long it stays before fading out by itself. */
  protected readonly duracion = computed(() => `${duracionTirada(this.tirada())}ms`);

  /** Only the first dice of a long roll, so the strip never needs scrolling. */
  protected visibles<T>(dados: T[]): T[] {
    return dados.slice(0, MAX_DADOS);
  }

  protected ocultos(dados: unknown[]): number {
    return Math.max(0, dados.length - MAX_DADOS);
  }

  /** Stagger of each die: steps one after another, never longer than a second in total. */
  protected retraso(paso: number, dado: number): string {
    return `${Math.min(paso * 0.2 + dado * 0.03, 1)}s`;
  }
}

const MAX_DADOS = 16;

/** Milliseconds a roll stays on screen: longer for big rolls, never past 7 s. */
export function duracionTirada(tirada: Tirada): number {
  const dados = tirada.grupos.reduce(
    (total, g) => total + g.filas.reduce((n, f) => n + Math.min(f.dados.length, MAX_DADOS), 0),
    0,
  );
  return Math.min(7000, 3500 + dados * 60);
}

/** One throw of the 3D dice: every die of a step (hit, wound...) of one roll, weapons together. */
export interface EtapaDados {
  titulo: string;
  paso: string;
  dados: { valor: number; resultado: Resultado }[];
  resumen: string;
}

/** The dice steps of some rolls, in order, for the 3D dice; never more than `maximo`. */
export function etapasDe(tiradas: Tirada[], maximo = 6): EtapaDados[] {
  const etapas: EtapaDados[] = [];
  for (const t of tiradas) {
    const porPaso = new Map<string, { umbrales: Set<string>; dados: EtapaDados['dados'] }>();
    for (const f of t.grupos.flatMap((g) => g.filas)) {
      if (!f.dados.length) {
        continue;
      }
      const paso = porPaso.get(f.etiqueta) ?? { umbrales: new Set<string>(), dados: [] };
      paso.umbrales.add(f.umbral);
      paso.dados.push(...f.dados);
      porPaso.set(f.etiqueta, paso);
    }
    for (const [etiqueta, paso] of porPaso) {
      const exitos = paso.dados.filter((d) => d.resultado !== 'fallo').length;
      etapas.push({
        titulo: t.titulo,
        paso: `${etiqueta} ${[...paso.umbrales].join(' / ')}`,
        dados: paso.dados,
        resumen: `${exitos} ${exitos === 1 ? 'éxito' : 'éxitos'} de ${paso.dados.length}`,
      });
    }
  }
  return etapas.slice(0, maximo);
}
