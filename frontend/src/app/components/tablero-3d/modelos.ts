import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { TipoFigura } from './holograma';

type Vec = [number, number, number];
type Partes = THREE.BufferGeometry[];

const {
  BoxGeometry: Caja,
  CapsuleGeometry: Capsula,
  ConeGeometry: Cono,
  CylinderGeometry: Cilindro,
  SphereGeometry: Esfera,
  TorusGeometry: Toro,
} = THREE;
const RECTO = Math.PI / 2;

/** Dome: the top half of a sphere. */
const cupula = (r: number) => new Esfera(r, 10, 6, 0, Math.PI * 2, 0, Math.PI / 2);

/** Places a primitive in the model: scaled, then rotated, then moved. */
function parte(
  geo: THREE.BufferGeometry,
  [x, y, z]: Vec,
  [rx, ry, rz]: Vec = [0, 0, 0],
  [sx, sy, sz]: Vec = [1, 1, 1],
) {
  return geo.scale(sx, sy, sz).rotateX(rx).rotateY(ry).rotateZ(rz).translate(x, y, z);
}

/** Left and right copies of a part, mirrored on the x axis. */
function par(
  crear: () => THREE.BufferGeometry,
  [x, y, z]: Vec,
  [rx, ry, rz]: Vec = [0, 0, 0],
  s?: Vec,
) {
  return [
    parte(crear(), [x, y, z], [rx, ry, rz], s),
    parte(crear(), [-x, y, z], [rx, -ry, -rz], s),
  ];
}

/** One geometry per model: a single draw call per figure, however detailed. */
function unir(partes: Partes, escala = 1): THREE.BufferGeometry {
  const modelo = mergeGeometries(partes).scale(escala, escala, escala);
  partes.forEach((p) => p.dispose());
  modelo.computeBoundingBox();
  return modelo;
}

// --- infantry ------------------------------------------------------------------------------------

/** Armoured body facing +z, about 0.36 tall: legs, belt, pack, helmet, pauldrons and arms. */
function armadura(): Partes {
  return [
    ...par(() => new Capsula(0.026, 0.07, 3, 8), [0.034, 0.068, 0]),
    ...par(() => new Caja(0.036, 0.03, 0.058), [0.034, 0.015, 0.012]),
    ...par(() => new Caja(0.034, 0.03, 0.014), [0.034, 0.075, 0.026]),
    parte(new Cilindro(0.058, 0.05, 0.024, 10), [0, 0.135, 0]),
    parte(new Caja(0.03, 0.026, 0.016), [0, 0.135, 0.054]),
    parte(new Cilindro(0.066, 0.052, 0.12, 8), [0, 0.205, 0]),
    parte(new Caja(0.088, 0.06, 0.03), [0, 0.218, 0.048], [-0.15, 0, 0]),
    parte(new Caja(0.1, 0.1, 0.055), [0, 0.225, -0.068]),
    ...par(() => new Cilindro(0.012, 0.015, 0.05, 6), [0.03, 0.29, -0.078]),
    parte(new Esfera(0.046, 12, 8), [0, 0.312, 0.004]),
    parte(new Caja(0.056, 0.014, 0.02), [0, 0.316, 0.04]),
    parte(new Caja(0.03, 0.024, 0.03), [0, 0.288, 0.038]),
    ...par(() => cupula(0.044), [0.082, 0.258, 0]),
    ...par(() => new Cilindro(0.046, 0.046, 0.012, 10), [0.082, 0.258, 0]),
    ...par(() => new Capsula(0.02, 0.06, 3, 6), [0.084, 0.198, 0.02], [0.5, 0, 0]),
  ];
}

/** Rifle at the hip: body, barrel, magazine and sight. */
function rifle(): Partes {
  return [
    parte(new Caja(0.032, 0.045, 0.15), [0.05, 0.19, 0.09]),
    parte(new Cilindro(0.011, 0.011, 0.09, 6), [0.05, 0.2, 0.205], [RECTO, 0, 0]),
    parte(new Caja(0.022, 0.055, 0.026), [0.05, 0.15, 0.08]),
    parte(new Caja(0.02, 0.02, 0.05), [0.05, 0.224, 0.07]),
  ];
}

