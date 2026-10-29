import { Injectable, signal } from '@angular/core';

export interface Aviso {
  id: number;
  texto: string;
}

export interface Pregunta {
  titulo: string;
  texto: string;
  /** Label of the button that carries out the action, e.g. "Eliminar torneo". */
  accion: string;
  peligro: boolean;
  responder: (si: boolean) => void;
}

/** Confirmation toasts after an action, and the dialog that asks before a destructive one. */
@Injectable({ providedIn: 'root' })
export class AvisosService {
  readonly avisos = signal<Aviso[]>([]);
  readonly pregunta = signal<Pregunta | null>(null);
  private siguiente = 0;

  hecho(texto: string): void {
    const id = ++this.siguiente;
    this.avisos.update((a) => [...a, { id, texto }]);
    setTimeout(() => this.cerrar(id), 3500);
  }

  cerrar(id: number): void {
    this.avisos.update((a) => a.filter((x) => x.id !== id));
  }

  confirmar(titulo: string, texto: string, accion: string, peligro = true): Promise<boolean> {
    this.pregunta()?.responder(false);
    return new Promise((resolve) =>
      this.pregunta.set({
        titulo,
        texto,
        accion,
        peligro,
        responder: (si) => {
          this.pregunta.set(null);
          resolve(si);
        },
      }),
    );
  }
}
