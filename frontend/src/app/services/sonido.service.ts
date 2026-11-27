import { Injectable, effect, signal } from '@angular/core';

export type Efecto =
  | 'seleccion'
  | 'mover'
  | 'disparo'
  | 'golpe'
  | 'dados'
  | 'carga'
  | 'estratagema'
  | 'destruida'
  | 'turno'
  | 'error'
  | 'victoria'
  | 'derrota';

const CLAVE = 'tk3-volumen';
const CLAVE_MUSICA = 'tk3-musica';
/** Seconds of music scheduled ahead of the clock; the scheduler wakes every second. */
const ANTELACION = 2.5;
/** D minor, the plagal way down and back: i - VI - iv - V. */
const ACORDES = [
  [146.83, 174.61, 220.0],
  [116.54, 146.83, 174.61],
  [98.0, 116.54, 146.83],
  [110.0, 138.59, 164.81],
];
const COMPAS = 8;

/** Battle sounds and music synthesised with Web Audio: no audio files to download. */
@Injectable({ providedIn: 'root' })
export class SonidoService {
  /** 0 = muted. Remembered per browser. */
  readonly volumen = signal(leer(CLAVE, 0.5));
  readonly musica = signal(leer(CLAVE_MUSICA, 0.4));
  private contexto?: AudioContext;
  private banda?: { salida: GainNode; parar: () => void };

  constructor() {
    effect(() => guardar(CLAVE, this.volumen()));
    effect(() => {
      const volumen = this.musica();
      guardar(CLAVE_MUSICA, volumen);
      if (this.banda && this.contexto) {
        this.banda.salida.gain.setTargetAtTime(volumen * 0.22, this.contexto.currentTime, 0.3);
      }
    });
  }

  reproducir(efecto: Efecto): void {
    const volumen = this.volumen();
    const ctx = this.ctx();
    if (!volumen || !ctx) {
      return;
    }
    const t = ctx.currentTime;
    const salida = ctx.createGain();
    salida.gain.value = volumen * 0.3;
    salida.connect(ctx.destination);
    switch (efecto) {
      case 'seleccion':
        this.tono(ctx, salida, t, 880, 0.07, 'sine', 1320);
        this.tono(ctx, salida, t + 0.05, 1760, 0.05, 'sine');
        break;
      case 'mover':
        // Servos whirring up, then the stomp of the landing
        this.tono(ctx, salida, t, 110, 0.32, 'sawtooth', 220, 0.18);
        this.ruido(ctx, salida, t + 0.3, 0.16, 300);
        this.tono(ctx, salida, t + 0.3, 90, 0.18, 'sine', 45);
        break;
      case 'disparo':
        this.ruido(ctx, salida, t, 0.08, 4000);
        this.ruido(ctx, salida, t + 0.02, 0.35, 700);
        this.tono(ctx, salida, t, 160, 0.25, 'sine', 50);
        break;
      case 'golpe':
        this.ruido(ctx, salida, t, 0.18, 500);
        this.tono(ctx, salida, t, 110, 0.15, 'square');
        // Steel on steel
        this.tono(ctx, salida, t + 0.02, 640, 0.3, 'triangle', 600, 0.25);
        this.tono(ctx, salida, t + 0.02, 1013, 0.25, 'triangle', 980, 0.15);
        break;
      case 'dados':
        // A handful of dice rattling on the table: short knocks that slow down
        [0, 0.05, 0.11, 0.19, 0.3, 0.44].forEach((d, i) => {
          this.ruido(ctx, salida, t + d, 0.035, 2600 - i * 250);
          this.tono(ctx, salida, t + d, 420 + ((i * 137) % 260), 0.04, 'triangle', 300, 0.25);
        });
        break;
      case 'carga':
        // A battle cry and the thunder of the charge
        this.tono(ctx, salida, t, 196, 0.5, 'sawtooth', 294, 0.3, 0.08);
        this.ruido(ctx, salida, t + 0.1, 0.6, 400, 150);
        this.tono(ctx, salida, t + 0.1, 70, 0.5, 'sine', 40);
        break;
      case 'estratagema':
        // Vox chirp of an order from command
        this.tono(ctx, salida, t, 1200, 0.08, 'square', 1600, 0.15);
        this.tono(ctx, salida, t + 0.1, 1600, 0.12, 'square', 900, 0.15);
        this.ruido(ctx, salida, t, 0.25, 3000, 1500);
        break;
      case 'destruida':
        this.ruido(ctx, salida, t, 1.1, 900, 120);
        this.tono(ctx, salida, t, 90, 0.9, 'sine', 28);
        this.ruido(ctx, salida, t + 0.18, 0.5, 2500, 400);
        break;
      case 'turno':
        // War horn: a low open fifth swelling in
        [73.42, 110.0, 146.83].forEach((f) =>
          this.tono(ctx, salida, t, f, 1.3, 'sawtooth', f, 0.12, 0.25),
        );
        break;
      case 'error':
        this.tono(ctx, salida, t, 220, 0.12, 'square');
        this.tono(ctx, salida, t + 0.14, 165, 0.18, 'square');
        break;
      case 'victoria':
        [392, 523, 659, 784].forEach((f, i) =>
          this.tono(ctx, salida, t + i * 0.14, f, 0.3, 'triangle'),
        );
        break;
      case 'derrota':
        [330, 262, 196].forEach((f, i) => this.tono(ctx, salida, t + i * 0.2, f, 0.4, 'sawtooth'));
        break;
    }
  }

