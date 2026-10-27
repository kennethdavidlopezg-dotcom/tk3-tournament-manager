import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_URL } from '../api.config';
import { EstadisticaParticipante, HistorialTorneo } from '../models/informe';
import { Formato } from '../models/torneo';

@Injectable({ providedIn: 'root' })
export class InformeService {
  private readonly http = inject(HttpClient);

  /** Global ranking, optionally of one tournament format. */
  estadisticas(formato: Formato | null = null): Observable<EstadisticaParticipante[]> {
    const params = formato ? new HttpParams().set('formato', formato) : undefined;
    return this.http.get<EstadisticaParticipante[]>(`${API_URL}/informes/participantes`, { params });
  }

  historial(torneoId: number): Observable<HistorialTorneo> {
    return this.http.get<HistorialTorneo>(`${API_URL}/torneos/${torneoId}/historial`);
  }
}
