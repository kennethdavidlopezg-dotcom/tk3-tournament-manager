import { Lado, LadoVista, PartidaVista } from '../../models/partida';
import { ladoEnTurno } from './turno';

const lado = (n: Lado, ha_elegido = false): LadoVista => ({
  lado: n,
  participante_id: n,
  nick: `P${n}`,
  logo: null,
  puntos: 0,
  transformacion_usada: false,
  cartas_restantes: 5,
  ha_elegido,
  mazo: [],
});

const vista = (p: Partial<PartidaVista> & { elegidos?: [boolean, boolean] }): PartidaVista => ({
  id: 1,
  combate_id: 1,
  torneo_id: 1,
  estado: 'en_juego',
  mano_actual: 1,
  ganador_lado: null,
  motivo_fin: null,
  mis_lados: [1, 2],
  lados: [lado(1, p.elegidos?.[0]), lado(2, p.elegidos?.[1])],
  manos: [],
  ...p,
});

describe('ladoEnTurno', () => {
  it('starts with side 1 in a hot-seat game', () => {
    expect(ladoEnTurno(vista({}))).toBe(1);
  });

  it('passes to side 2 once side 1 has chosen', () => {
    expect(ladoEnTurno(vista({ elegidos: [true, false] }))).toBe(2);
  });

  it('is nobody when my only side already chose', () => {
    expect(ladoEnTurno(vista({ mis_lados: [2], elegidos: [false, true] }))).toBeNull();
  });

  it('is nobody when the game is over', () => {
    expect(ladoEnTurno(vista({ estado: 'finalizada', ganador_lado: 1 }))).toBeNull();
  });
});
