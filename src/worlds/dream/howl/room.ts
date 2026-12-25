import * as THREE from 'three';
import { mesh } from '../../../engine/Builders';
import { Painter, boxUV, charToon } from '../../../engine/Paint';
import { easeOutBack, easeInOut } from '../../../engine/Rig';
import { TAU, smoothstep } from '../../../engine/math';
import { modelParts, type Look } from '../../../engine/Models';
import { CASTLE_ROOM } from '../layout';
import { lightShaft, optimize } from '../common';
import { deckPlanks } from '../../ghibli/propTextures';
import { woodGrain } from '../../ghibli/characterTextures';
import { dialFace, doorBoards, meadowView, panelling, plaster } from './paint';

/*
 * The room inside Howl's castle, built in place (world coordinates) in the box CASTLE_ROOM: a cosy, cluttered
 * kitchen and living room. Dark beams, a plank floor and a rug, the stone hearth where Calcifer sits on his logs
 * (left wall), a breakfast table (right wall), shelves of bottles and jars, a staircase climbing to a hatch in
 * the ceiling, hanging herbs, garlic and a lamp, and windows that show the meadow as painted pictures (the real
 * outside is never seen: the room is closed on every side).
 *
 * The front doors (in from the tongue) open inwards as the Catbus runs up and close behind it. On the back wall
 * the colour dial turns from green to black, click by click, and the inner doors open outwards onto the next
 * scene. Everything stays inside the box except the inner doors' leaves while they stand open (see `INNER`).
 */

const R = CASTLE_ROOM;
const W = R.halfW, Y0 = R.floorY, Y1 = R.floorY + R.height, ZF = R.z0, ZB = R.z1;
/** inner faces of the front and back walls, and the doorways' half width and top */
const FI = -1762.2, BI = -1792, DW = 2.8, DT = Y0 + 6.4;

/** Where things happen, in the rider's z. */
export const ROOM_CUES = {
  /** front doors swing open as the Catbus runs up the tongue */
  frontOpen: [-1726, -1738] as const,
  /** and close behind it, once its tail is through */
  frontClose: [-1771, -1775] as const,
  /** the dial clicks round: green, red, blue, black */
  clicks: [-1767, -1771.5, -1776] as const,
  /** the inner doors swing open onto the next scene (the Catbus's nose is six units ahead of the rider) */
  innerOpen: [-1779.5, -1785.5] as const,
};
/** The inner doors: hinged at x ±2.8 on the back wall's outer face (z -1792.9); open, each leaf reaches z -1795.7. */
export const INNER = { hingeZ: -1792.88, reach: -1795.7 };

/** Colours of the kit's slots (scripts/blender/kits/howl.py). */
export const ROOM_LOOK: Look = {
  wood: 0x8a5e3a, wood2: 0x7a5030, dark: 0x5a3a24, bark: 0x5e4630, cut: 0xd8b080, iron: 0x3a3638, tin: 0xa8a8a4, copper: 0xa85a30, gold: 0xd0a040,
  stone1: 0xa09080, stone2: 0x8c8074, stone3: 0x766a62, brick1: 0x9a5038, brick2: 0x84402e, brick3: 0xa8624a,
  glass_green: 0x4a8a5a, glass_blue: 0x3a5f94, glass_amber: 0xb87a2a, glass_red: 0x9a3038, glass_violet: 0x6a4a8a, cream: 0xf0e8d8, clay: 0xa8623c, cork: 0xb08a5a, paper: 0xf0e4c4,
  check: 0xc85048, curtain: 0xb8503a, rope: 0xc8a870, sack: 0xb89a6a, straw: 0xd8b45e, straw2: 0xb08a48, wax: 0xf4ead0, yolk: 0xf0a828, bacon: 0xa83a30, fat: 0xf0c8a8, crust: 0xb87838, tea: 0x6a3414, soil: 0x3a2618,
  leaf: 0x4e8a3e, herb1: 0x6f8f42, herb2: 0x8a6aa0, herb3: 0xb09a48, bloom1: 0xf2a0c0, bloom2: 0xf7d43a, bloom3: 0x8fb4f0, apple: 0x9ab83e, onion: 0xc8803a, potato: 0xb08a5a,
  book1: 0x8a2c2c, book2: 0x2c4c70, book3: 0x4a6a3a, book4: 0x8a6430, coat1: 0xd88aa0, coat2: 0x6a7ab0, coat3: 0xc8b8c8, hat: 0x2c2c40,
};

