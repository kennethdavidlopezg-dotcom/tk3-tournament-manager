import { HttpClient, HttpErrorResponse } from '@angular/common/http';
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

  desactivar(id: number): Observable<Participante> {
    return this.http.patch<Participante>(`${this.url}/${id}/desactivar`, {});
  }
}

/** Turns an API error (400 string detail, 422 validation list, network failure) into one message. */
export function mensajeError(err: HttpErrorResponse): string {
  if (err.status === 0) {
    return 'No se puede conectar con la API. Comprueba que el backend está en marcha en el puerto 8000.';
  }
  const detail = err.error?.detail;
  if (typeof detail === 'string') {
    return detail;
  }
  if (Array.isArray(detail) && detail.length) {
    return detail.map((d: { loc: string[]; msg: string }) => `${d.loc.at(-1)}: ${d.msg}`).join('. ');
  }
  return `Error inesperado (${err.status}).`;
}
