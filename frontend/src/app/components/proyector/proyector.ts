import {
  Component,
  DestroyRef,
  ElementRef,
  afterNextRender,
  effect,
  inject,
  input,
  viewChild,
} from '@angular/core';
import * as THREE from 'three';
import { Lista } from '../../models/lista';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import {
  MAX_FIGURAS,
  TipoFigura,
  escalaFigura,
  formacion,
  tipoFigura,
} from '../tablero-3d/holograma';

/** One unit of an army as the projector draws it. */
export interface UnidadProyectada {
  nombre: string;
  miniaturas: number;
  heridas: number;
  cantidad: number;
}

/** A saved army, ready for the projector. */
export function deLista(lista: Lista | undefined): UnidadProyectada[] {
  return (lista?.unidades ?? []).map((u) => ({
    nombre: u.nombre,
    miniaturas: u.miniaturas ?? 1,
    heridas: u.heridas ?? 1,
    cantidad: u.cantidad,
  }));
}

// Same hologram as the war table: fresnel rim, moving scan lines and flicker
const VERTICES = /* glsl */ `
  varying vec3 vNormal;
  varying vec3 vVista;
  varying float vAltura;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    vNormal = normalize(normalMatrix * normal);
    vVista = normalize(-mv.xyz);
    vAltura = (modelMatrix * vec4(position, 1.0)).y;
    gl_Position = projectionMatrix * mv;
  }
`;

const FRAGMENTOS = /* glsl */ `
  uniform vec3 color;
  uniform float tiempo;
  uniform float opacidad;
  uniform float realce;
  varying vec3 vNormal;
  varying vec3 vVista;
  varying float vAltura;
  void main() {
    float borde = pow(1.0 - abs(dot(vNormal, vVista)), 2.0);
    float lineas = 0.65 + 0.35 * step(0.5, fract(vAltura * 22.0 - tiempo * 1.2));
    float parpadeo = 0.93 + 0.07 * sin(tiempo * 23.0 + vAltura * 5.0);
    vec3 c = color * (1.0 + realce * 0.6) + borde * 0.5;
    float a = (0.5 + borde * 0.9 + realce * 0.3) * lineas * parpadeo * opacidad;
    gl_FragColor = vec4(c, a);
  }
`;

// The projector's light cone: bright at the lens, fading upwards
const CONO_FRAGMENTOS = /* glsl */ `
  uniform vec3 color;
  varying vec2 vUv;
  void main() {
    gl_FragColor = vec4(color, pow(1.0 - vUv.y, 2.2) * 0.22);
  }
`;
const CONO_VERTICES = /* glsl */ `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

/** Space between unit clusters on the plinth. */
const PASO = 1.25;

/**
 * Holographic projector: an army drawn as the battle's holograms, standing in formation on a
 * brass plinth that turns slowly. Drag to look around. `destacada` brightens one unit and
 * `vistaPrevia` adds a faint ghost of a unit not in the army yet.
 */
@Component({
  selector: 'app-proyector',
  template: `<div class="lienzo" #lienzo></div>`,
  styles: `
    :host {
      display: block;
      position: relative;
      min-height: 16rem;
    }
    .lienzo {
      position: absolute;
      inset: 0;
      cursor: grab;
    }
    .lienzo:active {
      cursor: grabbing;
    }
  `,
})
export class Proyector {
  readonly unidades = input<UnidadProyectada[]>([]);
  readonly destacada = input<number | null>(null);
  readonly vistaPrevia = input<UnidadProyectada | null>(null);
  readonly color = input(0xe8a33c);

  private readonly lienzo = viewChild.required<ElementRef<HTMLDivElement>>('lienzo');
  private readonly tiempo = { value: 0 };
  private readonly geo = {
    cuerpo: new THREE.CapsuleGeometry(0.065, 0.15, 4, 10),
    cabeza: new THREE.SphereGeometry(0.055, 12, 8),
    arma: new THREE.BoxGeometry(0.03, 0.035, 0.2),
    hombrera: new THREE.SphereGeometry(0.04, 8, 6),
    asta: new THREE.CylinderGeometry(0.01, 0.01, 0.62, 6),
    estandarte: new THREE.PlaneGeometry(0.15, 0.13),
    casco: new THREE.BoxGeometry(0.8, 0.28, 1.05),
    torreta: new THREE.CylinderGeometry(0.22, 0.28, 0.2, 8),
    canon: new THREE.BoxGeometry(0.07, 0.07, 0.55),
  };
  private readonly bordes = new Map<THREE.BufferGeometry, THREE.EdgesGeometry>();

  private renderer?: THREE.WebGLRenderer;
  private escena?: THREE.Scene;
  private camara?: THREE.PerspectiveCamera;
  private controles?: OrbitControls;
  private plinto?: THREE.Group;
  private ejercito?: THREE.Group;
  private materiales: THREE.Material[] = [];
  private radio = 2;
  private cuadro = 0;

