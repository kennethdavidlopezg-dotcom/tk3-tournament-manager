import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { TorneoDetalle, tamanoCuadro } from '../../models/torneo';
import { TorneoService } from '../../services/torneo.service';
import { mensajeError } from '../../services/mensaje-error';
import { Cuadro } from '../cuadro/cuadro';
import { ParticipanteLogo } from '../participante-logo/participante-logo';

@Component({
  selector: 'app-torneo-detail',
  imports: [RouterLink, Cuadro, ParticipanteLogo],
  templateUrl: './torneo-detail.html',
  styleUrl: './torneo-detail.scss'
})
export class TorneoDetail implements OnInit {
  private readonly service = inject(TorneoService);

  /** Route param, bound by withComponentInputBinding(). */
  readonly id = input.required<string>();

  protected readonly torneo = signal<TorneoDetalle | null>(null);
  protected readonly cargando = signal(true);
  protected readonly procesando = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly byes = computed(() => {
    const n = this.torneo()?.num_participantes ?? 0;
    return tamanoCuadro(n) - n;
  });

  ngOnInit(): void {
    this.cargar();
  }

  protected cargar(): void {
    this.cargando.set(true);
    this.error.set(null);
    this.service.obtener(Number(this.id())).subscribe({
      next: (t) => {
        this.torneo.set(t);
        this.cargando.set(false);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.cargando.set(false);
      }
    });
  }

  protected generarCuadro(): void {
    this.procesando.set(true);
    this.error.set(null);
    this.service.generarCuadro(Number(this.id())).subscribe({
      next: (t) => {
        this.torneo.set(t);
        this.procesando.set(false);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.procesando.set(false);
      }
    });
  }
}
