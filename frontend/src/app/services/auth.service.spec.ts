import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { API_URL } from '../api.config';
import { Sesion } from '../models/auth';
import { AuthService } from './auth.service';

const sesion: Sesion = {
  access_token: 'acceso',
  refresh_token: 'renovar',
  expires_at: 0,
  usuario: { id: 'u1', email: 'a@a.com', participante_id: 1, nick: 'Goku' },
};

function crear(): { auth: AuthService; http: HttpTestingController } {
  TestBed.configureTestingModule({
    providers: [provideHttpClient(), provideHttpClientTesting()],
  });
  return { auth: TestBed.inject(AuthService), http: TestBed.inject(HttpTestingController) };
}

describe('AuthService', () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
  });

  it('login guarda la sesión', () => {
    const { auth, http } = crear();
    auth.login('a@a.com', 'secreta').subscribe();
    http.expectOne(`${API_URL}/auth/login`).flush(sesion);

    expect(auth.usuario()?.nick).toBe('Goku');
    expect(auth.token()).toBe('acceso');
    expect(JSON.parse(localStorage.getItem('tk3.sesion')!).refresh_token).toBe('renovar');
  });

  it('logout borra la sesión', () => {
    localStorage.setItem('tk3.sesion', JSON.stringify(sesion));
    const { auth } = crear();
    expect(auth.usuario()?.id).toBe('u1');

    auth.logout();
    expect(auth.usuario()).toBeNull();
    expect(localStorage.getItem('tk3.sesion')).toBeNull();
  });

  it('cada pestaña conserva su cuenta aunque otra inicie sesión con otra', () => {
    sessionStorage.setItem('tk3.sesion', JSON.stringify(sesion));
    const otra = {
      ...sesion,
      access_token: 'otro',
      usuario: { ...sesion.usuario, id: 'u2', nick: 'Vegeta' },
    };
    localStorage.setItem('tk3.sesion', JSON.stringify(otra));
    const { auth } = crear();
    expect(auth.usuario()?.nick).toBe('Goku');

    auth.logout();
    expect(localStorage.getItem('tk3.sesion')).not.toBeNull();
  });

  it('una pestaña nueva arranca con el último inicio de sesión', () => {
    localStorage.setItem('tk3.sesion', JSON.stringify(sesion));
    const { auth } = crear();
    expect(auth.usuario()?.id).toBe('u1');
    expect(sessionStorage.getItem('tk3.sesion')).not.toBeNull();
  });

  it('una sesión corrupta no rompe el arranque', () => {
    localStorage.setItem('tk3.sesion', '{no es json');
    const { auth } = crear();
    expect(auth.usuario()).toBeNull();
    expect(auth.token()).toBeNull();
  });
});