  constructor() {
    const destroyRef = inject(DestroyRef);
    afterNextRender(() => {
      this.iniciar();
      destroyRef.onDestroy(() => this.destruir());
    });
    effect(() => {
      const unidades = this.unidades();
      const destacada = this.destacada();
      const vista = this.vistaPrevia();
      const color = this.color();
      if (this.escena) {
        this.componer(unidades, destacada, vista, color);
      }
    });
  }

  private iniciar(): void {
    const contenedor = this.lienzo().nativeElement;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      return; // No WebGL: the page still works without the hologram
    }
    this.renderer = renderer;
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    contenedor.appendChild(renderer.domElement);

    this.escena = new THREE.Scene();
    this.camara = new THREE.PerspectiveCamera(38, 1, 0.1, 100);
    this.controles = new OrbitControls(this.camara, renderer.domElement);
    this.controles.enablePan = false;
    this.controles.enableDamping = true;
    this.controles.minPolarAngle = 0.5;
    this.controles.maxPolarAngle = 1.35;
    this.controles.autoRotate = !matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.controles.autoRotateSpeed = 0.9;

    this.plinto = this.crearPlinto(this.color());
    this.escena.add(this.plinto);
    this.componer(this.unidades(), this.destacada(), this.vistaPrevia(), this.color());

    const ajustar = () => {
      const { clientWidth: w, clientHeight: h } = contenedor;
      if (!w || !h || !this.camara) return;
      renderer.setSize(w, h, false);
      renderer.domElement.style.width = '100%';
      renderer.domElement.style.height = '100%';
      this.camara.aspect = w / h;
      this.camara.updateProjectionMatrix();
    };
    new ResizeObserver(ajustar).observe(contenedor);
    ajustar();

