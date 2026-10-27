import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from '../services/auth.service';

/** Sends visitors without a session to the login page, remembering where they were going. */
export const authGuard: CanActivateFn = (_ruta, estado) =>
  inject(AuthService).usuario()
    ? true
    : inject(Router).createUrlTree(['/login'], { queryParams: { volver: estado.url } });

/** Only same-app paths are followed after logging in. */
export function destinoSeguro(volver: string | undefined): string {
  return volver?.startsWith('/') && !volver.startsWith('//') ? volver : '/torneos';
}
