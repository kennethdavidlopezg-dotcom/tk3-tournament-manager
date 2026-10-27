import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { HistorialTorneo } from '../../models/informe';
import { TorneoDetalle, nombreRonda } from '../../models/torneo';
import { InformeService } from '../../services/informe.service';
import { mensajeError } from '../../services/mensaje-error';

/** Played fights of a tournament; reloads whenever the tournament changes (e.g. after a result). */
@Component({
  selector: 'app-historial',
  imports: [DatePipe],
  templateUrl: './historial.html',
  styleUrl: './historial.scss',
})
export class Historial {
  private readonly service = inject(InformeService);

  readonly torneo = input.required<TorneoDetalle>();

  protected readonly historial = signal<HistorialTorneo | null>(null);
  protected readonly error = signal<string | null>(null);

  protected readonly porRonda = computed(() => {
    const h = this.historial();
    const formato = this.torneo().formato;
    if (!h) {
      return [];
    }
    const rondas = [...new Set(h.combates.map((c) => c.ronda))];
    return rondas.map((ronda) => ({
      nombre: nombreRonda(ronda, h.total_rondas, formato),
      combates: h.combates.filter((c) => c.ronda === ronda),
    }));
  });

  constructor() {
    effect((onCleanup) => {
      const sub = this.service.historial(this.torneo().id).subscribe({
        next: (h) => {
          this.historial.set(h);
          this.error.set(null);
        },
        error: (err) => this.error.set(mensajeError(err)),
      });
      onCleanup(() => sub.unsubscribe());
    });
  }
}