  /**
   * Dark ambient score for the war table: a droning organ, slow choir chords in D minor, war
   * drums and a distant bell. It starts silent until the browser lets sound play (first click).
   */
  iniciarMusica(): void {
    const ctx = this.ctx();
    if (!ctx || this.banda) {
      return;
    }
    const salida = ctx.createGain();
    salida.gain.value = 0;
    salida.gain.setTargetAtTime(this.musica() * 0.22, ctx.currentTime, 1.5);
    salida.connect(ctx.destination);
    const sala = ctx.createConvolver();
    sala.buffer = this.reverberacion(ctx, 3.5);
    const humedo = ctx.createGain();
    humedo.gain.value = 0.7;
    sala.connect(humedo).connect(salida);

    // Organ drone: detuned low saws through a slowly breathing filter
    const filtro = ctx.createBiquadFilter();
    filtro.type = 'lowpass';
    filtro.frequency.value = 260;
    const respiracion = ctx.createOscillator();
    const profundidad = ctx.createGain();
    respiracion.frequency.value = 0.06;
    profundidad.gain.value = 120;
    respiracion.connect(profundidad).connect(filtro.frequency);
    const zumbido = ctx.createGain();
    zumbido.gain.value = 0.32;
    filtro.connect(zumbido);
    zumbido.connect(salida);
    zumbido.connect(sala);
    const fuentes: OscillatorNode[] = [respiracion];
    for (const f of [36.71, 36.95, 73.42]) {
      const o = ctx.createOscillator();
      o.type = 'sawtooth';
      o.frequency.value = f;
      o.connect(filtro);
      fuentes.push(o);
    }
    fuentes.forEach((o) => o.start());

    let siguiente = ctx.currentTime + 0.5;
    let compas = 0;
    const programar = () => {
      while (siguiente < ctx.currentTime + ANTELACION) {
        const acorde = ACORDES[compas % ACORDES.length];
        acorde.forEach((f) => {
          this.voz(ctx, sala, siguiente, f, COMPAS, 0.05);
          this.voz(ctx, sala, siguiente, f * 2.003, COMPAS, 0.02);
        });
        // Drums: two heavy beats, then a rolling pair before the next chord
        for (const [paso, fuerza] of [
          [0, 1],
          [2, 0.6],
          [5.5, 0.5],
          [6, 0.8],
        ]) {
          this.tambor(ctx, salida, siguiente + paso, fuerza);
        }
        if (compas % 2 === 1) {
          this.campana(ctx, sala, siguiente + 4, compas % 4 === 1 ? 587.33 : 440);
        }
        siguiente += COMPAS;
        compas++;
      }
    };
    programar();
    const reloj = setInterval(programar, 1000);
    this.banda = {
      salida,
      parar: () => {
        clearInterval(reloj);
        const t = ctx.currentTime;
        salida.gain.cancelScheduledValues(t);
        salida.gain.setTargetAtTime(0, t, 0.4);
        fuentes.forEach((o) => o.stop(t + 2));
        setTimeout(() => salida.disconnect(), 2500);
      },
    };
  }

  detenerMusica(): void {
    this.banda?.parar();
    this.banda = undefined;
  }

  /** Shared audio context, resumed on the first click if the browser started it suspended. */
  private ctx(): AudioContext | null {
    if (typeof AudioContext === 'undefined') {
      return null;
    }
    if (!this.contexto) {
      const ctx = new AudioContext();
      this.contexto = ctx;
      if (ctx.state === 'suspended') {
        const reanudar = () => ctx.resume();
        document.addEventListener('pointerdown', reanudar, { once: true });
        document.addEventListener('keydown', reanudar, { once: true });
      }
    }
    return this.contexto;
  }

