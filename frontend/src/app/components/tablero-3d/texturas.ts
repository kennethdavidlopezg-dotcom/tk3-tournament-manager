import * as THREE from 'three';

/** Colour, relief and roughness maps of one procedural surface, ready for a standard material. */
export interface Superficie {
  map: THREE.CanvasTexture;
  bumpMap: THREE.CanvasTexture;
  roughnessMap: THREE.CanvasTexture;
}

interface Pincel {
  color: CanvasRenderingContext2D;
  relieve: CanvasRenderingContext2D;
  azar: () => number;
}

interface Acabado {
  base: string;
  /** How much the grime noise darkens and lightens the colour. */
  suciedad: number;
  /** How much the grime noise roughens the relief. */
  relieve: number;
  /** Roughness on clean and on dirty spots. */
  rugosidad: [number, number];
}

const T = 512;

function generador(semilla: number): () => number {
  let s = semilla;
  return () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
}

/** Tileable value noise with `celdas` cells per side, 0 to 1. */
function ruido(azar: () => number, celdas: number): (x: number, y: number) => number {
  const v = Float32Array.from({ length: celdas * celdas }, azar);
  const suave = (t: number) => t * t * (3 - 2 * t);
  const c = (i: number, j: number) => v[(j % celdas) * celdas + (i % celdas)];
  return (x, y) => {
    const fx = x * celdas;
    const fy = y * celdas;
    const x0 = Math.floor(fx);
    const y0 = Math.floor(fy);
    const tx = suave(fx - x0);
    const ty = suave(fy - y0);
    const a = c(x0, y0) + (c(x0 + 1, y0) - c(x0, y0)) * tx;
    const b = c(x0, y0 + 1) + (c(x0 + 1, y0 + 1) - c(x0, y0 + 1)) * tx;
    return a + (b - a) * ty;
  };
}

function lienzo(fondo: string): CanvasRenderingContext2D {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = T;
  const ctx = canvas.getContext('2d', { willReadFrequently: true })!;
  ctx.fillStyle = fondo;
  ctx.fillRect(0, 0, T, T);
  return ctx;
}

function textura(ctx: CanvasRenderingContext2D, color = false): THREE.CanvasTexture {
  const t = new THREE.CanvasTexture(ctx.canvas);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  if (color) {
    t.colorSpace = THREE.SRGBColorSpace;
  }
  return t;
}

/** Draws the shapes of a surface, then weathers the whole of it with layered grime noise. */
function superficie(semilla: number, acabado: Acabado, dibujar: (p: Pincel) => void): Superficie {
  const azar = generador(semilla);
  const color = lienzo(acabado.base);
  const relieve = lienzo('#808080');
  dibujar({ color, relieve, azar });

  const capas = [4, 8, 16, 32, 64].map((c) => ruido(azar, c));
  const ci = color.getImageData(0, 0, T, T);
  const ri = relieve.getImageData(0, 0, T, T);
  const rugosidad = lienzo('#000');
  const gi = rugosidad.getImageData(0, 0, T, T);
  const [limpio, sucio] = acabado.rugosidad;
  for (let y = 0; y < T; y++) {
    for (let x = 0; x < T; x++) {
      let n = 0;
      let amplitud = 0.5;
      for (const capa of capas) {
        n += capa(x / T, y / T) * amplitud;
        amplitud /= 2;
      }
      const grano = azar() - 0.5;
      const i = (y * T + x) * 4;
      const tono = 1 + (n - 0.48) * acabado.suciedad + grano * 0.08;
      ci.data[i] *= tono;
      ci.data[i + 1] *= tono;
      ci.data[i + 2] *= tono;
      const h = ri.data[i] + (n - 0.48) * acabado.relieve + grano * 12;
      ri.data[i] = ri.data[i + 1] = ri.data[i + 2] = h;
      gi.data[i] = gi.data[i + 1] = gi.data[i + 2] = (limpio + (sucio - limpio) * (1 - n)) * 255;
    }
  }
  color.putImageData(ci, 0, 0);
  relieve.putImageData(ri, 0, 0);
  rugosidad.putImageData(gi, 0, 0);
  return { map: textura(color, true), bumpMap: textura(relieve), roughnessMap: textura(rugosidad) };
}

