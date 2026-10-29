import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { nombreBatalla } from '../../models/lista';
import { EstadoTorneo, TorneoResumen } from '../../models/torneo';
import { TorneoService } from '../../services/torneo.service';
import { mensajeError } from '../../services/mensaje-error';
import { Proyector, UnidadProyectada } from '../proyector/proyector';

type Filtro = 'todos' | EstadoTorneo;

@Component({
  selector: 'app-torneo-list',
  imports: [RouterLink, Proyector],
  templateUrl: './torneo-list.html',
  styleUrl: './torneo-list.scss',
})
export class TorneoList implements OnInit {
  private readonly service = inject(TorneoService);

  protected readonly torneos = signal<TorneoResumen[]>([]);
  protected readonly cargando = signal(true);
  protected readonly error = signal<string | null>(null);
  /** The hero's hologram: a strike force in battle line. */
  protected readonly vanguardia: UnidadProyectada[] = [
    { nombre: 'Capitán', miniaturas: 1, heridas: 5, cantidad: 1 },
    { nombre: 'Escuadra de intercesores', miniaturas: 5, heridas: 2, cantidad: 2 },
    { nombre: 'Escuadra de exterminadores', miniaturas: 5, heridas: 3, cantidad: 1 },
    { nombre: 'Dreadnought', miniaturas: 1, heridas: 12, cantidad: 1 },
    { nombre: 'Tanque de asalto', miniaturas: 1, heridas: 16, cantidad: 2 },
  ];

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

  protected readonly generales = computed(() =>
    this.torneos()
      .filter((t) => t.estado !== 'finalizado')
      .reduce((total, t) => total + t.num_participantes, 0),
  );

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

  /** One stud per seat (open tournaments show those taken plus one free). */
  protected plazas(t: TorneoResumen): boolean[] {
    const total = Math.min(t.max_jugadores ?? t.num_participantes + 1, 16);
    return Array.from({ length: total }, (_, i) => i < t.num_participantes);
  }

  protected plazasTexto(t: TorneoResumen): string {
    const de = t.max_jugadores ? ` de ${t.max_jugadores}` : '';
    return `${t.num_participantes}${de} generales`;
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
