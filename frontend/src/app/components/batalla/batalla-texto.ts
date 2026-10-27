import { Evento, EstadoBatalla, MotivoFin } from '../../models/batalla';

export const MOTIVOS: Record<MotivoFin, string> = {
  rondas: 'tras cinco rondas',
  aniquilacion: 'por aniquilación',
  abandono: 'por rendición',
  desconexion: 'por desconexión',
};

/** One line of the battle log, in plain Spanish. */
export function textoEvento(evento: Evento, estado: EstadoBatalla): string {
  const nombre = (id: string) => estado.unidades.find((u) => u.id === id)?.nombre ?? id;
  switch (evento.tipo) {
    case 'movimiento':
      return `${nombre(evento.unidad)} ${evento.retirada ? 'se retira del combate' : 'avanza'}.`;
    case 'ataque': {
      const verbo = evento.cuerpo_a_cuerpo ? 'carga contra' : 'dispara a';
      const dano = evento.armas.reduce((total, a) => total + a.dano, 0);
      const resultado = evento.destruida
        ? ' y la destruye'
        : evento.bajas
          ? `: ${evento.bajas} ${evento.bajas === 1 ? 'baja' : 'bajas'}`
          : dano
            ? `: ${dano} de daño`
            : ' sin efecto';
      const cobertura = evento.cobertura ? ' (en cobertura)' : '';
      return `${nombre(evento.unidad)} ${verbo} ${nombre(evento.objetivo)}${resultado}${cobertura}.`;
    }
    case 'fin_turno':
      return evento.puntos_obtenidos
        ? `Fin del turno: +${evento.puntos_obtenidos} PV por ${evento.objetivos.length} ${evento.objetivos.length === 1 ? 'objetivo' : 'objetivos'}.`
        : 'Fin del turno.';
    case 'fin_batalla':
      return evento.ganador
        ? `Victoria del bando ${evento.ganador} ${MOTIVOS[evento.motivo]}.`
        : `Empate ${MOTIVOS[evento.motivo]}.`;
  }
}

/** Pixel centre of a hex (pointy top, odd rows pushed half a hex right). */
export function centro(col: number, fila: number, radio: number): [number, number] {
  const ancho = Math.sqrt(3) * radio;
  return [ancho * (col + 0.5 + (fila & 1) * 0.5), radio + fila * radio * 1.5];
}

export function puntosHex(x: number, y: number, radio: number): string {
  return Array.from({ length: 6 }, (_, i) => {
    const angulo = (Math.PI / 180) * (60 * i - 30);
    return `${(x + radio * Math.cos(angulo)).toFixed(1)},${(y + radio * Math.sin(angulo)).toFixed(1)}`;
  }).join(' ');
}
