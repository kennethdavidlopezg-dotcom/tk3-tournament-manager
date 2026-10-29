import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { BatallaResumen } from '../../models/batalla';
import { Lista } from '../../models/lista';
import { AvisosService } from '../../services/avisos.service';
import { BatallaService } from '../../services/batalla.service';
import { ListaService } from '../../services/lista.service';
import { mensajeError } from '../../services/mensaje-error';
import { ComoSeJuega } from '../como-se-juega/como-se-juega';
import { Proyector, deLista } from '../proyector/proyector';

@Component({
  selector: 'app-batalla-list',
  imports: [DatePipe, FormsModule, RouterLink, Proyector, ComoSeJuega],
  templateUrl: './batalla-list.html',
  styleUrl: './batalla-list.scss',
})
export class BatallaList implements OnInit {
  private readonly service = inject(BatallaService);
  private readonly listaService = inject(ListaService);
  private readonly router = inject(Router);
  private readonly avisos = inject(AvisosService);

  protected readonly batallas = signal<BatallaResumen[]>([]);
  protected readonly borrando = signal<number | null>(null);
  protected readonly listas = signal<Lista[]>([]);
  protected readonly cargando = signal(true);
  protected readonly creando = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly listaId = signal<number | null>(null);
  protected readonly rivalId = signal<number | null>(null);
  protected readonly contraIa = signal(true);

  /** The two armies facing each other on the projectors; no rival list means a mirror match. */
  protected readonly listaMia = computed(() => this.listas().find((l) => l.id === this.listaId()));
  protected readonly listaRival = computed(
    () => this.listas().find((l) => l.id === this.rivalId()) ?? this.listaMia(),
  );
  protected readonly mio = computed(() => deLista(this.listaMia()));
  protected readonly suyo = computed(() => deLista(this.listaRival()));
  /** The rival's hologram colour on the war table. */
  protected readonly verde = 0x5fd08a;

  ngOnInit(): void {
    this.listaService.listar().subscribe({
      next: (listas) => {
        const conUnidades = listas.filter((l) => l.unidades.length);
        this.listas.set(conUnidades);
        this.listaId.set(conUnidades[0]?.id ?? null);
      },
      error: (err) => this.error.set(mensajeError(err)),
    });
    this.service.listar().subscribe({
      next: (batallas) => {
        this.batallas.set(batallas);
        this.cargando.set(false);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.cargando.set(false);
      },
    });
  }

  protected entrenar(): void {
    const listaId = this.listaId();
    if (listaId === null) {
      return;
    }
    this.creando.set(true);
    this.error.set(null);
    this.service.entrenar(listaId, this.rivalId(), this.contraIa()).subscribe({
      next: (b) => this.router.navigate(['/batallas', b.id]),
      error: (err) => {
        this.creando.set(false);
        this.error.set(mensajeError(err));
      },
    });
  }

  protected async borrar(b: BatallaResumen): Promise<void> {
    if (
      !(await this.avisos.confirmar(
        `¿Borrar la batalla ${b.id}?`,
        'La batalla de entrenamiento desaparecerá de la Mesa de Guerra. No se puede deshacer.',
        'Borrar batalla',
      ))
    ) {
      return;
    }
    this.borrando.set(b.id);
    this.error.set(null);
    this.service.borrar(b.id).subscribe({
      next: () => {
        this.batallas.update((lista) => lista.filter((x) => x.id !== b.id));
        this.borrando.set(null);
        this.avisos.hecho('Batalla borrada');
      },
      error: (err) => {
        this.borrando.set(null);
        this.error.set(mensajeError(err));
      },
    });
  }

  protected mios(b: BatallaResumen): number {
    return b.mi_bando === 1 ? b.puntos1 : b.puntos2;
  }

  protected rival(b: BatallaResumen): number {
    return b.mi_bando === 1 ? b.puntos2 : b.puntos1;
  }

  /** Share of the victory points that are mine, 0.5 while nobody has scored. */
  protected reparto(b: BatallaResumen): number {
    const total = b.puntos1 + b.puntos2;
    return total ? this.mios(b) / total : 0.5;
  }

  protected resultado(b: BatallaResumen): string {
    if (b.estado !== 'finalizada') {
      return `Ronda ${b.ronda}`;
    }
    if (b.ganador_bando === null) {
      return 'Empate';
    }
    return b.ganador_bando === b.mi_bando ? 'Victoria' : 'Derrota';
  }
}
