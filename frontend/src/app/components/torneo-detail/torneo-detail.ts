import { Component, DestroyRef, OnInit, computed, inject, input, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { Router, RouterLink } from '@angular/router';
import { Observable } from 'rxjs';
import { Lista, nombreBatalla } from '../../models/lista';
import { Combate, TorneoDetalle, nombreRonda, tamanoCuadro } from '../../models/torneo';
import { AuthService } from '../../services/auth.service';
import { BatallaService } from '../../services/batalla.service';
import { ListaService } from '../../services/lista.service';
import { TorneoService } from '../../services/torneo.service';
import { AvisosService } from '../../services/avisos.service';
import { mensajeError } from '../../services/mensaje-error';
import { Clasificacion } from '../clasificacion/clasificacion';
import { Cuadro } from '../cuadro/cuadro';
import { Historial } from '../historial/historial';
import { ParticipanteLogo } from '../participante-logo/participante-logo';
import { ResultadoEnviado, Resultados } from '../resultados/resultados';

@Component({
  selector: 'app-torneo-detail',
  imports: [RouterLink, DatePipe, Clasificacion, Cuadro, Historial, ParticipanteLogo, Resultados],
  templateUrl: './torneo-detail.html',
  styleUrl: './torneo-detail.scss',
})
export class TorneoDetail implements OnInit {
  private readonly avisos = inject(AvisosService);
  private readonly service = inject(TorneoService);
  private readonly listaService = inject(ListaService);
  private readonly batallaService = inject(BatallaService);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);
  protected readonly auth = inject(AuthService);
  protected readonly nombreBatalla = nombreBatalla;

  /** Route param, bound by withComponentInputBinding(). */
  readonly id = input.required<string>();

  protected readonly torneo = signal<TorneoDetalle | null>(null);
  protected readonly misListas = signal<Lista[]>([]);
  protected readonly cargando = signal(true);
  protected readonly procesando = signal(false);
  protected readonly error = signal<string | null>(null);

  /** The creator closes registration and records or corrects results. */
  protected readonly esCreador = computed(() => {
    const id = this.auth.usuario()?.id;
    return !!id && id === this.torneo()?.creador_id;
  });

  /** The creator or an admin may delete the tournament. */
  protected readonly puedeEliminar = computed(
    () => this.esCreador() || !!this.auth.usuario()?.es_admin,
  );

  protected readonly inscrito = computed(() => {
    const participanteId = this.auth.usuario()?.participante_id;
    return this.torneo()?.participantes.find((p) => p.id === participanteId) ?? null;
  });

  /** Lists that meet the tournament's edition and points limit. */
  protected readonly listasAptas = computed(() => {
    const t = this.torneo();
    return this.misListas().filter(
      (l) => t && l.es_valida && l.edicion === t.edicion && l.puntos <= t.limite_puntos,
    );
  });

  protected readonly completo = computed(() => {
    const t = this.torneo();
    return !!t?.max_jugadores && t.num_participantes >= t.max_jugadores;
  });

  protected readonly byes = computed(() => {
    const n = this.torneo()?.num_participantes ?? 0;
    return tamanoCuadro(n) - n;
  });

  protected readonly campeon = computed(() => {
    const t = this.torneo();
    return t?.participantes.find((p) => p.id === t.ganador_id) ?? null;
  });

  /** Current round name and how many of its fights still need a confirmed winner. */
  protected readonly progreso = computed(() => {
    const t = this.torneo();
    if (!t?.ronda_actual || t.estado === 'finalizado') {
      return null;
    }
    const pendientes = t.combates.filter(
      (c) => c.ronda === t.ronda_actual && c.estado !== 'finalizado',
    ).length;
    return { ronda: nombreRonda(t.ronda_actual, t.total_rondas, t.formato), pendientes };
  });

  ngOnInit(): void {
    this.cargar();
    // Another player registering, the draw or a result: every open page follows at once
    this.destroyRef.onDestroy(this.service.sala(Number(this.id()), () => this.refrescar()));
    if (this.auth.usuario()) {
      this.listaService.listar().subscribe({
        next: (listas) => this.misListas.set(listas),
        error: (err) => this.error.set(mensajeError(err)),
      });
    }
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

  /** Quiet reload for live changes: no loading state, and a failed read keeps what is shown. */
  private refrescar(): void {
    this.service.obtener(Number(this.id())).subscribe({
      next: (t) => this.torneo.set(t),
      // Deleted by its creator while open here
      error: (err) => err?.status === 404 && this.router.navigate(['/torneos']),
    });
  }

  protected async borrar(): Promise<void> {
    const t = this.torneo();
    if (
      !t ||
      !(await this.avisos.confirmar(
        `¿Eliminar «${t.nombre}»?`,
        'Se borran las inscripciones, los combates y sus batallas. No se puede deshacer.',
        'Eliminar torneo',
      ))
    ) {
      return;
    }
    this.procesando.set(true);
    this.error.set(null);
    this.service.borrar(t.id).subscribe({
      next: () => {
        this.avisos.hecho('Torneo eliminado');
        this.router.navigate(['/torneos']);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.procesando.set(false);
      },
    });
  }

  protected inscribirse(listaId: string): void {
    this.ejecutar(
      this.service.inscribirse(Number(this.id()), Number(listaId)),
      'Inscrito en el torneo',
    );
  }

  protected retirarse(): void {
    this.ejecutar(this.service.retirarse(Number(this.id())), 'Te has retirado del torneo');
  }

  protected generarCuadro(): void {
    this.ejecutar(this.service.generarCuadro(Number(this.id())), 'Emparejamientos sorteados');
  }

  protected reportar({ combate, datos }: ResultadoEnviado): void {
    this.ejecutar(
      this.esCreador()
        ? this.service.registrarResultado(combate.id, datos)
        : this.service.reportar(combate.id, datos),
      this.esCreador() ? 'Resultado registrado' : 'Resultado enviado al rival',
    );
  }

  protected jugar(combate: Combate): void {
    this.procesando.set(true);
    this.error.set(null);
    this.batallaService.deCombate(combate.id).subscribe({
      next: (b) => this.router.navigate(['/batallas', b.id]),
      error: (err) => {
        this.error.set(mensajeError(err));
        this.procesando.set(false);
      },
    });
  }

  protected confirmar(combate: Combate): void {
    this.ejecutar(this.service.confirmar(combate.id), 'Resultado confirmado');
  }

  protected rechazar(combate: Combate): void {
    this.ejecutar(this.service.rechazar(combate.id), 'Resultado rechazado');
  }

  /** Runs an action that returns the updated tournament. */
  private ejecutar(accion: Observable<TorneoDetalle>, hecho: string): void {
    this.procesando.set(true);
    this.error.set(null);
    accion.subscribe({
      next: (t) => {
        this.torneo.set(t);
        this.procesando.set(false);
        this.avisos.hecho(hecho);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.procesando.set(false);
      },
    });
  }
}
