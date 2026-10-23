import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_URL } from '../api.config';
import { EstadisticaParticipante, HistorialTorneo } from '../models/informe';

@Injectable({ providedIn: 'root' })
export class InformeService {
  private readonly http = inject(HttpClient);

  estadisticas(): Observable<EstadisticaParticipante[]> {
    return this.http.get<EstadisticaParticipante[]>(`${API_URL}/informes/participantes`);
  }

  historial(torneoId: number): Observable<HistorialTorneo> {
    return this.http.get<HistorialTorneo>(`${API_URL}/torneos/${torneoId}/historial`);
  }
}
