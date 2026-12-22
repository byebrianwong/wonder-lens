import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { buildTerrain, type Placement } from '../../../engine/Builders';
import { canopyGeometry, foliageMaterial, treeLayout } from '../../../engine/Foliage';
import { Rng, TAU, fbm, lerp, smoothstep } from '../../../engine/math';

/*
 * The valley beyond the midnight garden, seen from the tree while the Catbus climbs it: flooded paddies running
 * off between dark hills, clumps of trees, and a few farmhouses with their lamps lit. It fills the ground from where
 * the garden stops to the horizon. The next scene has its own ground in the same place, so this one is only shown
 * until the sea of cloud has closed over it (see sets/garden.ts). Nothing here is ever seen from close by.
 */
export interface ValleyOpts {
  /** world z where the garden's own ground ends; the valley runs from there towards -z */
  z: number;
  /** the garden's ground, and the same land without the garden's levelled lane and yards */
  height(x: number, z: number): number;
  wild(x: number, z: number): number;
  colour(x: number, z: number, y: number, slope: number, out: THREE.Color): void;
  ground: THREE.Material;
  water: THREE.Material;
  lowDetail: boolean;
}

/** The glow of lamplight in misty air: a soft spot round each house's lit screens. */
function glows(at: number[]) {
  const geo = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
  return new THREE.Points(geo, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: /* glsl */ `varying float vFade; void main() {
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      vFade = exp(mv.z * 0.0022);
      gl_PointSize = clamp(projectionMatrix[1][1] * 4200.0 / -mv.z, 6.0, 90.0);
      gl_Position = projectionMatrix * mv;
    }`,
    fragmentShader: /* glsl */ `varying float vFade; void main() {
      float r = length(gl_PointCoord - 0.5) * 2.0, k = max(1.0 - r, 0.0);
      gl_FragColor = vec4(vec3(1.0, 0.56, 0.2) * (k * k * k * 0.8 + exp(-r * r * 60.0) * 0.8) * vFade, 1.0);
    }`,
  }));
}

