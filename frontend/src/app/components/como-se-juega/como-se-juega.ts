import { Component } from '@angular/core';

/** The war table's rules, told as a campaign manual (docs/reglas-mesa-de-guerra.md). */
@Component({
  selector: 'app-como-se-juega',
  templateUrl: './como-se-juega.html',
  styleUrl: './como-se-juega.scss',
})
export class ComoSeJuega {
  /** Minimum D6 to wound, from the weapon's Strength (F) against the target's Toughness (R). */
  protected readonly herir = [
    { caso: 'F el doble de R o más', tirada: '2+' },
    { caso: 'F mayor que R', tirada: '3+' },
    { caso: 'F igual a R', tirada: '4+' },
    { caso: 'F menor que R', tirada: '5+' },
    { caso: 'F la mitad de R o menos', tirada: '6+' },
  ];
}
