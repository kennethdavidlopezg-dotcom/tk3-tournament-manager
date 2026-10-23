import { Component, computed, input, output } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { CartaVista } from '../../models/partida';

@Component({
  selector: 'app-carta',
  imports: [NgTemplateOutlet],
  templateUrl: './carta.html',
  styleUrl: './carta.scss',
})
export class Carta {
  readonly carta = input<CartaVista | null>(null);
  /** Face-down card (rival's remaining cards). */
  readonly oculta = input(false);
  readonly seleccionada = input(false);
  /** Shows the transformation's name, image and ki. */
  readonly transformada = input(false);
  /** False on the table, where the card is only shown. */
  readonly interactiva = input(true);
  readonly elegir = output<void>();

  /** Tier 1..5, drawn as that many Dragon Balls. */
  protected readonly bolas = computed(() => Array.from({ length: this.carta()?.nivel ?? 0 }));

  protected readonly cara = computed(() => {
    const c = this.carta();
    if (!c) {
      return null;
    }
    return this.transformada() && c.transformacion_nombre
      ? {
          nombre: c.transformacion_nombre,
          imagen: c.transformacion_imagen ?? c.imagen,
          ki: c.transformacion_ki_texto ?? c.ki_texto,
          base: c.nombre,
        }
      : { nombre: c.nombre, imagen: c.imagen, ki: c.ki_texto, base: null };
  });
}