function bx(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, mat: THREE.Material, uv = 2) {
  return mesh(boxUV(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), uv), mat, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
}

/** A rug: deep red with a patterned border and a medallion; the texture covers the whole rug. */
function rugTexture() {
  const p = new Painter(256, 512, 1401).fill('#8a2a24');
  const g = p.g;
  g.strokeStyle = '#e8c070'; g.lineWidth = 10; g.strokeRect(14, 14, 228, 484);
  g.strokeStyle = '#2a3a5a'; g.lineWidth = 16; g.strokeRect(34, 34, 188, 444);
  g.fillStyle = '#e8c070';
  for (let y = 60; y < 460; y += 24) { g.beginPath(); g.moveTo(42, y); g.lineTo(50, y + 8); g.lineTo(42, y + 16); g.fill(); g.beginPath(); g.moveTo(214, y); g.lineTo(206, y + 8); g.lineTo(214, y + 16); g.fill(); }
  for (const [cy, r] of [[256, 70], [130, 34], [382, 34]] as const) {
    g.fillStyle = '#2a3a5a'; g.beginPath(); g.moveTo(128, cy - r); g.lineTo(128 + r * 0.8, cy); g.lineTo(128, cy + r); g.lineTo(128 - r * 0.8, cy); g.fill();
    g.fillStyle = '#e8c070'; g.beginPath(); g.arc(128, cy, r * 0.3, 0, TAU); g.fill();
  }
  p.dabs({ n: 40, colors: ['#000', '#fff'], r: [6, 20], alpha: [0.03, 0.07] });
  return p.texture({ wrap: false });
}

export interface CastleRoom {
  group: THREE.Group;
  /** where Calcifer sits on his logs, and which way he faces */
  calcifer: { pos: THREE.Vector3; yaw: number };
  /** a good spot for his light, in front of the hearth, and for a warm fill light over the far end */
  calciferLight: THREE.Vector3;
  fillLight: THREE.Vector3;
  /** doors and dial, keyed to the rider's z */
  update(dt: number, t: number, z: number): void;
}

