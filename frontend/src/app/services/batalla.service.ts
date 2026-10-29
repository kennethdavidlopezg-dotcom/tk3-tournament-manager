import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_URL } from '../api.config';
import { Accion, AccionesDisponibles, Batalla, BatallaResumen, Repeticion } from '../models/batalla';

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
    let ws: WebSocket | null = null;
    let espera = 1000;
    let cerrada = false;
    let latido: ReturnType<typeof setInterval> | undefined;
    let reintento: ReturnType<typeof setTimeout> | undefined;
    const abrir = () => {
      const t = token();
      ws = new WebSocket(`${this.url.replace(/^http/, 'ws')}/${id}/ws${t ? `?token=${encodeURIComponent(t)}` : ''}`);
      ws.onopen = () => {
        espera = 1000;
        avisos.conexion(true);
        latido = setInterval(() => ws?.send('ping'), 25000);
      };
      ws.onmessage = (m) => {
        const datos = JSON.parse(m.data);
        if (datos.tipo === 'version') {
          avisos.version(datos.version);
        } else if (datos.tipo === 'presencia') {
          avisos.presencia(datos.presentes);
        }
      };
      ws.onclose = () => {
        clearInterval(latido);
        avisos.conexion(false);
        if (!cerrada) {
          reintento = setTimeout(abrir, espera);
          espera = Math.min(espera * 2, 15000);
        }
      };
    };
    abrir();
    return () => {
      cerrada = true;
      clearTimeout(reintento);
      ws?.close();
    };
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