// --- brushes -------------------------------------------------------------------------------------

function costura(p: Pincel, x1: number, y1: number, x2: number, y2: number): void {
  for (const [ctx, estilo, ancho, dx] of [
    [p.color, 'rgba(0,0,0,0.65)', 3, 0],
    [p.color, 'rgba(255,255,255,0.07)', 1, 2],
    [p.relieve, '#2a2a2a', 3, 0],
  ] as const) {
    ctx.strokeStyle = estilo;
    ctx.lineWidth = ancho;
    ctx.beginPath();
    ctx.moveTo(x1 + dx, y1 + dx);
    ctx.lineTo(x2 + dx, y2 + dx);
    ctx.stroke();
  }
}

function remache(p: Pincel, x: number, y: number, r = 4): void {
  const sombra = p.color.createRadialGradient(x + 1, y + 1, 0, x + 1, y + 1, r + 2);
  sombra.addColorStop(0, 'rgba(0,0,0,0.6)');
  sombra.addColorStop(1, 'rgba(0,0,0,0)');
  p.color.fillStyle = sombra;
  p.color.fillRect(x - r - 2, y - r - 2, 2 * r + 6, 2 * r + 6);
  const cabeza = p.color.createRadialGradient(x - r / 3, y - r / 3, 0, x, y, r);
  cabeza.addColorStop(0, 'rgba(190,192,200,0.95)');
  cabeza.addColorStop(1, 'rgba(45,46,52,0.95)');
  p.color.fillStyle = cabeza;
  p.color.beginPath();
  p.color.arc(x, y, r, 0, Math.PI * 2);
  p.color.fill();
  const alto = p.relieve.createRadialGradient(x, y, 0, x, y, r);
  alto.addColorStop(0, '#ffffff');
  alto.addColorStop(1, '#808080');
  p.relieve.fillStyle = alto;
  p.relieve.beginPath();
  p.relieve.arc(x, y, r, 0, Math.PI * 2);
  p.relieve.fill();
}

function remaches(p: Pincel, x1: number, y1: number, x2: number, y2: number, paso: number): void {
  const n = Math.floor(Math.hypot(x2 - x1, y2 - y1) / paso);
  for (let i = 0; i <= n; i++) {
    remache(p, x1 + ((x2 - x1) * i) / n, y1 + ((y2 - y1) * i) / n);
  }
}

function aranazos(p: Pincel, cuantos: number): void {
  for (let i = 0; i < cuantos; i++) {
    const x = p.azar() * T;
    const y = p.azar() * T;
    const largo = 4 + p.azar() ** 2 * 50;
    const angulo = p.azar() * Math.PI;
    const fin = [x + Math.cos(angulo) * largo, y + Math.sin(angulo) * largo];
    p.color.strokeStyle = `rgba(200,204,214,${0.04 + p.azar() * 0.14})`;
    p.color.lineWidth = 0.5 + p.azar();
    p.color.beginPath();
    p.color.moveTo(x, y);
    p.color.lineTo(fin[0], fin[1]);
    p.color.stroke();
    p.relieve.strokeStyle = 'rgba(60,60,60,0.5)';
    p.relieve.lineWidth = p.color.lineWidth;
    p.relieve.beginPath();
    p.relieve.moveTo(x, y);
    p.relieve.lineTo(fin[0], fin[1]);
    p.relieve.stroke();
  }
}

