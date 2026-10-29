import { Component, inject } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from './services/auth.service';
import { Avisos } from './components/avisos/avisos';

// Original lines in the voice of an Imperial cogitator, one per day
const PENSAMIENTOS = [
  'La victoria se escribe en la lista antes de jugarse en la mesa.',
  'Un objetivo sin guardia es un objetivo perdido.',
  'El dado no conoce la piedad; el general prudente, tampoco.',
  'Quien reserva sus fuerzas para la última ronda llega a contarla.',
  'La duda abre más brechas que el plasma.',
  'Cada punto de victoria cuesta una decisión.',
  'Ningún plan sobrevive al primer turno; el buen general lleva tres.',
];

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, Avisos],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {
  private readonly router = inject(Router);
  protected readonly auth = inject(AuthService);
  protected readonly pensamiento =
    PENSAMIENTOS[Math.floor(Date.now() / 86_400_000) % PENSAMIENTOS.length];

  protected salir(): void {
    this.auth.logout();
    this.router.navigate(['/torneos']);
  }
}
