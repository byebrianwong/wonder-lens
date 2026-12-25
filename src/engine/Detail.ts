import * as THREE from 'three';

/*
 * Copies of a thing that swap to simpler versions with distance, and drop out behind the camera.
 *
 * The renderer says where the eye is (`viewFrom`) before it draws; each `DetailField` in the scene then sorts its
 * copies as three.js walks the scene for the frame. The instance buffers are only written when a copy changes version.
 */

export interface Part {
  geometry: THREE.BufferGeometry;
  material: THREE.Material;
  /** what it draws its shadow with, where the usual one will not do */
  depth?: THREE.Material;
  /** overrides the field's */
  castShadow?: boolean;
}

const eye = new THREE.Vector3(), forward = new THREE.Vector3();
let ready = false;
/** scales every switching distance; below 1 on slower machines */
let reach = 1;
/** The same for shaders: the eye, and in w the scale of the distances (0 until a camera has been given). */
export const eyeUniform = { value: new THREE.Vector4() };

/** Where the next frame is seen from. */
export function viewFrom(camera: THREE.Camera) {
  camera.updateMatrixWorld();
  eye.setFromMatrixPosition(camera.matrixWorld);
  forward.set(0, 0, -1).transformDirection(camera.matrixWorld);
  eyeUniform.value.set(eye.x, eye.y, eye.z, reach);
  ready = true;
}
export function setDetail(scale: number) { reach = scale; }

export interface DetailOpts {
  /** a copy uses version i while it is closer than ranges[i] (world units, for a copy of scale 1); the last version has no limit */
  ranges: number[];
  castShadow?: boolean;
  receiveShadow?: boolean;
  /** copies further than this behind the eye are not drawn (they could still cast a shadow into view, so not 0) */
  behind?: number;
}

const HIDDEN = 255;
const inverse = new THREE.Matrix4(), at = new THREE.Vector3(), dir = new THREE.Vector3(), centre = new THREE.Vector3();

export class DetailField extends THREE.Group {
  private readonly total: number;
  private readonly copies: THREE.Matrix4[];
  private readonly o: DetailOpts;
  private readonly tints?: Array<THREE.Color | undefined>;
  private readonly state: Uint8Array;
  private readonly spots: Float32Array;
  private readonly scales: Float32Array;
  private readonly layersOf: THREE.InstancedMesh[][];

  /** `versions` go from the full model to the simplest one; `copies` are their places in this group's space. */
  constructor(versions: Part[][], copies: THREE.Matrix4[], o: DetailOpts, tints?: Array<THREE.Color | undefined>) {
    super();
    const n = copies.length;
    this.total = n; this.copies = copies; this.o = o; this.tints = tints;
    this.userData.keep = true;
    this.state = new Uint8Array(n);
    this.spots = new Float32Array(n * 3);
    this.scales = new Float32Array(n);
    const all = new THREE.Box3(), part = new THREE.Box3();
    versions[0]?.forEach((p) => { p.geometry.computeBoundingBox(); all.union(p.geometry.boundingBox!); });
    all.getCenter(centre);
    const sphere = new THREE.Box3();
    copies.forEach((m, i) => {
      at.copy(centre).applyMatrix4(m).toArray(this.spots, i * 3);
      this.scales[i] = m.getMaxScaleOnAxis();
      sphere.union(part.copy(all).applyMatrix4(m));
    });
    const bounds = sphere.getBoundingSphere(new THREE.Sphere());
    const tinted = !!tints?.some(Boolean);
    this.layersOf = versions.map((parts, v) => parts.map(({ geometry, material, depth, castShadow }) => {
      const im = new THREE.InstancedMesh(geometry, material, n);
      copies.forEach((m, i) => { im.setMatrixAt(i, m); if (tinted) im.setColorAt(i, tints![i] ?? WHITE); });
      im.castShadow = castShadow ?? o.castShadow ?? true; im.receiveShadow = o.receiveShadow ?? false;
      im.boundingSphere = bounds.clone(); // of every copy, whichever are drawn
      if (depth) im.customDepthMaterial = depth;
      im.userData.keep = true;
      im.visible = v === 0; // until the first frame, all of them in full
      this.add(im);
      return im;
    }));
  }

  override updateMatrixWorld(force?: boolean) {
    super.updateMatrixWorld(force);
    if (ready && this.visible && this.layersOf.length) this.sort();
  }

  private sort() {
    // the eye in this group's space; distances there are scaled by the group
    inverse.copy(this.matrixWorld).invert();
    const unit = this.matrixWorld.getMaxScaleOnAxis();
    at.copy(eye).applyMatrix4(inverse); dir.copy(forward).transformDirection(inverse);
    const { ranges, behind = 30 } = this.o, { spots, scales, state } = this;
    const last = this.layersOf.length - 1;
    let changed = false;
    for (let i = 0; i < this.total; i++) {
      const x = spots[i * 3] - at.x, y = spots[i * 3 + 1] - at.y, z = spots[i * 3 + 2] - at.z;
      const was = state[i];
      let now = last;
      if ((x * dir.x + y * dir.y + z * dir.z) * unit < -behind) now = HIDDEN;
      else {
        const d = Math.sqrt(x * x + y * y + z * z) / (scales[i] * reach);
        // a little further to step down than to step up, so nothing flickers between two versions
        for (let v = 0; v < last; v++) if (d < ranges[v] * (was <= v ? 1.08 : 1)) { now = v; break; }
      }
      if (now !== was) { state[i] = now; changed = true; }
    }
    if (!changed && this.userData.sorted) return;
    this.userData.sorted = true;
    this.layersOf.forEach((meshes, v) => {
      let n = 0;
      for (let i = 0; i < this.total; i++) {
        if (state[i] !== v) continue;
        for (const m of meshes) { m.setMatrixAt(n, this.copies[i]); if (m.instanceColor) m.setColorAt(n, this.tints![i] ?? WHITE); }
        n++;
      }
      for (const m of meshes) { m.count = n; m.visible = n > 0; m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; }
    });
  }
}
const WHITE = new THREE.Color(1, 1, 1);
