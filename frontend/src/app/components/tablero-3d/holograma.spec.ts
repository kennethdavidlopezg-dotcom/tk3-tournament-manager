import { escalaFigura, formacion, mundo, numeroUnidad, tipoFigura } from './holograma';

describe('holograma', () => {
  it('centres the board on the origin', () => {
    // Odd rows are pushed half a hex right: the rightmost centre is on row 1
    const [izquierda, arriba] = mundo([0, 0], 13, 11);
    const [derecha] = mundo([12, 1], 13, 11);
    const [, abajo] = mundo([0, 10], 13, 11);
    expect(izquierda + derecha).toBeCloseTo(0);
    expect(arriba + abajo).toBeCloseTo(0);
  });

  it('draws squads, characters and vehicles differently', () => {
    expect(tipoFigura({ heridas: 2, miniaturas: 5 })).toBe('escuadra');
    expect(tipoFigura({ heridas: 5, miniaturas: 1 })).toBe('personaje');
    expect(tipoFigura({ heridas: 12, miniaturas: 1 })).toBe('vehiculo');
    expect(escalaFigura(1)).toBeLessThan(escalaFigura(4));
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
