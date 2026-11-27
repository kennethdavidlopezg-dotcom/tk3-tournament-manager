import {
  Component,
  DestroyRef,
  ElementRef,
  ViewEncapsulation,
  afterNextRender,
  effect,
  inject,
  input,
  output,
  viewChild,
} from '@angular/core';
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { CSS2DObject, CSS2DRenderer } from 'three/addons/renderers/CSS2DRenderer.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { AccionesDisponibles, Casilla, EstadoBatalla, UnidadBatalla } from '../../models/batalla';
import {
  MAX_FIGURAS,
  TipoFigura,
  escalaFigura,
  formacion,
  mundo,
  numeroUnidad,
  tipoFigura,
  vidaRestante,
} from './holograma';
import { crearModelos } from './modelos';
import { Superficie, blindaje, metal, piedra, tierra } from './texturas';

export interface Ataque {
  unidad: string;
  objetivo: string;
  cuerpo_a_cuerpo: boolean;
}

const COLOR_BANDO = { 1: 0xe8a33c, 2: 0x5fd08a } as const;
const ROJO = 0xff4a3a;
const ORO = 0xd9b25a;
const FONDO = 0x101215;
const DURACION_MOVIMIENTO = 0.45;
const DURACION_EFECTO = 0.6;

// Sky dome: the table's dark overhead, a fire-lit haze along the horizon
const CIELO_VERTICES = /* glsl */ `
  varying vec3 vDireccion;
  void main() {
    vDireccion = normalize(position);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;
const CIELO_FRAGMENTOS = /* glsl */ `
  uniform vec3 fondo;
  varying vec3 vDireccion;
  void main() {
    float h = vDireccion.y;
    float horizonte = exp(-abs(h - 0.04) * 9.0);
    vec3 fuego = vec3(0.42, 0.11, 0.04) * horizonte + vec3(0.25, 0.16, 0.05) * exp(-abs(h) * 22.0);
    gl_FragColor = vec4(fondo + fuego, 1.0);
  }
`;

// Embers rising and swaying, wrapping back to the ground; they flicker as they cool
const BRASAS_VERTICES = /* glsl */ `
  uniform float tiempo;
  varying float vVida;
  void main() {
    vec3 p = position;
    float fase = fract(position.y / 9.0 + tiempo * 0.035 + position.x * 0.013);
    p.y = fase * 9.0;
    p.x += sin(tiempo * 0.6 + position.z) * 0.5;
    p.z += cos(tiempo * 0.5 + position.x) * 0.5;
    vVida = 1.0 - fase;
    vec4 mv = modelViewMatrix * vec4(p, 1.0);
    gl_PointSize = (1.5 + 3.0 * vVida) * (14.0 / -mv.z);
    gl_Position = projectionMatrix * mv;
  }
`;
const BRASAS_FRAGMENTOS = /* glsl */ `
  varying float vVida;
  void main() {
    float d = length(gl_PointCoord - 0.5);
    if (d > 0.5) discard;
    vec3 color = mix(vec3(0.9, 0.25, 0.05), vec3(1.0, 0.75, 0.35), vVida);
    gl_FragColor = vec4(color, (1.0 - d * 2.0) * vVida * 0.85);
  }
`;

const VERTICES = /* glsl */ `
  varying vec3 vNormal;
  varying vec3 vVista;
  varying vec3 vNormalMundo;
  varying float vAltura;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    vNormal = normalize(normalMatrix * normal);
    vNormalMundo = normalize(mat3(modelMatrix) * normal);
    vVista = normalize(-mv.xyz);
    vAltura = (modelMatrix * vec4(position, 1.0)).y;
    gl_Position = projectionMatrix * mv;
  }
`;

// Fresnel rim + key light + moving scan lines, a fine raster and glitch rows: a projected hologram
const FRAGMENTOS = /* glsl */ `
  uniform vec3 color;
  uniform float tiempo;
  uniform float opacidad;
  uniform float destello;
  uniform float realce;
  varying vec3 vNormal;
  varying vec3 vVista;
  varying vec3 vNormalMundo;
  varying float vAltura;
  float azar(float n) { return fract(sin(n) * 43758.5453); }
  void main() {
    float borde = pow(1.0 - abs(dot(vNormal, vVista)), 2.0);
    // Lit from above so every plate and limb reads as a solid shape
    float luz = 0.35 + 0.65 * max(dot(normalize(vNormalMundo), normalize(vec3(0.45, 1.0, 0.3))), 0.0);
    float lineas = 0.65 + 0.35 * step(0.5, fract(vAltura * 22.0 - tiempo * 1.2));
    // Fine projector raster, faded out where it would shimmer at a distance
    float fase = vAltura * 260.0;
    float trama = mix(0.8 + 0.2 * sin(fase), 0.9, clamp(fwidth(fase) * 0.5, 0.0, 1.0));
    float fallo = step(0.985, azar(floor(vAltura * 90.0) + floor(tiempo * 12.0))) * 0.5;
    float parpadeo = 0.93 + 0.07 * sin(tiempo * 23.0 + vAltura * 5.0);
    vec3 c = mix(color, vec3(1.0, 0.32, 0.22), destello) * luz * (1.0 + realce * 0.6) +
      borde * 0.5 + fallo * 0.4;
    float a = (0.45 + borde * 0.9 + realce * 0.3 + fallo) * lineas * trama * parpadeo * opacidad;
    gl_FragColor = vec4(c, a);
  }
