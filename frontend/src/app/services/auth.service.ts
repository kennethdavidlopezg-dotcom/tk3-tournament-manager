import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';
import { API_URL } from '../api.config';
import { Sesion, Usuario } from '../models/auth';

const CLAVE = 'tk3.sesion';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly url = `${API_URL}/auth`;
  private readonly sesion = signal<Sesion | null>(leer());

  readonly usuario = computed<Usuario | null>(() => this.sesion()?.usuario ?? null);

  token(): string | null {
    return this.sesion()?.access_token ?? null;
  }

  login(email: string, password: string): Observable<Sesion> {
    return this.http
      .post<Sesion>(`${this.url}/login`, { email, password })
      .pipe(tap((s) => this.guardar(s)));
  }

  registro(email: string, password: string, nick: string): Observable<Sesion> {
    return this.http
      .post<Sesion>(`${this.url}/registro`, { email, password, nick })
      .pipe(tap((s) => this.guardar(s)));
  }

  refrescar(): Observable<Sesion> {
    return this.http
      .post<Sesion>(`${this.url}/refresh`, { refresh_token: this.sesion()?.refresh_token ?? '' })
      .pipe(tap((s) => this.guardar(s)));
  }

  logout(): void {
    this.sesion.set(null);
    try {
      localStorage.removeItem(CLAVE);
    } catch {
      // Storage unavailable (private mode): the in-memory session is already gone
    }
  }

  private guardar(sesion: Sesion): void {
    this.sesion.set(sesion);
    try {
      localStorage.setItem(CLAVE, JSON.stringify(sesion));
    } catch {
      // Storage unavailable: the session lasts until the tab is closed
    }
  }
}

function leer(): Sesion | null {
  try {
    const guardada = JSON.parse(localStorage.getItem(CLAVE) ?? 'null');
    return guardada?.access_token && guardada?.usuario ? guardada : null;
  } catch {
    return null;
  }
}
