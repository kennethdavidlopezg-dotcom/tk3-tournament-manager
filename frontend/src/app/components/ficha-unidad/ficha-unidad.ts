import {
  Component,
  ElementRef,
  afterNextRender,
  computed,
  inject,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';
import { KeyValuePipe } from '@angular/common';
import { describirClave } from '../../models/claves-arma';
import { Ficha, PerfilArma, Unidad } from '../../models/lista';
import { ListaService } from '../../services/lista.service';
import { mensajeError } from '../../services/mensaje-error';
import { Proyector, UnidadProyectada } from '../proyector/proyector';

/** Spanish names of the datasheet stats. */
const ATRIBUTOS: Partial<Record<string, string>> = {
  M: 'Movimiento',
  T: 'Resistencia',
  SV: 'Salvación',
  W: 'Heridas',
  LD: 'Liderazgo',
  OC: 'Control de objetivo',
};

/** Already fetched datasheets: opening one again is instant. */
const cache = new Map<string, Ficha>();

/**
 * Datasheet of a catalog unit in a modal: its hologram, profile, weapons with their abilities
 * explained, abilities, keywords and point tiers.
 */
@Component({
  selector: 'app-ficha-unidad',
  imports: [KeyValuePipe, Proyector],
  templateUrl: './ficha-unidad.html',
  styleUrl: './ficha-unidad.scss',
})
export class FichaUnidad {
  private readonly service = inject(ListaService);
  private readonly dialogo = viewChild.required<ElementRef<HTMLDialogElement>>('dialogo');

  readonly unidad = input.required<Unidad>();
  readonly anadir = output<Unidad>();
  readonly cerrar = output<void>();

  protected readonly ficha = signal<Ficha | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly atributos = ATRIBUTOS;
  protected readonly sinOrden = () => 0;

  protected readonly holograma = computed<UnidadProyectada[]>(() => {
    const u = this.unidad();
    return [
      {
        nombre: u.nombre,
        miniaturas: u.tamanos[0]?.miniaturas ?? 1,
        heridas: Number.parseInt(u.atributos['W'] ?? '1', 10) || 1,
        cantidad: 1,
      },
    ];
  });

  /** Keywords without the "Faction:" ones, which the faction line already says. */
  protected readonly palabras = computed(
    () => this.ficha()?.palabras_clave.filter((k) => !k.startsWith('Faction')) ?? [],
  );

  constructor() {
    afterNextRender(() => {
      this.dialogo().nativeElement.showModal();
      const id = this.unidad().id;
      const guardada = cache.get(id);
      if (guardada) {
        this.ficha.set(guardada);
        return;
      }
      this.service.ficha(id).subscribe({
        next: (f) => {
          cache.set(id, f);
          this.ficha.set(f);
        },
        error: (err) => this.error.set(mensajeError(err)),
      });
    });
  }

  protected claves(arma: PerfilArma) {
    return (arma['Keywords'] ?? '')
      .split(',')
      .map((k) => k.trim())
      .filter((k) => k && k !== '-')
      .map(describirClave);
  }

  protected alistar(): void {
    this.anadir.emit(this.unidad());
  }

  protected fuera(evento: MouseEvent): void {
    if (evento.target === this.dialogo().nativeElement) {
      this.dialogo().nativeElement.close();
    }
  }
}
