import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { TipoFigura } from './holograma';

type Vec = [number, number, number];

/** Places a primitive in the model: rotated first, then moved. */
function parte(geo: THREE.BufferGeometry, [x, y, z]: Vec, [rx, ry, rz]: Vec = [0, 0, 0]) {
  return geo.rotateX(rx).rotateY(ry).rotateZ(rz).translate(x, y, z);
}

/** Left and right copies of a part, mirrored on the x axis. */
function par(crear: () => THREE.BufferGeometry, [x, y, z]: Vec, [rx, ry, rz]: Vec = [0, 0, 0]) {
  return [parte(crear(), [x, y, z], [rx, ry, rz]), parte(crear(), [-x, y, z], [rx, -ry, -rz])];
}

/** One geometry per model: a single draw call per figure, however detailed. */
function unir(partes: THREE.BufferGeometry[]): THREE.BufferGeometry {
  const modelo = mergeGeometries(partes);
  partes.forEach((p) => p.dispose());
  return modelo;
}

/** Armoured trooper facing +z, about 0.36 tall: helmet, pack, pauldrons and a rifle at the hip. */
function trooper(): THREE.BufferGeometry[] {
  const { BoxGeometry: Caja, CapsuleGeometry: Capsula, CylinderGeometry: Cilindro } = THREE;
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
    parte(new THREE.SphereGeometry(0.046, 12, 8), [0, 0.312, 0.004]),
    parte(new Caja(0.056, 0.014, 0.02), [0, 0.316, 0.04]),
    parte(new Caja(0.03, 0.024, 0.03), [0, 0.288, 0.038]),
    ...par(
      () => new THREE.SphereGeometry(0.044, 10, 6, 0, Math.PI * 2, 0, Math.PI / 2),
      [0.082, 0.258, 0],
    ),
    ...par(() => new Cilindro(0.046, 0.046, 0.012, 10), [0.082, 0.258, 0]),
    ...par(() => new Capsula(0.02, 0.06, 3, 6), [0.084, 0.198, 0.02], [0.5, 0, 0]),
    // Rifle: body, barrel, magazine and sight
    parte(new Caja(0.032, 0.045, 0.15), [0.05, 0.19, 0.09]),
    parte(new Cilindro(0.011, 0.011, 0.09, 6), [0.05, 0.2, 0.205], [Math.PI / 2, 0, 0]),
    parte(new Caja(0.022, 0.055, 0.026), [0.05, 0.15, 0.08]),
    parte(new Caja(0.02, 0.02, 0.05), [0.05, 0.224, 0.07]),
  ];
}

/** A hero: the trooper with a banner, a crested helmet, an iron halo and a cloak. */
function heroe(): THREE.BufferGeometry[] {
  const { BoxGeometry: Caja, CylinderGeometry: Cilindro } = THREE;
  return [
    ...trooper(),
    parte(new Cilindro(0.008, 0.008, 0.62, 6), [-0.11, 0.38, -0.04]),
    parte(new Cilindro(0.006, 0.006, 0.17, 6), [-0.11, 0.672, 0.035], [Math.PI / 2, 0, 0]),
    parte(new THREE.PlaneGeometry(0.15, 0.13, 2, 2), [-0.11, 0.6, 0.035], [0, Math.PI / 2, 0]),
    parte(new THREE.ConeGeometry(0.018, 0.045, 6), [-0.11, 0.713, -0.04]),
    parte(new Caja(0.012, 0.03, 0.075), [0, 0.355, -0.005]),
    parte(new THREE.TorusGeometry(0.052, 0.006, 4, 18), [0, 0.34, -0.075]),
    parte(new THREE.PlaneGeometry(0.15, 0.2, 2, 3), [0, 0.16, -0.105], [0.18, 0, 0]),
  ];
}

/** Battle tank facing +z: tracks and road wheels, sloped glacis, sponsons, turret and gun. */
function tanque(): THREE.BufferGeometry[] {
  const { BoxGeometry: Caja, CylinderGeometry: Cilindro } = THREE;
  const recto = Math.PI / 2;
  return [
    ...par(() => new Caja(0.2, 0.2, 1.12), [0.44, 0.12, 0]),
    ...par(() => new Caja(0.24, 0.03, 1.16), [0.44, 0.235, 0]),
    ...[-0.4, -0.2, 0, 0.2, 0.4].flatMap((z) =>
      par(() => new Cilindro(0.075, 0.075, 0.21, 10), [0.44, 0.09, z], [0, 0, recto]),
    ),
    ...[-0.52, 0.52].flatMap((z) =>
      par(() => new Cilindro(0.09, 0.09, 0.22, 10), [0.44, 0.14, z], [0, 0, recto]),
    ),
    parte(new Caja(0.66, 0.24, 0.95), [0, 0.22, -0.03]),
    parte(new Caja(0.66, 0.04, 0.3), [0, 0.27, 0.5], [0.5, 0, 0]),
    parte(new Caja(0.4, 0.03, 0.25), [0, 0.355, -0.36]),
    ...par(() => new Cilindro(0.03, 0.03, 0.18, 8), [0.2, 0.42, -0.45]),
    ...par(() => new Caja(0.08, 0.1, 0.18), [0.38, 0.3, 0.12]),
    ...par(() => new Cilindro(0.015, 0.015, 0.16, 6), [0.38, 0.3, 0.28], [recto, 0, 0]),
    parte(new Cilindro(0.2, 0.26, 0.18, 8), [0, 0.43, -0.02]),
    parte(new Cilindro(0.07, 0.07, 0.03, 10), [0.06, 0.535, -0.08]),
    parte(new Caja(0.16, 0.12, 0.08), [0, 0.43, 0.22]),
    parte(new Cilindro(0.035, 0.035, 0.55, 10), [0, 0.44, 0.5], [recto, 0, 0]),
    parte(new Cilindro(0.05, 0.05, 0.07, 8), [0, 0.44, 0.78], [recto, 0, 0]),
    parte(new Cilindro(0.025, 0.03, 0.04, 8), [0.14, 0.53, 0.06], [recto, 0, 0]),
    parte(new Cilindro(0.004, 0.004, 0.22, 4), [-0.12, 0.62, -0.12]),
  ];
}

/** Shared geometry for each kind of figure; the caller disposes it. */
export function crearModelos(): Record<TipoFigura, THREE.BufferGeometry> {
  return { escuadra: unir(trooper()), personaje: unir(heroe()), vehiculo: unir(tanque()) };
}
