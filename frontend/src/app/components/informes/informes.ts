import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { PercentPipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { EstadisticaParticipante } from '../../models/informe';
import { InformeService } from '../../services/informe.service';
import { mensajeError } from '../../services/mensaje-error';
import { ParticipanteLogo } from '../participante-logo/participante-logo';

@Component({
  selector: 'app-informes',
  imports: [RouterLink, PercentPipe, ParticipanteLogo],
  templateUrl: './informes.html',
  styleUrl: './informes.scss',
})
export class Informes implements OnInit {
  private readonly service = inject(InformeService);

  protected readonly estadisticas = signal<EstadisticaParticipante[]>([]);
  protected readonly cargando = signal(true);
  protected readonly error = signal<string | null>(null);

  protected readonly hayCombates = computed(() => this.estadisticas().some((e) => e.combates > 0));

  ngOnInit(): void {
    this.cargar();
  }

  protected cargar(): void {
    this.cargando.set(true);
    this.error.set(null);
    this.service.estadisticas().subscribe({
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
