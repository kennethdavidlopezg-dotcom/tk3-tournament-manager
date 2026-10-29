import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { nombreBatalla } from '../../models/lista';
import { EstadoTorneo, TorneoResumen } from '../../models/torneo';
import { TorneoService } from '../../services/torneo.service';
import { mensajeError } from '../../services/mensaje-error';

type Filtro = 'todos' | EstadoTorneo;

@Component({
  selector: 'app-torneo-list',
  imports: [RouterLink],
  templateUrl: './torneo-list.html',
  styleUrl: './torneo-list.scss',
})
export class TorneoList implements OnInit {
  private readonly service = inject(TorneoService);

  protected readonly torneos = signal<TorneoResumen[]>([]);
  protected readonly cargando = signal(true);
  protected readonly error = signal<string | null>(null);
  protected readonly filtro = signal<Filtro>('todos');
  protected readonly busqueda = signal('');

  protected readonly filtros: { valor: Filtro; texto: string }[] = [
    { valor: 'todos', texto: 'Todos' },
    { valor: 'inscripcion', texto: 'Inscripción' },
    { valor: 'en_curso', texto: 'En curso' },
    { valor: 'finalizado', texto: 'Finalizados' },
  ];

  protected readonly totales = computed(() => {
    const total = { todos: 0, inscripcion: 0, en_curso: 0, finalizado: 0 };
    for (const t of this.torneos()) {
      total.todos++;
      total[t.estado]++;
    }
    return total;
  });

  protected readonly visibles = computed(() => {
    const texto = this.busqueda().trim().toLowerCase();
    return this.torneos().filter(
      (t) =>
        (this.filtro() === 'todos' || t.estado === this.filtro()) &&
        t.nombre.toLowerCase().includes(texto),
    );
  });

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

  private readonly fecha = new DatePipe('es');

  protected detalle(t: TorneoResumen): string {
    const formato = t.formato === 'suizo' ? 'Sistema suizo' : 'Eliminación directa';
    return t.fecha_inicio
      ? `${formato}, ${this.fecha.transform(t.fecha_inicio, 'd MMM y')}`
      : formato;
  }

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
