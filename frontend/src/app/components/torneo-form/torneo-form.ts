import { Component, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { TAMANOS_BATALLA } from '../../models/lista';
import { Formato } from '../../models/torneo';
import { Participante } from '../../models/participante';
import { TorneoService } from '../../services/torneo.service';
import { AvisosService } from '../../services/avisos.service';
import { ParticipanteService } from '../../services/participante.service';
import { mensajeError } from '../../services/mensaje-error';
import { ParticipanteLogo } from '../participante-logo/participante-logo';

@Component({
  selector: 'app-torneo-form',
  imports: [ReactiveFormsModule, RouterLink, ParticipanteLogo],
  templateUrl: './torneo-form.html',
  styleUrl: './torneo-form.scss',
})
export class TorneoForm {
  private readonly avisos = inject(AvisosService);
  private readonly torneoService = inject(TorneoService);
  private readonly router = inject(Router);

  protected readonly tamanos = TAMANOS_BATALLA;
  protected readonly plazas = [2, 4, 8, 16, 32];
  /** Swiss rounds; 0 = automatic, ceil(log2(players)). */
  protected readonly rondas = [0, 3, 4, 5, 6, 7];
  protected readonly guardando = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly form = inject(NonNullableFormBuilder).group({
    nombre: ['', [Validators.required, Validators.maxLength(255), Validators.pattern(/\S/)]],
    formato: ['eliminacion' as Formato],
    num_rondas: [0],
    limite_puntos: [2000],
    max_jugadores: [8],
    fecha_inicio: [''],
  });

  /** Players in service; the first ones are called up until the seats are full. */
  protected readonly activos = signal<Participante[]>([]);
  protected readonly elegidos = signal(new Set<number>());
  protected readonly maximo = toSignal(this.form.controls.max_jugadores.valueChanges, {
    initialValue: this.form.controls.max_jugadores.value,
  });
  protected readonly lleno = computed(() => this.elegidos().size >= this.maximo());
  /** Nobody else can be called up: the seats are full or every player is in. */
  protected readonly completos = computed(
    () => this.lleno() || this.elegidos().size === this.activos().length,
  );

  constructor() {
    inject(ParticipanteService)
      .listar()
      .subscribe({
        next: (lista) => {
          const activos = lista.filter((p) => p.activo);
          this.activos.set(activos);
          this.elegir(activos.map((p) => p.id));
        },
        error: (err) => this.error.set(mensajeError(err)),
      });
    // Fewer seats: the players called up last drop out
    this.form.controls.max_jugadores.valueChanges
      .pipe(takeUntilDestroyed())
      .subscribe(() => this.elegir([...this.elegidos()]));
  }

  protected alternar(id: number): void {
    const ids = new Set(this.elegidos());
    if (!ids.delete(id) && !this.lleno()) {
      ids.add(id);
    }
    this.elegir([...ids]);
  }

  /** Fill the free seats in roster order, or empty them all when they are full. */
  protected alternarTodos(): void {
    this.elegir(this.completos() ? [] : [...this.elegidos(), ...this.activos().map((p) => p.id)]);
  }

  /** Never more players than seats. */
  private elegir(ids: number[]): void {
    this.elegidos.set(new Set([...new Set(ids)].slice(0, this.form.controls.max_jugadores.value)));
  }

  protected guardar(): void {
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
        descripcion: null,
        formato: valores.formato,
        edicion: '10e',
        limite_puntos: Number(valores.limite_puntos),
        max_jugadores: Number(valores.max_jugadores),
        num_rondas:
          valores.formato === 'suizo' && Number(valores.num_rondas)
            ? Number(valores.num_rondas)
            : null,
        fecha_inicio: valores.fecha_inicio || null,
        participante_ids: [...this.elegidos()],
      })
      .subscribe({
        next: (torneo) => {
          this.avisos.hecho('Torneo convocado');
          this.router.navigate(['/torneos', torneo.id]);
        },
        error: (err) => {
          this.error.set(mensajeError(err));
          this.guardando.set(false);
        },
      });
  }
}