`;

// Selection column: bright at the base, fading out upwards
const HAZ_VERTICES = /* glsl */ `
  varying float vAltura;
  void main() {
    vAltura = uv.y;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

const HAZ_FRAGMENTOS = /* glsl */ `
  uniform vec3 color;
  uniform float intensidad;
  varying float vAltura;
  void main() {
    gl_FragColor = vec4(color, pow(1.0 - vAltura, 2.2) * intensidad);
  }
`;

interface Visual {
  unidad: UnidadBatalla;
  grupo: THREE.Group;
  modelo: THREE.Group;
  figuras: THREE.Object3D[];
  material: THREE.ShaderMaterial;
  aristas: THREE.LineBasicMaterial;
  anillo: THREE.Mesh<THREE.RingGeometry, THREE.MeshBasicMaterial>;
  diana: THREE.Mesh<THREE.RingGeometry, THREE.MeshBasicMaterial>;
  haz: THREE.Mesh<THREE.CylinderGeometry, THREE.ShaderMaterial>;
  impacto: THREE.Mesh;
  etiqueta: HTMLDivElement;
  objetoEtiqueta: CSS2DObject;
  desde: THREE.Vector3;
  hasta: THREE.Vector3;
  avance: number;
  fase: number;
  opacidad: number;
  elegida: boolean;
  objetivo: boolean;
  gastada: boolean;
}

interface Casilla3d {
  casilla: Casilla;
  malla: THREE.Mesh;
  base: THREE.Material;
  alcanzable: boolean;
}

interface Efecto {
  objeto: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  vida: number;
  crecer: boolean;
}

/** Holographic war table drawn with Three.js; the server state is the only source of truth. */
@Component({
  selector: 'app-tablero-3d',
  templateUrl: './tablero-3d.html',
  styleUrl: './tablero-3d.scss',
  // Unit labels are DOM nodes created by Three.js, outside Angular's templates
  encapsulation: ViewEncapsulation.None,
})
export class Tablero3d {
  readonly estado = input.required<EstadoBatalla>();
  readonly seleccion = input<string | null>(null);
  readonly acciones = input<AccionesDisponibles | null>(null);
  readonly ataques = input<Ataque[]>([]);
  /** Unit hovered in the side list, highlighted on the table. */
  readonly resaltada = input<string | null>(null);
  /** Side whose player looks at the table; the camera starts behind it. */
  readonly miBando = input<1 | 2 | null>(null);

  readonly unidad = output<UnidadBatalla>();
  readonly casilla = output<Casilla>();
  /** WebGL is not available: the parent falls back to the flat board. */
  readonly sinWebgl = output<void>();

  private readonly lienzo = viewChild.required<ElementRef<HTMLDivElement>>('lienzo');
  private readonly destroyRef = inject(DestroyRef);

  private renderer?: THREE.WebGLRenderer;
  private etiquetas?: CSS2DRenderer;
  private readonly escena = new THREE.Scene();
  private readonly camara = new THREE.PerspectiveCamera(40, 1.6, 0.1, 120);
  private controles?: OrbitControls;
  private readonly raycaster = new THREE.Raycaster();
  private readonly puntero = new THREE.Vector2();
  private readonly tiempo = { value: 0 };
  private readonly reducido = matchMedia('(prefers-reduced-motion: reduce)').matches;

  private readonly visuales = new Map<string, Visual>();
  private readonly casillas = new Map<string, Casilla3d>();
  private readonly objetivos: THREE.Object3D[] = [];
  private readonly efectos: Efecto[] = [];
  private tablero = new THREE.Group();
  private dimensiones = '';
  private hover: string | null = null;
  private casillaHover: string | null = null;
  private pulsado: { x: number; y: number } | null = null;
  private punteroDentro = false;
  private raf = 0;
  private encuadrada = false;
  private ultimo = 0;
  private cielo?: THREE.Mesh;

  private readonly geo = {
    casilla: new THREE.CylinderGeometry(0.97, 0.97, 0.12, 6),
    muro: new THREE.CylinderGeometry(0.88, 0.95, 0.95, 6),
    escombro: new THREE.DodecahedronGeometry(0.07, 0),
    anillo: new THREE.RingGeometry(0.66, 0.74, 48),
    diana: new THREE.RingGeometry(0.78, 0.9, 6),
    haz: new THREE.CylinderGeometry(0.7, 0.7, 2.4, 32, 1, true),
    impactoArea: new THREE.CircleGeometry(0.66, 32),
    rayo: new THREE.CylinderGeometry(0.025, 0.025, 1, 6),
    onda: new THREE.RingGeometry(0.2, 0.3, 32),
    objetivo: new THREE.RingGeometry(0.52, 0.6, 48),
    gema: new THREE.OctahedronGeometry(0.16),
  };
  private readonly modelos = crearModelos();
  private superficies: Superficie[] = [];
  private readonly bordes = new Map<THREE.BufferGeometry, THREE.EdgesGeometry>();

  private readonly mat = {
    // Colour comes from the procedural textures; these only tint them
    casilla: new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0.55, roughness: 0.55 }),
    ruinas: new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0.3, roughness: 0.8 }),
    piedra: new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0.1, roughness: 0.9 }),
    muro: new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0.7, roughness: 0.4 }),
    alcanzable: new THREE.MeshStandardMaterial({
      color: 0x6a5838,
      emissive: 0xe8a33c,
      emissiveIntensity: 0.14,
      metalness: 0.3,
      roughness: 0.6,
    }),
    alcanzableHover: new THREE.MeshStandardMaterial({
      color: 0xa08048,
      emissive: 0xffc25a,
      emissiveIntensity: 0.55,
      metalness: 0.3,
      roughness: 0.6,
    }),
    bordeCasilla: new THREE.LineBasicMaterial({
      color: 0xe8a33c,
      transparent: true,
      opacity: 0.22,
    }),
    bordeMuro: new THREE.LineBasicMaterial({ color: 0xe8a33c, transparent: true, opacity: 0.5 }),
    objetivo: new THREE.MeshBasicMaterial({
      color: ORO,
      transparent: true,
      opacity: 0.8,
      side: THREE.DoubleSide,
    }),
    golpe: new THREE.MeshBasicMaterial({ visible: false }),
  };

  constructor() {
    effect(() =>
      this.sincronizar(this.estado(), this.seleccion(), this.acciones(), this.resaltada()),
    );
    effect(() => this.lanzarEfectos(this.ataques()));
    effect(() => this.miBando() && this.renderer && this.centrarCamara());
    afterNextRender(() => this.iniciar());
    this.destroyRef.onDestroy(() => this.destruir());
  }

  /** Look from behind the viewer's side, far enough to fit the whole board. */
  centrarCamara(): void {
    const lado = this.miBando() === 2 ? 1 : -1;
    const { ancho, alto } = this.estado().tablero;
    const medioAncho = (Math.sqrt(3) * (ancho + 0.5)) / 2;
    const medioFondo = (1.5 * alto + 0.5) / 2;
    const tanVertical = Math.tan(THREE.MathUtils.degToRad(this.camara.fov / 2));
    // Slightly tight: the near corners may crop a little, units read bigger
    const distancia =
      Math.max(medioAncho / (tanVertical * this.camara.aspect), medioFondo / tanVertical) * 0.95;
    const inclinacion = 0.7;
    this.camara.position.set(
      0,
      Math.cos(inclinacion) * distancia,
      Math.sin(inclinacion) * distancia * lado,
    );
    // Aim a little past the centre so the near rows are not cropped
    this.controles?.target.set(0, 0, -0.6 * lado);
    this.controles?.update();
  }

  private iniciar(): void {
    const contenedor = this.lienzo().nativeElement;
    try {
      this.renderer = new THREE.WebGLRenderer({
        antialias: true,
        powerPreference: 'high-performance',
      });
    } catch {
      this.sinWebgl.emit();
      return;
    }
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    contenedor.appendChild(this.renderer.domElement);
    this.texturizar();
    this.etiquetas = new CSS2DRenderer();
    this.etiquetas.domElement.className = 'capa-etiquetas';
    contenedor.appendChild(this.etiquetas.domElement);

    this.escena.background = new THREE.Color(FONDO);
    this.escena.fog = new THREE.Fog(FONDO, 24, 48);
    this.escena.add(new THREE.HemisphereLight(0x9aa6b8, 0x0b0b0d, 1.1));
    const sol = new THREE.DirectionalLight(0xffe2b8, 1.6);
    sol.position.set(6, 14, 4);
    sol.castShadow = true;
    sol.shadow.mapSize.set(2048, 2048);
    sol.shadow.bias = -0.0005;
    sol.shadow.normalBias = 0.02;
    Object.assign(sol.shadow.camera, { left: -16, right: 16, top: 16, bottom: -16, far: 40 });
    this.escena.add(sol);
    const suelo = new THREE.Mesh(
      new THREE.PlaneGeometry(300, 300),
      new THREE.MeshStandardMaterial({ color: 0x0c0d10, metalness: 0.4, roughness: 0.9 }),
    );
    suelo.rotation.x = -Math.PI / 2;
    suelo.position.y = -0.13;
    this.escena.add(suelo);
    const rejilla = new THREE.GridHelper(80, 80, 0x2a2418, 0x17171b);
    rejilla.position.y = -0.12;
    this.escena.add(rejilla);
    this.crearAtmosfera();
    this.escena.add(this.tablero);

    this.controles = new OrbitControls(this.camara, this.renderer.domElement);
    this.controles.enableDamping = true;
    this.controles.dampingFactor = 0.08;
    this.controles.minDistance = 5;
    this.controles.maxDistance = 45;
    this.controles.minPolarAngle = 0.15;
    this.controles.maxPolarAngle = 1.32;
    this.controles.screenSpacePanning = false;
    this.centrarCamara();

    const lienzo = this.renderer.domElement;
    lienzo.addEventListener('pointerdown', this.alPulsar);
    lienzo.addEventListener('pointerup', this.alSoltar);
    lienzo.addEventListener('pointermove', this.alMover);
    lienzo.addEventListener('pointerleave', this.alSalir);

    const observador = new ResizeObserver(() => this.ajustarTamano());
    observador.observe(contenedor);
    this.destroyRef.onDestroy(() => observador.disconnect());
    this.ajustarTamano();

    this.sincronizar(this.estado(), this.seleccion(), this.acciones(), this.resaltada());
    this.raf = requestAnimationFrame(this.bucle);
    // Fade the table in once its first frame is drawn, instead of popping in
    requestAnimationFrame(() => contenedor.classList.add('listo'));
  }

  /** Worn metal, rubble, masonry and plating for the table, plus soft reflections on the metal. */
  private texturizar(): void {
    const renderer = this.renderer!;
    const generador = new THREE.PMREMGenerator(renderer);
    this.escena.environment = generador.fromScene(new RoomEnvironment(), 0.04).texture;
    this.escena.environmentIntensity = 0.3;
    generador.dispose();

    const acabados: [THREE.MeshStandardMaterial[], Superficie][] = [
      [[this.mat.casilla, this.mat.alcanzable, this.mat.alcanzableHover], metal()],
      [[this.mat.ruinas], tierra()],
      [[this.mat.piedra], piedra()],
      [[this.mat.muro], blindaje()],
    ];
    const anisotropia = renderer.capabilities.getMaxAnisotropy();
    for (const [materiales, superficie] of acabados) {
      Object.values(superficie).forEach((t) => (t.anisotropy = anisotropia));
      for (const m of materiales) {
        Object.assign(m, superficie, { roughness: 1, bumpScale: 1.5 });
      }
      this.superficies.push(superficie);
    }
  }

  /**
   * The battlefield around the table: a burning sky low on the horizon, the ruined spires of a
   * hive city fading into the fog and embers drifting up through the air.
   */
  private crearAtmosfera(): void {
    // The dome travels with the camera, so it is always the farthest thing in view
    this.cielo = new THREE.Mesh(
      new THREE.SphereGeometry(100, 32, 16),
      new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        fog: false,
        uniforms: { fondo: { value: new THREE.Color(FONDO) } },
        vertexShader: CIELO_VERTICES,
        fragmentShader: CIELO_FRAGMENTOS,
      }),
    );
    this.escena.add(this.cielo);

    // Fixed seed: every player sees the same skyline
    let semilla = 7;
    const azar = () => ((semilla = (semilla * 16807) % 2147483647) - 1) / 2147483646;
    const agujas = new THREE.InstancedMesh(
      new THREE.BoxGeometry(1, 1, 1),
      new THREE.MeshStandardMaterial({ color: 0x15161b, metalness: 0.6, roughness: 0.8 }),
      70,
    );
    const m = new THREE.Matrix4();
    for (let i = 0; i < agujas.count; i++) {
      const angulo = (i / agujas.count) * Math.PI * 2 + azar() * 0.2;
      const radio = 50 + azar() * 14;
      const alto = 4 + azar() ** 2 * 22;
      const ancho = 1 + azar() * 2.5;
      m.compose(
        new THREE.Vector3(Math.cos(angulo) * radio, alto / 2 - 0.2, Math.sin(angulo) * radio),
        new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), azar() * Math.PI),
        new THREE.Vector3(ancho, alto, ancho * (0.6 + azar())),
      );
      agujas.setMatrixAt(i, m);
    }
    this.escena.add(agujas);

    const cuantas = 260;
    const posiciones = new Float32Array(cuantas * 3);
    for (let i = 0; i < cuantas; i++) {
      posiciones.set([(azar() - 0.5) * 34, azar() * 9, (azar() - 0.5) * 30], i * 3);
    }
    const geometria = new THREE.BufferGeometry();
    geometria.setAttribute('position', new THREE.BufferAttribute(posiciones, 3));
    const brasas = new THREE.Points(
      geometria,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        uniforms: { tiempo: this.tiempo },
        vertexShader: BRASAS_VERTICES,
        fragmentShader: BRASAS_FRAGMENTOS,
      }),
    );
    this.escena.add(brasas);
  }

  private ajustarTamano(): void {
    const contenedor = this.lienzo().nativeElement;
    const { clientWidth: ancho, clientHeight: alto } = contenedor;
    if (!this.renderer || !ancho || !alto) {
      return;
    }
    this.renderer.setSize(ancho, alto);
    this.etiquetas?.setSize(ancho, alto);
    this.camara.aspect = ancho / alto;
    this.camara.updateProjectionMatrix();
    if (!this.encuadrada) {
      this.encuadrada = true;
      this.centrarCamara();
    }
  }

  // --- scene from state ------------------------------------------------------------------------

  private sincronizar(
    estado: EstadoBatalla,
    seleccion: string | null,
    acciones: AccionesDisponibles | null,
    resaltada: string | null,
  ): void {
    if (!this.renderer) {
      return;
    }
    const { tablero } = estado;
    const dimensiones = `${tablero.ancho}x${tablero.alto}:${JSON.stringify(tablero.terreno)}`;
    if (dimensiones !== this.dimensiones) {
      this.construirTablero(estado);
      this.dimensiones = dimensiones;
    }

    const alcanzables = new Set((acciones?.mover ?? []).map(clave));
    for (const [k, c] of this.casillas) {
      c.alcanzable = alcanzables.has(k);
    }
    this.pintarCasillas();

    for (const u of estado.unidades) {
      let v = this.visuales.get(u.id);
      const [x, z] = mundo(u.posicion, tablero.ancho, tablero.alto);
      const destino = new THREE.Vector3(x, 0, z);
      if (!v) {
        v = this.crearVisual(u);
        v.grupo.position.copy(destino);
        v.desde.copy(destino);
        v.hasta.copy(destino);
        this.visuales.set(u.id, v);
      } else if (!v.hasta.equals(destino)) {
        v.desde.copy(v.grupo.position);
        v.hasta.copy(destino);
        v.avance = this.reducido ? 1 : 0;
      }
      v.unidad = u;
      v.elegida = u.id === seleccion;
      v.objetivo =
        !!acciones && (acciones.disparar.includes(u.id) || acciones.combatir.includes(u.id));
      v.gastada = estado.estado === 'en_juego' && estado.bando_activo === u.bando && u.ha_atacado;
      this.mostrarFiguras(v);
      this.actualizarEtiqueta(v, acciones, resaltada);
    }
  }

  private construirTablero(estado: EstadoBatalla): void {
    this.escena.remove(this.tablero);
    this.liberar(this.tablero);
    this.tablero = new THREE.Group();
    this.escena.add(this.tablero);
    this.casillas.clear();
    this.objetivos.length = 0;
    const { ancho, alto, terreno, objetivos } = estado.tablero;
    for (let fila = 0; fila < alto; fila++) {
      for (let col = 0; col < ancho; col++) {
        const k = `${col},${fila}`;
        const [x, z] = mundo([col, fila], ancho, alto);
        const tipo = terreno[k];
        const base = tipo === 'ruinas' ? this.mat.ruinas : this.mat.casilla;
        const malla = new THREE.Mesh(this.geo.casilla, base);
        malla.position.set(x, -0.06, z);
        // Turned by whole sixths, so the hex keeps its shape but no two plates look alike
        malla.rotation.y = ((col * 7 + fila * 3) % 6) * (Math.PI / 3);
        malla.receiveShadow = true;
        malla.userData = { clave: k };
        malla.add(this.aristasDe(this.geo.casilla, this.mat.bordeCasilla));
        this.tablero.add(malla);
        if (tipo === 'muro') {
          const muro = new THREE.Mesh(this.geo.muro, this.mat.muro);
          muro.castShadow = muro.receiveShadow = true;
          muro.position.set(x, 0.47, z);
          muro.add(this.aristasDe(this.geo.muro, this.mat.bordeMuro));
          this.tablero.add(muro);
        } else {
          this.casillas.set(k, { casilla: [col, fila], malla, base, alcanzable: false });
        }
        if (tipo === 'ruinas') {
          this.tablero.add(this.ruinas(x, z, col * 31 + fila * 17));
        }
      }
    }
    for (const o of objetivos) {
      const [x, z] = mundo(o, ancho, alto);
      const anillo = new THREE.Mesh(this.geo.objetivo, this.mat.objetivo);
      anillo.rotation.x = -Math.PI / 2;
      anillo.position.set(x, 0.01, z);
      const gema = new THREE.Mesh(this.geo.gema, this.holograma(ORO));
      gema.position.set(x, 1.35, z);
      gema.add(this.aristasDe(this.geo.gema, new THREE.LineBasicMaterial({ color: ORO })));
      this.tablero.add(anillo, gema);
      this.objetivos.push(gema);
    }
  }

  /** Broken walls, a fallen girder and rubble, the same for every viewer of the same hex. */
  private ruinas(x: number, z: number, semilla: number): THREE.Group {
    const grupo = new THREE.Group();
    let s = semilla;
    const azar = () => (s = (s * 9301 + 49297) % 233280) / 233280;
    const sombra = (m: THREE.Mesh) => {
      m.castShadow = m.receiveShadow = true;
      grupo.add(m);
      return m;
    };
    for (let i = 0; i < 3; i++) {
      const alto = 0.15 + azar() * 0.4;
      const ancho = 0.35 + azar() * 0.4;
      const pared = sombra(
        new THREE.Mesh(new THREE.BoxGeometry(ancho, alto, 0.09), this.mat.piedra),
      );
      const angulo = (i / 3) * Math.PI * 2 + azar();
      pared.position.set(Math.cos(angulo) * 0.48, alto / 2, Math.sin(angulo) * 0.48);
      pared.rotation.y = -angulo + Math.PI / 2;
      // A jagged stub left standing on one end of the wall
      const resto = 0.06 + azar() * 0.14;
      const diente = new THREE.Mesh(
        new THREE.BoxGeometry(ancho * 0.35, resto, 0.09),
        this.mat.piedra,
      );
      diente.castShadow = true;
      diente.position.set((azar() - 0.5) * ancho * 0.6, alto / 2 + resto / 2, 0);
      pared.add(diente);
    }
    const viga = sombra(new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.05, 0.62), this.mat.muro));
    viga.position.set((azar() - 0.5) * 0.3, 0.09, (azar() - 0.5) * 0.3);
    viga.rotation.set(0.28, azar() * Math.PI, 0);
    for (let i = 0; i < 7; i++) {
      const piedra = sombra(new THREE.Mesh(this.geo.escombro, this.mat.piedra));
      const r = azar() * 0.55;
      const a = azar() * Math.PI * 2;
      piedra.position.set(Math.cos(a) * r, 0.02, Math.sin(a) * r);
      piedra.rotation.set(azar() * 3, azar() * 3, azar() * 3);
      piedra.scale.set(0.5 + azar(), 0.4 + azar() * 0.6, 0.5 + azar());
    }
    grupo.position.set(x, 0, z);
    return grupo;
  }

  private crearVisual(u: UnidadBatalla): Visual {
    const color = COLOR_BANDO[u.bando];
    const material = this.holograma(color);
    const aristas = new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.9 });
    const grupo = new THREE.Group();
    const modelo = new THREE.Group();
    // Side 1 faces the far edge (+z), side 2 faces back
    modelo.rotation.y = u.bando === 1 ? 0 : Math.PI;
    const tipo = tipoFigura(u);
    const n = Math.min(u.miniaturas, MAX_FIGURAS);
    const figuras = formacion(n, tipo === 'vehiculo' ? 0.32 : 0.5).map(([fx, fz]) => {
      const figura = this.figura(tipo, u.heridas, material, aristas, n);
      figura.position.set(fx, 0, fz);
      modelo.add(figura);
      return figura;
    });
    grupo.add(modelo);

    const anillo = new THREE.Mesh(
      this.geo.anillo,
      new THREE.MeshBasicMaterial({
        color,
        transparent: true,
        opacity: 0.85,
        side: THREE.DoubleSide,
      }),
    );
    anillo.rotation.x = -Math.PI / 2;
    anillo.position.y = 0.02;
    const diana = new THREE.Mesh(
      this.geo.diana,
      new THREE.MeshBasicMaterial({
        color: ROJO,
        transparent: true,
        opacity: 0.9,
        side: THREE.DoubleSide,
      }),
    );
    diana.rotation.set(-Math.PI / 2, 0, Math.PI / 6);
    diana.position.y = 0.03;
    const haz = new THREE.Mesh(
      this.geo.haz,
      new THREE.ShaderMaterial({
        uniforms: {
          color: { value: new THREE.Color(color).lerp(new THREE.Color(0xffffff), 0.5) },
          intensidad: { value: 0.5 },
        },
        vertexShader: HAZ_VERTICES,
        fragmentShader: HAZ_FRAGMENTOS,
        transparent: true,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      }),
    );
    haz.position.y = 1.2;
    const impacto = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.7, 1.3, 12), this.mat.golpe);
    impacto.position.y = 0.65;
    impacto.userData = { unidad: u.id };
    const brillo = new THREE.Mesh(
      this.geo.impactoArea,
      new THREE.MeshBasicMaterial({
        color,
        transparent: true,
        opacity: 0.22,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      }),
    );
    brillo.rotation.x = -Math.PI / 2;
    brillo.position.y = 0.015;
    grupo.add(brillo, anillo, diana, haz, impacto);

    const etiqueta = document.createElement('div');
    etiqueta.className = `etiqueta-3d bando-${u.bando}`;
    etiqueta.innerHTML =
      '<span class="et-num"></span><span class="et-nombre"></span><span class="et-accion"></span>' +
      '<span class="et-datos"></span><span class="et-vida"><span></span></span>';
    etiqueta.addEventListener('pointerdown', (e) => e.stopPropagation());
    etiqueta.addEventListener('click', () => {
      const v = this.visuales.get(u.id);
      if (v && v.unidad.miniaturas_vivas > 0) {
        this.unidad.emit(v.unidad);
      }
    });
    const objetoEtiqueta = new CSS2DObject(etiqueta);
    // Anchored by its bottom edge, just above the model
    objetoEtiqueta.center.set(0.5, 1);
    objetoEtiqueta.position.y =
      tipo === 'vehiculo' ? 0.8 * escalaVehiculo(u.heridas) : tipo === 'personaje' ? 1.25 : 0.75;
    grupo.add(objetoEtiqueta);
    this.escena.add(grupo);

    return {
      unidad: u,
      grupo,
      modelo,
      figuras,
      material,
      aristas,
      anillo,
      diana,
      haz,
      impacto,
      etiqueta,
      objetoEtiqueta,
      desde: new THREE.Vector3(),
      hasta: new THREE.Vector3(),
      avance: 1,
      fase: Math.random() * Math.PI * 2,
      opacidad: 1,
      elegida: false,
      objetivo: false,
      gastada: false,
    };
  }

  private figura(
    tipo: TipoFigura,
    heridas: number,
    material: THREE.Material,
    aristas: THREE.LineBasicMaterial,
    enFormacion: number,
  ): THREE.Mesh {
    const geo = this.modelos[tipo];
    const m = new THREE.Mesh(geo, material);
    m.add(this.aristasDe(geo, aristas));
    m.scale.setScalar(
      tipo === 'vehiculo'
        ? enFormacion > 1
          ? 0.6
          : escalaVehiculo(heridas) * 1.1
        : tipo === 'personaje'
          ? 2.1
          : 1.35 * escalaFigura(heridas) * (enFormacion > 6 ? 0.85 : 1),
    );
    return m;
  }

  private holograma(color: number): THREE.ShaderMaterial {
    return new THREE.ShaderMaterial({
      uniforms: {
        color: { value: new THREE.Color(color) },
        tiempo: this.tiempo,
        opacidad: { value: 1 },
        destello: { value: 0 },
        realce: { value: 0 },
      },
      vertexShader: VERTICES,
      fragmentShader: FRAGMENTOS,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
  }

  private aristasDe(
    geo: THREE.BufferGeometry,
    material: THREE.LineBasicMaterial,
  ): THREE.LineSegments {
    let bordes = this.bordes.get(geo);
    if (!bordes) {
      bordes = new THREE.EdgesGeometry(geo, 25);
      this.bordes.set(geo, bordes);
    }
    return new THREE.LineSegments(bordes, material);
  }

  /** Slain models vanish one by one; huge squads show proportionally fewer figures. */
  private mostrarFiguras(v: Visual): void {
    const { miniaturas, miniaturas_vivas } = v.unidad;
    const visibles = Math.ceil((miniaturas_vivas * v.figuras.length) / miniaturas);
    v.figuras.forEach((f, i) => (f.visible = i < visibles));
  }

  private actualizarEtiqueta(
    v: Visual,
    acciones: AccionesDisponibles | null,
    resaltada: string | null,
  ): void {
    const u = v.unidad;
    const e = v.etiqueta;
    e.querySelector('.et-num')!.textContent = numeroUnidad(u.id);
    e.querySelector('.et-nombre')!.textContent = u.nombre;
    e.querySelector('.et-datos')!.textContent =
      u.miniaturas > 1
        ? `${u.miniaturas_vivas}/${u.miniaturas} miniaturas · ${u.herida_actual}/${u.heridas} H`
        : `${u.herida_actual}/${u.heridas} heridas`;
    e.querySelector('.et-accion')!.textContent = acciones?.combatir.includes(u.id)
      ? 'Combatir'
      : acciones?.disparar.includes(u.id)
        ? 'Disparar'
        : '';
    (e.querySelector('.et-vida span') as HTMLElement).style.width = `${vidaRestante(u) * 100}%`;
    e.classList.toggle('elegida', v.elegida);
    e.classList.toggle('objetivo', v.objetivo);
    e.classList.toggle('gastada', v.gastada);
    e.classList.toggle('resaltada', resaltada === u.id || this.hover === u.id);
    e.title = u.nombre;
  }

  private pintarCasillas(): void {
    for (const [k, c] of this.casillas) {
      c.malla.material = c.alcanzable
        ? k === this.casillaHover
          ? this.mat.alcanzableHover
          : this.mat.alcanzable
        : c.base;
      c.malla.position.y = c.alcanzable ? -0.03 : -0.06;
    }
  }

  // --- effects ---------------------------------------------------------------------------------

  private lanzarEfectos(ataques: Ataque[]): void {
    if (!this.renderer) {
      return;
    }
    for (const a of ataques) {
      const origen = this.visuales.get(a.unidad);
      const destino = this.visuales.get(a.objetivo);
      if (!origen || !destino) {
        continue;
      }
      destino.material.uniforms['destello'].value = 1;
      const desde = origen.hasta.clone().setY(a.cuerpo_a_cuerpo ? 0.3 : 0.45);
      const hasta = destino.hasta.clone().setY(0.3);
      const color = a.cuerpo_a_cuerpo ? ROJO : COLOR_BANDO[origen.unidad.bando];
      const rayo = new THREE.Mesh(
        this.geo.rayo,
        new THREE.MeshBasicMaterial({
          color,
          transparent: true,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
        }),
      );
      const direccion = hasta.clone().sub(desde);
      rayo.scale.set(a.cuerpo_a_cuerpo ? 3 : 1, direccion.length(), a.cuerpo_a_cuerpo ? 3 : 1);
      rayo.position.copy(desde).addScaledVector(direccion, 0.5);
      rayo.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), direccion.normalize());
      const onda = new THREE.Mesh(
        this.geo.onda,
        new THREE.MeshBasicMaterial({
          color: ROJO,
          transparent: true,
          side: THREE.DoubleSide,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
        }),
      );
      onda.rotation.x = -Math.PI / 2;
      onda.position.copy(hasta).setY(0.05);
      this.escena.add(rayo, onda);
      this.efectos.push(
        { objeto: rayo, vida: 1, crecer: false },
        { objeto: onda, vida: 1, crecer: true },
      );
    }
  }

  // --- loop and input --------------------------------------------------------------------------

  private readonly bucle = (ms: number) => {
    this.raf = requestAnimationFrame(this.bucle);
    const dt = Math.min(0.05, (ms - (this.ultimo || ms)) / 1000);
    this.ultimo = ms;
    if (!this.reducido) {
      this.tiempo.value += dt;
    }
    const t = this.tiempo.value;
    this.controles?.update();
    this.cielo?.position.copy(this.camara.position);
    if (this.punteroDentro) {
      this.actualizarHover();
    }
    this.ajustarDetalle();

    for (const v of this.visuales.values()) {
      const viva = v.unidad.miniaturas_vivas > 0;
      if (v.avance < 1) {
        v.avance = Math.min(1, v.avance + dt / DURACION_MOVIMIENTO);
        const suave = 1 - (1 - v.avance) ** 3;
        v.grupo.position.lerpVectors(v.desde, v.hasta, suave);
        v.grupo.position.y = Math.sin(Math.PI * v.avance) * 0.3;
      }
      const meta = !viva ? 0 : v.gastada ? 0.4 : 1;
      v.opacidad += (meta - v.opacidad) * Math.min(1, dt * (viva ? 8 : 2.5));
      if (this.reducido) {
        v.opacidad = meta;
      }
      const u = v.material.uniforms;
      u['opacidad'].value = v.opacidad;
      u['destello'].value = Math.max(0, u['destello'].value - dt * 1.6);
      const realzada = v.elegida || v.etiqueta.classList.contains('resaltada');
      u['realce'].value = realzada ? 1 : 0;
      v.aristas.opacity = 0.9 * v.opacidad;
      v.grupo.visible = v.opacidad > 0.02;
      v.objetoEtiqueta.visible = viva;
      v.impacto.userData['activa'] = viva;
      v.modelo.position.y = this.reducido ? 0 : 0.04 + Math.sin(t * 2 + v.fase) * 0.025;

      v.anillo.material.color.set(v.elegida ? 0xffffff : COLOR_BANDO[v.unidad.bando]);
      v.anillo.scale.setScalar(v.elegida ? 1.08 + Math.sin(t * 4) * 0.04 : 1);
      v.anillo.material.opacity = (realzada ? 1 : 0.7) * v.opacidad;
      v.haz.visible = v.elegida && viva;
      v.haz.material.uniforms['intensidad'].value = 0.85 + Math.sin(t * 3) * 0.15;
      v.diana.visible = v.objetivo && viva;
      v.diana.scale.setScalar(1 + Math.sin(t * 6) * 0.06);
    }

    for (const o of this.objetivos) {
      o.rotation.y = t * 0.8;
      o.position.y = 1.35 + Math.sin(t * 1.5) * 0.08;
    }

    for (let i = this.efectos.length - 1; i >= 0; i--) {
      const e = this.efectos[i];
      e.vida -= dt / DURACION_EFECTO;
      e.objeto.material.opacity = Math.max(0, e.vida);
      if (e.crecer) {
        e.objeto.scale.setScalar(1 + (1 - e.vida) * 3);
      }
      if (e.vida <= 0) {
        this.escena.remove(e.objeto);
        e.objeto.material.dispose();
        this.efectos.splice(i, 1);
      }
    }

    this.renderer!.render(this.escena, this.camara);
    this.etiquetas!.render(this.escena, this.camara);
  };

  /** Names only when the camera is close enough for them to fit side by side. */
  private ajustarDetalle(): void {
    const contenedor = this.lienzo().nativeElement;
    const distancia = this.camara.position.distanceTo(this.controles!.target);
    const anchoVisible =
      2 * Math.tan(THREE.MathUtils.degToRad(this.camara.fov / 2)) * distancia * this.camara.aspect;
    const pixelesPorCasilla = (contenedor.clientWidth * Math.sqrt(3)) / anchoVisible;
    contenedor.classList.toggle('con-nombres', pixelesPorCasilla > 92);
  }

  private readonly alPulsar = (e: PointerEvent) => {
    this.pulsado = { x: e.clientX, y: e.clientY };
  };

  private readonly alSoltar = (e: PointerEvent) => {
    const p = this.pulsado;
    this.pulsado = null;
    // A drag turns the camera; only a still click picks
    if (!p || Math.hypot(e.clientX - p.x, e.clientY - p.y) > 6) {
      return;
    }
    this.moverPuntero(e);
    const unidad = this.unidadBajoPuntero();
    if (unidad) {
      this.unidad.emit(unidad.unidad);
      return;
    }
    const casilla = this.casillaBajoPuntero();
    if (casilla?.alcanzable) {
      this.casilla.emit(casilla.casilla);
    }
  };

  private readonly alMover = (e: PointerEvent) => {
    this.punteroDentro = true;
    this.moverPuntero(e);
  };

  private readonly alSalir = () => {
    this.punteroDentro = false;
    this.cambiarHover(null, null);
  };

  private moverPuntero(e: PointerEvent): void {
    const rect = this.renderer!.domElement.getBoundingClientRect();
    this.puntero.set(
      ((e.clientX - rect.left) / rect.width) * 2 - 1,
      -((e.clientY - rect.top) / rect.height) * 2 + 1,
    );
    this.raycaster.setFromCamera(this.puntero, this.camara);
  }

  private actualizarHover(): void {
    this.raycaster.setFromCamera(this.puntero, this.camara);
    const unidad = this.unidadBajoPuntero();
    const casilla = unidad ? null : this.casillaBajoPuntero();
    this.cambiarHover(
      unidad?.unidad.id ?? null,
      casilla?.alcanzable ? clave(casilla.casilla) : null,
    );
  }

  private cambiarHover(unidad: string | null, casilla: string | null): void {
    if (unidad !== this.hover) {
      this.hover = unidad;
      for (const v of this.visuales.values()) {
        v.etiqueta.classList.toggle(
          'resaltada',
          v.unidad.id === unidad || v.unidad.id === this.resaltada(),
        );
      }
    }
    if (casilla !== this.casillaHover) {
      this.casillaHover = casilla;
      this.pintarCasillas();
    }
    if (this.renderer) {
      this.renderer.domElement.style.cursor = unidad || casilla ? 'pointer' : '';
    }
  }

  private unidadBajoPuntero(): Visual | null {
    const cajas = [...this.visuales.values()]
      .filter((v) => v.impacto.userData['activa'])
      .map((v) => v.impacto);
    const [golpe] = this.raycaster.intersectObjects(cajas, false);
    return golpe ? (this.visuales.get(golpe.object.userData['unidad']) ?? null) : null;
  }

  private casillaBajoPuntero(): Casilla3d | null {
    const mallas = [...this.casillas.values()].map((c) => c.malla);
    const [golpe] = this.raycaster.intersectObjects(mallas, false);
    return golpe ? (this.casillas.get(golpe.object.userData['clave']) ?? null) : null;
  }

  // --- cleanup ---------------------------------------------------------------------------------

  private liberar(raiz: THREE.Object3D): void {
    raiz.traverse((o) => {
      if (o instanceof THREE.Mesh && o.geometry instanceof THREE.BoxGeometry) {
        // Ruin walls own their geometry; shared geometries are freed in `destruir`
        o.geometry.dispose();
      }
    });
  }

  private destruir(): void {
    cancelAnimationFrame(this.raf);
    if (!this.renderer) {
      return;
    }
    const lienzo = this.renderer.domElement;
    lienzo.removeEventListener('pointerdown', this.alPulsar);
    lienzo.removeEventListener('pointerup', this.alSoltar);
    lienzo.removeEventListener('pointermove', this.alMover);
    lienzo.removeEventListener('pointerleave', this.alSalir);
    this.controles?.dispose();
    this.escena.traverse((o) => {
      if (o instanceof THREE.Mesh || o instanceof THREE.LineSegments || o instanceof THREE.Points) {
        o.geometry.dispose();
        (Array.isArray(o.material) ? o.material : [o.material]).forEach((m: THREE.Material) =>
          m.dispose(),
        );
      }
    });
    Object.values(this.geo).forEach((g) => g.dispose());
    Object.values(this.modelos).forEach((g) => g.dispose());
    Object.values(this.mat).forEach((m) => m.dispose());
    this.superficies.forEach((s) => Object.values(s).forEach((t) => t.dispose()));
    this.escena.environment?.dispose();
    this.renderer.dispose();
  }
}

/** Titans and big monsters tower over light vehicles. */
function escalaVehiculo(heridas: number): number {
  return heridas >= 24 ? 1.4 : heridas >= 14 ? 1.2 : 1;
}

function clave(c: Casilla): string {
  return `${c[0]},${c[1]}`;
}
