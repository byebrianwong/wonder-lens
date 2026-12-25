import * as THREE from 'three';
import { Rng } from '../../engine/math';
import { modelParts, type Look } from '../../engine/Models';
import { Acc } from './acc';

/**
 * The bathhouse across the night sea: tiers of lacquered red timber with glowing paper screens, green tiled
 * skirt roofs between the tiers, balconies, and a hip-and-gable roof on top. Local frame: the front faces +z.
 * The walls are painted here; the roofs, posts, brackets and balconies come from scripts/blender/kits/aburaya.py.
 */

/** Colours of the kit's slots. */
export const ABURAYA_LOOK: Look = {
  tile: 0x36745c, ridge: 0x2a4e48, gold: 0xd8a840, red: 0x9e2c1e, dark: 0x4a221a, under: 0x3a1c14, plaster: 0xe8dcc4, straw: 0xb8944e, stone: 0x8a8478, moss: 0x5a7a3a, wood: 0x7a5434, iron: 0x2c2a2c,
};

const CW = 128, CH = 144, S = 512;

/** Colour and glow atlases for the timber-and-paper walls (4 x 3 cells, one bay by one storey each). */
function bathAtlas() {
  const rng = new Rng(1717);
  const mk = () => { const c = document.createElement('canvas'); c.width = c.height = S; return c; };
  const colC = mk(), glowC = mk();
  const c = colC.getContext('2d')!, e = glowC.getContext('2d')!;
  e.fillStyle = '#000'; e.fillRect(0, 0, S, S);
  const cells: Array<{ u0: number; v0: number; u1: number; v1: number }> = [];
  const RED = '#8e2a1e', DARK = '#3a1712', BEAM = '#6e1f16';
  for (let i = 0; i < 12; i++) {
    const x0 = (i % 4) * CW, y0 = Math.floor(i / 4) * CH;
    const kind = i < 4 ? 'lit' : i < 6 ? 'dim' : i < 8 ? 'rail' : i === 8 ? 'door' : 'wood';
    // posts and beams
    c.fillStyle = RED; c.fillRect(x0, y0, CW, CH);
    c.fillStyle = BEAM; c.fillRect(x0, y0, CW, 12); c.fillRect(x0, y0 + CH - 16, CW, 16);
    c.fillStyle = DARK; c.fillRect(x0, y0, 10, CH); c.fillRect(x0 + CW - 4, y0, 4, CH);
    if (kind === 'lit' || kind === 'dim' || kind === 'rail') {
      const wx = x0 + 18, wy = y0 + 20, ww = CW - 34, wh = CH - (kind === 'rail' ? 64 : 44);
      const paper = kind === 'dim' ? '#6a5040' : '#f3dca6';
      c.fillStyle = paper; c.fillRect(wx, wy, ww, wh);
      // lattice
      c.fillStyle = DARK;
      for (let k = 0; k <= 4; k++) c.fillRect(wx + (ww * k) / 4 - 1.5, wy, 3, wh);
      for (let k = 0; k <= 5; k++) c.fillRect(wx, wy + (wh * k) / 5 - 1.5, ww, 3);
      // glow: warm, a little uneven, sometimes a guest's shadow on the paper
      if (kind !== 'dim') {
        const gr = e.createRadialGradient(wx + ww / 2, wy + wh / 2, 4, wx + ww / 2, wy + wh / 2, ww * 0.8);
        const hot = rng.range(0.75, 1);
        gr.addColorStop(0, `rgba(255,${Math.round(200 * hot)},${Math.round(120 * hot)},1)`); gr.addColorStop(1, 'rgba(255,150,70,0.75)');
        e.fillStyle = gr; e.fillRect(wx, wy, ww, wh);
        e.fillStyle = '#000';
        for (let k = 0; k <= 4; k++) e.fillRect(wx + (ww * k) / 4 - 1.5, wy, 3, wh);
        for (let k = 0; k <= 5; k++) e.fillRect(wx, wy + (wh * k) / 5 - 1.5, ww, 3);
        if (i === 2) {
          // a silhouette behind the screen
          for (const g of [c, e]) { g.fillStyle = g === c ? 'rgba(60,30,20,0.55)' : 'rgba(0,0,0,0.55)'; g.beginPath(); g.ellipse(wx + ww * 0.6, wy + wh * 0.35, 9, 11, 0, 0, Math.PI * 2); g.fill(); g.beginPath(); g.ellipse(wx + ww * 0.6, wy + wh * 0.8, 18, 26, 0, 0, Math.PI * 2); g.fill(); }
        }
      }
      if (kind === 'rail') {
        // balcony balustrade in front of the lower part of the bay
        const ry = y0 + CH - 44;
        c.fillStyle = RED; c.fillRect(x0, ry, CW, 8);
        for (let k = 0; k < 9; k++) { c.fillStyle = DARK; c.fillRect(x0 + 6 + k * 14, ry + 8, 4, 26); }
        c.fillStyle = RED; c.fillRect(x0, ry + 30, CW, 6);
      }
    } else if (kind === 'door') {
      // entrance: dark doorway behind a two-panel curtain
      c.fillStyle = '#1e0f0b'; c.fillRect(x0 + 16, y0 + 18, CW - 32, CH - 34);
      e.fillStyle = 'rgba(255,170,90,0.6)'; e.fillRect(x0 + 16, y0 + 60, CW - 32, CH - 76);
      for (let k = 0; k < 2; k++) { c.fillStyle = '#e8e0d0'; c.fillRect(x0 + 18 + k * 47, y0 + 20, 44, 46); c.fillStyle = '#b3372c'; c.beginPath(); c.arc(x0 + 40 + k * 47, y0 + 43, 11, 0, Math.PI * 2); c.fill(); }
    } else {
      // plain boarded wall
      for (let k = 18; k < CW - 6; k += 14) { c.fillStyle = 'rgba(0,0,0,0.25)'; c.fillRect(x0 + k, y0 + 12, 2, CH - 28); }
    }
    cells.push({ u0: (x0 + 1) / S, u1: (x0 + CW - 1) / S, v0: 1 - (y0 + CH - 1) / S, v1: 1 - (y0 + 1) / S });
  }
  const tex = (cv: HTMLCanvasElement) => { const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  return { map: tex(colC), glow: tex(glowC), cells };
}

export function buildBathhouse(lantern: (x: number, y: number, z: number, s?: number) => THREE.Object3D) {
  const g = new THREE.Group();
  const atlas = bathAtlas();
  const wallMat = new THREE.MeshLambertMaterial({ map: atlas.map, emissive: 0xffffff, emissiveMap: atlas.glow, emissiveIntensity: 1.25 });
  const trimMat = new THREE.MeshLambertMaterial({ vertexColors: true });
  const walls = new Acc(), trim = new Acc();
  const I = new THREE.Matrix4();
  walls.setMatrix(I); trim.setMatrix(I);
  const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
  const rng = new Rng(4);
  const cells = atlas.cells;
  const RED = new THREE.Color(0x8e2a1e), STONE = new THREE.Color(0x6a655c);
  const tiers: [number, number, number][] = [[44, 9, 30], [38, 8, 26], [32, 8, 22], [24, 7, 18], [16, 7, 12]];
  const BW = 3.2;
  // stone base
  trim.box(-24, 24, -6, 1.2, -17, 17, STONE);
  let y = 1.2;
  tiers.forEach(([w, h, d], ti) => {
    const floors = 2, fh = h / floors;
    // four walls, bay by bay
    const side = (len: number, place: (a: number, b: number, y0: number, y1: number) => [THREE.Vector3, THREE.Vector3, THREE.Vector3, THREE.Vector3], front: boolean) => {
      const bays = Math.max(1, Math.round(len / BW)), bw = len / bays;
      for (let f = 0; f < floors; f++) for (let b = 0; b < bays; b++) {
        const a = -len / 2 + b * bw;
        const [p0, p1, p2, p3] = place(a, a + bw, y + f * fh, y + (f + 1) * fh);
        let cell = cells[rng.chance(0.82) ? rng.int(0, 3) : rng.int(4, 5)];
        if (f === 0 && ti > 0) cell = cells[6 + rng.int(0, 1)];
        if (ti === 0 && f === 0 && front && Math.abs(a + bw / 2) < bw) cell = cells[8];
        walls.quad(p0, p1, p2, p3, cell, RED);
      }
    };
    side(w, (a, b, y0, y1) => [V(a, y0, d / 2), V(b, y0, d / 2), V(b, y1, d / 2), V(a, y1, d / 2)], true);
    side(w, (a, b, y0, y1) => [V(-a, y0, -d / 2), V(-b, y0, -d / 2), V(-b, y1, -d / 2), V(-a, y1, -d / 2)], false);
    side(d, (a, b, y0, y1) => [V(w / 2, y0, -a), V(w / 2, y0, -b), V(w / 2, y1, -b), V(w / 2, y1, -a)], false);
    side(d, (a, b, y0, y1) => [V(-w / 2, y0, a), V(-w / 2, y0, b), V(-w / 2, y1, b), V(-w / 2, y1, a)], false);
    y += h;
    // lanterns hanging under the eaves of each skirt roof
    if (tiers[ti + 1]) {
      const ow = w / 2 + 2.4, od = d / 2 + 2.4, y0 = y - 0.6;
      for (let x = -ow + 3; x <= ow - 3; x += 5) g.add(lantern(x, y0 - 1.1, od - 0.6, 0.8), lantern(x, y0 - 1.1, -od + 0.6, 0.8));
      for (let z = -od + 4; z <= od - 4; z += 6) g.add(lantern(ow - 0.6, y0 - 1.1, z, 0.8), lantern(-ow + 0.6, y0 - 1.1, z, 0.8));
    }
  });
  for (const [name, bounce] of [['aburaya_roofs', 2.2], ['aburaya_timber', 1]] as const) {
    for (const part of modelParts(name, ABURAYA_LOOK)) {
      // `bounce` is how much of the dusk's warm light it needs so as not to go black (see dream/bathhouse/aburaya.ts)
      const mat = new THREE.MeshLambertMaterial({ vertexColors: true });
      mat.userData.bounce = bounce;
      const m = new THREE.Mesh(part.geometry, mat);
      m.castShadow = true; m.receiveShadow = true;
      g.add(m);
    }
  }
  // tall brick chimney at the back
  const chim = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 2.1, 34, 12), new THREE.MeshLambertMaterial({ color: 0x5a3a2e }));
  chim.position.set(-17, 17, -9);
  g.add(chim);
  for (const [a, mat] of [[walls, wallMat], [trim, trimMat]] as const) {
    const m = new THREE.Mesh(a.build(), mat);
    m.castShadow = true; m.receiveShadow = true;
    g.add(m);
  }
  return { group: g, height: y };
}
