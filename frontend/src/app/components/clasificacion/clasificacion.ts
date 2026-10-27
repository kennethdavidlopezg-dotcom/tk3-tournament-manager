import { Component, input } from '@angular/core';
import { TorneoDetalle } from '../../models/torneo';

/** Swiss standings from confirmed fights. */
@Component({
  selector: 'app-clasificacion',
  templateUrl: './clasificacion.html',
  styleUrl: './clasificacion.scss',
})
export class Clasificacion {
  readonly torneo = input.required<TorneoDetalle>();
}
