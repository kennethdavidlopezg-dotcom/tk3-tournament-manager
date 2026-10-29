import { Component, ElementRef, effect, inject, viewChild } from '@angular/core';
import { AvisosService } from '../../services/avisos.service';

@Component({
  selector: 'app-avisos',
  templateUrl: './avisos.html',
  styleUrl: './avisos.scss',
})
export class Avisos {
  protected readonly avisos = inject(AvisosService);
  private readonly dialogo = viewChild.required<ElementRef<HTMLDialogElement>>('dialogo');

  constructor() {
    effect(() => {
      const dialogo = this.dialogo().nativeElement;
      if (this.avisos.pregunta()) {
        if (!dialogo.open) dialogo.showModal();
      } else if (dialogo.open) {
        dialogo.close();
      }
    });
  }

  /** Esc or a click on the backdrop counts as "no". */
  protected cancelar(): void {
    this.avisos.pregunta()?.responder(false);
  }

  protected fuera(evento: MouseEvent): void {
    if (evento.target === this.dialogo().nativeElement) {
      this.cancelar();
    }
  }
}
