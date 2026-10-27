import { Component, computed, effect, input, output, signal } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import {
  Combate,
  ParticipanteInscrito,
  TorneoDetalle,
  ladosControlados,
  nombreRonda,
} from '../../models/torneo';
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

export interface ResultadoElegido {
  combate: Combate;
  ganadorId: number;
}

@Component({
  selector: 'app-cuadro',
  imports: [NgTemplateOutlet, ParticipanteLogo],
  templateUrl: './cuadro.html',
  styleUrl: './cuadro.scss',
})
export class Cuadro {
  readonly torneo = input.required<TorneoDetalle>();
  /** Disables the winner buttons while a result is being saved. */
  readonly ocupado = input(false);
  /** Only the tournament creator records manual results. */
  readonly puedeGestionar = input(false);
  readonly usuarioId = input<string | null>(null);
  readonly resultado = output<ResultadoElegido>();
  /** Card mode: id of the fight whose game should be opened. */
  readonly jugar = output<number>();

  /** Winner picked but not confirmed yet (results cannot be changed once saved). */
  protected readonly propuesta = signal<ResultadoElegido | null>(null);

  constructor() {
    // A new tournament state (saved result, new round) discards any pending pick
    effect(() => {
      this.torneo();
      this.propuesta.set(null);
    });
  }

  protected readonly editable = computed(() => this.torneo().estado === 'en_curso');

  protected readonly modoCartas = computed(() => this.torneo().modo_juego === 'cartas');

  private disputable(combate: Combate | null): combate is Combate {
    return (
      this.editable() &&
      combate?.estado === 'pendiente' &&
      combate.participante1_id !== null &&
      combate.participante2_id !== null
    );
  }

  protected esElegible(combate: Combate | null): boolean {
    return !this.modoCartas() && this.puedeGestionar() && this.disputable(combate);
  }

  /** Card mode button: "Jugar" for whoever plays a side, "Ver partida" once a game exists. */
  protected accionPartida(combate: Combate | null): string | null {
    if (!this.modoCartas() || !this.disputable(combate)) {
      return null;
    }
    if (ladosControlados(this.torneo(), combate, this.usuarioId()).length) {
      return 'Jugar';
    }
    return combate.partida_id ? 'Ver partida' : null;
  }

  protected confirmar(): void {
    const propuesta = this.propuesta();
    if (propuesta) {
      this.resultado.emit(propuesta);
    }
  }

  protected readonly participantes = computed(
    () => new Map<number, ParticipanteInscrito>(this.torneo().participantes.map((p) => [p.id, p])),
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
          return {
            combate,
            participante1_id: combate.participante1_id,
            participante2_id: combate.participante2_id,
          };
        }
        // Fight k is fed by fights 2k-1 and 2k of the previous round
        return {
          combate: null,
          participante1_id: anterior?.[2 * j].combate?.ganador_id ?? null,
          participante2_id: anterior?.[2 * j + 1].combate?.ganador_id ?? null,
        };
      });
      rondas.push({ numero, nombre: nombreRonda(numero, total_rondas), casillas });
    }
    return rondas;
  });
}
