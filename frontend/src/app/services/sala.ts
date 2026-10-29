/**
 * Live room over a WebSocket: hands every JSON message to `mensaje` and reconnects with growing
 * pauses until the returned function closes it. `url` is built on each attempt (fresh token).
 */
export function abrirSala(
  url: () => string,
  mensaje: (datos: { tipo: string } & Record<string, unknown>) => void,
  conexion: (abierta: boolean) => void = () => {},
): () => void {
  let ws: WebSocket | null = null;
  let espera = 1000;
  let cerrada = false;
  let latido: ReturnType<typeof setInterval> | undefined;
  let reintento: ReturnType<typeof setTimeout> | undefined;
  const abrir = () => {
    ws = new WebSocket(url());
    ws.onopen = () => {
      espera = 1000;
      conexion(true);
      latido = setInterval(() => ws?.send('ping'), 25000);
    };
    ws.onmessage = (m) => mensaje(JSON.parse(m.data));
    ws.onclose = () => {
      clearInterval(latido);
      conexion(false);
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
