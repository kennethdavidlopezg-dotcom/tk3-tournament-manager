import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { RouterLink } from '@angular/router';
import { Lista } from '../../models/lista';
import { ListaService } from '../../services/lista.service';
import { AvisosService } from '../../services/avisos.service';
import { mensajeError } from '../../services/mensaje-error';
import { Proyector, deLista } from '../proyector/proyector';

@Component({
  selector: 'app-lista-list',
  imports: [RouterLink, NgTemplateOutlet, Proyector],
  templateUrl: './lista-list.html',
  styleUrl: './lista-list.scss',
})
export class ListaList implements OnInit {
  private readonly avisos = inject(AvisosService);
  private readonly service = inject(ListaService);

  protected readonly listas = signal<Lista[]>([]);
  protected readonly cargando = signal(true);
  protected readonly error = signal<string | null>(null);
  protected readonly predefinidas = computed(() => this.listas().filter((l) => l.nivel !== null));
  protected readonly propias = computed(() => this.listas().filter((l) => l.nivel === null));

  /** Army whose composition is unfolded. */
  protected readonly abierta = signal<number | null>(null);

  /** Army on the projector: the one under the pointer, else the last one opened, else the first. */
  protected readonly ojeada = signal<number | null>(null);
  private readonly elegida = signal<number | null>(null);
  protected readonly vista = computed<Lista | undefined>(() => {
    const id = this.ojeada() ?? this.elegida();
    return this.listas().find((l) => l.id === id) ?? this.listas()[0];
  });
  protected readonly formacion = computed(() => deLista(this.vista()));

  protected alternar(id: number): void {
    this.abierta.update((actual) => (actual === id ? null : id));
    this.elegida.set(id);
  }

  protected unidades(lista: Lista): number {
    return lista.unidades.reduce((total, u) => total + u.cantidad, 0);
  }

  protected miniaturas(lista: Lista): number {
    return lista.unidades.reduce((total, u) => total + (u.miniaturas ?? 1) * u.cantidad, 0);
  }

  ngOnInit(): void {
    this.cargar();
  }

  protected cargar(): void {
    this.cargando.set(true);
    this.error.set(null);
    this.service.listar().subscribe({
      next: (listas) => {
        this.listas.set(listas);
        this.cargando.set(false);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.cargando.set(false);
      },
    });
  }

  protected async borrar(lista: Lista): Promise<void> {
    if (
      !(await this.avisos.confirmar(
        `¿Disolver «${lista.nombre}»?`,
        'El ejército se borra para siempre.',
        'Disolver ejército',
      ))
    ) {
      return;
    }
    this.service.borrar(lista.id).subscribe({
      next: () => {
        this.listas.update((ls) => ls.filter((l) => l.id !== lista.id));
        this.avisos.hecho('Ejército disuelto');
      },
      error: (err) => this.error.set(mensajeError(err)),
    });
  }
}
