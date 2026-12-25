import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { charToon } from './Paint';

/*
 * Figures in a few draw calls. A person is built from about 36 meshes hung on joints (groups placed at the shoulder,
 * elbow, hip and so on), and every mesh is a draw call, twice over when it casts a shadow. `skinFigure` merges them
 * into one skinned mesh per material, with each part tied to the joint it hung on, so the joints still pose the figure
 * as before and the code that animates them does not change.
 */

const plainMats = new Map<string, THREE.Material>();
/**
 * Give every plain-coloured cel material under `root` (charToon or toon, no map) one shared material per shading style,
 * with the colour moved into the geometry's vertex colours, so a merge can put a figure's skin, socks and shoes (or a
 * room of furniture) into one draw call. Geometries are cloned first, since primitives are often shared. Do not use it
 * on a material whose colour changes later.
 */
export function unify(root: THREE.Object3D) {
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || (m as THREE.InstancedMesh).isInstancedMesh || Array.isArray(m.material) || leftAlone(m)) return;
    const mat = m.material as THREE.MeshToonMaterial;
    if (mat.type !== 'MeshToonMaterial' || mat.map || mat.vertexColors || mat.transparent || mat.emissiveMap) return;
    const rim = (mat.userData.rim as { value: number } | undefined)?.value;
    const key = `${rim ?? 'toon'}|${mat.emissive.getHexString()}|${mat.side}|${mat.gradientMap?.uuid}`;
    let shared = plainMats.get(key);
    if (!shared) {
      const look = { color: 0xffffff, emissive: mat.emissive.clone(), side: mat.side, gradientMap: mat.gradientMap, vertexColors: true };
      shared = rim !== undefined ? charToon({ rim, ...look }) : new THREE.MeshToonMaterial(look);
      plainMats.set(key, shared);
    }
    const g = m.geometry.clone();
    const n = g.attributes.position.count, c = mat.color, arr = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { arr[i * 3] = c.r; arr[i * 3 + 1] = c.g; arr[i * 3 + 2] = c.b; }
    g.setAttribute('color', new THREE.BufferAttribute(arr, 3));
    m.geometry = g;
    m.material = shared;
  });
  return root;
}

/** Marked to stay a mesh of its own: `keep` (see mergeStatic) or `keepMesh`. */
const leftAlone = (o: THREE.Object3D) => !!(o.userData.keep || o.userData.keepMesh);

/**
 * Mark a prop so `skinFigure` leaves it alone: anything that is shown and hidden, or handed from one joint to another.
 * (A prop that only turns or slides can be one of the `movers` instead.)
 */
export function keepApart<T extends THREE.Object3D>(o: T): T { o.traverse((c) => { c.userData.keepMesh = true; }); return o; }

/** the joints of a figure made by makeAdult or makeKid */
interface Jointed { group: THREE.Group; pelvis: THREE.Group; spine: THREE.Group; neck: THREE.Group; head: THREE.Group; shoulder: THREE.Group[]; elbow: THREE.Group[]; hip: THREE.Group[]; knee: THREE.Group[]; hand: THREE.Object3D[] }
export const jointsOf = (f: Jointed): THREE.Object3D[] => [f.pelvis, f.spine, f.neck, f.head, ...f.shoulder, ...f.elbow, ...f.hip, ...f.knee];

/** One of the meshes a merged mesh was made from: the mover it rides on, where it sits on that, and its size. */
interface Part { bone: THREE.Object3D; place: THREE.Matrix4; box: THREE.Box3 }
const partsOf = new WeakMap<THREE.Object3D, Part[]>();

/**
 * Bring the boxes of the merged figures under `root` up to date with the pose they stand in, for `Box3.setFromObject`.
 * A merged mesh's box is otherwise from the pose it was built in. World matrices must be up to date.
 */
