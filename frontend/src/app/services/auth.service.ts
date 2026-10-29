import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';
import { API_URL } from '../api.config';
import { Sesion, Usuario } from '../models/auth';

const CLAVE = 'tk3.sesion';
/**
 * Each tab keeps its own session (sessionStorage), so two accounts can play in two tabs of the
 * same browser. localStorage holds the latest login, which new tabs start from.
 */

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
    const id = this.sesion()?.usuario.id;
    this.sesion.set(null);
    try {
      sessionStorage.removeItem(CLAVE);
      // Another tab may have logged in since with a different account: keep its session
      if (leerDe(localStorage)?.usuario.id === id) {
        localStorage.removeItem(CLAVE);
      }
    } catch {
      // Storage unavailable (private mode): the in-memory session is already gone
    }
  }

  private guardar(sesion: Sesion): void {
    this.sesion.set(sesion);
    try {
      sessionStorage.setItem(CLAVE, JSON.stringify(sesion));
      localStorage.setItem(CLAVE, JSON.stringify(sesion));
    } catch {
      // Storage unavailable: the session lasts until the tab is closed
    }
  }
}

function leer(): Sesion | null {
  try {
    const propia = leerDe(sessionStorage);
    if (propia) {
      return propia;
    }
    // A new tab adopts the latest login and from then on keeps it as its own
    const ultima = leerDe(localStorage);
    if (ultima) {
      sessionStorage.setItem(CLAVE, JSON.stringify(ultima));
    }
    return ultima;
  } catch {
    return null;
  }
}

function leerDe(almacen: Storage): Sesion | null {
  try {
    const guardada = JSON.parse(almacen.getItem(CLAVE) ?? 'null');
    return guardada?.access_token && guardada?.usuario ? guardada : null;
  } catch {
    return null;
  }
}
