import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { charToon } from './Paint';
import type { Placement } from './Builders';
import { DetailField, type Part } from './Detail';

/*
 * Models made in Blender (scripts/blender/), one file per kit in src/models/ (a gzipped .glb).
 *
 * A model's parts belong to named slots ("frame", "seat"). Whoever places it says what each slot is: a colour, or a
 * material of its own. All the plain colours of a model end up in one mesh, so a chair in three colours is one draw
 * call. The files hold no colours, only a grey for each vertex: soft shadow where parts meet and lighter worn edges,
 * baked in Blender and multiplied with the slot's colour here.
 *
 * Worlds are built in one go, so their kits have to be loaded first: list them in `WorldDef.models`, and await
 * `loadModels` before `build`. A model that is missing (its file did not load) is left out rather than stopping the ride.
 */

const FILES = import.meta.glob<string>('../models/*.kit', { query: '?url', import: 'default', eager: true });
export type Kit = 'furniture' | 'cafe' | 'room' | 'home' | 'street' | 'roofs' | 'land' | 'catbus' | 'totoro' | 'castle' | 'spirits' | 'robot' | 'haku' | 'howl' | 'aburaya';

/** the files store the vertex shade scaled by this, so that edges can be lighter than the plain colour (NEUTRAL in kit.py) */
const NEUTRAL = 0.8;

type Slots = Map<string, THREE.BufferGeometry>;
/** model name → its versions, near to far → a geometry for each slot */
const library = new Map<string, Slots[]>();
const loading = new Map<string, Promise<void>>();

/** Fetch kits (all of them when none are named). Kits already here cost nothing; a kit that fails is tried twice. */
export async function loadModels(kits?: readonly Kit[]) {
  const names = kits ?? Object.keys(FILES).map((f) => f.slice(f.lastIndexOf('/') + 1, -4) as Kit);
  await Promise.all(names.map((k) => {
    let p = loading.get(k);
    if (!p) {
      p = read(k).catch(() => read(k)).catch((e) => { loading.delete(k); console.warn(`[models] ${k} did not load`, e); });
      loading.set(k, p);
    }
    return p;
  }));
}

async function read(kit: string) {
  // the loader is only fetched by worlds that use models
  const [{ GLTFLoader }, { MeshoptDecoder }] = await Promise.all([import('three/addons/loaders/GLTFLoader.js'), import('three/addons/libs/meshopt_decoder.module.js')]);
  const res = await fetch(FILES[`../models/${kit}.kit`]);
  if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);
  const glb = await new Response(res.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(glb, '');
  gltf.scene.updateMatrixWorld(true);
  for (const node of gltf.scene.children) {
    const [name, far] = node.name.split('@');
    const slots: Slots = new Map();
    node.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh) slots.set((m.material as THREE.Material).name, unpack(m));
    });
    const versions = library.get(name) ?? [];
    versions[far ? +far : 0] = slots;
    library.set(name, versions);
  }
}

/** The files store small whole numbers; turn them back into plain floats in the model's own units. */
function unpack(m: THREE.Mesh) {
  const g = new THREE.BufferGeometry();
  for (const [name, a] of Object.entries(m.geometry.attributes)) {
    const size = name === 'color' ? 3 : a.itemSize, out = new Float32Array(a.count * size);
    const k = name === 'color' ? 1 / NEUTRAL : 1;
    for (let i = 0; i < a.count; i++) for (let c = 0; c < size; c++) out[i * size + c] = a.getComponent(i, c) * k;
    g.setAttribute(name, new THREE.BufferAttribute(out, size));
  }
  g.setIndex(m.geometry.index);
  return g.applyMatrix4(m.matrixWorld);
}

/** What fills each slot. A slot that is not mentioned is left out. */
export type Look = Record<string, THREE.ColorRepresentation | THREE.Material | Painted>;
/** A colour of a shared material (one with vertex colours): all the slots that name the same material are one draw call. */
export interface Painted { color: THREE.ColorRepresentation; of: THREE.Material }

