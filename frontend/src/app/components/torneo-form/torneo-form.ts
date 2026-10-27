import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { Participante } from '../../models/participante';
import { ModoJuego, tamanoCuadro } from '../../models/torneo';
import { ParticipanteService } from '../../services/participante.service';
import { TorneoService } from '../../services/torneo.service';
import { mensajeError } from '../../services/mensaje-error';
import { ParticipanteLogo } from '../participante-logo/participante-logo';

@Component({
  selector: 'app-torneo-form',
  imports: [ReactiveFormsModule, RouterLink, ParticipanteLogo],
  templateUrl: './torneo-form.html',
  styleUrl: './torneo-form.scss',
})
export class TorneoForm implements OnInit {
  private readonly participanteService = inject(ParticipanteService);
  private readonly torneoService = inject(TorneoService);
  private readonly router = inject(Router);

  protected readonly activos = signal<Participante[]>([]);
  protected readonly seleccion = signal<ReadonlySet<number>>(new Set());
  protected readonly cargando = signal(true);
  protected readonly guardando = signal(false);
  protected readonly enviado = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly form = inject(NonNullableFormBuilder).group({
    nombre: ['', [Validators.required, Validators.maxLength(255), Validators.pattern(/\S/)]],
    descripcion: ['', Validators.maxLength(2000)],
    limite_puntos: [2000, [Validators.required, Validators.min(1), Validators.max(10000)]],
    // Empty = no limit
    max_jugadores: ['', [Validators.min(2), Validators.max(256)]],
    fecha_inicio: [''],
    modo_juego: ['manual' as ModoJuego],
  });

  protected readonly resumen = computed(() => {
    const n = this.seleccion().size;
    if (n < 2) {
      return null;
    }
    const plazas = tamanoCuadro(n);
    return { plazas, byes: plazas - n, rondas: Math.log2(plazas) };
  });

  ngOnInit(): void {
    this.participanteService.listar().subscribe({
      next: (lista) => {
        this.activos.set(
          lista.filter((p) => p.activo).sort((a, b) => a.nick.localeCompare(b.nick)),
        );
        this.cargando.set(false);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.cargando.set(false);
      },
    });
  }

  protected alternar(id: number): void {
    this.seleccion.update((actual) => {
      const nueva = new Set(actual);
      if (!nueva.delete(id)) {
        nueva.add(id);
      }
      return nueva;
    });
  }

  protected seleccionarTodos(): void {
    this.seleccion.set(new Set(this.activos().map((p) => p.id)));
  }

  protected quitarTodos(): void {
    this.seleccion.set(new Set());
  }

  protected guardar(): void {
    this.enviado.set(true);
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.guardando.set(true);
    this.error.set(null);
    const valores = this.form.getRawValue();
    this.torneoService
      .crear({
        nombre: valores.nombre.trim(),
        descripcion: valores.descripcion.trim() || null,
        edicion: '10e',
        limite_puntos: valores.limite_puntos,
        max_jugadores: valores.max_jugadores ? Number(valores.max_jugadores) : null,
        fecha_inicio: valores.fecha_inicio || null,
        participante_ids: [...this.seleccion()],
        modo_juego: valores.modo_juego,
      })
      .subscribe({
        next: (torneo) => this.router.navigate(['/torneos', torneo.id]),
        error: (err) => {
          this.error.set(mensajeError(err));
          this.guardando.set(false);
        },
      });
  }
}
