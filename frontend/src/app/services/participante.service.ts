import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_URL } from '../api.config';
import { Participante, ParticipanteInput } from '../models/participante';

@Injectable({ providedIn: 'root' })
export class ParticipanteService {
  private readonly http = inject(HttpClient);
  private readonly url = `${API_URL}/participantes`;

  listar(): Observable<Participante[]> {
    return this.http.get<Participante[]>(this.url);
  }

  obtener(id: number): Observable<Participante> {
    return this.http.get<Participante>(`${this.url}/${id}`);
  }

  crear(datos: ParticipanteInput): Observable<Participante> {
    return this.http.post<Participante>(this.url, datos);
  }

  actualizar(id: number, datos: ParticipanteInput): Observable<Participante> {
    return this.http.put<Participante>(`${this.url}/${id}`, datos);
  }

  activar(id: number): Observable<Participante> {
    return this.http.patch<Participante>(`${this.url}/${id}/activar`, {});
  }

  /** Only local players without tournaments or battles. */
  borrar(id: number): Observable<void> {
    return this.http.delete<void>(`${this.url}/${id}`);
  }

  desactivar(id: number): Observable<Participante> {
    return this.http.patch<Participante>(`${this.url}/${id}/desactivar`, {});
  }
}
