import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { TorneoDetalle, nombreRonda, tamanoCuadro } from '../../models/torneo';
import { AuthService } from '../../services/auth.service';
import { PartidaService } from '../../services/partida.service';
import { TorneoService } from '../../services/torneo.service';
import { mensajeError } from '../../services/mensaje-error';
import { Cuadro, ResultadoElegido } from '../cuadro/cuadro';
import { Historial } from '../historial/historial';
import { ParticipanteLogo } from '../participante-logo/participante-logo';

@Component({
  selector: 'app-torneo-detail',
  imports: [RouterLink, Cuadro, Historial, ParticipanteLogo],
  templateUrl: './torneo-detail.html',
  styleUrl: './torneo-detail.scss',
})
export class TorneoDetail implements OnInit {
  private readonly service = inject(TorneoService);
  private readonly partidas = inject(PartidaService);
  private readonly router = inject(Router);
  protected readonly auth = inject(AuthService);

  /** Route param, bound by withComponentInputBinding(). */
  readonly id = input.required<string>();

  protected readonly torneo = signal<TorneoDetalle | null>(null);
  protected readonly cargando = signal(true);
  protected readonly procesando = signal(false);
  protected readonly error = signal<string | null>(null);

  /** The creator generates the bracket and records manual results. */
  protected readonly esCreador = computed(() => {
    const id = this.auth.usuario()?.id;
    return !!id && id === this.torneo()?.creador_id;
  });

  protected readonly byes = computed(() => {
    const n = this.torneo()?.num_participantes ?? 0;
    return tamanoCuadro(n) - n;
  });

  protected readonly campeon = computed(() => {
    const t = this.torneo();
    return t?.participantes.find((p) => p.id === t.ganador_id) ?? null;
  });

  /** Current round name and how many of its fights still need a winner. */
  protected readonly progreso = computed(() => {
    const t = this.torneo();
    if (!t?.ronda_actual || t.estado === 'finalizado') {
      return null;
    }
    const pendientes = t.combates.filter(
      (c) => c.ronda === t.ronda_actual && c.estado === 'pendiente',
    ).length;
    return { ronda: nombreRonda(t.ronda_actual, t.total_rondas), pendientes };
  });

  protected registrarResultado({ combate, ganadorId }: ResultadoElegido): void {
    this.procesando.set(true);
    this.error.set(null);
    this.service.registrarResultado(combate.id, ganadorId).subscribe({
      next: (t) => {
        this.torneo.set(t);
        this.procesando.set(false);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.procesando.set(false);
      },
    });
  }

  protected abrirPartida(combateId: number): void {
    this.procesando.set(true);
    this.error.set(null);
    this.partidas.iniciar(combateId).subscribe({
      next: (partida) => this.router.navigate(['/partidas', partida.id]),
      error: (err) => {
        this.error.set(mensajeError(err));
        this.procesando.set(false);
      },
    });
  }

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
      },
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
      },
    });
  }
}