/** A hero: the trooper with a banner, a crested helmet, an iron halo and a cloak. */
function heroe(): Partes {
  return [
    ...armadura(),
    ...rifle(),
    parte(new Cilindro(0.008, 0.008, 0.62, 6), [-0.11, 0.38, -0.04]),
    parte(new Cilindro(0.006, 0.006, 0.17, 6), [-0.11, 0.672, 0.035], [RECTO, 0, 0]),
    parte(new Caja(0.15, 0.13, 0.005), [-0.11, 0.6, 0.035], [0, RECTO, 0]),
    parte(new Cono(0.018, 0.045, 6), [-0.11, 0.713, -0.04]),
    parte(new Caja(0.012, 0.03, 0.075), [0, 0.355, -0.005]),
    parte(new Toro(0.052, 0.006, 4, 18), [0, 0.34, -0.075]),
    parte(new Caja(0.15, 0.2, 0.005), [0, 0.16, -0.105], [0.18, 0, 0]),
  ];
}

/** Jump trooper: twin thrusters with their flames, stabiliser vanes, chainsword and pistol. */
function asalto(): Partes {
  return [
    ...armadura(),
    ...par(() => new Cilindro(0.028, 0.022, 0.13, 8), [0.04, 0.24, -0.11], [-0.35, 0, 0]),
    ...par(() => new Cono(0.02, 0.08, 8), [0.04, 0.15, -0.14], [Math.PI - 0.35, 0, 0]),
    ...par(() => new Caja(0.12, 0.012, 0.05), [0.1, 0.3, -0.1], [0, 0, 0.5]),
    parte(new Caja(0.018, 0.03, 0.17), [0.085, 0.17, 0.13]),
    parte(new Caja(0.05, 0.012, 0.02), [0.085, 0.17, 0.05]),
    parte(new Caja(0.03, 0.045, 0.05), [0.085, 0.165, 0.025]),
    parte(new Caja(0.02, 0.035, 0.06), [-0.085, 0.18, 0.07]),
    parte(new Cilindro(0.008, 0.008, 0.04, 6), [-0.085, 0.19, 0.11], [RECTO, 0, 0]),
  ];
}

/** Rider hunched over an armoured bike with twin guns and a headlamp. */
function motorista(): Partes {
  return [
    // Bike
    parte(new Cilindro(0.065, 0.065, 0.03, 14), [0, 0.065, 0.15], [0, 0, RECTO]),
    parte(new Cilindro(0.065, 0.065, 0.045, 14), [0, 0.065, -0.14], [0, 0, RECTO]),
    parte(new Caja(0.07, 0.07, 0.26), [0, 0.12, 0]),
    parte(new Caja(0.11, 0.08, 0.09), [0, 0.17, 0.12], [-0.4, 0, 0]),
    parte(new Caja(0.1, 0.07, 0.1), [0, 0.13, -0.02]),
    parte(new Caja(0.06, 0.02, 0.1), [0, 0.17, -0.08]),
    parte(new Caja(0.14, 0.012, 0.012), [0, 0.21, 0.08]),
    parte(new Cilindro(0.018, 0.018, 0.02, 8), [0, 0.17, 0.17], [RECTO, 0, 0]),
    ...par(() => new Cilindro(0.008, 0.008, 0.12, 6), [0.035, 0.16, 0.2], [RECTO, 0, 0]),
    ...par(() => new Cilindro(0.012, 0.012, 0.12, 6), [0.05, 0.1, -0.14], [RECTO, 0, 0]),
    // Rider
    ...par(() => new Capsula(0.022, 0.06, 3, 6), [0.045, 0.19, -0.04], [RECTO, 0, 0]),
    ...par(() => new Capsula(0.02, 0.06, 3, 6), [0.055, 0.14, 0], [0.3, 0, 0]),
    parte(new Cilindro(0.06, 0.048, 0.11, 8), [0, 0.27, -0.05], [0.25, 0, 0]),
    parte(new Caja(0.09, 0.08, 0.045), [0, 0.29, -0.11], [0.25, 0, 0]),
    parte(new Esfera(0.042, 12, 8), [0, 0.36, -0.01]),
    parte(new Caja(0.05, 0.012, 0.018), [0, 0.362, 0.025]),
    ...par(() => cupula(0.04), [0.075, 0.31, -0.04]),
    ...par(() => new Capsula(0.018, 0.07, 3, 6), [0.07, 0.25, 0.03], [1.1, 0, 0]),
  ];
}