  /** Oscillator with a pitch glide and an attack/decay envelope. */
  private tono(
    ctx: AudioContext,
    salida: AudioNode,
    inicio: number,
    frecuencia: number,
    duracion: number,
    forma: OscillatorType,
    hasta = frecuencia,
    nivel = 0.5,
    ataque = 0,
  ): void {
    const osc = ctx.createOscillator();
    const env = ctx.createGain();
    osc.type = forma;
    osc.frequency.setValueAtTime(frecuencia, inicio);
    if (hasta !== frecuencia) {
      osc.frequency.exponentialRampToValueAtTime(hasta, inicio + duracion);
    }
    env.gain.setValueAtTime(ataque ? 0.001 : nivel, inicio);
    if (ataque) {
      env.gain.exponentialRampToValueAtTime(nivel, inicio + ataque);
    }
    env.gain.exponentialRampToValueAtTime(0.001, inicio + duracion);
    osc.connect(env).connect(salida);
    osc.start(inicio);
    osc.stop(inicio + duracion);
  }

  /** Burst of noise through a low-pass filter that can sweep down. */
  private ruido(
    ctx: AudioContext,
    salida: AudioNode,
    inicio: number,
    duracion: number,
    corte: number,
    corteFinal = corte,
  ): void {
    const fuente = ctx.createBufferSource();
    fuente.buffer = this.blanco(ctx, duracion);
    const filtro = ctx.createBiquadFilter();
    filtro.type = 'lowpass';
    filtro.frequency.setValueAtTime(corte, inicio);
    if (corteFinal !== corte) {
      filtro.frequency.exponentialRampToValueAtTime(corteFinal, inicio + duracion);
    }
    fuente.connect(filtro).connect(salida);
    fuente.start(inicio);
  }

  /** One choir voice: a soft triangle that swells and fades over the chord. */
  private voz(
    ctx: AudioContext,
    salida: AudioNode,
    inicio: number,
    f: number,
    dura: number,
    nivel: number,
  ): void {
    const osc = ctx.createOscillator();
    const env = ctx.createGain();
    osc.type = 'triangle';
    osc.frequency.value = f;
    osc.detune.value = (Math.random() - 0.5) * 12;
    env.gain.setValueAtTime(0, inicio);
    env.gain.linearRampToValueAtTime(nivel, inicio + dura * 0.35);
    env.gain.linearRampToValueAtTime(0, inicio + dura * 1.1);
    osc.connect(env).connect(salida);
    osc.start(inicio);
    osc.stop(inicio + dura * 1.15);
  }

  private tambor(ctx: AudioContext, salida: AudioNode, inicio: number, fuerza: number): void {
    this.tono(ctx, salida, inicio, 75, 0.7, 'sine', 38, 0.9 * fuerza);
    this.ruido(ctx, salida, inicio, 0.12, 900, 200);
  }

  /** Inharmonic partials of a big bell, left to ring in the hall. */
  private campana(ctx: AudioContext, salida: AudioNode, inicio: number, f: number): void {
    [1, 2.4, 2.98, 4.2].forEach((p, i) =>
      this.tono(ctx, salida, inicio, f * p, 4 - i * 0.7, 'sine', f * p, 0.06 / (i + 1)),
    );
  }

  private blanco(ctx: AudioContext, duracion: number): AudioBuffer {
    const datos = ctx.createBuffer(1, Math.ceil(ctx.sampleRate * duracion), ctx.sampleRate);
    const canal = datos.getChannelData(0);
    for (let i = 0; i < canal.length; i++) {
      canal[i] = (Math.random() * 2 - 1) * (1 - i / canal.length);
    }
    return datos;
  }

  /** Impulse response of a stone hall: stereo noise decaying over `segundos`. */
  private reverberacion(ctx: AudioContext, segundos: number): AudioBuffer {
    const largo = Math.ceil(ctx.sampleRate * segundos);
    const impulso = ctx.createBuffer(2, largo, ctx.sampleRate);
    for (let c = 0; c < 2; c++) {
      const canal = impulso.getChannelData(c);
      for (let i = 0; i < largo; i++) {
        canal[i] = (Math.random() * 2 - 1) * (1 - i / largo) ** 3;
      }
    }
    return impulso;
  }
}

function leer(clave: string, defecto: number): number {
  try {
    const guardado = Number(localStorage.getItem(clave) ?? defecto);
    return Number.isFinite(guardado) ? Math.min(1, Math.max(0, guardado)) : defecto;
  } catch {
    return defecto;
  }
}

function guardar(clave: string, valor: number): void {
  try {
    localStorage.setItem(clave, String(valor));
  } catch {
    // Storage blocked: the volume just lasts for this visit
  }
}
