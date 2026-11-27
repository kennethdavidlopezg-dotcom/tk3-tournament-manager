import {
  Component,
  OnDestroy,
  ElementRef,
  afterNextRender,
  computed,
  effect,
  inject,
  input,
  output,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { SonidoService } from '../../services/sonido.service';
import { EtapaDados, Resultado } from './bandeja-dados';

type Fase = 'esperando' | 'volando' | 'asentando' | 'mostrando' | 'fin';

/** Value on each face, in BoxGeometry's face order (+x, -x, +y, -y, +z, -z): opposites add to 7. */
const CARAS = [2, 5, 1, 6, 3, 4];
const NORMALES = [
  new THREE.Vector3(1, 0, 0),
  new THREE.Vector3(-1, 0, 0),
  new THREE.Vector3(0, 1, 0),
  new THREE.Vector3(0, -1, 0),
  new THREE.Vector3(0, 0, 1),
  new THREE.Vector3(0, 0, -1),
];
const ARRIBA = new THREE.Vector3(0, 1, 0);
const MAX_DADOS = 30;
const LADO = 0.9;
/** Half width and half depth of the tray floor. */
const MEDIO_X = 5.6;
const MEDIO_Z = 3.1;
const GRAVEDAD = 32;
const MARFIL = new THREE.Color(0xf1e8d2);
const TINTES: Record<Resultado, { color: number; brillo: number }> = {
  exito: { color: 0xb9f0a0, brillo: 0x0d2a08 },
  critico: { color: 0xffd25a, brillo: 0x5a3c00 },
  fallo: { color: 0x5c5850, brillo: 0x000000 },
};

interface Dado {
  malla: THREE.Mesh;
  materiales: THREE.MeshStandardMaterial[];
  vel: THREE.Vector3;
  giro: THREE.Vector3;
  desde: THREE.Vector3;
  desdeQ: THREE.Quaternion;
  hasta: THREE.Vector3;
  hastaQ: THREE.Quaternion;
}

/**
 * The player's dice cup: drag and release (or press Space) to throw. The throw's motion and timing
 * become the entropy the server mixes into the roll, so the result truly comes from this throw.
 * The dice tumble while the server answers, then land on the rolled faces, step by step (hit,
 * wound, save...), tinted by result. Click to skip.
 */
@Component({
  selector: 'app-cubilete',
  templateUrl: './cubilete.html',
  styleUrl: './cubilete.scss',
  host: {
    tabindex: '0',
    '(keydown)': 'tecla($event)',
  },
})
export class Cubilete implements OnDestroy {
  private readonly sonido = inject(SonidoService);
  private readonly anfitrion = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly lienzo = viewChild.required<ElementRef<HTMLDivElement>>('lienzo');

  /** What is being rolled, shown while waiting for the throw. */
  readonly orden = input('');
  /** Dice to throw before the server says how many there are. */
  readonly previstos = input(6);
  /** The rolled dice, step by step, once the server answers. */
  readonly etapas = input<EtapaDados[] | null>(null);

  readonly lanzar = output<string>();
  readonly cancelar = output<void>();
  readonly terminado = output<void>();

  protected readonly fase = signal<Fase>('esperando');
  protected readonly indice = signal(0);
  protected readonly etapa = computed(() => this.etapas()?.[this.indice()] ?? null);
  protected readonly sinWebgl = signal(false);

  private renderer?: THREE.WebGLRenderer;
  private escena?: THREE.Scene;
  private camara?: THREE.PerspectiveCamera;
  private geometria?: THREE.BufferGeometry;
  private texturas: THREE.CanvasTexture[] = [];
  private dados: Dado[] = [];
  private cuadro = 0;
  private observador?: ResizeObserver;
  private ultimo = 0;
  private inicioFase = 0;
  private puntos: { x: number; y: number; t: number }[] = [];
  private readonly suave = matchMedia('(prefers-reduced-motion: reduce)').matches;

  constructor() {
    afterNextRender(() => {
      this.anfitrion.nativeElement.focus();
      try {
        this.montar();
      } catch {
        this.sinWebgl.set(true);
      }
    });
    effect(() => {
      const etapas = this.etapas();
      if (etapas && untracked(() => this.sinWebgl())) {
        untracked(() => this.terminar());
      }
    });
  }

  ngOnDestroy(): void {
    cancelAnimationFrame(this.cuadro);
    this.observador?.disconnect();
    this.geometria?.dispose();
    this.texturas.forEach((t) => t.dispose());
    this.dados.forEach((d) => d.materiales.forEach((m) => m.dispose()));
    this.escena?.traverse((o) => {
      if (o instanceof THREE.Mesh && !Array.isArray(o.material)) {
        o.geometry.dispose();
        (o.material as THREE.Material).dispose();
      }
    });
    this.renderer?.dispose();
  }

  // --- input -------------------------------------------------------------------------------------

  protected empezarGesto(evento: PointerEvent): void {
    if (this.fase() !== 'esperando') {
      // Impatient: straight to the results
      if (this.etapas()) {
        this.terminar();
      }
      return;
    }
    (evento.target as HTMLElement).setPointerCapture?.(evento.pointerId);
    this.puntos = [{ x: evento.clientX, y: evento.clientY, t: evento.timeStamp }];
  }

  protected moverGesto(evento: PointerEvent): void {
    if (this.puntos.length) {
      this.puntos.push({ x: evento.clientX, y: evento.clientY, t: evento.timeStamp });
    }
  }

  protected soltarGesto(evento: PointerEvent): void {
    if (!this.puntos.length || this.fase() !== 'esperando') {
      return;
    }
    this.puntos.push({ x: evento.clientX, y: evento.clientY, t: evento.timeStamp });
    const final = this.puntos.at(-1)!;
    const tramo = this.puntos.filter((p) => final.t - p.t <= 120);
    const inicio = tramo[0];
    const dt = Math.max(16, final.t - inicio.t);
    this.lanzarDados((final.x - inicio.x) / dt, (final.y - inicio.y) / dt);
  }

  protected tecla(evento: KeyboardEvent): void {
    if (evento.key === 'Escape' && this.fase() === 'esperando') {
      this.cancelar.emit();
    } else if ((evento.key === ' ' || evento.key === 'Enter') && this.fase() === 'esperando') {
      evento.preventDefault();
      this.puntos = [{ x: 0, y: 0, t: evento.timeStamp }];
      this.lanzarDados(0, -1);
    }
  }

  protected lanzarSinAnimacion(): void {
    this.puntos = [{ x: 0, y: 0, t: performance.now() }];
    this.lanzarDados(0, -1);
  }

  /** Throw with the gesture's velocity (screen px/ms) and send its entropy to the server. */
  private lanzarDados(vx: number, vy: number): void {
    this.lanzar.emit(entropia(this.puntos));
    this.puntos = [];
    this.sonido.reproducir('dados');
    this.volar(this.previstos(), vx, vy);
  }

  private terminar(): void {
    if (this.fase() !== 'fin') {
      this.fase.set('fin');
      this.terminado.emit();
    }
  }

  // --- scene -------------------------------------------------------------------------------------

  private montar(): void {
    const host = this.lienzo().nativeElement;
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    host.appendChild(this.renderer.domElement);

    this.escena = new THREE.Scene();
    this.camara = new THREE.PerspectiveCamera(36, 1, 0.1, 100);
    this.camara.position.set(0, 12, 7.2);
    this.camara.lookAt(0, 0, 0.4);

    this.escena.add(new THREE.HemisphereLight(0xfff2dc, 0x1a1610, 1.3));
    const sol = new THREE.DirectionalLight(0xffffff, 2.2);
    sol.position.set(4, 11, 5);
    sol.castShadow = true;
    sol.shadow.mapSize.set(1024, 1024);
    Object.assign(sol.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8 });
    this.escena.add(sol);

    // Felt tray with a brass rim
    const fieltro = new THREE.Mesh(
      new THREE.PlaneGeometry(MEDIO_X * 2 + 0.8, MEDIO_Z * 2 + 0.8),
      new THREE.MeshStandardMaterial({ color: 0x23301f, roughness: 1 }),
    );
    fieltro.rotation.x = -Math.PI / 2;
    fieltro.receiveShadow = true;
    this.escena.add(fieltro);
    const laton = new THREE.MeshStandardMaterial({
      color: 0xb08a3e,
      metalness: 0.8,
      roughness: 0.35,
    });
    for (const [x, z, ancho, fondo] of [
      [0, -(MEDIO_Z + 0.5), MEDIO_X * 2 + 1.2, 0.2],
      [0, MEDIO_Z + 0.5, MEDIO_X * 2 + 1.2, 0.2],
      [-(MEDIO_X + 0.5), 0, 0.2, MEDIO_Z * 2 + 1.2],
      [MEDIO_X + 0.5, 0, 0.2, MEDIO_Z * 2 + 1.2],
    ]) {
      const borde = new THREE.Mesh(new THREE.BoxGeometry(ancho, 0.5, fondo), laton.clone());
      borde.position.set(x, 0.25, z);
      borde.castShadow = true;
      this.escena.add(borde);
    }
    laton.dispose();

    this.geometria = new RoundedBoxGeometry(LADO, LADO, LADO, 4, 0.12);
    this.texturas = CARAS.map(cara);

    this.observador = new ResizeObserver(() => this.ajustar());
    this.observador.observe(host);
    this.ajustar();
    // Three dice wait in the hand
    this.prepararMano();
    this.ultimo = performance.now();
    // One clock for everything: frame timestamps may run on another timeline than performance.now()
    const bucle = () => {
      this.cuadro = requestAnimationFrame(bucle);
      this.animar(performance.now());
    };
    this.cuadro = requestAnimationFrame(bucle);
  }

  private ajustar(): void {
    const host = this.lienzo().nativeElement;
    const ancho = host.clientWidth || 1;
    const alto = host.clientHeight || 1;
    this.renderer!.setSize(ancho, alto);
    this.camara!.aspect = ancho / alto;
    // Keep the whole tray in view on narrow screens
    this.camara!.position.set(0, 12 / Math.min(1, this.camara!.aspect / 1.7), 7.2);
    this.camara!.lookAt(0, 0, 0.4);
    this.camara!.updateProjectionMatrix();
  }

  private dadosEnMesa(cuantos: number): void {
    while (this.dados.length < cuantos) {
      const materiales = this.texturas.map(
        (map) => new THREE.MeshStandardMaterial({ map, roughness: 0.4, metalness: 0.05 }),
      );
      const malla = new THREE.Mesh(this.geometria, materiales);
      malla.castShadow = true;
      this.escena!.add(malla);
      this.dados.push({
        malla,
        materiales,
        vel: new THREE.Vector3(),
        giro: new THREE.Vector3(),
        desde: new THREE.Vector3(),
        desdeQ: new THREE.Quaternion(),
        hasta: new THREE.Vector3(),
        hastaQ: new THREE.Quaternion(),
      });
    }
    this.dados.forEach((d, i) => {
      d.malla.visible = i < cuantos;
      d.materiales.forEach((m) => {
        m.color.copy(MARFIL);
        m.emissive.setHex(0);
      });
    });
  }

  private prepararMano(): void {
    this.dadosEnMesa(3);
    this.dados.slice(0, 3).forEach((d, i) => {
      d.malla.position.set((i - 1) * 1.1, LADO / 2, MEDIO_Z - 0.4);
      d.malla.quaternion.setFromEuler(new THREE.Euler(i, i * 2, 0));
    });
  }

  /** Dice leave the near edge with the gesture's push (dragging up sends them away). */
  private volar(cuantos: number, vx: number, vy: number): void {
    const n = Math.max(1, Math.min(MAX_DADOS, cuantos));
    this.dadosEnMesa(n);
    const empuje = Math.min(3, Math.hypot(vx, vy)) || 1;
    const direccion = new THREE.Vector2(vx, vy).normalize();
    if (!Number.isFinite(direccion.x) || direccion.lengthSq() < 0.5) {
      direccion.set(Math.random() - 0.5, -1).normalize();
    }
    this.dados.slice(0, n).forEach((d, i) => {
      d.malla.position.set(
        (i % 6) * 0.5 - 1.25 + Math.random() * 0.3,
        1.5 + Math.random(),
        MEDIO_Z - 0.4,
      );
      d.vel.set(
        direccion.x * (5 + empuje * 3) + (Math.random() - 0.5) * 4,
        4 + Math.random() * 3,
        Math.min(-4, direccion.y * (6 + empuje * 4)) + (Math.random() - 0.5) * 3,
      );
      d.giro.set(
        (Math.random() - 0.5) * 30,
        (Math.random() - 0.5) * 30,
        (Math.random() - 0.5) * 30,
      );
      d.malla.quaternion.random();
    });
    this.fase.set('volando');
    this.inicioFase = performance.now();
  }

  /** Bring the dice of a step to their slots, the rolled face up. */
  private asentar(indice: number): void {
    const etapa = this.etapas()![indice];
    const n = Math.min(MAX_DADOS, etapa.dados.length);
    const visibles = this.dados.filter((d) => d.malla.visible).length;
    this.dadosEnMesa(n);
    const huecos = huecosEnMesa(n);
    this.dados.slice(0, n).forEach((d, i) => {
      if (i >= visibles) {
        d.malla.position.set((Math.random() - 0.5) * 4, 3, MEDIO_Z);
        d.malla.quaternion.random();
      }
      d.desde.copy(d.malla.position);
      d.desdeQ.copy(d.malla.quaternion);
      d.hasta.copy(huecos[i]);
      const normal = NORMALES[CARAS.indexOf(etapa.dados[i].valor)];
      const alinear = new THREE.Quaternion().setFromUnitVectors(normal, ARRIBA);
      const girar = new THREE.Quaternion().setFromAxisAngle(ARRIBA, (Math.random() - 0.5) * 0.6);
      d.hastaQ.copy(girar.multiply(alinear));
    });
    this.indice.set(indice);
    this.fase.set('asentando');
    this.inicioFase = performance.now();
  }

  private animar(ahora: number): void {
    const dt = Math.min(0.05, (ahora - this.ultimo) / 1000);
    this.ultimo = ahora;
    const t = (ahora - this.inicioFase) / 1000;
    const etapas = this.etapas();
    const vuelo = this.suave ? 0.1 : 0.65;
    const asiento = this.suave ? 0.05 : 0.7;
    const pausa = 1.2;
    switch (this.fase()) {
      case 'esperando':
        // The dice wait in the hand, rocking a little
        this.dados.slice(0, 3).forEach((d, i) => {
          d.malla.position.y = LADO / 2 + Math.abs(Math.sin(ahora / 300 + i)) * 0.15;
          d.malla.rotateY(dt * 0.8);
        });
        break;
      case 'volando':
        this.fisica(dt);
        if (etapas && t >= vuelo) {
          if (etapas.length) {
            this.asentar(this.indice());
          } else {
            this.terminar();
          }
        }
        break;
      case 'asentando': {
        const s = Math.min(1, t / asiento);
        const e = 1 - (1 - s) ** 3;
        for (const d of this.dados.filter((x) => x.malla.visible)) {
          d.malla.position.lerpVectors(d.desde, d.hasta, e);
          d.malla.position.y += Math.sin(Math.PI * Math.min(1, s * 1.4)) * 0.9 * (1 - s);
          d.malla.quaternion.slerpQuaternions(d.desdeQ, d.hastaQ, e);
        }
        if (s >= 1) {
          this.colorear();
          this.fase.set('mostrando');
          this.inicioFase = ahora;
        }
        break;
      }
      case 'mostrando':
        if (t >= pausa) {
          const siguiente = this.indice() + 1;
          if (etapas && siguiente < etapas.length) {
            // The next step is thrown on its own: hits are done, now the wounds...
            this.indice.set(siguiente);
            this.sonido.reproducir('dados');
            this.volar(etapas[siguiente].dados.length, (Math.random() - 0.5) * 0.6, -1);
          } else {
            this.terminar();
          }
        }
        break;
    }
    this.renderer!.render(this.escena!, this.camara!);
  }

  /** Bouncing dice inside the tray while the result is on its way. */
  private fisica(dt: number): void {
    const eje = new THREE.Vector3();
    const paso = new THREE.Quaternion();
    for (const d of this.dados.filter((x) => x.malla.visible)) {
      const p = d.malla.position;
      d.vel.y -= GRAVEDAD * dt;
      p.addScaledVector(d.vel, dt);
      if (p.y < LADO / 2) {
        p.y = LADO / 2;
        d.vel.y = Math.abs(d.vel.y) * 0.45;
        d.vel.x *= 0.78;
        d.vel.z *= 0.78;
        d.giro.multiplyScalar(0.7);
      }
      for (const [eje2, limite] of [
        ['x', MEDIO_X],
        ['z', MEDIO_Z],
      ] as const) {
        if (Math.abs(p[eje2]) > limite) {
          p[eje2] = Math.sign(p[eje2]) * limite;
          d.vel[eje2] *= -0.6;
        }
      }
      const velocidad = d.giro.length();
      if (velocidad > 0.01) {
        eje.copy(d.giro).divideScalar(velocidad);
        paso.setFromAxisAngle(eje, velocidad * dt);
        d.malla.quaternion.premultiply(paso);
      }
      d.giro.multiplyScalar(0.99);
    }
  }

  /** Hits glow green, criticals gold, misses go grey. */
  private colorear(): void {
    const etapa = this.etapa();
    if (!etapa) {
      return;
    }
    this.dados.forEach((d, i) => {
      const resultado = etapa.dados[i]?.resultado;
      if (d.malla.visible && resultado) {
        const tinte = TINTES[resultado];
        d.materiales.forEach((m) => {
          m.color.setHex(tinte.color);
          m.emissive.setHex(tinte.brillo);
        });
      }
    });
  }
}