/** Six-legged xenos beast with a ridged carapace, scything talons and a tail. */
function bestia(): Partes {
  return [
    parte(new Capsula(0.06, 0.14, 4, 10), [0, 0.15, 0], [RECTO, 0, 0]),
    ...[-0.08, 0, 0.08].map((z) => parte(cupula(0.055), [0, 0.18, z], [0, 0, 0], [1, 0.6, 1.2])),
    parte(new Esfera(0.045, 10, 8), [0, 0.17, 0.15], [0, 0, 0], [0.9, 0.8, 1.3]),
    parte(new Cono(0.03, 0.08, 6), [0, 0.21, 0.12], [-RECTO - 0.3, 0, 0]),
    ...par(() => new Cono(0.008, 0.05, 5), [0.02, 0.14, 0.2], [RECTO, 0, 0]),
    ...[-0.07, 0, 0.07].flatMap((z) => [
      ...par(() => new Cilindro(0.01, 0.012, 0.1, 5), [0.09, 0.17, z], [0, 0, -1.1]),
      ...par(() => new Cilindro(0.004, 0.008, 0.17, 5), [0.15, 0.085, z], [0, 0, 0.3]),
    ]),
    ...par(() => new Caja(0.012, 0.012, 0.12), [0.06, 0.24, 0.13], [-0.6, 0, 0]),
    ...par(() => new Cono(0.012, 0.14, 4), [0.07, 0.27, 0.22], [1.9, 0, 0]),
    parte(new Cono(0.035, 0.14, 6), [0, 0.15, -0.2], [-RECTO, 0, 0]),
  ];
}

// --- big models ----------------------------------------------------------------------------------

/** Battle tank facing +z: tracks and road wheels, sloped glacis, sponsons, turret and gun. */
function tanque(): Partes {
  return [
    ...par(() => new Caja(0.2, 0.2, 1.12), [0.44, 0.12, 0]),
    ...par(() => new Caja(0.24, 0.03, 1.16), [0.44, 0.235, 0]),
    ...[-0.4, -0.2, 0, 0.2, 0.4].flatMap((z) =>
      par(() => new Cilindro(0.075, 0.075, 0.21, 10), [0.44, 0.09, z], [0, 0, RECTO]),
    ),
    ...[-0.52, 0.52].flatMap((z) =>
      par(() => new Cilindro(0.09, 0.09, 0.22, 10), [0.44, 0.14, z], [0, 0, RECTO]),
    ),
    parte(new Caja(0.66, 0.24, 0.95), [0, 0.22, -0.03]),
    parte(new Caja(0.66, 0.04, 0.3), [0, 0.27, 0.5], [0.5, 0, 0]),
    parte(new Caja(0.4, 0.03, 0.25), [0, 0.355, -0.36]),
    ...par(() => new Cilindro(0.03, 0.03, 0.18, 8), [0.2, 0.42, -0.45]),
    ...par(() => new Caja(0.08, 0.1, 0.18), [0.38, 0.3, 0.12]),
    ...par(() => new Cilindro(0.015, 0.015, 0.16, 6), [0.38, 0.3, 0.28], [RECTO, 0, 0]),
    parte(new Cilindro(0.2, 0.26, 0.18, 8), [0, 0.43, -0.02]),
    parte(new Cilindro(0.07, 0.07, 0.03, 10), [0.06, 0.535, -0.08]),
    parte(new Caja(0.16, 0.12, 0.08), [0, 0.43, 0.22]),
    parte(new Cilindro(0.035, 0.035, 0.55, 10), [0, 0.44, 0.5], [RECTO, 0, 0]),
    parte(new Cilindro(0.05, 0.05, 0.07, 8), [0, 0.44, 0.78], [RECTO, 0, 0]),
    parte(new Cilindro(0.025, 0.03, 0.04, 8), [0.14, 0.53, 0.06], [RECTO, 0, 0]),
    parte(new Cilindro(0.004, 0.004, 0.22, 4), [-0.12, 0.62, -0.12]),
  ];
}

