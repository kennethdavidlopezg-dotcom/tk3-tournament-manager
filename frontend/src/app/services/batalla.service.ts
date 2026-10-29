import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_URL } from '../api.config';
import {
  Accion,
  AccionesDisponibles,
  Batalla,
  BatallaResumen,
  Repeticion,
} from '../models/batalla';
import { abrirSala } from './sala';

export interface AvisosSala {
  version: (version: number) => void;
  presencia: (bandos: number[]) => void;
  conexion: (abierta: boolean) => void;
}

@Injectable({ providedIn: 'root' })
export class BatallaService {
  private readonly http = inject(HttpClient);
  private readonly url = `${API_URL}/batallas`;

  listar(): Observable<BatallaResumen[]> {
    return this.http.get<BatallaResumen[]>(this.url);
  }

  /** Training battles only. */
  borrar(id: number): Observable<void> {
    return this.http.delete<void>(`${this.url}/${id}`);
  }

  entrenar(listaId: number, listaRivalId: number | null, contraIa: boolean): Observable<Batalla> {
    return this.http.post<Batalla>(`${this.url}/entrenamiento`, {
      lista_id: listaId,
      lista_rival_id: listaRivalId,
      contra_ia: contraIa,
    });
  }

  /** Opens (creating it the first time) the battle of a tournament fight. */
  deCombate(combateId: number): Observable<Batalla> {
    return this.http.post<Batalla>(`${API_URL}/combates/${combateId}/batalla`, {});
  }

  obtener(id: number): Observable<Batalla> {
    return this.http.get<Batalla>(`${this.url}/${id}`);
  }

  acciones(id: number, unidad: string): Observable<AccionesDisponibles> {
    return this.http.get<AccionesDisponibles>(`${this.url}/${id}/unidades/${unidad}/acciones`);
  }

  repeticion(id: number): Observable<Repeticion> {
    return this.http.get<Repeticion>(`${this.url}/${id}/repeticion`);
  }

  reclamarVictoria(id: number): Observable<Batalla> {
    return this.http.post<Batalla>(`${this.url}/${id}/reclamar-victoria`, {});
  }

  /**
   * Live room of a battle: the server pushes new versions and who is connected. Reconnects with
   * growing pauses until the returned function closes it.
   */
  sala(id: number, token: () => string | null, avisos: AvisosSala): () => void {
    return abrirSala(
      () => {
        const t = token();
        return `${this.url.replace(/^http/, 'ws')}/${id}/ws${t ? `?token=${encodeURIComponent(t)}` : ''}`;
      },
      (datos) => {
        if (datos.tipo === 'version') {
          avisos.version(datos['version'] as number);
        } else if (datos.tipo === 'presencia') {
          avisos.presencia(datos['presentes'] as number[]);
        }
      },
      avisos.conexion,
    );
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