/** Resting slots for n dice, in rows centred on the tray. */
function huecosEnMesa(n: number): THREE.Vector3[] {
  const columnas = Math.min(n, Math.max(1, Math.ceil(Math.sqrt(n * 2.2))));
  const filas = Math.ceil(n / columnas);
  const paso = 1.15;
  return Array.from({ length: n }, (_, i) => {
    const fila = Math.floor(i / columnas);
    const enFila = Math.min(columnas, n - fila * columnas);
    return new THREE.Vector3(
      ((i % columnas) - (enFila - 1) / 2) * paso,
      LADO / 2,
      (fila - (filas - 1) / 2) * paso,
    );
  });
}

/** Face texture: ivory with dark pips (the one in red). */
function cara(valor: number): THREE.CanvasTexture {
  const lienzo = document.createElement('canvas');
  lienzo.width = lienzo.height = 128;
  const ctx = lienzo.getContext('2d')!;
  ctx.fillStyle = '#f3ead6';
  ctx.fillRect(0, 0, 128, 128);
  const puntos: Record<number, [number, number][]> = {
    1: [[0.5, 0.5]],
    2: [
      [0.27, 0.27],
      [0.73, 0.73],
    ],
    3: [
      [0.25, 0.25],
      [0.5, 0.5],
      [0.75, 0.75],
    ],
    4: [
      [0.27, 0.27],
      [0.73, 0.27],
      [0.27, 0.73],
      [0.73, 0.73],
    ],
    5: [
      [0.25, 0.25],
      [0.75, 0.25],
      [0.5, 0.5],
      [0.25, 0.75],
      [0.75, 0.75],
    ],
    6: [
      [0.28, 0.22],
      [0.72, 0.22],
      [0.28, 0.5],
      [0.72, 0.5],
      [0.28, 0.78],
      [0.72, 0.78],
    ],
  };
  ctx.fillStyle = valor === 1 ? '#9b1c14' : '#231a14';
  for (const [x, y] of puntos[valor]) {
    ctx.beginPath();
    ctx.arc(x * 128, y * 128, valor === 1 ? 17 : 11, 0, Math.PI * 2);
    ctx.fill();
  }
  const textura = new THREE.CanvasTexture(lienzo);
  textura.colorSpace = THREE.SRGBColorSpace;
  textura.anisotropy = 4;
  return textura;
}

/** The throw as a short code: the gesture's path and timing hashed, plus browser randomness. */
function entropia(puntos: { x: number; y: number; t: number }[]): string {
  let h = 0x811c9dc5;
  for (const p of puntos) {
    for (const n of [p.x, p.y, p.t]) {
      h = Math.imul(h ^ Math.round(n * 1000), 0x01000193) >>> 0;
    }
  }
  const azar = crypto.getRandomValues(new Uint32Array(2));
  return [h, azar[0], azar[1]].map((n) => n.toString(16).padStart(8, '0')).join('');
}
