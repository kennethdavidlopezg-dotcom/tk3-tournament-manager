import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { KeyValuePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { toSignal } from '@angular/core/rxjs-interop';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { Edicion, Faccion, ListaInput, TAMANOS_BATALLA, Unidad } from '../../models/lista';
import { ListaService } from '../../services/lista.service';
import { AvisosService } from '../../services/avisos.service';
import { mensajeError } from '../../services/mensaje-error';
import { FichaUnidad } from '../ficha-unidad/ficha-unidad';
import { Proyector, UnidadProyectada } from '../proyector/proyector';

interface Entrada {
  unidad: Unidad;
  tamano: number;
  cantidad: number;
}

const EDICION: Edicion = '10e';

@Component({
  selector: 'app-lista-form',
  imports: [ReactiveFormsModule, RouterLink, KeyValuePipe, Proyector, FichaUnidad],
  templateUrl: './lista-form.html',
  styleUrl: './lista-form.scss',
})
export class ListaForm implements OnInit {
  private readonly avisos = inject(AvisosService);
  private readonly service = inject(ListaService);
  private readonly router = inject(Router);

  /** Route parameter: editing when present. */
  readonly id = input<string>();

  protected readonly facciones = signal<Faccion[]>([]);
  protected readonly catalogo = signal<Unidad[]>([]);
  protected readonly entradas = signal<Entrada[]>([]);
  protected readonly busqueda = signal('');
  protected readonly erroresServidor = signal<string[]>([]);
  protected readonly cargando = signal(true);
  protected readonly guardando = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly form = inject(NonNullableFormBuilder).group({
    nombre: ['', [Validators.required, Validators.maxLength(255), Validators.pattern(/\S/)]],
    faccion: ['', Validators.required],
    limite_puntos: [2000],
  });

  protected readonly tamanos = TAMANOS_BATALLA;

  /** Factions grouped by allegiance (Imperium, Chaos, Xenos...) for the picker. */
  protected readonly alianzas = computed(() => {
    const grupos = new Map<string, Faccion[]>();
    for (const f of this.facciones()) {
      grupos.set(f.alianza, [...(grupos.get(f.alianza) ?? []), f]);
    }
    return [...grupos].map(([alianza, facciones]) => ({ alianza, facciones }));
  });

  protected readonly limite = toSignal(this.form.controls.limite_puntos.valueChanges, {
    initialValue: 2000,
  });

  protected readonly encontradas = computed(() => {
    const texto = this.busqueda().trim().toLowerCase();
    return this.catalogo().filter((u) => !texto || u.nombre.toLowerCase().includes(texto));
  });

  protected readonly total = computed(() =>
    this.entradas().reduce((suma, e) => suma + this.puntos(e), 0),
  );

  protected readonly excede = computed(() => this.total() > this.limite());

  protected readonly porcentaje = computed(() =>
    Math.min(100, (this.total() / Number(this.limite())) * 100),
  );

  /** Keeps the stats in the data's order (M, T, SV, W, LD, OC). */
  protected readonly sinOrden = () => 0;

  /** Roster entry under the pointer: its hologram lights up. */
  protected readonly destacada = signal<number | null>(null);
  /** Catalog unit under the pointer: shown as a ghost before it is added. */
  protected readonly ojeada = signal<Unidad | null>(null);
  /** Unit whose full datasheet is open. */
  protected readonly fichaAbierta = signal<Unidad | null>(null);

  protected readonly formacion = computed(() =>
    this.entradas().map((e) => proyectada(e.unidad, e.tamano, e.cantidad)),
  );

  protected readonly fantasma = computed(() => {
    const u = this.ojeada();
    return u ? proyectada(u, 0, 1) : null;
  });

  protected readonly miniaturas = computed(() =>
    this.formacion().reduce((total, u) => total + u.miniaturas * u.cantidad, 0),
  );

  ngOnInit(): void {
    this.service.facciones(EDICION).subscribe({
      next: (f) => this.facciones.set(f),
      error: (err) => this.error.set(mensajeError(err)),
    });
    const id = Number(this.id());
    if (!id) {
      this.cargando.set(false);
      return;
    }
    this.service.obtener(id).subscribe({
      next: (lista) => {
        this.form.setValue({
          nombre: lista.nombre,
          faccion: lista.faccion,
          limite_puntos: lista.limite_puntos,
        });
        this.erroresServidor.set(lista.errores);
        // Entries are rebuilt from the faction catalog so tiers and stats are current
        this.service.unidades(EDICION, lista.faccion).subscribe({
          next: (unidades) => {
            this.catalogo.set(unidades);
            const porId = new Map(unidades.map((u) => [u.id, u]));
            this.entradas.set(
              lista.unidades.flatMap((e) => {
                const unidad = porId.get(e.unidad_id);
                return unidad ? [{ unidad, tamano: e.tamano, cantidad: e.cantidad }] : [];
              }),
            );
            this.cargando.set(false);
          },
          error: (err) => this.fallo(err),
        });
      },
      error: (err) => this.fallo(err),
    });
  }

  protected cambiarFaccion(): void {
    this.entradas.set([]);
    this.catalogo.set([]);
    this.busqueda.set('');
    this.service.unidades(EDICION, this.form.controls.faccion.value).subscribe({
      next: (u) => this.catalogo.set(u),
      error: (err) => this.error.set(mensajeError(err)),
    });
  }

  /** A unit already in the army at its basic size gets one more copy instead of a new entry. */
  protected anadir(unidad: Unidad): void {
    this.entradas.update((es) => {
      const i = es.findIndex((e) => e.unidad.id === unidad.id && e.tamano === 0 && e.cantidad < 6);
      return i < 0
        ? [...es, { unidad, tamano: 0, cantidad: 1 }]
        : es.map((e, j) => (j === i ? { ...e, cantidad: e.cantidad + 1 } : e));
    });
  }

  protected cambiar(indice: number, campo: 'tamano' | 'cantidad', valor: string): void {
    this.entradas.update((es) =>
      es.map((e, i) => (i === indice ? { ...e, [campo]: Number(valor) } : e)),
    );
  }

  protected quitar(indice: number): void {
    this.entradas.update((es) => es.filter((_, i) => i !== indice));
  }

  protected puntos(e: Entrada): number {
    return (e.unidad.tamanos[e.tamano]?.puntos ?? 0) * e.cantidad;
  }

  protected guardar(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.guardando.set(true);
    this.error.set(null);
    const valores = this.form.getRawValue();
    const datos: ListaInput = {
      ...valores,
      nombre: valores.nombre.trim(),
      edicion: EDICION,
      unidades: this.entradas().map((e) => ({
        unidad_id: e.unidad.id,
        tamano: e.tamano,
        cantidad: e.cantidad,
      })),
    };
    const id = Number(this.id());
    (id ? this.service.actualizar(id, datos) : this.service.crear(datos)).subscribe({
      next: () => {
        this.avisos.hecho(id ? 'Ejército guardado' : 'Ejército reunido');
        this.router.navigate(['/listas']);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.guardando.set(false);
      },
    });
  }

  private fallo(err: HttpErrorResponse): void {
    this.error.set(mensajeError(err));
    this.cargando.set(false);
  }
}

function proyectada(unidad: Unidad, tamano: number, cantidad: number): UnidadProyectada {
  return {
    nombre: unidad.nombre,
    miniaturas: unidad.tamanos[tamano]?.miniaturas ?? 1,
    heridas: Number.parseInt(unidad.atributos['W'] ?? '1', 10) || 1,
    cantidad,
  };
}
