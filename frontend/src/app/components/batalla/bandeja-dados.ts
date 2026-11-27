import { Component, input, output } from '@angular/core';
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
          ? [{ titulo: a.arma, filas: filasArma(a.dados, a.ataques), efectos: a.efectos ?? [] }]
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
  readonly cerrar = output<void>();

  /** Stagger of each die: rows one after another, never longer than a second in total. */
  protected retraso(fila: number, dado: number, total: number): string {
    return `${Math.min(fila * 0.25 + dado * Math.min(0.04, 0.6 / Math.max(1, total)), 1.2)}s`;
  }
}