export function buildValley(o: ValleyOpts) {
  const group = new THREE.Group();
  const rng = new Rng(7301);
  const MID = 6, HALF = 128, END = -640;
  // level ground down the middle, rising into the hills on both sides and at the far end
  const H = (x: number, z: number) => {
    const level = smoothstep(o.z, o.z - 24, z) * (1 - smoothstep(HALF + 6, HALF + 70, Math.abs(x - MID))) * (1 - smoothstep(-END, -END + 110, -z));
    const h = lerp(o.height(x, z), o.wild(x, z), smoothstep(o.z, o.z - 50, z)) + 26 * smoothstep(-END + 60, -END + 420, -z) * (0.6 + 0.8 * fbm(x * 0.006 + 4, z * 0.004, 2));
    return lerp(h, 0, level);
  };
  // a little under the garden's ground where the two overlap
  group.add(buildTerrain({ xMin: -720, xMax: 740, zMin: -1080, zMax: o.z + 4, res: 12, chunk: 730, height: (x, z) => H(x, z) - (z > o.z - 1 ? 0.3 : 0), color: o.colour, material: o.ground }));

  const farms: Array<{ x: number; z: number; yaw: number }> = [];
  for (let i = 0; i < 200 && farms.length < 13; i++) {
    const f = { x: MID + rng.sign() * rng.range(14, HALF + 16), z: rng.range(o.z - 34, END), yaw: rng.range(-0.5, 0.5) };
    if (farms.every((g) => Math.hypot(g.x - f.x, g.z - f.z) > 52)) farms.push(f);
  }

  // ---------- paddies ----------
  {
    const panes: THREE.BufferGeometry[] = [];
    for (let z = o.z - 26; z > END; z -= 15) for (let x = MID - HALF, w = 0; x < MID + HALF; x += w) {
      w = rng.range(15, 27);
      const cx = x + w / 2;
      if (farms.some((f) => Math.abs(f.x - cx) < 9 + w / 2 && Math.abs(f.z - z) < 17) || rng.chance(0.07) || Math.abs(cx - MID + 14) < 5) continue;
      const g = new THREE.PlaneGeometry(w - 1.3, 13.6).rotateX(-Math.PI / 2).translate(cx, 0.12, z);
      const cell = [0, rng.chance(0.3) ? 0.2 : rng.range(2, 6.5), rng.range(-1, 1), rng.next()];
      g.setAttribute('aCell', new THREE.Float32BufferAttribute([...cell, ...cell, ...cell, ...cell], 4));
      panes.push(g);
    }
    group.add(new THREE.Mesh(mergeGeometries(panes)!, o.water));
  }

  // ---------- farmhouses: a dark roof, and lamplight in the screens on the side that faces the garden ----------
  const near: Placement[] = [];
  {
    const halos: number[] = [];
    const walls: THREE.BufferGeometry[] = [], roofs: THREE.BufferGeometry[] = [], lamps: THREE.BufferGeometry[] = [];
    for (const f of farms) {
      const y = H(f.x, f.z), w = rng.range(9, 14), d = rng.range(6, 8);
      const put = (g: THREE.BufferGeometry) => g.rotateY(f.yaw).translate(f.x, y, f.z);
      walls.push(put(new THREE.BoxGeometry(w, 3, d).translate(0, 1.5, 0)));
      // a hipped roof: a four-sided cone with its point drawn out into a ridge
      const r = new THREE.CylinderGeometry(0.42, 1, 3.4, 4, 1).rotateY(Math.PI / 4).scale((w + 3) * 0.72, 1, (d + 3) * 0.72).translate(0, 4.6, 0);
      roofs.push(put(r));
      const n = rng.int(2, 4);
      for (let k = 0; k < n; k++) lamps.push(put(new THREE.PlaneGeometry(1.8, 2.1).translate((k - (n - 1) / 2) * 2.3 + rng.range(-0.2, 0.2), 1.6, d / 2 + 0.06)));
      const front = new THREE.Vector3(0, 1.8, d / 2 + 0.8).applyAxisAngle(new THREE.Vector3(0, 1, 0), f.yaw);
      halos.push(f.x + front.x, y + front.y, f.z + front.z);
      for (let k = 0; k < 6; k++) { const a = rng.range(0.15, 0.85) * Math.PI, r2 = rng.range(10, 18), x = f.x + Math.cos(a) * r2, z = f.z - Math.sin(a) * r2 * 0.8; near.push({ x, y: H(x, z) - 0.4, z, scale: rng.range(1.0, 1.9), rot: rng.range(0, TAU) }); }
    }
    group.add(new THREE.Mesh(mergeGeometries(walls)!, new THREE.MeshLambertMaterial({ color: 0x5a5048 })));
    group.add(new THREE.Mesh(mergeGeometries(roofs)!, new THREE.MeshLambertMaterial({ color: 0x4a4a4c, flatShading: true })));
    group.add(new THREE.Mesh(mergeGeometries(lamps)!, new THREE.MeshBasicMaterial({ color: new THREE.Color(3.2, 1.9, 0.75) })));
    group.add(glows(halos));
  }

  // ---------- trees: round the farms, in clumps by the fields, and thick on the hills ----------
  {
    const pl = near;
    for (let i = 0; i < 2600 && pl.length < (o.lowDetail ? 260 : 520); i++) {
      const x = rng.range(-520, 540), z = rng.range(o.z - 16, -1000), side = Math.abs(x - MID) - HALF;
      if (side < 12 && z > END - 20) continue;
      if (fbm(x * 0.014 + 7, z * 0.014, 2) < 0.4) continue;
      pl.push({ x, y: H(x, z) - 1, z, scale: rng.range(2.2, 4.4), rot: rng.range(0, TAU) });
    }
    const geo = canopyGeometry(treeLayout('broad', new Rng(7302), 1).blobs, new Rng(7303), { density: 0.55 });
    const { material, depth } = foliageMaterial();
    material.emissive.set(0x060e0c);
    const im = new THREE.InstancedMesh(geo, material, pl.length);
    im.customDepthMaterial = depth;
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), c = new THREE.Color();
    const cols = [0x2c4a34, 0x35553a, 0x26402e];
    pl.forEach((e, i) => {
      im.setMatrixAt(i, m.compose(p.set(e.x, e.y, e.z), q.setFromAxisAngle(up, e.rot), s.setScalar(e.scale)));
      im.setColorAt(i, c.set(cols[i % 3]));
    });
    im.computeBoundingSphere();
    group.add(im);
  }
  return group;
}
