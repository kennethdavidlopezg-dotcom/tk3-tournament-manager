import { HttpErrorResponse, HttpInterceptorFn, HttpRequest } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, switchMap, throwError } from 'rxjs';
import { API_URL } from '../api.config';
import { AuthService } from '../services/auth.service';

const SIN_TOKEN = ['/auth/login', '/auth/registro', '/auth/refresh'];

/** Sends the Bearer token to the API; on a 401 refreshes the session once and retries. */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  if (!req.url.startsWith(API_URL) || SIN_TOKEN.some((ruta) => req.url.endsWith(ruta))) {
    return next(req);
  }
  const auth = inject(AuthService);
  const router = inject(Router);

  return next(conToken(req, auth.token())).pipe(
    catchError((err) => {
      if (!(err instanceof HttpErrorResponse) || err.status !== 401 || !auth.token()) {
        return throwError(() => err);
      }
      return auth.refrescar().pipe(
        catchError(() => {
          auth.logout();
          router.navigate(['/login'], { queryParams: { volver: router.url } });
          return throwError(() => err);
        }),
        switchMap((sesion) => next(conToken(req, sesion.access_token))),
      );
    }),
  );
};

function conToken<T>(req: HttpRequest<T>, token: string | null): HttpRequest<T> {
  return token ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : req;
}