/** Walking sarcophagus: stomping legs, a crushing fist, a twin-barrelled gun arm and smokestacks. */
function caminante(): Partes {
  return [
    ...par(() => new Caja(0.12, 0.04, 0.16), [0.11, 0.02, 0.02]),
    ...par(() => new Cilindro(0.045, 0.055, 0.16, 8), [0.11, 0.12, 0]),
    ...par(() => new Caja(0.09, 0.07, 0.05), [0.11, 0.2, 0.045]),
    ...par(() => new Cilindro(0.05, 0.045, 0.12, 8), [0.09, 0.26, -0.01], [0, 0, 0.25]),
    parte(new Caja(0.24, 0.08, 0.14), [0, 0.33, 0]),
    parte(new Caja(0.32, 0.3, 0.26), [0, 0.5, 0]),
    parte(new Caja(0.2, 0.2, 0.03), [0, 0.5, 0.14], [-0.12, 0, 0]),
    parte(new Toro(0.05, 0.01, 4, 16), [0, 0.52, 0.165]),
    parte(new Caja(0.08, 0.06, 0.07), [0, 0.66, 0.08]),
    parte(new Caja(0.24, 0.18, 0.08), [0, 0.53, -0.16]),
    ...par(() => new Esfera(0.09, 10, 8), [0.21, 0.58, 0]),
    ...par(() => new Cilindro(0.025, 0.025, 0.14, 8), [0.08, 0.68, -0.1]),
    // Fist with three fingers
    parte(new Caja(0.12, 0.2, 0.14), [-0.24, 0.42, 0.06]),
    ...[0, 1, 2].map((i) => parte(new Caja(0.025, 0.07, 0.03), [-0.27 + i * 0.03, 0.3, 0.1])),
    // Twin-barrelled gun arm
    parte(new Caja(0.11, 0.12, 0.22), [0.24, 0.47, 0.08]),
    ...[0.22, 0.26].map((x) =>
      parte(new Cilindro(0.02, 0.02, 0.16, 8), [x, 0.47, 0.26], [RECTO, 0, 0]),
    ),
  ];
}

/** Winged monster on digitigrade legs: horns, clawed arms, spined back and a long tail. */
function monstruo(): Partes {
  return [
    ...par(() => new Capsula(0.055, 0.1, 4, 8), [0.12, 0.38, 0.03], [-0.36, 0, 0.1]),
    ...par(() => new Capsula(0.04, 0.16, 4, 8), [0.13, 0.19, 0.01], [0.42, 0, 0]),
    ...par(() => new Caja(0.07, 0.035, 0.15), [0.13, 0.025, 0.03]),
    ...par(() => new Cono(0.015, 0.05, 4), [0.13, 0.02, 0.11], [RECTO, 0, 0]),
    parte(new Esfera(0.11, 12, 8), [0, 0.46, -0.03]),
    parte(new Esfera(0.18, 14, 10), [0, 0.66, 0.02], [0, 0, 0], [1.1, 1, 0.8]),
    parte(new Caja(0.2, 0.14, 0.04), [0, 0.68, 0.15]),
    parte(new Esfera(0.08, 12, 8), [0, 0.84, 0.12]),
    parte(new Caja(0.09, 0.04, 0.08), [0, 0.79, 0.16]),
    ...par(() => new Cono(0.02, 0.14, 6), [0.06, 0.92, 0.08], [-0.5, 0, -0.6]),
    ...par(() => new Capsula(0.045, 0.16, 4, 8), [0.24, 0.68, 0.02], [0.2, 0, 0.5]),
    ...par(() => new Capsula(0.04, 0.15, 4, 8), [0.3, 0.5, 0.1], [0.8, 0, 0.1]),
    ...par(() => new Cono(0.02, 0.1, 4), [0.31, 0.42, 0.2], [1.8, 0, 0]),
    ...par(() => new Caja(0.45, 0.3, 0.006), [0.3, 0.88, -0.18], [0, 0.6, -0.4]),
    ...[0.62, 0.72, 0.82].map((y) => parte(new Cono(0.02, 0.08, 5), [0, y, -0.13], [-1.2, 0, 0])),
    parte(new Cono(0.05, 0.35, 6), [0, 0.38, -0.3], [-2, 0, 0]),
  ];
}