function manchas(p: Pincel, cuantas: number, rgb: string, opacidad: number, tamano: number): void {
  for (let i = 0; i < cuantas; i++) {
    const x = p.azar() * T;
    const y = p.azar() * T;
    const r = tamano * (0.4 + p.azar());
    const g = p.color.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(${rgb},${opacidad})`);
    g.addColorStop(1, `rgba(${rgb},0)`);
    p.color.fillStyle = g;
    p.color.fillRect(x - r, y - r, 2 * r, 2 * r);
  }
}

function grietas(p: Pincel, cuantas: number, largo: number): void {
  for (let i = 0; i < cuantas; i++) {
    let x = p.azar() * T;
    let y = p.azar() * T;
    let angulo = p.azar() * Math.PI * 2;
    const trazo: [number, number][] = [[x, y]];
    for (let paso = 0; paso < largo; paso++) {
      angulo += (p.azar() - 0.5) * 1.1;
      x += Math.cos(angulo) * 6;
      y += Math.sin(angulo) * 6;
      trazo.push([x, y]);
    }
    for (const [ctx, estilo, ancho] of [
      [p.color, 'rgba(10,8,6,0.7)', 1.6],
      [p.relieve, '#303030', 2],
    ] as const) {
      ctx.strokeStyle = estilo;
      ctx.lineWidth = ancho;
      ctx.beginPath();
      trazo.forEach(([tx, ty], k) => (k ? ctx.lineTo(tx, ty) : ctx.moveTo(tx, ty)));
      ctx.stroke();
    }
  }
}

// --- surfaces ------------------------------------------------------------------------------------

/** Worn tread-plate deck of the war table, with an engraved ring, seams and rivets. */
export function metal(): Superficie {
  return superficie(
    11,
    { base: '#2c2e34', suciedad: 0.9, relieve: 30, rugosidad: [0.35, 0.8] },
    (p) => {
      // Diamond tread: raised lozenges alternating in direction
      for (let y = 0; y < T; y += 16) {
        for (let x = 0; x < T; x += 16) {
          const giro = ((x + y) / 16) % 2 ? Math.PI / 4 : -Math.PI / 4;
          for (const [ctx, estilo] of [
            [p.color, 'rgba(255,255,255,0.05)'],
            [p.relieve, 'rgba(255,255,255,0.35)'],
          ] as const) {
            ctx.fillStyle = estilo;
            ctx.beginPath();
            ctx.ellipse(x + 8, y + 8, 5, 1.4, giro, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }
      costura(p, 0, T * 0.31, T, T * 0.33);
      costura(p, T * 0.64, 0, T * 0.62, T);
      remaches(p, 10, T * 0.31 + 9, T - 10, T * 0.33 + 9, 32);
      remaches(p, T * 0.64 + 9, 10, T * 0.62 + 9, T - 10, 32);
      // Engraved ring that frames the hex top
      for (const [ctx, estilo] of [
        [p.color, 'rgba(0,0,0,0.55)'],
        [p.relieve, '#3a3a3a'],
      ] as const) {
        ctx.strokeStyle = estilo;
        ctx.lineWidth = 4;
        ctx.beginPath();
        ctx.arc(T / 2, T / 2, T * 0.43, 0, Math.PI * 2);
        ctx.stroke();
      }
      for (let i = 0; i < 18; i++) {
        const a = (i / 18) * Math.PI * 2;
        remache(p, T / 2 + Math.cos(a) * T * 0.4, T / 2 + Math.sin(a) * T * 0.4, 3.5);
      }
      manchas(p, 9, '115,58,24', 0.32, 60);
      manchas(p, 6, '0,0,0', 0.4, 45);
      aranazos(p, 280);
    },
  );
}

/** Scorched rubble-strewn ground under the ruins. */
export function tierra(): Superficie {
  return superficie(
    23,
    { base: '#2f2a23', suciedad: 1.2, relieve: 70, rugosidad: [0.75, 0.98] },
    (p) => {
      for (let i = 0; i < 420; i++) {
        const x = p.azar() * T;
        const y = p.azar() * T;
        const rx = 2 + p.azar() ** 2 * 9;
        const ry = rx * (0.5 + p.azar() * 0.5);
        const giro = p.azar() * Math.PI;
        const luz = 14 + p.azar() * 14;
        p.color.fillStyle = `hsl(32, ${6 + p.azar() * 10}%, ${luz}%)`;
        p.color.beginPath();
        p.color.ellipse(x, y, rx, ry, giro, 0, Math.PI * 2);
        p.color.fill();
        const alto = p.relieve.createRadialGradient(x, y, 0, x, y, rx);
        alto.addColorStop(0, '#e0e0e0');
        alto.addColorStop(1, '#808080');
        p.relieve.fillStyle = alto;
        p.relieve.beginPath();
        p.relieve.ellipse(x, y, rx, ry, giro, 0, Math.PI * 2);
        p.relieve.fill();
      }
      manchas(p, 10, '0,0,0', 0.5, 70);
      grietas(p, 6, 30);
    },
  );
}

/** Cracked masonry of the broken walls. */
export function piedra(): Superficie {
  return superficie(
    37,
    { base: '#6c6454', suciedad: 0.8, relieve: 60, rugosidad: [0.7, 0.95] },
    (p) => {
      const hilada = T / 4;
      for (let fila = 0; fila < 4; fila++) {
        const y = fila * hilada;
        costura(p, 0, y, T, y);
        const desfase = fila % 2 ? T / 6 : 0;
        for (let x = desfase; x < T; x += T / 3) {
          costura(p, x, y, x, y + hilada);
        }
      }
      manchas(p, 40, '220,210,190', 0.18, 14);
      manchas(p, 8, '20,16,12', 0.45, 60);
      grietas(p, 8, 25);
    },
  );
}

/** Armoured bulkhead plating for the wall columns; one face, tiled around the column. */
export function blindaje(): Superficie {
  const s = superficie(
    53,
    { base: '#35373f', suciedad: 0.7, relieve: 35, rugosidad: [0.3, 0.7] },
    (p) => {
      costura(p, 1, 0, 1, T);
      for (const y of [T * 0.16, T * 0.62]) {
        costura(p, 0, y, T, y);
        remaches(p, 22, y + 12, T - 22, y + 12, 46);
      }
      // Vent grille
      for (let i = 0; i < 6; i++) {
        const y = T * 0.25 + i * 26;
        p.color.fillStyle = 'rgba(0,0,0,0.75)';
        p.color.fillRect(T * 0.2, y, T * 0.6, 10);
        p.color.fillStyle = 'rgba(255,255,255,0.08)';
        p.color.fillRect(T * 0.2, y + 10, T * 0.6, 2);
        p.relieve.fillStyle = '#202020';
        p.relieve.fillRect(T * 0.2, y, T * 0.6, 10);
      }
      // Faded hazard stripes along the foot
      p.color.save();
      p.color.beginPath();
      p.color.rect(0, T * 0.84, T, T * 0.16);
      p.color.clip();
      for (let x = -T; x < T * 2; x += 64) {
        p.color.fillStyle = 'rgba(200,150,40,0.35)';
        p.color.beginPath();
        p.color.moveTo(x, T);
        p.color.lineTo(x + 32, T);
        p.color.lineTo(x + 32 + T * 0.16, T * 0.84);
        p.color.lineTo(x + T * 0.16, T * 0.84);
        p.color.fill();
      }
      p.color.restore();
      // Rust streaks running down from the rivet lines
      for (let i = 0; i < 14; i++) {
        const x = p.azar() * T;
        const y = (p.azar() < 0.5 ? 0.16 : 0.62) * T + 14;
        const g = p.color.createLinearGradient(0, y, 0, y + 60 + p.azar() * 90);
        g.addColorStop(0, 'rgba(120,60,25,0.45)');
        g.addColorStop(1, 'rgba(120,60,25,0)');
        p.color.fillStyle = g;
        p.color.fillRect(x - 3, y, 6 + p.azar() * 6, 150);
      }
      aranazos(p, 160);
    },
  );
  // A hex column has six faces around it
  Object.values(s).forEach((t) => t.repeat.set(6, 1));
  return s;
}
