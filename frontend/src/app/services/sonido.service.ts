import { Injectable, effect, signal } from '@angular/core';

export type Efecto = 'disparo' | 'golpe' | 'victoria' | 'derrota';

const CLAVE = 'tk3-volumen';

/** Battle sound effects synthesised with Web Audio: no audio files to download. */
@Injectable({ providedIn: 'root' })
export class SonidoService {
  /** 0 = muted. Remembered per browser. */
  readonly volumen = signal(leerVolumen());
  private contexto?: AudioContext;

  constructor() {
    effect(() => {
      try {
        localStorage.setItem(CLAVE, String(this.volumen()));
      } catch {
        // Storage blocked: the volume just lasts for this visit
      }
    });
  }

  reproducir(efecto: Efecto): void {
    const volumen = this.volumen();
    if (!volumen || typeof AudioContext === 'undefined') {
      return;
    }
    this.contexto ??= new AudioContext();
    const ctx = this.contexto;
    const ahora = ctx.currentTime;
    const salida = ctx.createGain();
    salida.gain.value = volumen * 0.3;
    salida.connect(ctx.destination);
    switch (efecto) {
      case 'disparo':
        this.ruido(ctx, salida, ahora, 0.12, 1800);
        break;
      case 'golpe':
        this.ruido(ctx, salida, ahora, 0.18, 500);
        this.tono(ctx, salida, ahora, 110, 0.15, 'square');
        break;
      case 'victoria':
        [392, 523, 659, 784].forEach((f, i) =>
          this.tono(ctx, salida, ahora + i * 0.14, f, 0.3, 'triangle'),
        );
        break;
      case 'derrota':
        [330, 262, 196].forEach((f, i) =>
          this.tono(ctx, salida, ahora + i * 0.2, f, 0.4, 'sawtooth'),
        );
        break;
    }
  }

  private tono(
    ctx: AudioContext,
    salida: AudioNode,
    inicio: number,
    frecuencia: number,
    duracion: number,
    forma: OscillatorType,
  ): void {
    const osc = ctx.createOscillator();
    const env = ctx.createGain();
    osc.type = forma;
    osc.frequency.value = frecuencia;
    env.gain.setValueAtTime(0.5, inicio);
    env.gain.exponentialRampToValueAtTime(0.001, inicio + duracion);
    osc.connect(env).connect(salida);
    osc.start(inicio);
    osc.stop(inicio + duracion);
  }

  private ruido(
    ctx: AudioContext,
    salida: AudioNode,
    inicio: number,
    duracion: number,
    corte: number,
  ): void {
    const datos = ctx.createBuffer(1, Math.ceil(ctx.sampleRate * duracion), ctx.sampleRate);
    const canal = datos.getChannelData(0);
    for (let i = 0; i < canal.length; i++) {
      canal[i] = (Math.random() * 2 - 1) * (1 - i / canal.length);
    }
    const fuente = ctx.createBufferSource();
    const filtro = ctx.createBiquadFilter();
    fuente.buffer = datos;
    filtro.type = 'lowpass';
    filtro.frequency.value = corte;
    fuente.connect(filtro).connect(salida);
    fuente.start(inicio);
  }
}

function leerVolumen(): number {
  try {
    const guardado = Number(localStorage.getItem(CLAVE) ?? '0.5');
    return Number.isFinite(guardado) ? Math.min(1, Math.max(0, guardado)) : 0.5;
  } catch {
    return 0.5;
  }
}
