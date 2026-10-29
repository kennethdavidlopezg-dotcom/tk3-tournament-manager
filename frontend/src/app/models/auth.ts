export interface Usuario {
  id: string;
  email: string;
  participante_id: number | null;
  nick: string | null;
  /** May delete any tournament or battle. */
  es_admin?: boolean;
}

export interface Sesion {
  access_token: string;
  refresh_token: string;
  expires_at: number;
  usuario: Usuario;
}
