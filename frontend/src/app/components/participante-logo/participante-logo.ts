import { Component, computed, input } from '@angular/core';

/** Square portrait: the participant's logo, or their initials when there is none. */
@Component({
  selector: 'app-participante-logo',
  template: `
    @if (logo()) {
      <img [src]="logo()" [alt]="'Logo de ' + nick()" />
    } @else {
      <span aria-hidden="true">{{ iniciales() }}</span>
    }
  `,
  styles: `
    :host {
      display: grid;
      place-items: center;
      aspect-ratio: 1;
      overflow: hidden;
      background: linear-gradient(160deg, var(--panel-alto), var(--panel));
      color: var(--muted);
      font-family: var(--font-display);
      font-weight: 700;
      font-size: clamp(1.5rem, 30cqi, 3rem);
      container-type: inline-size;
    }
    img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }
  `,
})
export class ParticipanteLogo {
  readonly logo = input<string | null>(null);
  readonly nick = input('');

  protected readonly iniciales = computed(
    () => this.nick().trim().slice(0, 2).toUpperCase() || '?',
  );
}