export function measurePose(root: THREE.Object3D) {
  const inv = new THREE.Matrix4(), at = new THREE.Matrix4(), part = new THREE.Box3();
  root.traverse((o) => {
    const parts = partsOf.get(o), box = (o as THREE.SkinnedMesh).boundingBox;
    if (!parts || !box) return;
    inv.copy(o.matrixWorld).invert();
    box.makeEmpty();
    for (const p of parts) box.union(part.copy(p.box).applyMatrix4(at.multiplyMatrices(inv, p.bone.matrixWorld).multiply(p.place)));
  });
}

/**
 * Merge every mesh under `root` into one skinned mesh per material, tied to its nearest ancestor among `movers` (or to
 * the root). Call it once the figure is dressed. The pose it has now does not matter: a mover keeps turning, sliding and
 * scaling its part, and everything between two movers is frozen as it is.
 *
 * Hiding a mover does not hide its part: use `keepApart` for props that come and go. Meshes with several materials,
 * transparent, instanced and already skinned ones stay as they are. `reach` is how far (in the root's units) parts can
 * travel from where they are now, for the sphere that decides whether the figure is in view; the default suits a person
 * moving on the spot.
 */
export function skinFigure(root: THREE.Object3D, movers: THREE.Object3D[], o: { hands?: THREE.Object3D[]; reach?: number } = {}) {
  unify(root);
  root.updateWorldMatrix(true, true);
  const bones = [root, ...movers.filter((m) => m !== root)];
  const boneOf = new Map(bones.map((b, i) => [b, i]));
  const fromRoot = new THREE.Matrix4().copy(root.matrixWorld).invert();
  // from the root's space to each bone's, as they stand now
  const inverses = bones.map((b) => new THREE.Matrix4().multiplyMatrices(fromRoot, b.matrixWorld).invert());
  const buckets = new Map<string, { mat: THREE.Material; geos: THREE.BufferGeometry[]; cast: boolean; receive: boolean; outline: boolean; order: number; parts: Part[] }>();
  const gone: THREE.Mesh[] = [];
  const rel = new THREE.Matrix4();
  root.traverse((obj) => {
    const m = obj as THREE.Mesh;
    if (!m.isMesh || leftAlone(m) || (m as THREE.SkinnedMesh).isSkinnedMesh || (m as THREE.InstancedMesh).isInstancedMesh || Array.isArray(m.material) || m.material.transparent) return;
    let hidden = false;
    for (let p: THREE.Object3D | null = m; p && p !== root; p = p.parent) if (!p.visible) hidden = true;
    if (hidden) return;
    let at: THREE.Object3D | null = m;
    while (at && !boneOf.has(at)) at = at.parent;
    if (!at) return;
    gone.push(m);
    const geo = m.geometry.index ? m.geometry.toNonIndexed() : m.geometry.clone();
    const isInk = !!m.userData.outline;
    for (const k of Object.keys(geo.attributes)) if (k !== 'position' && k !== 'normal' && (isInk || (k !== 'uv' && k !== 'color'))) geo.deleteAttribute(k);
    if (!geo.attributes.normal) geo.computeVertexNormals();
    const n = geo.attributes.position.count;
    if (!isInk && !geo.attributes.uv) geo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
    if (!m.material.vertexColors && geo.attributes.color) geo.deleteAttribute('color');
    geo.morphAttributes = {};
    rel.multiplyMatrices(fromRoot, m.matrixWorld);
    geo.applyMatrix4(rel);
    if (rel.determinant() < 0) flipWinding(geo);
    const idx = new Uint8Array(n * 4), wt = new Float32Array(n * 4), b = boneOf.get(at)!;
    for (let i = 0; i < n; i++) { idx[i * 4] = b; wt[i * 4] = 1; }
    geo.setAttribute('skinIndex', new THREE.BufferAttribute(idx, 4));
    geo.setAttribute('skinWeight', new THREE.BufferAttribute(wt, 4));
    const key = `${m.material.uuid}|${m.renderOrder}`;
    let bk = buckets.get(key);
    if (!bk) { bk = { mat: m.material, geos: [], cast: false, receive: false, outline: isInk, order: m.renderOrder, parts: [] }; buckets.set(key, bk); }
    bk.geos.push(geo);
    if (!m.geometry.boundingBox) m.geometry.computeBoundingBox();
    bk.parts.push({ bone: at, place: new THREE.Matrix4().copy(at.matrixWorld).invert().multiply(m.matrixWorld), box: m.geometry.boundingBox!.clone() });
    bk.cast ||= m.castShadow; bk.receive ||= m.receiveShadow;
  });
  if (!gone.length) return root;

  // take the merged meshes out, but keep what hangs on them: joints, props kept apart, and the hands, which other code
  // uses as places to put things (those stay in the tree and are not drawn)
  const places = new Set(o.hands ?? []);
  const merged = new Set<THREE.Object3D>(gone);
  // from the innermost out, so what is handed up never lands on a part that has already gone
  for (const m of gone.reverse()) {
    if (places.has(m) || boneOf.has(m)) { m.layers.disableAll(); m.castShadow = false; m.userData.keep = true; continue; }
    for (const c of [...m.children]) if (!merged.has(c) || places.has(c) || boneOf.has(c)) m.parent?.attach(c);
    m.removeFromParent();
  }

  const skeleton = new THREE.Skeleton(bones as THREE.Bone[], inverses);
  const identity = new THREE.Matrix4();
  // one sphere for the whole figure, with room for arms, bows and jumps
  const ball = new THREE.Sphere(), all = new THREE.Box3();
  for (const bk of buckets.values()) for (const g of bk.geos) { g.computeBoundingBox(); all.union(g.boundingBox!); }
  all.getBoundingSphere(ball);
  ball.radius = o.reach !== undefined ? ball.radius + o.reach : ball.radius * 1.5 + 0.2;
  for (const bk of buckets.values()) {
    const geo = mergeGeometries(bk.geos, false);
    bk.geos.forEach((g) => g.dispose());
    if (!geo) throw new Error('skinFigure: parts with different attributes share a material');
    const mesh = new THREE.SkinnedMesh(geo, bk.mat);
    mesh.bind(skeleton, identity);
    mesh.boundingSphere = ball; mesh.boundingBox = all.clone();
    partsOf.set(mesh, bk.parts);
    geo.boundingSphere = ball.clone(); geo.boundingBox = all.clone();
    mesh.castShadow = bk.cast && !bk.outline; mesh.receiveShadow = bk.receive; mesh.renderOrder = bk.order;
    // later merges must not take it for a still mesh
    mesh.userData.keep = true; mesh.userData.keepMesh = true;
    if (bk.outline) mesh.userData.outline = true;
    root.add(mesh);
  }
  return root;
}

/** `skinFigure` for a figure from makeAdult or makeKid: all its joints move, and so do any `extra` props. */
export function skinPerson<T extends Jointed>(f: T, extra: THREE.Object3D[] = []): T {
  skinFigure(f.group, [...jointsOf(f), ...extra], { hands: f.hand });
  return f;
}

/** The same for several people and their props under one `root` (a couple on a bench, riders on a moped), in one go. */
export function skinPeople(root: THREE.Object3D, people: Jointed[], extra: THREE.Object3D[] = [], reach?: number) {
  return skinFigure(root, [...people.flatMap((f) => [f.group, ...jointsOf(f)]), ...extra], { hands: people.flatMap((f) => f.hand), reach });
}

/** A mirrored part turns its triangles inside out: swap two corners of each to put them right. */
function flipWinding(geo: THREE.BufferGeometry) {
  for (const at of Object.values(geo.attributes) as THREE.BufferAttribute[]) {
    for (let i = 0; i < at.count; i += 3) for (let k = 0; k < at.itemSize; k++) {
      const t = at.getComponent(i + 1, k);
      at.setComponent(i + 1, k, at.getComponent(i + 2, k)); at.setComponent(i + 2, k, t);
    }
  }
}
