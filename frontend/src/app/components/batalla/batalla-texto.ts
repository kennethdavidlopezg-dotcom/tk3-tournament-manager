import { Estratagema, Evento, EstadoBatalla, MotivoFin } from '../../models/batalla';

export const MOTIVOS: Record<MotivoFin, string> = {
  rondas: 'tras cinco rondas',
  aniquilacion: 'por aniquilación',
  abandono: 'por rendición',
  desconexion: 'por desconexión',
};

export const ESTRATAGEMAS: Record<Estratagema, { nombre: string; descripcion: string }> = {
  fuego_defensivo: {
    nombre: 'Fuego defensivo',
    descripcion:
      'Hasta tu próximo turno, dispara a la primera unidad que la cargue, impactando con 6.',
  },
  cuerpo_a_tierra: {
    nombre: 'Cuerpo a tierra',
    descripcion:
      'Hasta tu próximo turno, la unidad está en cobertura y tiene salvación invulnerable de 6+.',
  },
};

/** One line of the battle log, in plain Spanish. */
export function textoEvento(evento: Evento, estado: EstadoBatalla): string {
  const nombre = (id: string) => estado.unidades.find((u) => u.id === id)?.nombre ?? id;
  switch (evento.tipo) {
    case 'movimiento':
      return `${nombre(evento.unidad)} ${evento.retirada ? 'se retira del combate' : 'avanza'}.`;
    case 'ataque': {
      const verbo = evento.fuego_defensivo
        ? 'hace fuego defensivo contra'
        : evento.respuesta
          ? 'responde a'
          : evento.cuerpo_a_cuerpo
            ? 'combate contra'
            : 'dispara a';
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
    case 'avance':
      return `${nombre(evento.unidad)} avanza a la carrera: ${evento.dados.at(-1)} en el dado, +${evento.hexes} ${evento.hexes === 1 ? 'casilla' : 'casillas'}${evento.repetida ? ' (repetida con 1 PM)' : ''}.`;
    case 'carga': {
      const suma = evento.dados[0] + evento.dados[1];
      const repetida = evento.repetida ? ', repetida con 1 PM' : '';
      return evento.exito
        ? `${nombre(evento.unidad)} carga contra ${nombre(evento.objetivo)} (${suma} en 2D6, necesitaba ${evento.necesaria}${repetida}).`
        : `La carga de ${nombre(evento.unidad)} contra ${nombre(evento.objetivo)} falla (${suma} en 2D6, necesitaba ${evento.necesaria}${repetida}).`;
    }
    case 'granada':
      return `${nombre(evento.unidad)} lanza granadas a ${nombre(evento.objetivo)}: ${evento.mortales} ${evento.mortales === 1 ? 'herida mortal' : 'heridas mortales'}${evento.destruida ? ' y la destruye' : ''}.`;
    case 'estratagema':
      return `${nombre(evento.unidad)}: estratagema ${ESTRATAGEMAS[evento.nombre].nombre} (1 PM).`;
    case 'mando': {
      const fallidas = evento.pruebas.filter((p) => !p.superada).map((p) => nombre(p.unidad));
      const moral = fallidas.length ? ` Desmoralizadas: ${fallidas.join(', ')}.` : '';
      return `Fase de mando del bando ${evento.bando}: ${evento.puntos_mando} PM.${moral}`;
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
