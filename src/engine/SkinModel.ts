import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { modelParts, type Look, type ModelOpts } from './Models';
import type { Rig } from './Rig';

/*
 * Creatures made from Blender models. The pieces (a head, a leg, a tail) are placed on a `Rig` in its rest pose and
 * merged into one skinned mesh for each material, so a whole creature is one or two draw calls however many pieces and
 * joints it has.
 */

/** Weights of a point (in the rig's own space): joint names with their shares, four at most. */
export type Weigh = (p: THREE.Vector3) => ReadonlyArray<readonly [string, number]>;

export interface Piece {
  model: string;
  look: Look;
  /** slots that shine by themselves, drawn with the `lamp` material; a colour above 1 blooms */
  lights?: Record<string, THREE.Color>;
  /** where the piece's origin goes, in the rig's space at rest */
  at: [number, number, number];
  scale?: number;
  mirror?: boolean;
  turn?: THREE.Euler;
  /** the joint that carries it, or how it bends between joints */
  joint: string | Weigh;
}

/** Merge the pieces onto the rig. Pieces of a model that did not load are left out. */
export function skinModels(rig: Rig, pieces: Piece[], o: ModelOpts & { lamp?: THREE.Material } = {}): THREE.SkinnedMesh[] {
  const index = new Map(rig.list.map((b, i) => [b.name, i]));
  const byMat = new Map<THREE.Material, THREE.BufferGeometry[]>();
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), at = new THREE.Vector3(), p = new THREE.Vector3();
  for (const piece of pieces) {
    const k = piece.scale ?? 1;
    m.compose(at.set(...piece.at), piece.turn ? q.setFromEuler(piece.turn) : q.identity(), s.set(piece.mirror ? -k : k, k, k));
    const parts = modelParts(piece.model, piece.look, o).map((x) => ({ geometry: x.geometry.clone(), material: x.material }));
    if (o.lamp) for (const [slot, c] of Object.entries(piece.lights ?? {})) for (const x of modelParts(piece.model, { [slot]: o.lamp }, o)) {
      const geometry = x.geometry.clone(), col = geometry.attributes.color;
      for (let i = 0; i < col.count; i++) col.setXYZ(i, col.getX(i) * c.r, col.getY(i) * c.g, col.getZ(i) * c.b);
      parts.push({ geometry, material: x.material });
    }
    for (const part of parts) {
      const g = part.geometry.applyMatrix4(m);
      if (piece.mirror) flip(g);
      const pos = g.attributes.position, n = pos.count, idx = new Uint8Array(n * 4), wts = new Float32Array(n * 4);
      const fixed = typeof piece.joint === 'string' ? index.get(piece.joint) ?? 0 : -1;
      for (let i = 0; i < n; i++) {
        if (fixed >= 0) { idx[i * 4] = fixed; wts[i * 4] = 1; continue; }
        const w = (piece.joint as Weigh)(p.fromBufferAttribute(pos, i));
        let sum = 0;
        for (const [, v] of w) sum += v;
        w.forEach(([name, v], j) => { idx[i * 4 + j] = index.get(name) ?? 0; wts[i * 4 + j] = v / (sum || 1); });
      }
      g.setAttribute('skinIndex', new THREE.BufferAttribute(idx, 4));
      g.setAttribute('skinWeight', new THREE.BufferAttribute(wts, 4));
      const list = byMat.get(part.material) ?? [];
      list.push(g);
      byMat.set(part.material, list);
    }
  }
  return [...byMat].map(([mat, list]) => {
    const mesh = new THREE.SkinnedMesh(mergeGeometries(list)!, mat);
    rig.root.parent!.add(mesh);
    mesh.updateMatrixWorld(true);
    mesh.bind(rig.skeleton, mesh.matrixWorld.clone());
    // measured in the rest pose, with room for bending
    mesh.geometry.computeBoundingSphere();
    mesh.boundingSphere = mesh.geometry.boundingSphere!.clone();
    mesh.boundingSphere.radius *= 1.35;
    return mesh;
  });
}

/** Turn the triangles round after a mirror, so they still face out. */
function flip(g: THREE.BufferGeometry) {
  const i = g.index!;
  const out = i.array.slice();
  for (let k = 0; k < out.length; k += 3) { const a = out[k]; out[k] = out[k + 1]; out[k + 1] = a; }
  g.setIndex(new THREE.BufferAttribute(out, 1));
}
