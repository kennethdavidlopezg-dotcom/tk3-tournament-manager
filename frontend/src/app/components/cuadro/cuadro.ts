import { Component, computed, input } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { Combate, ParticipanteInscrito, TorneoDetalle } from '../../models/torneo';
import { ParticipanteLogo } from '../participante-logo/participante-logo';

/** A bracket slot: the stored fight, or (if not generated yet) who already advanced into it. */
interface Casilla {
  combate: Combate | null;
  participante1_id: number | null;
  participante2_id: number | null;
}

interface Ronda {
  numero: number;
  nombre: string;
  casillas: Casilla[];
}

function nombreRonda(ronda: number, total: number): string {
  switch (total - ronda) {
    case 0:
      return 'Final';
    case 1:
      return 'Semifinales';
    case 2:
      return 'Cuartos de final';
    default:
      return `Ronda ${ronda}`;
  }
}

@Component({
  selector: 'app-cuadro',
  imports: [NgTemplateOutlet, ParticipanteLogo],
  templateUrl: './cuadro.html',
  styleUrl: './cuadro.scss'
})
export class Cuadro {
  readonly torneo = input.required<TorneoDetalle>();

  protected readonly participantes = computed(
    () => new Map<number, ParticipanteInscrito>(this.torneo().participantes.map((p) => [p.id, p]))
  );

  protected readonly rondas = computed<Ronda[]>(() => {
    const { total_rondas, combates } = this.torneo();
    const plazas = 2 ** total_rondas;
    const rondas: Ronda[] = [];
    for (let numero = 1; numero <= total_rondas; numero++) {
      const anterior = rondas.at(-1)?.casillas;
      const casillas = Array.from({ length: plazas / 2 ** numero }, (_, j): Casilla => {
        const combate = combates.find((c) => c.ronda === numero && c.posicion === j + 1) ?? null;
        if (combate) {
          return { combate, participante1_id: combate.participante1_id, participante2_id: combate.participante2_id };
        }
        // Fight k is fed by fights 2k-1 and 2k of the previous round
        return {
          combate: null,
          participante1_id: anterior?.[2 * j].combate?.ganador_id ?? null,
          participante2_id: anterior?.[2 * j + 1].combate?.ganador_id ?? null
        };
      });
      rondas.push({ numero, nombre: nombreRonda(numero, total_rondas), casillas });
    }
    return rondas;
  });
}
