import { HttpErrorResponse } from '@angular/common/http';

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
    return detail
      .map((d: { loc: string[]; msg: string }) => `${d.loc.at(-1)}: ${d.msg}`)
      .join('. ');
  }
  return `Error inesperado (${err.status}).`;
}
