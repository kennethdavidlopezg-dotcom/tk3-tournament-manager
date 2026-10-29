import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_URL } from '../api.config';
import { ResultadoInput, TorneoDetalle, TorneoInput, TorneoResumen } from '../models/torneo';
import { abrirSala } from './sala';

/** Every action returns the whole tournament, since it can create the next round or finish it. */
@Injectable({ providedIn: 'root' })
export class TorneoService {
  private readonly http = inject(HttpClient);
  private readonly url = `${API_URL}/torneos`;
  private readonly combates = `${API_URL}/combates`;

  listar(): Observable<TorneoResumen[]> {
    return this.http.get<TorneoResumen[]>(this.url);
  }

  obtener(id: number): Observable<TorneoDetalle> {
    return this.http.get<TorneoDetalle>(`${this.url}/${id}`);
  }

  /**
   * Live room of a tournament: `cambio` runs whenever registrations, the draw or a result change,
   * and after a reconnection, since something may have been missed meanwhile.
   */
  sala(id: number, cambio: () => void): () => void {
    let conectada = false;
    return abrirSala(
      () => `${this.url.replace(/^http/, 'ws')}/${id}/ws`,
      (datos) => datos.tipo === 'cambio' && cambio(),
      (abierta) => {
        if (abierta && conectada) {
          cambio();
        }
        conectada ||= abierta;
      },
    );
  }

  crear(datos: TorneoInput): Observable<TorneoDetalle> {
    return this.http.post<TorneoDetalle>(this.url, datos);
  }

  /** Creator only, in any state. */
  borrar(id: number): Observable<void> {
    return this.http.delete<void>(`${this.url}/${id}`);
  }

  inscribirse(id: number, listaId: number): Observable<TorneoDetalle> {
    return this.http.post<TorneoDetalle>(`${this.url}/${id}/inscripcion`, { lista_id: listaId });
  }

  retirarse(id: number): Observable<TorneoDetalle> {
    return this.http.delete<TorneoDetalle>(`${this.url}/${id}/inscripcion`);
  }

  generarCuadro(id: number): Observable<TorneoDetalle> {
    return this.http.post<TorneoDetalle>(`${this.url}/${id}/generar-cuadro`, {});
  }

  /** Organizer: the result is confirmed at once. */
  registrarResultado(combateId: number, datos: ResultadoInput): Observable<TorneoDetalle> {
    return this.http.post<TorneoDetalle>(`${this.combates}/${combateId}/resultado`, datos);
  }

  /** Player: the rival or the organizer has to confirm it. */
  reportar(combateId: number, datos: ResultadoInput): Observable<TorneoDetalle> {
    return this.http.post<TorneoDetalle>(`${this.combates}/${combateId}/reporte`, datos);
  }

  confirmar(combateId: number): Observable<TorneoDetalle> {
    return this.http.post<TorneoDetalle>(`${this.combates}/${combateId}/confirmar`, {});
  }

  rechazar(combateId: number): Observable<TorneoDetalle> {
    return this.http.post<TorneoDetalle>(`${this.combates}/${combateId}/rechazar`, {});
  }
}
