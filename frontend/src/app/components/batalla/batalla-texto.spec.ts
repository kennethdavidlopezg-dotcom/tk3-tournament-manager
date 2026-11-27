import { EstadoBatalla, Evento } from '../../models/batalla';
import { centro, textoEvento } from './batalla-texto';

const estado = {
  unidades: [
    { id: '1-1', nombre: 'Intercessors' },
    { id: '2-1', nombre: 'Necron Warriors' },
  ],
} as unknown as EstadoBatalla;

describe('textoEvento', () => {
  it('narrates an attack with its casualties and cover', () => {
    const evento = {
      secuencia: 2,
      bando: 1,
      tipo: 'ataque',
      unidad: '1-1',
      objetivo: '2-1',
      cuerpo_a_cuerpo: false,
      cobertura: true,
      armas: [
        {
          arma: 'Bolt rifle',
          ataques: 10,
          impactos: 7,
          heridas: 4,
          salvaciones_falladas: 2,
          dano: 2,
        },
      ],
      bajas: 2,
      destruida: false,
    } as Evento;
    expect(textoEvento(evento, estado)).toBe(
      'Intercessors dispara a Necron Warriors: 2 bajas (en cobertura).',
    );
  });

  it('names the winner or the draw at the end', () => {
    const base = {
      secuencia: 9,
      bando: null,
      tipo: 'fin_batalla' as const,
      puntos: [20, 20] as [number, number],
    };
    expect(textoEvento({ ...base, ganador: 2, motivo: 'abandono' }, estado)).toBe(
      'Victoria del bando 2 por rendición.',
    );
    expect(textoEvento({ ...base, ganador: null, motivo: 'rondas' }, estado)).toBe(
      'Empate tras cinco rondas.',
    );
  });
});

describe('centro', () => {
  it('pushes odd rows half a hex to the right', () => {
    const [x0] = centro(0, 0, 30);
    const [x1, y1] = centro(0, 1, 30);
    expect(x1 - x0).toBeCloseTo((Math.sqrt(3) * 30) / 2);
    expect(y1).toBe(75);
  });
});
