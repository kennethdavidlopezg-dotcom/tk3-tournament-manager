import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_URL } from '../api.config';
import { Edicion, Faccion, Ficha, Lista, ListaInput, Unidad } from '../models/lista';

@Injectable({ providedIn: 'root' })
export class ListaService {
  private readonly http = inject(HttpClient);
  private readonly url = `${API_URL}/listas`;

  listar(): Observable<Lista[]> {
    return this.http.get<Lista[]>(this.url);
  }

  obtener(id: number): Observable<Lista> {
    return this.http.get<Lista>(`${this.url}/${id}`);
  }

  crear(datos: ListaInput): Observable<Lista> {
    return this.http.post<Lista>(this.url, datos);
  }

  actualizar(id: number, datos: ListaInput): Observable<Lista> {
    return this.http.put<Lista>(`${this.url}/${id}`, datos);
  }

  borrar(id: number): Observable<void> {
    return this.http.delete<void>(`${this.url}/${id}`);
  }

  facciones(edicion: Edicion): Observable<Faccion[]> {
    return this.http.get<Faccion[]>(`${API_URL}/unidades/facciones`, { params: { edicion } });
  }

  unidades(edicion: Edicion, faccion: string): Observable<Unidad[]> {
    return this.http.get<Unidad[]>(`${API_URL}/unidades`, { params: { edicion, faccion } });
  }

  ficha(id: string): Observable<Ficha> {
    return this.http.get<Ficha>(`${API_URL}/unidades/${encodeURIComponent(id)}`);
  }
}
