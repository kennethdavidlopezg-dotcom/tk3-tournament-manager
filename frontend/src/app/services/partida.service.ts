import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_URL } from '../api.config';
import { Jugada, Lado, PartidaVista } from '../models/partida';

@Injectable({ providedIn: 'root' })
export class PartidaService {
  private readonly http = inject(HttpClient);
  private readonly url = `${API_URL}/partidas`;

  /** Starts the fight's card game, or returns the one already started. */
  iniciar(combateId: number): Observable<PartidaVista> {
    return this.http.post<PartidaVista>(`${API_URL}/combates/${combateId}/partida`, {});
  }

  obtener(id: number): Observable<PartidaVista> {
    return this.http.get<PartidaVista>(`${this.url}/${id}`);
  }

  jugar(id: number, jugada: Jugada): Observable<PartidaVista> {
    return this.http.post<PartidaVista>(`${this.url}/${id}/jugadas`, jugada);
  }

  abandonar(id: number, lado: Lado): Observable<PartidaVista> {
    return this.http.post<PartidaVista>(`${this.url}/${id}/abandonar`, { lado });
  }
}
