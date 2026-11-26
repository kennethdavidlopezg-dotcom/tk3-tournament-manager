import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { FiltroEstado, Participante } from '../../models/participante';
import { AuthService } from '../../services/auth.service';
import { AvisosService } from '../../services/avisos.service';
import { ParticipanteService } from '../../services/participante.service';
import { mensajeError } from '../../services/mensaje-error';
import { ParticipanteLogo } from '../participante-logo/participante-logo';

@Component({
  selector: 'app-participante-list',
  imports: [RouterLink, ParticipanteLogo],
  templateUrl: './participante-list.html',
  styleUrl: './participante-list.scss',
})
export class ParticipanteList implements OnInit {
  private readonly service = inject(ParticipanteService);
  private readonly auth = inject(AuthService);
  private readonly avisos = inject(AvisosService);

  protected readonly participantes = signal<Participante[]>([]);
  protected readonly filtro = signal<FiltroEstado>('todos');
  protected readonly cargando = signal(true);
  protected readonly error = signal<string | null>(null);
  protected readonly enCurso = signal<number | null>(null);

  protected readonly filtros: { valor: FiltroEstado; texto: string }[] = [
    { valor: 'todos', texto: 'Todos' },
    { valor: 'activos', texto: 'En servicio' },
    { valor: 'inactivos', texto: 'Retirados' },
  ];

  protected readonly totales = computed(() => {
    const lista = this.participantes();
    const activos = lista.filter((p) => p.activo).length;
    return { todos: lista.length, activos, inactivos: lista.length - activos };
  });

  protected readonly visibles = computed(() => {
    const lista = [...this.participantes()].sort((a, b) => a.nick.localeCompare(b.nick));
    switch (this.filtro()) {
      case 'activos':
        return lista.filter((p) => p.activo);
      case 'inactivos':
        return lista.filter((p) => !p.activo);
      default:
        return lista;
    }
  });

  ngOnInit(): void {
    this.cargar();
  }

  /** A participant linked to an account is managed only by that account. */
  protected puedeEditar(p: Participante): boolean {
    return p.usuario_id === null || p.usuario_id === this.auth.usuario()?.id;
  }

  protected cargar(): void {
    this.cargando.set(true);
    this.error.set(null);
    this.service.listar().subscribe({
      next: (lista) => {
        this.participantes.set(lista);
        this.cargando.set(false);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.cargando.set(false);
      },
    });
  }

  protected alternarActivo(p: Participante): void {
    this.enCurso.set(p.id);
    this.error.set(null);
    const peticion = p.activo ? this.service.desactivar(p.id) : this.service.activar(p.id);
    peticion.subscribe({
      next: (actualizado) => {
        this.participantes.update((lista) =>
          lista.map((x) => (x.id === actualizado.id ? actualizado : x)),
        );
        this.enCurso.set(null);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.enCurso.set(null);
      },
    });
  }

  protected async borrar(p: Participante): Promise<void> {
    if (
      !(await this.avisos.confirmar(
        `¿Eliminar a ${p.nick}?`,
        'Si está en un torneo en curso, queda descalificado y su rival gana los combates pendientes. No se puede deshacer.',
        'Eliminar jugador',
      ))
    ) {
      return;
    }
    this.enCurso.set(p.id);
    this.error.set(null);
    this.service.borrar(p.id).subscribe({
      next: () => {
        this.participantes.update((lista) => lista.filter((x) => x.id !== p.id));
        this.enCurso.set(null);
        this.avisos.hecho('Jugador eliminado');
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.enCurso.set(null);
      },
    });
  }
}