export function buildCastleRoom(): CastleRoom {
  const group = new THREE.Group();
  const stat = new THREE.Group();
  group.add(stat);
  const warm = new THREE.Color(0x160a04);
  const floorTex = deckPlanks(0x8a6440);
  const floorM = charToon({ map: floorTex, emissive: warm, rim: 0 });
  const ceilM = charToon({ map: deckPlanks(0x6a4a30), emissive: warm, rim: 0 });
  const beamM = charToon({ map: woodGrain(0x5a3a24, 1403), emissive: warm, rim: 0.1 });
  const plasterM = charToon({ map: plaster(0xe4cca4, 1405), emissive: warm, rim: 0 });
  const panelM = charToon({ map: panelling(0x6a4a30, 1407), emissive: warm, rim: 0 });
  const mortar = charToon({ color: 0x5a4a3c, emissive: warm, rim: 0 });
  const soot = charToon({ color: 0x1c1410, rim: 0 });
  const darkWood = charToon({ color: 0x5a3a24, emissive: warm, rim: 0.15 });
  const midWood = charToon({ color: 0x8a5e3a, emissive: warm, rim: 0.15 });
  const doorM = charToon({ map: doorBoards(0x7a5234, 1413), emissive: warm, rim: 0.15 });
  const lampGlow = new THREE.MeshBasicMaterial({ color: new THREE.Color(0xffc870).multiplyScalar(1.7) });
  const model = (name: string) => modelParts(name, { ...ROOM_LOOK, glow: lampGlow }, { self: 0.12 }).map((p) => new THREE.Mesh(p.geometry, p.material));

  // ---------- shell: floor, ceiling, side walls with a panelled dado ----------
  stat.add(bx(-W, W, Y0 - 0.5, Y0, ZB, ZF, floorM, 1.8));
  // the ceiling, with a hatch where the stairs come up (right side, near the back)
  stat.add(bx(-W, 3.9, Y1, Y1 + 0.6, ZB, ZF, ceilM, 1.8), bx(3.9, W, Y1, Y1 + 0.6, -1786.5, ZF, ceilM, 1.8), bx(3.9, W, Y1, Y1 + 0.6, ZB, -1790.8, ceilM, 1.8));
  stat.add(bx(3.9, W, Y1 + 0.55, Y1 + 0.6, -1790.8, -1786.5, soot));
  for (const s of [-1, 1]) {
    stat.add(bx(s < 0 ? -W - 0.6 : W, s < 0 ? -W : W + 0.6, Y0, Y1, ZB, ZF, plasterM, 4));
    stat.add(bx(s < 0 ? -W : W - 0.1, s < 0 ? -W + 0.1 : W, Y0, Y0 + 1.7, ZB, ZF, panelM, 2));
    stat.add(bx(s < 0 ? -W : W - 0.18, s < 0 ? -W + 0.18 : W, Y0 + 1.7, Y0 + 1.85, ZB, ZF, darkWood, 2));
  }
  // timber posts along the walls, cross beams, and two long beams under them
  for (const z of [-1763, -1770.5, -1778, -1785.5, -1791.6]) for (const s of [-1, 1]) {
    stat.add(bx(s < 0 ? -W : W - 0.45, s < 0 ? -W + 0.45 : W, Y0, Y1, z - 0.25, z + 0.25, beamM, 2));
    // knee braces up to the beam
    const br = bx(-0.15, 0.15, -0.9, 0.9, -0.15, 0.15, beamM);
    br.position.set(s * (W - 0.9), Y1 - 1.0, z); br.rotation.z = s * 0.8; stat.add(br);
  }
  for (let z = -1763; z > ZB + 1; z -= 3.75) {
    // the beam over the stair hatch stops short of it
    const x1 = z < -1786 && z > -1791 ? 3.9 : W;
    stat.add(bx(-W, x1, Y1 - 0.55, Y1, z - 0.28, z + 0.28, beamM, 2));
  }
  for (const s of [-1, 1]) stat.add(bx(s * 3.2 - 0.25, s * 3.2 + 0.25, Y1 - 0.95, Y1 - 0.55, ZB, ZF, beamM, 2));
  // the rug down the middle
  stat.add(mesh(new THREE.PlaneGeometry(3.4, 20).rotateX(-Math.PI / 2), charToon({ map: rugTexture(), emissive: warm, rim: 0 }), 0, Y0 + 0.02, -1775.5));

  // ---------- front wall, with a doorway and two leaves that open inwards ----------
  const frontWall = (z0: number, z1: number, mat: THREE.Material) => [
    bx(-W - 0.6, -DW, Y0, Y1 + 0.6, z0, z1, mat, 4), bx(DW, W + 0.6, Y0, Y1 + 0.6, z0, z1, mat, 4), bx(-DW, DW, DT, Y1 + 0.6, z0, z1, mat, 4),
  ];
  stat.add(...frontWall(FI, ZF, plasterM));
  // door frame on the room side and the threshold
  stat.add(bx(-DW - 0.35, -DW, Y0, DT + 0.35, FI - 0.18, FI + 0.02, beamM), bx(DW, DW + 0.35, Y0, DT + 0.35, FI - 0.18, FI + 0.02, beamM), bx(-DW - 0.35, DW + 0.35, DT, DT + 0.35, FI - 0.18, FI + 0.02, beamM));
  // the threshold runs out through the castle's face plate to meet the tongue
  stat.add(bx(-DW, DW, Y0 - 0.3, Y0 - 0.06, FI, ZF + 0.7, darkWood));
  // a door leaf, hinged on one edge (its local x runs from the hinge)
  const leaf = (dir: number) => {
    const g = new THREE.Group();
    g.add(...model('howl_door'));
    if (dir < 0) g.rotation.y = Math.PI;
    return g;
  };
  const front: THREE.Group[] = [];
  for (const s of [-1, 1]) {
    const piv = new THREE.Group(); piv.position.set(s * DW, Y0, FI - 0.12);
    piv.add(leaf(-s)); group.add(piv); front.push(piv);
  }

  // ---------- back wall, the inner doors and the colour dial ----------
  stat.add(...frontWall(ZB + 0.15, BI - 0.15, plasterM));
  for (const zf of [BI, ZB + 0.15]) {
    const z0 = zf === BI ? BI - 0.15 : ZB, z1 = zf === BI ? BI + 0.02 : ZB + 0.15;
    stat.add(bx(-DW - 0.4, -DW, Y0, DT + 0.4, z0, z1, beamM), bx(DW, DW + 0.4, Y0, DT + 0.4, z0, z1, beamM), bx(-DW - 0.4, DW + 0.4, DT, DT + 0.4, z0, z1, beamM));
  }
  // a carved lintel board over the inner door
  stat.add(bx(-DW - 0.6, DW + 0.6, DT + 0.4, DT + 0.75, BI - 0.1, BI + 0.08, midWood));
  stat.add(bx(-DW, DW, Y0 - 0.1, Y0 + 0.04, ZB, BI, darkWood));
  const inner: THREE.Group[] = [];
  for (const s of [-1, 1]) {
    const piv = new THREE.Group(); piv.position.set(s * DW, Y0, INNER.hingeZ);
    piv.add(leaf(-s)); group.add(piv); inner.push(piv);
  }
  // the dial: the coloured wheel that turns, on the plaque from the kit
  const wheel = mesh(new THREE.CircleGeometry(0.88, 40), charToon({ map: dialFace(), emissive: new THREE.Color(0x1a1408), rim: 0, alphaTest: 0.5 }), 4.15, 10.3, BI + 0.14);
  group.add(wheel);

  // ---------- the hearth on the left wall: the firebox and the mortar behind the kit's stones and bricks ----------
  const HZ = -1773.5;
  stat.add(bx(-W, -3.75, Y0, Y0 + 0.42, HZ - 2.95, HZ + 2.95, mortar));
  stat.add(bx(-W, -3.95, Y0 + 0.4, Y0 + 3.6, HZ - 2.95, HZ - 1.85, mortar), bx(-W, -3.95, Y0 + 0.4, Y0 + 3.6, HZ + 1.85, HZ + 2.95, mortar));
  stat.add(bx(-W, -3.95, Y0 + 3.45, Y0 + 4.05, HZ - 2.95, HZ + 2.95, mortar));
  stat.add(bx(-W, -5.3, Y0 + 0.45, Y0 + 3.5, HZ - 1.9, HZ + 1.9, soot));
  stat.add(bx(-W, -4.2, Y0 + 4.2, Y1, HZ - 2.4, HZ + 2.4, mortar));

  // ---------- windows: painted pictures of the meadow in wooden frames, with curtains and sunbeams ----------
  const TZ = -1767.3;
  const windows: Array<[number, number, number]> = [[-1, -1766.2, 0], [1, TZ, 1], [-1, -1789.2, 2]];
  for (const [s, zc, v] of windows) {
    const wx = s * (W - 0.02), y0 = Y0 + 2.6, y1 = Y0 + 5.6, hw = 1.7;
    const pic = mesh(new THREE.PlaneGeometry(hw * 2, y1 - y0), new THREE.MeshBasicMaterial({ map: meadowView(v), color: new THREE.Color(1.18, 1.14, 1.08) }), wx, (y0 + y1) / 2, zc);
    pic.rotation.y = -s * Math.PI / 2;
    stat.add(pic);
    const fx = s * (W - 0.12);
    stat.add(bx(fx - 0.12, fx + 0.12, y0 - 0.2, y0, zc - hw - 0.2, zc + hw + 0.2, darkWood), bx(fx - 0.12, fx + 0.12, y1, y1 + 0.2, zc - hw - 0.2, zc + hw + 0.2, darkWood));
    stat.add(bx(fx - 0.12, fx + 0.12, y0, y1, zc - hw - 0.2, zc - hw, darkWood), bx(fx - 0.12, fx + 0.12, y0, y1, zc + hw, zc + hw + 0.2, darkWood));
    stat.add(bx(fx - 0.06, fx + 0.06, y0, y1, zc - 0.05, zc + 0.05, darkWood), bx(fx - 0.06, fx + 0.06, (y0 + y1) / 2 - 0.05, (y0 + y1) / 2 + 0.05, zc - hw, zc + hw, darkWood));
    // a beam of evening sun falling into the room
    const from = new THREE.Vector3(s * (W - 0.4), y1 - 0.3, zc), to = new THREE.Vector3(s * (W - 4.2), Y0 + 0.05, zc - 1.2);
    group.add(lightShaft(from, to, 3.0, 0xffd8a0, 0.16));
  }

  // ---------- everything else is modelled in Blender: hearth stones, table, curtains, shelves, stairs, hanging things ----------
  const kit = model('howl_room');
  for (const m of kit) { m.position.set(0, Y0, -1775); m.receiveShadow = true; group.add(m); }
  // the stairs' hatch: a warm glow round the edge of a trapdoor propped half open
  stat.add(bx(3.95, W - 0.05, Y1 + 0.5, Y1 + 0.55, -1790.7, -1786.6, new THREE.MeshBasicMaterial({ color: new THREE.Color(0xffb860).multiplyScalar(1.3) })));
  { const trap = bx(-0.8, 0.8, -0.06, 0.06, -2.1, 0, doorM); trap.position.set(4.7, Y1, -1786.6); trap.rotation.x = -0.55; stat.add(trap); }

  // walls, ceiling and floor block the low sun outside (the room must stay dark but for its own lights)
  stat.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.receiveShadow = true; m.castShadow = false; } });
  stat.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && (m.material === plasterM || m.material === ceilM || m.material === floorM)) m.castShadow = true; });
  optimize(stat);

  return {
    group,
    calcifer: { pos: new THREE.Vector3(-4.45, Y0 + 0.9, HZ), yaw: Math.PI / 2 },
    calciferLight: new THREE.Vector3(-3.4, Y0 + 2.0, HZ),
    fillLight: new THREE.Vector3(0.5, Y1 - 1.9, -1781),
    update(_dt, _t, z) {
      // front doors: open as the Catbus runs up the tongue, shut behind it
      const fo = smoothstep(ROOM_CUES.frontOpen[0], ROOM_CUES.frontOpen[1], z) * (1 - smoothstep(ROOM_CUES.frontClose[0], ROOM_CUES.frontClose[1], z));
      const fa = easeInOut(fo) * Math.PI * 0.5;
      front[0].rotation.y = fa; front[1].rotation.y = -fa;
      // the dial: one quarter turn per click, each with a little overshoot, green → red → blue → black at the top
      let turns = 0;
      for (const c of ROOM_CUES.clicks) turns += easeOutBack(smoothstep(c + 0.2, c - 1.0, z), 2.4);
      wheel.rotation.z = turns * Math.PI / 2;
      // the inner doors swing out onto the next scene once the dial shows black
      const io = smoothstep(ROOM_CUES.innerOpen[0], ROOM_CUES.innerOpen[1], z);
      const ia = easeOutBack(io, 0.8) * Math.PI * 0.5;
      inner[0].rotation.y = ia; inner[1].rotation.y = -ia;
    },
  };
}