export interface ModelOpts {
  /** start from this version: 1 leaves out the full model, for things that stay far away */
  far?: number;
  /** how close (for a copy of scale 1) each version is used; the default suits the model's size */
  ranges?: number[];
  rim?: number;
  /** light of its own, as a fraction of its colour, for dim rooms (see `toonE`) */
  self?: number;
  side?: THREE.Side;
  castShadow?: boolean;
  receiveShadow?: boolean;
}

const materials = new Map<string, THREE.Material>();
/** The shared material for vertex-coloured models. */
export function modelMaterial(o: ModelOpts = {}) {
  const { rim = 0.35, self = 0.1, side = THREE.FrontSide } = o;
  const key = `${rim}|${self}|${side}`;
  let m = materials.get(key);
  if (!m) { m = charToon({ color: 0xffffff, vertexColors: true, rim, side, selfLight: self }); materials.set(key, m); }
  return m;
}

const cache = new Map<string, THREE.BufferGeometry>();

/** The meshes that make up a model: one for all its plain colours, one for every shared material, and one for every slot with its own. */
export function modelParts(name: string, look: Look, o: ModelOpts = {}): Part[] {
  const versions = library.get(name);
  if (!versions) { console.warn(`[models] no model "${name}": is its kit in WorldDef.models?`); return []; }
  const far = Math.min(o.far ?? 0, versions.length - 1);
  const slots = versions[far];
  const parts: Part[] = [];
  // slots by the material their colours are painted on (the usual one for plain colours)
  const painted = new Map<THREE.Material | null, Array<[string, THREE.Color]>>();
  for (const [slot, fill] of Object.entries(look)) {
    if (!slots.has(slot)) continue;
    if ((fill as THREE.Material).isMaterial) parts.push({ geometry: slots.get(slot)!, material: fill as THREE.Material });
    else {
      const { color, of } = (fill as Painted).of ? fill as Painted : { color: fill as THREE.ColorRepresentation, of: null };
      if (!painted.has(of)) painted.set(of, []);
      painted.get(of)!.push([slot, new THREE.Color(color)]);
    }
  }
  for (const [of, plain] of painted) {
    const key = `${name}@${far}|${plain.map(([s, c]) => s + c.getHexString()).join()}`;
    let g = cache.get(key);
    if (!g) {
      g = mergeGeometries(plain.map(([s, c]) => {
        const part = slots.get(s)!.clone(), col = part.attributes.color;
        for (let i = 0; i < col.count; i++) col.setXYZ(i, col.getX(i) * c.r, col.getY(i) * c.g, col.getZ(i) * c.b);
        return part;
      }))!;
      g.computeBoundingSphere();
      cache.set(key, g);
    }
    parts.unshift({ geometry: g, material: of ?? modelMaterial(o) });
  }
  return parts;
}

/**
 * Many copies of a model, each part one draw call. Up close a copy is the full model; further off it is the simple one,
 * and behind the camera it is not drawn (src/engine/Detail.ts). `tint` in a placement colours that copy.
 */
export function placeModel(name: string, look: Look, placements: Placement[], o: ModelOpts = {}) {
  const versions = library.get(name) ?? [undefined];
  const parts = versions.map((_, far) => modelParts(name, look, { ...o, far })).slice(o.far ?? 0);
  if (!placements.length || !parts[0]?.length) return new THREE.Group();
  const p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
  const copies = placements.map((pl) => new THREE.Matrix4().compose(p.set(pl.x, pl.y, pl.z), q.setFromAxisAngle(up, pl.rot), s.setScalar(pl.scale)));
  const size = Math.max(...parts[0].map((x) => { x.geometry.computeBoundingSphere(); return x.geometry.boundingSphere!.radius; }));
  return new DetailField(parts, copies, { ranges: o.ranges ?? [size * 11], castShadow: o.castShadow, receiveShadow: o.receiveShadow }, placements.map((pl) => pl.tint));
}

/** One copy of a model, `s` times its size. For more than a few, `placeModel` is cheaper. */
export const model = (name: string, look: Look, s = 1, o: ModelOpts = {}) => placeModel(name, look, [{ x: 0, y: 0, z: 0, scale: s, rot: 0 }], o);
