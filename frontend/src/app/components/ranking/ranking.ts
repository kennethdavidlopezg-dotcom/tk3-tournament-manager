import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { EstadisticaParticipante } from '../../models/informe';
import { Formato } from '../../models/torneo';
import { InformeService } from '../../services/informe.service';
import { mensajeError } from '../../services/mensaje-error';
import { ParticipanteLogo } from '../participante-logo/participante-logo';

/** Ranking row with its place in the full ranking, kept while filtering by name. */
interface Fila extends EstadisticaParticipante {
  puesto: number;
}

@Component({
  selector: 'app-ranking',
  imports: [RouterLink, ParticipanteLogo],
  templateUrl: './ranking.html',
  styleUrl: './ranking.scss',
})
export class Ranking implements OnInit {
  private readonly service = inject(InformeService);

  protected readonly estadisticas = signal<EstadisticaParticipante[]>([]);
  protected readonly cargando = signal(true);
  protected readonly error = signal<string | null>(null);

  protected readonly formato = signal<Formato | null>(null);
  protected readonly busqueda = signal('');
  protected readonly soloConCombates = signal(true);

  protected readonly hayCombates = computed(() => this.estadisticas().some((e) => e.combates > 0));

  protected readonly filas = computed<Fila[]>(() => {
    const texto = this.busqueda().trim().toLowerCase();
    return this.estadisticas()
      .map((e, i) => ({ ...e, puesto: i + 1 }))
      .filter((e) => !this.soloConCombates() || e.combates > 0)
      .filter((e) => !texto || e.nick.toLowerCase().includes(texto));
  });

  ngOnInit(): void {
    this.cargar();
  }

  protected elegirFormato(valor: string): void {
    this.formato.set((valor || null) as Formato | null);
    this.cargar();
  }

  protected cargar(): void {
    this.cargando.set(true);
    this.error.set(null);
    this.service.estadisticas(this.formato()).subscribe({
      next: (lista) => {
        this.estadisticas.set(lista);
        this.cargando.set(false);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.cargando.set(false);
      },
    });
  }
}