    const reloj = new THREE.Clock();
    const bucle = () => {
      this.cuadro = requestAnimationFrame(bucle);
      this.tiempo.value = reloj.getElapsedTime();
      this.controles?.update();
      renderer.render(this.escena!, this.camara!);
    };
    bucle();
  }

  /** The brass lens the hologram stands on, its rings and the cone of light. */
  private crearPlinto(color: number): THREE.Group {
    const g = new THREE.Group();
    const anillo = (r1: number, r2: number, opacidad: number) => {
      const m = new THREE.Mesh(
        new THREE.RingGeometry(r1, r2, 96),
        new THREE.MeshBasicMaterial({
          color,
          transparent: true,
          opacity: opacidad,
          side: THREE.DoubleSide,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        }),
      );
      m.rotation.x = -Math.PI / 2;
      g.add(m);
      return m;
    };
    anillo(0.96, 1, 0.9).name = 'borde';
    anillo(0.7, 0.71, 0.35).name = 'interior';
    const disco = new THREE.Mesh(
      new THREE.CircleGeometry(1, 96),
      new THREE.MeshBasicMaterial({
        color,
        transparent: true,
        opacity: 0.07,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      }),
    );
    disco.rotation.x = -Math.PI / 2;
    disco.position.y = -0.005;
    g.add(disco);
    const cono = new THREE.Mesh(
      new THREE.CylinderGeometry(1, 0.85, 1, 64, 1, true),
      new THREE.ShaderMaterial({
        uniforms: { color: { value: new THREE.Color(color) } },
        vertexShader: CONO_VERTICES,
        fragmentShader: CONO_FRAGMENTOS,
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
      }),
    );
    cono.name = 'cono';
    cono.position.y = 0.5;
    g.add(cono);
    return g;
  }

  /** Rebuild the formation: one cluster per unit, laid out in ranks around the centre. */
  private componer(
    unidades: UnidadProyectada[],
    destacada: number | null,
    vista: UnidadProyectada | null,
    color: number,
  ): void {
    if (this.ejercito) {
      this.escena!.remove(this.ejercito);
      this.liberar(this.ejercito);
    }
    this.materiales.forEach((m) => m.dispose());
    this.materiales = [];

    const normal = this.holograma(color, 1, 0);
    const brillante = this.holograma(color, 1, 1);
    const fantasma = this.holograma(0xf5f0e0, 0.4, 0.4);
    const aristas = this.lineas(color, 0.85);
    const aristasFantasma = this.lineas(0xf5f0e0, 0.35);

    const plazas: { u: UnidadProyectada; mat: THREE.Material; lin: THREE.LineBasicMaterial }[] = [];
    unidades.forEach((u, i) => {
      for (let c = 0; c < u.cantidad; c++) {
        plazas.push({ u, mat: i === destacada ? brillante : normal, lin: aristas });
      }
    });
    if (vista) {
      plazas.push({ u: { ...vista, cantidad: 1 }, mat: fantasma, lin: aristasFantasma });
    }

    const ejercito = new THREE.Group();
    const posiciones = this.rejilla(plazas.length);
    plazas.forEach(({ u, mat, lin }, i) => {
      const tipo = tipoFigura(u);
      const n = Math.min(u.miniaturas, MAX_FIGURAS);
      const cluster = new THREE.Group();
      formacion(n, tipo === 'vehiculo' ? 0.32 : 0.45).forEach(([fx, fz]) => {
        const f = this.figura(tipo, u.heridas, mat, lin, n);
        f.position.set(fx, 0, fz);
        cluster.add(f);
      });
      const [x, z] = posiciones[i];
      cluster.position.set(x, 0, z);
      ejercito.add(cluster);
    });

    this.radio = Math.max(1.6, ...posiciones.map(([x, z]) => Math.hypot(x, z) + 0.9));
    this.plinto!.scale.set(this.radio, 1, this.radio);
    const cono = this.plinto!.getObjectByName('cono')!;
    cono.scale.y = 1.6 / this.radio;
    this.escena!.add(ejercito);
    this.ejercito = ejercito;

    const d = this.radio * 2.1 + 1.5;
    this.camara!.position.set(0, d * 0.62, d);
    this.controles!.target.set(0, 0.25, 0);
    this.controles!.minDistance = d * 0.5;
    this.controles!.maxDistance = d * 1.6;
  }

  /** Spots for `n` clusters: rings around the centre, the general first. */
  private rejilla(n: number): [number, number][] {
    if (n === 0) return [];
    const puntos: [number, number][] = [[0, 0]];
    for (let anillo = 1; puntos.length < n; anillo++) {
      const r = anillo * PASO;
      const plazas = Math.floor((2 * Math.PI * r) / PASO);
      for (let k = 0; k < plazas && puntos.length < n; k++) {
        const a = (k / plazas) * Math.PI * 2 + anillo * 0.4;
        puntos.push([Math.cos(a) * r, Math.sin(a) * r]);
      }
    }
    return puntos;
  }

  private figura(
    tipo: TipoFigura,
    heridas: number,
    material: THREE.Material,
    aristas: THREE.LineBasicMaterial,
    enFormacion: number,
  ): THREE.Group {
    const g = new THREE.Group();
    const pieza = (geo: THREE.BufferGeometry, x: number, y: number, z: number) => {
      const m = new THREE.Mesh(geo, material);
      m.position.set(x, y, z);
      m.add(new THREE.LineSegments(this.bordesDe(geo), aristas));
      g.add(m);
      return m;
    };
    if (tipo === 'vehiculo') {
      pieza(this.geo.casco, 0, 0.2, 0);
      pieza(this.geo.torreta, 0, 0.44, -0.05);
      pieza(this.geo.canon, 0, 0.46, 0.3);
      g.scale.setScalar(heridas >= 16 ? 0.7 : 0.6);
      return g;
    }
    pieza(this.geo.cuerpo, 0, 0.16, 0);
    pieza(this.geo.cabeza, 0, 0.36, 0);
    pieza(this.geo.hombrera, 0.075, 0.27, 0);
    pieza(this.geo.hombrera, -0.075, 0.27, 0);
    pieza(this.geo.arma, 0.08, 0.22, 0.07);
    if (tipo === 'personaje') {
      pieza(this.geo.asta, -0.11, 0.38, -0.04);
      const bandera = pieza(this.geo.estandarte, -0.11, 0.6, 0.035);
      bandera.rotation.y = Math.PI / 2;
      g.scale.setScalar(2.1);
    } else {
      g.scale.setScalar(1.35 * escalaFigura(heridas) * (enFormacion > 6 ? 0.85 : 1));
    }
    return g;
  }

  private holograma(color: number, opacidad: number, realce: number): THREE.ShaderMaterial {
    const m = new THREE.ShaderMaterial({
      uniforms: {
        color: { value: new THREE.Color(color) },
        tiempo: this.tiempo,
        opacidad: { value: opacidad },
        realce: { value: realce },
      },
      vertexShader: VERTICES,
      fragmentShader: FRAGMENTOS,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    this.materiales.push(m);
    return m;
  }

  private lineas(color: number, opacidad: number): THREE.LineBasicMaterial {
    const m = new THREE.LineBasicMaterial({ color, transparent: true, opacity: opacidad });
    this.materiales.push(m);
    return m;
  }

  private bordesDe(geo: THREE.BufferGeometry): THREE.EdgesGeometry {
    let bordes = this.bordes.get(geo);
    if (!bordes) {
      bordes = new THREE.EdgesGeometry(geo, 25);
      this.bordes.set(geo, bordes);
    }
    return bordes;
  }

  /** Shared geometries stay; only per-build objects go. */
  private liberar(raiz: THREE.Object3D): void {
    raiz.clear();
  }

  private destruir(): void {
    cancelAnimationFrame(this.cuadro);
    this.controles?.dispose();
    this.materiales.forEach((m) => m.dispose());
    Object.values(this.geo).forEach((g) => g.dispose());
    this.bordes.forEach((b) => b.dispose());
    this.plinto?.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.geometry.dispose();
        (o.material as THREE.Material).dispose();
      }
    });
    this.renderer?.dispose();
    this.renderer?.domElement.remove();
  }
}