/** Flyer on its flight stand: swept wings, cockpit, twin engines, tail fins and missiles. */
function aeronave(): Partes {
  return [
    parte(new Cilindro(0.18, 0.2, 0.025, 24), [0, 0.0125, 0]),
    parte(new Cilindro(0.008, 0.008, 0.5, 6), [0, 0.26, 0]),
    parte(new Capsula(0.06, 0.5, 4, 10), [0, 0.55, 0], [RECTO, 0, 0]),
    parte(new Cono(0.06, 0.14, 10), [0, 0.55, 0.38], [RECTO, 0, 0]),
    parte(new Esfera(0.045, 10, 8), [0, 0.6, 0.17], [0, 0, 0], [1, 0.8, 1.6]),
    ...par(() => new Caja(0.42, 0.015, 0.18), [0.24, 0.53, -0.02], [0, 0.35, 0]),
    ...par(() => new Cilindro(0.012, 0.012, 0.14, 6), [0.4, 0.51, -0.06], [RECTO, 0, 0]),
    ...par(() => new Cilindro(0.04, 0.045, 0.18, 10), [0.08, 0.55, -0.25], [RECTO, 0, 0]),
    ...par(() => new Caja(0.012, 0.12, 0.12), [0.06, 0.64, -0.3], [0, 0, -0.35]),
    ...par(() => new Caja(0.16, 0.012, 0.09), [0.1, 0.56, -0.32]),
    ...par(() => new Cilindro(0.008, 0.008, 0.12, 6), [0.04, 0.51, 0.36], [RECTO, 0, 0]),
  ];
}

/** War engine: armoured legs, carapace with a cockpit, battle cannon arm and a huge chainsword. */
function titan(): Partes {
  return [
    ...par(() => new Caja(0.14, 0.05, 0.22), [0.16, 0.025, 0.03]),
    ...par(() => new Cilindro(0.05, 0.065, 0.3, 8), [0.16, 0.2, -0.02], [0.15, 0, 0]),
    ...par(() => new Caja(0.1, 0.22, 0.04), [0.16, 0.22, 0.05], [0.15, 0, 0]),
    ...par(() => new Esfera(0.06, 10, 8), [0.16, 0.36, 0]),
    ...par(() => new Caja(0.1, 0.1, 0.05), [0.16, 0.38, 0.06]),
    ...par(() => new Cilindro(0.055, 0.05, 0.26, 8), [0.13, 0.5, -0.04], [-0.3, 0, 0.12]),
    parte(new Caja(0.3, 0.1, 0.16), [0, 0.64, -0.04]),
    parte(new Caja(0.42, 0.26, 0.34), [0, 0.8, -0.02]),
    parte(new Caja(0.46, 0.06, 0.4), [0, 0.95, -0.04]),
    parte(new Caja(0.42, 0.04, 0.18), [0, 0.9, 0.2], [0.6, 0, 0]),
    parte(new Caja(0.14, 0.1, 0.12), [0, 0.8, 0.2]),
    parte(new Caja(0.1, 0.02, 0.02), [0, 0.82, 0.265]),
    ...par(() => cupula(0.1), [0.27, 0.9, -0.02], [0, 0, 0], [1, 0.7, 1.1]),
    ...par(() => new Caja(0.1, 0.16, 0.12), [0.3, 0.76, 0]),
    ...par(() => new Cilindro(0.03, 0.03, 0.2, 8), [0.12, 1.02, -0.18]),
    parte(new Caja(0.12, 0.08, 0.14), [0.1, 1.02, 0.02]),
    // Battle cannon
    parte(new Caja(0.12, 0.12, 0.3), [0.32, 0.64, 0.12]),
    parte(new Cilindro(0.035, 0.035, 0.4, 10), [0.32, 0.64, 0.45], [RECTO, 0, 0]),
    parte(new Cilindro(0.05, 0.05, 0.06, 10), [0.32, 0.64, 0.66], [RECTO, 0, 0]),
    // Chainsword
    parte(new Caja(0.1, 0.12, 0.14), [-0.32, 0.62, 0.08]),
    parte(new Caja(0.04, 0.1, 0.7), [-0.32, 0.6, 0.5]),
  ];
}

/** Shared geometry for each kind of figure, with its bounding box; the caller disposes it. */
export function crearModelos(): Record<TipoFigura, THREE.BufferGeometry> {
  return {
    escuadra: unir([...armadura(), ...rifle()]),
    personaje: unir(heroe()),
    asalto: unir(asalto()),
    motorista: unir(motorista()),
    bestia: unir(bestia()),
    vehiculo: unir(tanque()),
    caminante: unir(caminante()),
    monstruo: unir(monstruo(), 0.8),
    aeronave: unir(aeronave()),
    titan: unir(titan(), 0.85),
  };
}
