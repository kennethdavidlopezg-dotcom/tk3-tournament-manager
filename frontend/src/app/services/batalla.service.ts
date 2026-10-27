import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_URL } from '../api.config';
import { Accion, AccionesDisponibles, Batalla, BatallaResumen } from '../models/batalla';

@Injectable({ providedIn: 'root' })
export class BatallaService {
  private readonly http = inject(HttpClient);
  private readonly url = `${API_URL}/batallas`;

  listar(): Observable<BatallaResumen[]> {
    return this.http.get<BatallaResumen[]>(this.url);
  }

  entrenar(listaId: number, listaRivalId: number | null, contraIa: boolean): Observable<Batalla> {
    return this.http.post<Batalla>(`${this.url}/entrenamiento`, {
      lista_id: listaId,
      lista_rival_id: listaRivalId,
      contra_ia: contraIa,
    });
  }

  obtener(id: number): Observable<Batalla> {
    return this.http.get<Batalla>(`${this.url}/${id}`);
  }

  acciones(id: number, unidad: string): Observable<AccionesDisponibles> {
    return this.http.get<AccionesDisponibles>(`${this.url}/${id}/unidades/${unidad}/acciones`);
  }

  /** `version` is the state the player saw; a fresh `accion_id` makes retries safe. */
  actuar(id: number, version: number, accion: Accion): Observable<Batalla> {
    return this.http.post<Batalla>(`${this.url}/${id}/acciones`, {
      ...accion,
      version,
      accion_id: crypto.randomUUID(),
    });
  }
}
