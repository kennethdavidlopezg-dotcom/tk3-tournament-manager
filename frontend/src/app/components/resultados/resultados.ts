import { Component, computed, input, output } from '@angular/core';
import { RouterLink } from '@angular/router';
import {
  Combate,
  ParticipanteInscrito,
  ResultadoInput,
  TorneoDetalle,
  ladosControlados,
} from '../../models/torneo';

/** What the viewer can do with one fight of the current round. */
interface Fila {
  combate: Combate;
  p1: ParticipanteInscrito;
  p2: ParticipanteInscrito;
  puedeReportar: boolean;
  puedeRevisar: boolean;
  /** Both players brought a list: the fight can be played on the battle table. */
  jugable: boolean;
  juega: boolean;
}

export interface ResultadoEnviado {
  combate: Combate;
  datos: ResultadoInput;
}

@Component({
  selector: 'app-resultados',
  imports: [RouterLink],
  templateUrl: './resultados.html',
  styleUrl: './resultados.scss',
})
export class Resultados {
  readonly torneo = input.required<TorneoDetalle>();
  readonly usuarioId = input<string | null>(null);
  readonly ocupado = input(false);
  /** The organizer's result is confirmed at once; a player's waits for the rival. */
  readonly reportar = output<ResultadoEnviado>();
  readonly confirmar = output<Combate>();
  readonly jugar = output<Combate>();
  readonly rechazar = output<Combate>();

  protected readonly esCreador = computed(() => {
    const id = this.usuarioId();
    return !!id && id === this.torneo().creador_id;
  });

  protected readonly filas = computed<Fila[]>(() => {
    const t = this.torneo();
    if (t.estado !== 'en_curso') {
      return [];
    }
    const porId = new Map(t.participantes.map((p) => [p.id, p]));
    return t.combates.flatMap((combate) => {
      const p1 = porId.get(combate.participante1_id ?? -1);
      const p2 = porId.get(combate.participante2_id ?? -1);
      if (combate.estado === 'finalizado' || !p1 || !p2) {
        return [];
      }
      const juega = ladosControlados(t, combate, this.usuarioId()).length > 0;
      return [
        {
          combate,
          p1,
          p2,
          puedeReportar:
            combate.estado === 'pendiente' && (this.esCreador() || (juega && !combate.batalla_id)),
          jugable: !!p1.lista_id && !!p2.lista_id,
          juega,
          puedeRevisar:
            combate.estado === 'reportado' &&
            (this.esCreador() || (juega && combate.reportado_por !== this.usuarioId())),
        },
      ];
    });
  });

  protected nick(fila: Fila, id: number | null): string {
    return id === fila.p1.id ? fila.p1.nick : fila.p2.nick;
  }

  protected enviar(
    combate: Combate,
    ganador: string,
    puntos1: string,
    puntos2: string,
    notas: string,
  ): void {
    this.reportar.emit({
      combate,
      datos: {
        ganador_id: ganador === '' ? null : Number(ganador),
        puntos_batalla1: puntos1 === '' ? null : Number(puntos1),
        puntos_batalla2: puntos2 === '' ? null : Number(puntos2),
        notas: notas.trim() || null,
      },
    });
  }
}
