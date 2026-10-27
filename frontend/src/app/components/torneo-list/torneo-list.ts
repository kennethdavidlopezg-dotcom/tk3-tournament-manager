import { Component, OnInit, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { nombreBatalla } from '../../models/lista';
import { TorneoResumen } from '../../models/torneo';
import { TorneoService } from '../../services/torneo.service';
import { mensajeError } from '../../services/mensaje-error';

@Component({
  selector: 'app-torneo-list',
  imports: [RouterLink, DatePipe],
  templateUrl: './torneo-list.html',
  styleUrl: './torneo-list.scss',
})
export class TorneoList implements OnInit {
  private readonly service = inject(TorneoService);

  protected readonly torneos = signal<TorneoResumen[]>([]);
  protected readonly cargando = signal(true);
  protected readonly error = signal<string | null>(null);

  ngOnInit(): void {
    this.cargar();
  }

  protected cargar(): void {
    this.cargando.set(true);
    this.error.set(null);
    this.service.listar().subscribe({
      next: (lista) => {
        this.torneos.set(lista);
        this.cargando.set(false);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.cargando.set(false);
      },
    });
  }

  protected readonly nombreBatalla = nombreBatalla;

  protected estado(t: TorneoResumen): string {
    if (t.estado === 'finalizado') {
      return 'Finalizado';
    }
    if (t.cuadro_generado) {
      return 'En curso';
    }
    return t.estado === 'inscripcion' ? 'Inscripción abierta' : 'Sin cuadro';
  }
}
