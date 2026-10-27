import { Component, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { TAMANOS_BATALLA } from '../../models/lista';
import { TorneoService } from '../../services/torneo.service';
import { mensajeError } from '../../services/mensaje-error';

@Component({
  selector: 'app-torneo-form',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './torneo-form.html',
  styleUrl: './torneo-form.scss',
})
export class TorneoForm {
  private readonly torneoService = inject(TorneoService);
  private readonly router = inject(Router);

  protected readonly tamanos = TAMANOS_BATALLA;
  protected readonly plazas = [4, 8, 16, 32];
  protected readonly guardando = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly form = inject(NonNullableFormBuilder).group({
    nombre: ['', [Validators.required, Validators.maxLength(255), Validators.pattern(/\S/)]],
    limite_puntos: [2000],
    max_jugadores: [8],
    fecha_inicio: [''],
  });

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
        edicion: '10e',
        limite_puntos: Number(valores.limite_puntos),
        max_jugadores: Number(valores.max_jugadores),
        fecha_inicio: valores.fecha_inicio || null,
        participante_ids: [],
        modo_juego: 'manual',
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
