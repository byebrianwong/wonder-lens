import * as THREE from 'three';

/*
 * A small tiling 3D noise texture for volumetric clouds, computed once.
 *  red    billowy cloud shapes: smooth noise pushed out by round cells (0..1)
 *  green  finer round cells, for wearing the edges away (0..1)
 */

const SIZE = 64;
let cache: THREE.Data3DTexture | null = null;

/** A repeatable random number in 0..1 for a lattice point. */
function hash(x: number, y: number, z: number, seed: number) {
  let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(z, 2147483647) ^ Math.imul(seed, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h = Math.imul(h ^ (h >>> 15), 2246822519);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

/** Smooth value noise on a lattice of `n` cells across the tile. */
function valueLayer(n: number, seed: number) {
  const lat = new Float32Array(n * n * n);
  for (let k = 0; k < n; k++) for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) lat[(k * n + j) * n + i] = hash(i, j, k, seed);
  const i0 = new Int32Array(SIZE), i1 = new Int32Array(SIZE), w = new Float32Array(SIZE);
  for (let i = 0; i < SIZE; i++) {
    const f = (i / SIZE) * n, a = Math.floor(f), t = f - a;
    i0[i] = a % n; i1[i] = (a + 1) % n; w[i] = t * t * (3 - 2 * t);
  }
  const out = new Float32Array(SIZE ** 3);
  let o = 0;
  for (let z = 0; z < SIZE; z++) for (let y = 0; y < SIZE; y++) {
    const a00 = (i0[z] * n + i0[y]) * n, a01 = (i0[z] * n + i1[y]) * n, a10 = (i1[z] * n + i0[y]) * n, a11 = (i1[z] * n + i1[y]) * n;
    for (let x = 0; x < SIZE; x++, o++) {
      const p = i0[x], q = i1[x], u = w[x];
      const b0 = lat[a00 + p] + (lat[a00 + q] - lat[a00 + p]) * u, b1 = lat[a01 + p] + (lat[a01 + q] - lat[a01 + p]) * u;
      const c0 = lat[a10 + p] + (lat[a10 + q] - lat[a10 + p]) * u, c1 = lat[a11 + p] + (lat[a11 + q] - lat[a11 + p]) * u;
      const b = b0 + (b1 - b0) * w[y], c = c0 + (c1 - c0) * w[y];
      out[o] = b + (c - b) * w[z];
    }
  }
  return out;
}

/** Round cells: 1 in the middle of a cell, falling to 0 between them. `n` cells across the tile. */
function cellLayer(n: number, seed: number) {
  const px = new Float32Array(n ** 3), py = new Float32Array(n ** 3), pz = new Float32Array(n ** 3);
  for (let k = 0; k < n; k++) for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const c = (k * n + j) * n + i;
    px[c] = hash(i, j, k, seed); py[c] = hash(i, j, k, seed + 1); pz[c] = hash(i, j, k, seed + 2);
  }
  const out = new Float32Array(SIZE ** 3);
  let o = 0;
  for (let z = 0; z < SIZE; z++) for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++, o++) {
    const fx = (x / SIZE) * n, fy = (y / SIZE) * n, fz = (z / SIZE) * n;
    const ix = Math.floor(fx), iy = Math.floor(fy), iz = Math.floor(fz);
    let best = 9;
    for (let dz = -1; dz <= 1; dz++) for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      const c = (((iz + dz + n) % n) * n + ((iy + dy + n) % n)) * n + ((ix + dx + n) % n);
      const ex = ix + dx + px[c] - fx, ey = iy + dy + py[c] - fy, ez = iz + dz + pz[c] - fz;
      const d = ex * ex + ey * ey + ez * ez;
      if (d < best) best = d;
    }
    out[o] = Math.max(0, 1 - Math.sqrt(best));
  }
  return out;
}

export function cloudNoiseTexture() {
  if (cache) return cache;
  const v4 = valueLayer(4, 1), v8 = valueLayer(8, 2), v16 = valueLayer(16, 3), v32 = valueLayer(32, 4);
  const c4 = cellLayer(4, 11), c8 = cellLayer(8, 21), c16 = cellLayer(16, 31);
  const data = new Uint8Array(SIZE ** 3 * 2);
  for (let i = 0; i < SIZE ** 3; i++) {
    const smooth = v4[i] * 0.5 + v8[i] * 0.27 + v16[i] * 0.15 + v32[i] * 0.08;
    const cells = c4[i] * 0.6 + c8[i] * 0.28 + c16[i] * 0.12;
    // heaped rather than smoky: the cells push the smooth noise out into rounded lobes
    data[i * 2] = Math.round(255 * Math.min(1, Math.max(0, smooth * 0.55 + cells * 0.62 - 0.04)));
    data[i * 2 + 1] = Math.round(255 * Math.min(1, Math.max(0, c8[i] * 0.55 + c16[i] * 0.3 + v32[i] * 0.15)));
  }
  const t = new THREE.Data3DTexture(data, SIZE, SIZE, SIZE);
  t.format = THREE.RGFormat;
  t.type = THREE.UnsignedByteType;
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping;
  t.unpackAlignment = 1;
  t.needsUpdate = true;
  cache = t;
  return t;
}
