import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_URL } from '../api.config';
import { TorneoDetalle, TorneoInput, TorneoResumen } from '../models/torneo';

@Injectable({ providedIn: 'root' })
export class TorneoService {
  private readonly http = inject(HttpClient);
  private readonly url = `${API_URL}/torneos`;

  listar(): Observable<TorneoResumen[]> {
    return this.http.get<TorneoResumen[]>(this.url);
  }

  obtener(id: number): Observable<TorneoDetalle> {
    return this.http.get<TorneoDetalle>(`${this.url}/${id}`);
  }

  crear(datos: TorneoInput): Observable<TorneoDetalle> {
    return this.http.post<TorneoDetalle>(this.url, datos);
  }

  generarCuadro(id: number): Observable<TorneoDetalle> {
    return this.http.post<TorneoDetalle>(`${this.url}/${id}/generar-cuadro`, {});
  }

  /** Returns the whole tournament, since a result can create the next round or finish it. */
  registrarResultado(combateId: number, ganadorId: number): Observable<TorneoDetalle> {
    return this.http.post<TorneoDetalle>(`${API_URL}/combates/${combateId}/resultado`, {
      ganador_id: ganadorId,
    });
  }
}
