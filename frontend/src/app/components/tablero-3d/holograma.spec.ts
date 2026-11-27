import {
  esGrande,
  escalaFigura,
  escalaModelo,
  formacion,
  mundo,
  motivoCorto,
  numeroUnidad,
  tipoFigura,
} from './holograma';

describe('holograma', () => {
  it('centres the board on the origin', () => {
    // Odd rows are pushed half a hex right: the rightmost centre is on row 1
    const [izquierda, arriba] = mundo([0, 0], 13, 11);
    const [derecha] = mundo([12, 1], 13, 11);
    const [, abajo] = mundo([0, 10], 13, 11);
    expect(izquierda + derecha).toBeCloseTo(0);
    expect(arriba + abajo).toBeCloseTo(0);
  });

  it('draws squads, characters and vehicles from their size', () => {
    expect(tipoFigura({ nombre: 'Intercessor Squad', heridas: 2, miniaturas: 5 })).toBe('escuadra');
    expect(tipoFigura({ nombre: 'Captain', heridas: 5, miniaturas: 1 })).toBe('personaje');
    expect(tipoFigura({ nombre: 'Predator Destructor', heridas: 11, miniaturas: 1 })).toBe(
      'vehiculo',
    );
    expect(tipoFigura({ nombre: 'Baneblade', heridas: 24, miniaturas: 1 })).toBe('titan');
    expect(escalaFigura(1)).toBeLessThan(escalaFigura(4));
  });

  it('recognises models by their datasheet name', () => {
    const tipo = (nombre: string, heridas = 3, miniaturas = 5) =>
      tipoFigura({ nombre, heridas, miniaturas });
    expect(tipo('Redemptor Dreadnought', 12, 1)).toBe('caminante');
    expect(tipo('Knight Paladin', 22, 1)).toBe('titan');
    expect(tipo('Grey Knights Strike Squad', 2)).toBe('escuadra');
    expect(tipo('Stormraven Gunship', 14, 1)).toBe('aeronave');
    expect(tipo('Winged Hive Tyrant', 10, 1)).toBe('monstruo');
    expect(tipo('Outrider Squad')).toBe('motorista');
    expect(tipo('Assault Intercessors with Jump Packs', 2)).toBe('asalto');
    expect(tipo('Hormagaunts', 1, 10)).toBe('bestia');
    // A big namesake of a small kind is a hull, not a beast
    expect(tipo('Hellhound', 11, 1)).toBe('vehiculo');
  });

  it('keeps big models smaller when they come in squadrons', () => {
    expect(esGrande('vehiculo')).toBe(true);
    expect(esGrande('bestia')).toBe(false);
    expect(escalaModelo('vehiculo', 12, 3)).toBeLessThan(escalaModelo('vehiculo', 12, 1));
    expect(escalaModelo('titan', 30, 1)).toBeGreaterThan(escalaModelo('vehiculo', 12, 1));
  });

  it('keeps every figure of a formation inside the hex', () => {
    const puntos = formacion(10, 0.5);
    expect(puntos).toHaveLength(10);
    expect(puntos.every(([x, z]) => Math.hypot(x, z) <= 0.5)).toBe(true);
    expect(formacion(1, 0.5)).toEqual([[0, 0]]);
  });

  it('numbers units by their id', () => {
    expect(numeroUnidad('2-7')).toBe('7');
  });
});

describe('motivoCorto', () => {
  it('keeps the reason before its detail', () => {
    expect(motivoCorto('Fuera de alcance: está a 9 casillas y sus armas llegan a 8')).toBe(
      'Fuera de alcance',
    );
    expect(motivoCorto('Sin armas a distancia')).toBe('Sin armas a distancia');
  });
});
