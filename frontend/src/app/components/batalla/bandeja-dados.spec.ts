import { describe, expect, it } from 'vitest';
import { describirClave, textoClaves } from '../../models/claves-arma';
import { Evento } from '../../models/batalla';
import { FilaDados, Tirada, etapasDe, tiradaDe } from './bandeja-dados';

const nombre = (id: string) => `U${id}`;

describe('tiradaDe', () => {
  it('splits an attack into hit, wound and save rows with criticals', () => {
    const evento: Evento = {
      secuencia: 3,
      bando: 1,
      tipo: 'ataque',
      unidad: '1-1',
      objetivo: '2-1',
      cuerpo_a_cuerpo: false,
      cobertura: false,
      bajas: 0,
      destruida: false,
      armas: [
        {
          arma: 'Rifle',
          ataques: 4,
          impactos: 3,
          heridas: 2,
          salvaciones_falladas: 1,
          dano: 1,
          efectos: ['Fuego rápido: +2 ataques'],
          dados: {
            impactar: [6, 3, 1, 4],
            necesaria_impactar: 3,
            modificador_impactar: 0,
            herir: [5, 2, 4],
            necesaria_herir: 4,
            modificador_herir: 0,
            critico_herir: 6,
            salvar: [3, 2],
            necesaria_salvar: 3,
          },
        },
      ],
    };
    const t = tiradaDe(evento, nombre)!;
    expect(t.titulo).toBe('Disparo: U1-1 → U2-1');
    const [impactar, herir, salvar] = t.grupos[0].filas;
    expect(impactar.dados.map((d) => d.resultado)).toEqual(['critico', 'exito', 'fallo', 'exito']);
    expect(herir.resumen).toBe('2 de 3');
    expect(salvar.resumen).toBe('1 salvadas, 1 fallidas');
    expect(t.grupos[0].efectos).toEqual(['Fuego rápido: +2 ataques']);
  });

  it('shows a charge roll and skips events without dice', () => {
    const carga: Evento = {
      secuencia: 4,
      bando: 1,
      tipo: 'carga',
      unidad: '1-1',
      objetivo: '2-1',
      dados: [2, 3],
      necesaria: 7,
      exito: false,
      repetida: false,
      desde: [1, 1],
      hasta: [1, 1],
    };
    expect(tiradaDe(carga, nombre)!.grupos[0].filas[0].resumen).toBe('5: se queda corta');
    expect(
      tiradaDe(
        { secuencia: 5, bando: 1, tipo: 'fin_turno', ronda: 1, objetivos: [], puntos_obtenidos: 0 },
        nombre,
      ),
    ).toBeNull();
  });
});

describe('claves de arma', () => {
  it('translates the datasheet keywords and flags the ones not played', () => {
    expect(describirClave('Rapid Fire 2')).toEqual({
      nombre: 'Fuego rápido 2',
      descripcion: '+2 ataques a media distancia o menos.',
      aplica: true,
    });
    expect(describirClave('Anti-Vehicle 4+').nombre).toBe('Anti-Vehicle 4+');
    expect(describirClave('Precision').aplica).toBe(false);
    expect(textoClaves({ asalto: true, fusion: 'D3', anti: [['infantry', 4]] })).toBe(
      'Asalto, Fusión D3, Anti-infantry 4+',
    );
  });
});

describe('etapasDe', () => {
  const fila = (etiqueta: string, umbral: string, valores: number[]): FilaDados => ({
    etiqueta,
    umbral,
    dados: valores.map((valor) => ({ valor, resultado: valor >= 4 ? 'exito' : 'fallo' })),
    resumen: '',
  });

  it('merges each step across weapons and skips empty rows', () => {
    const tirada: Tirada = {
      titulo: 'Disparo',
      grupos: [
        {
          titulo: 'Bólter',
          filas: [fila('Impactar', '3+', [5, 2]), fila('Herir', '4+', [])],
          efectos: [],
        },
        { titulo: 'Lanzallamas', filas: [fila('Impactar', 'auto', [6])], efectos: [] },
      ],
    };
    expect(etapasDe([tirada])).toEqual([
      {
        titulo: 'Disparo',
        paso: 'Impactar 3+ / auto',
        dados: tirada.grupos[0].filas[0].dados.concat(tirada.grupos[1].filas[0].dados),
        resumen: '2 éxitos de 3',
      },
    ]);
  });

  it('keeps at most the given number of steps', () => {
    const tirada: Tirada = {
      titulo: 'Combate',
      grupos: [
        { titulo: 'Espada', filas: ['A', 'B', 'C'].map((e) => fila(e, '4+', [4])), efectos: [] },
      ],
    };
    expect(etapasDe([tirada], 2).map((e) => e.paso)).toEqual(['A 4+', 'B 4+']);
    expect(etapasDe([tirada])[0].resumen).toBe('1 éxito de 1');
  });
});
