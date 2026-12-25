import * as THREE from 'three';
import { charToon } from '../../../engine/Paint';
import { modelParts, type Look } from '../../../engine/Models';
import { skinModels, type Piece } from '../../../engine/SkinModel';
import { profileShape, Rig, Spring, envelope, LookAt, type JointSpec } from '../../../engine/Rig';
import { clamp, lerp, Rng, TAU } from '../../../engine/math';
import type { ClimbHost } from './foxsquirrel';
import { polarAtHeight, surfaceAt, type Character } from '../../ghibli/character';

/*
 * The robot gardener of Laputa: a rounded clay body shaped like a bell (widest a little below the middle,
 * curving in at the top), a small domed head sitting on top with one round eye that glows softly, very long
 * thin segmented arms hanging from the sides of the bell, three-fingered hands, short legs, patches of moss
 * and lichen, and a bird's nest on one shoulder.
 * Also the fallen robot: the same parts lying in the grass, overgrown, with birds nesting in it.
 *
 * Local +z is the front. Feet at y 0. About 5.3 units tall.
 */

/** The colours of its parts, which are modelled in Blender (the `robot` kit). */
export const ROBOT_LOOK: Look = {
  clay: 0xb98a60, clay2: 0xa87650, band: 0x7a5238, metal: 0x5c4a3e, dark: 0x1c1512, lichen: 0xc4c9a4, lichen2: 0xd8b868,
  moss: 0x5a7f38, moss2: 0x7a9c48, stem: 0x4f6a30, leaf: 0x5c8a3a, leaf2: 0x7ba64c, petal: 0xf8f0f4, heart: 0xf0c040,
  twig: 0x6a5034, twig2: 0x8a6c46, straw: 0xb89a62,
};
const FEEL = { rim: 0.4, self: 0.06 };

export interface RobotMats { eye: THREE.MeshBasicMaterial; egg: THREE.Material; petal: THREE.Material; stem: THREE.Material; acornNut: THREE.Material; acornCap: THREE.Material }
let mats: RobotMats | null = null;
export function robotMats(): RobotMats {
  if (mats) return mats;
  mats = {
    eye: new THREE.MeshBasicMaterial({ color: new THREE.Color(1.1, 0.82, 0.48) }),
    egg: charToon({ color: 0xc8e4ec, rim: 0.3 }),
    petal: charToon({ color: 0xf4a8c4, rim: 0.3, side: THREE.DoubleSide }),
    stem: charToon({ color: 0x4f8a3a, rim: 0.2 }),
    acornNut: charToon({ color: 0x9a6a3a, rim: 0.3 }),
    acornCap: charToon({ color: 0x5a4028, rim: 0.2 }),
  };
  return mats;
}

/**
 * The bell: from the hips (y 0) it swells to its widest a little below the middle, then curves in to a narrow top (y 2.6)
 * where the head sits. The model in scripts/blender/kits/robot.py follows the same outline.
 */
const BELL = profileShape([[2.6, 0], [2.55, 0.28], [2.42, 0.52], [2.2, 0.72], [1.85, 0.9], [1.4, 1.02], [0.95, 1.05], [0.5, 0.96], [0.18, 0.75], [0.0, 0.45], [-0.1, 0]], { depth: 0.92 });
/** a point on the bell's surface at an angle round it (0 front, + towards +x) and a height, with its outward normal */
const onBell = (around: number, y: number) => surfaceAt(BELL, around, polarAtHeight(BELL, y, around));

/** Two fingers and a thumb: where each starts below the wrist, how far it is splayed, and which way it faces. */
const FINGERS = [{ x: 0.07, z: 0.04, splay: 0.25, turn: 0 }, { x: -0.07, z: 0.04, splay: -0.25, turn: 0 }, { x: 0, z: -0.07, splay: 0, turn: Math.PI }];
const UPPER = 1.45, FORE = 1.35, THIGH = 0.78, SHIN = 0.72, FINGER = 0.26;

type At = [number, number, number];
const plus = (a: At, x: number, y: number, z: number): At => [a[0] + x, a[1] + y, a[2] + z];
/** lying on the shell: +y along the normal */
const lying = (n: THREE.Vector3, spin: number) => new THREE.Euler().setFromQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), n.clone().normalize()).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), spin)));

/** A little five-petalled flower on a stem, pointing along -y from its base (for a hand to hold). */
function smallFlower(m: RobotMats) {
  const g = new THREE.Group();
  const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.018, 0.5, 5).translate(0, -0.25, 0), m.stem);
  g.add(stem);
  const head = new THREE.Group(); head.position.y = -0.52; g.add(head);
  for (let i = 0; i < 5; i++) {
    const pt = new THREE.Mesh(new THREE.SphereGeometry(1, 8, 6), m.petal);
    const a = (i / 5) * TAU;
    pt.scale.set(0.07, 0.025, 0.045);
    pt.position.set(Math.cos(a) * 0.07, -0.02, Math.sin(a) * 0.07);
    pt.rotation.y = -a;
    head.add(pt);
  }
  const c = new THREE.Mesh(new THREE.SphereGeometry(0.035, 8, 6), new THREE.MeshBasicMaterial({ color: 0xffd860 }));
  c.position.y = -0.03;
  head.add(c);
  // the bloom faces out along the stem
  head.rotation.x = Math.PI;
  return g;
}

/** A small acorn, the robot's own copy of the one that was thrown. */
export function acornMesh(m = robotMats()) {
  const g = new THREE.Group();
  const nut = new THREE.Mesh(new THREE.SphereGeometry(0.13, 10, 8), m.acornNut); nut.scale.set(1, 1.25, 1);
  const cap = new THREE.Mesh(new THREE.SphereGeometry(0.14, 10, 6), m.acornCap); cap.scale.set(1, 0.55, 1); cap.position.y = 0.12;
  g.add(nut, cap);
  return g;
}

export interface Robot extends Character {
  /** a world point to watch (the rider), or null to tend the flowers */
  watch: THREE.Vector3 | null;
  /** straighten up, pluck a flower and hold it out towards `to` (about 5 s) */
  offerFlower(to: THREE.Vector3): void;
  /** bend down, pick up the acorn lying at `pickSpot` and look at it closely (about 5.5 s) */
  pickUp(acorn: THREE.Object3D): void;
  /** where an acorn should lie for the robot to reach it, in world space */
  pickSpot(out: THREE.Vector3): THREE.Vector3;
  /** spots on its shoulders for riders (foxsquirrels): world matrices are read from these */
  perches: THREE.Object3D[];
  /** the head, for the camera's look target */
  head: THREE.Object3D;
  readonly busy: boolean;
  /** how covered in foxsquirrels it is, 0..1: it stands up straight, holds its arms out and looks round at them */
  covered: number;
  /** see ClimbHost in foxsquirrel.ts */
  cling: ClimbHost['cling'];
  onHead: ClimbHost['onHead'];
}

const OFFER = 5.2, PICK = 6.0;
/** the robot is built about 4.8 tall and drawn a little bigger */
const SCALE = 1.1;

export function makeRobot(): Robot {
  const m = robotMats();
  const g = new THREE.Group();
  // ---- the skeleton: legs, then hips -> twist -> lean -> neck -> head, and the arms from the sides of the bell ----
  const LEAN: At = [0, 1.5, 0], NECK = plus(LEAN, 0, 2.5, 0.03), HEAD = plus(NECK, 0, 0.3, 0.02);
  const joints: JointSpec[] = [
    { name: 'root', at: [0, 0, 0] }, { name: 'hips', parent: 'root', at: LEAN }, { name: 'twist', parent: 'hips', at: LEAN }, { name: 'lean', parent: 'twist', at: LEAN },
    { name: 'neck', parent: 'lean', at: NECK }, { name: 'head', parent: 'neck', at: HEAD },
  ];
  const pieces: Piece[] = [];
  const put = (model: string, at: At, joint: string, o: Partial<Piece> = {}) => pieces.push({ model, look: ROBOT_LOOK, at, joint, ...o });
  put('robot_body', LEAN, 'lean'); put('robot_head', HEAD, 'head');
  for (const s of [-1, 1]) {
    // legs: short, bent at the knee, flat feet
    const hip: At = [s * 0.42, 1.55, 0], knee = plus(hip, 0, -THIGH, 0), ankle = plus(knee, 0, -SHIN, 0);
    joints.push({ name: `hip${s}`, parent: 'root', at: hip }, { name: `knee${s}`, parent: `hip${s}`, at: knee }, { name: `ankle${s}`, parent: `knee${s}`, at: ankle });
    put('robot_thigh', hip, `hip${s}`, { mirror: s < 0 }); put('robot_shin', knee, `knee${s}`, { mirror: s < 0 }); put('robot_foot', ankle, `ankle${s}`, { mirror: s < 0 });
    // arms: the right one (x < 0) does the gardening
    const sock = onBell(s * Math.PI / 2, 1.95), a = sock.p.addScaledVector(sock.n, -0.04);
    const sh = plus(LEAN, a.x, a.y, a.z), el = plus(sh, 0, -UPPER, 0), wr = plus(el, 0, -FORE, 0);
    joints.push({ name: `shoulder${s}`, parent: 'lean', at: sh }, { name: `elbow${s}`, parent: `shoulder${s}`, at: el }, { name: `wrist${s}`, parent: `elbow${s}`, at: wr });
    put('robot_upper', sh, `shoulder${s}`, { mirror: s < 0 }); put('robot_fore', el, `elbow${s}`, { mirror: s < 0 }); put('robot_palm', wr, `wrist${s}`, { mirror: s < 0 });
    FINGERS.forEach((f, i) => {
      const base = plus(wr, f.x * s, -0.26, f.z), tip = plus(base, 0, -FINGER, 0);
      joints.push({ name: `finger${s}${i}`, parent: `wrist${s}`, at: base }, { name: `tip${s}${i}`, parent: `finger${s}${i}`, at: tip });
      put('robot_finger', base, `finger${s}${i}`); put('robot_fingertip', tip, `tip${s}${i}`);
    });
  }
  // moss on the shoulders, the back and the head
  for (const [around, y, r] of [[2.4, 2.25, 1.0], [-2.5, 2.3, 0.9], [Math.PI, 1.7, 1.3], [2.2, 1.2, 0.95], [-2.3, 0.9, 1.1], [-1.2, 2.05, 0.7]] as const) {
    const { p, n } = onBell(around, y);
    put(r > 0.92 ? 'robot_moss' : 'robot_moss_small', plus(LEAN, p.x, p.y, p.z), 'lean', { scale: r > 0.92 ? r : r * 1.5, turn: lying(n, around * 3) });
  }
  put('robot_moss_small', plus(HEAD, -0.06, 0.41, -0.1), 'head', { turn: lying(new THREE.Vector3(-0.1, 1, -0.25), 1) });
  const rig = new Rig(g, joints), B = rig.bones;
  // the nest on the left shoulder, on top of the shoulder, two eggs in it
  const nestAt = B.shoulder1.position.clone().add(new THREE.Vector3(0.03, 0.2, -0.24));
  put('robot_nest', plus(LEAN, nestAt.x, nestAt.y, nestAt.z), 'lean', { turn: new THREE.Euler(0, 0, -0.3) });
  skinModels(rig, pieces, FEEL);
  const { hips, twist, lean, head } = B;
  head.rotation.order = 'YXZ';
  const legs = [-1, 1].map((s) => ({ hip: B[`hip${s}`], knee: B[`knee${s}`], ankle: B[`ankle${s}`] }));
  const arms = [-1, 1].map((s) => ({
    sh: B[`shoulder${s}`], el: B[`elbow${s}`], wr: B[`wrist${s}`],
    fingers: FINGERS.map((f, i) => { const a = B[`finger${s}${i}`]; a.rotation.set(0, f.turn, f.splay * s); return { a, b: B[`tip${s}${i}`] }; }),
  }));
  const [R, L] = arms;
  R.wr.name = 'handR';
  // the lenses glow in the sockets, one big and one small
  for (const [x, y, z, r, yaw] of [[0, 0.06, 0.425, 0.1, 0], [0.228, 0.15, 0.342, 0.04, 0.5]] as const) {
    const lens = new THREE.Mesh(new THREE.SphereGeometry(r, 16, 10), m.eye);
    lens.scale.set(1, 1, 0.45); lens.position.set(x, y, z); lens.rotation.y = yaw; head.add(lens);
  }
  const eggs = new THREE.Group(); eggs.position.copy(nestAt); eggs.rotation.z = -0.3; lean.add(eggs);
  for (const [x, z] of [[0.05, 0.03], [-0.06, -0.03]]) { const e = new THREE.Mesh(new THREE.SphereGeometry(0.07, 10, 8), m.egg); e.scale.set(1, 0.8, 1.25); e.position.set(x, 0.02, z); eggs.add(e); }
  // perches for the foxsquirrels: on the tops of both shoulders, beside the head (not above it), facing
  // forward and a little outwards, so their tails hang down behind
  const perches: THREE.Object3D[] = [];
  for (const [around, y, yaw] of [[-1.32, 2.2, -0.3], [1.32, 2.2, 0.3]] as const) {
    const sp0 = onBell(around, y);
    const o = new THREE.Object3D(); o.position.copy(sp0.p).addScaledVector(sp0.n, -0.05); o.rotation.y = yaw; lean.add(o); perches.push(o);
    // undo the robot's own scale, so a passenger is drawn at its own size
    o.scale.setScalar(1 / SCALE);
  }
  // ---- props: a flower to give and the acorn it picks up ----
  const flower = smallFlower(m); flower.position.set(0, -0.3, 0.02); flower.visible = false; R.wr.add(flower);
  let held: THREE.Object3D | null = null;
  g.scale.setScalar(SCALE);

  // ---- motion ----
  const sp = {
    lean: new Spring(0.36, 0.9, 0.85), twist: new Spring(0, 0.7, 0.9),
    rsx: new Spring(0.25, 1.1, 0.8), rsz: new Spring(-0.15, 1.1, 0.8), rel: new Spring(-0.3, 1.2, 0.8), rwr: new Spring(0, 1.2, 0.8),
    lsz: new Spring(0.08, 0.9, 0.7), cov: new Spring(0, 0.8, 0.9), lsx: new Spring(0.2, 1, 0.85), lel: new Spring(-0.2, 1, 0.85), curl: new Spring(0.4, 2, 0.8), glow: new Spring(1, 2, 0.9),
  };
  const look = new LookAt(1.0, 0.5);
  const tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3();
  let offerT = -1, pickT = -1;
  let offerTo = new THREE.Vector3(), acorn: THREE.Object3D | null = null;
  const toLocalYaw = (p: THREE.Vector3) => {
    g.updateWorldMatrix(true, false);
    tmp.copy(p); g.worldToLocal(tmp);
    return Math.atan2(tmp.x, tmp.z);
  };
  const up = new THREE.Vector3(0, 1, 0), cx = new THREE.Vector3(), cy = new THREE.Vector3(), cz = new THREE.Vector3(), cn = new THREE.Vector3(), cp = new THREE.Vector3();
  const robot: Robot = {
    group: g, watch: null, perches, head, covered: 0,
    cling(around, y, upright, out) {
      const s0 = onBell(around, y);
      lean.updateWorldMatrix(true, false);
      cp.copy(s0.p).applyMatrix4(lean.matrixWorld);
      cn.copy(s0.n).transformDirection(lean.matrixWorld);
      // clinging: feet to the shell, head up it. upright: standing, facing out
      cy.copy(cn).lerp(up, upright).normalize();
      cz.copy(up).lerp(cn, upright);
      cz.addScaledVector(cy, -cz.dot(cy)).normalize();
      return out.makeBasis(cx.crossVectors(cy, cz), cy, cz).setPosition(cp);
    },
    onHead(out) {
      head.updateWorldMatrix(true, false);
      cy.set(0, 1, 0).transformDirection(head.matrixWorld);
      cz.set(0, 0, 1).transformDirection(head.matrixWorld);
      return out.makeBasis(cx.crossVectors(cy, cz), cy, cz).setPosition(cp.set(0, 0.42, -0.02).applyMatrix4(head.matrixWorld));
    },
    get busy() { return offerT >= 0 || pickT >= 0; },
    offerFlower(to) { if (this.busy) return; offerT = 0; offerTo.copy(to); },
    pickUp(a) { if (this.busy) return; pickT = 0; acorn = a; },
    pickSpot(out) { g.updateWorldMatrix(true, false); return out.set(0, 0, 1.95).applyMatrix4(g.matrixWorld); },
    update(dt, t) {
      // idle: bent over the flowers, one hand slowly moving among them; it pauses now and then to straighten a little
      const pause = Math.max(0, Math.sin(t * 0.13 + 1.2)) ** 4;
      let leanT = 0.36 - pause * 0.2, twistT = 0, rsx = 0, rsz = 0.1 + Math.sin(t * 0.37) * 0.08, rel = -0.14 + Math.sin(t * 0.7 + 1) * 0.12, rwr = 0.3;
      let lsx = 0, lel = -0.25, curl = 0.45 + Math.sin(t * 1.1) * 0.2, glow = 0.95 + Math.sin(t * 1.7) * 0.05;
      let lookAt: THREE.Vector3 | null = null;
      // Somebody is coming: first its eye turns to follow them, and only when they are closer does it slowly
      // straighten up from its work, so the head leads and the heavy body follows.
      if (robot.watch) {
        const d = tmp2.copy(robot.watch).distanceTo(g.getWorldPosition(tmp));
        const k = clamp(1 - (d - 12) / 28, 0, 1), rise = clamp(1 - (d - 8) / 20, 0, 1);
        leanT = lerp(leanT, 0.12, rise * rise * (3 - 2 * rise));
        if (k > 0.05) lookAt = robot.watch;
        glow += k * 0.15;
      }
      // arm angles are relative to the leaning body: undo the lean so the working hand hangs a little in front
      // of the feet, among the flowers, and the other hangs straight down
      rsx = -(leanT + 0.3) + Math.sin(t * 0.55) * 0.1;
      lsx = -(leanT + 0.06) + Math.sin(t * 0.4) * 0.04;
      let lsz = 0.08;
      const cov = clamp(sp.cov.update(this.covered, dt), 0, 1);
      if (cov > 0.001) {
        // covered in foxsquirrels: up straight, so they do not fall off, arms held out for them, looking from
        // one shoulder to the other
        const sway = Math.sin(t * 1.4) * 0.06;
        leanT = lerp(leanT, -0.04, cov);
        rsx = lerp(rsx, -0.35, cov); rsz = lerp(rsz, -0.85 + sway, cov); rel = lerp(rel, -0.5, cov); rwr = lerp(rwr, -0.2, cov);
        lsx = lerp(lsx, -0.35, cov); lsz = lerp(lsz, 0.85 + sway, cov); lel = lerp(lel, -0.5, cov);
        curl = lerp(curl, 0.15, cov); glow = lerp(glow, 1.5 + Math.sin(t * 5) * 0.15, cov);
        twistT = Math.sin(t * 0.9) * 0.16 * cov;
        if (cov > 0.3) lookAt = null;
      }
      if (offerT >= 0) {
        offerT += dt;
        const pluck = envelope(offerT, 0, 0.45, 0.6, 1.0), raise = envelope(offerT, 0.75, 1.8, 4.2, 5.0);
        flower.visible = offerT > 0.55 && offerT < 4.9;
        leanT = lerp(lerp(leanT, 0.5, pluck), 0.02, raise);
        rsx = lerp(lerp(rsx, -0.82, pluck), -1.62, raise); rsz = lerp(rsz, -0.08, raise); rel = lerp(lerp(rel, -0.05, pluck), -0.12, raise); rwr = lerp(rwr, -0.35, raise);
        curl = lerp(curl, 0.85, Math.max(pluck, raise));
        twistT = clamp(toLocalYaw(offerTo), -1.1, 1.1) * raise;
        lookAt = raise > 0.3 ? offerTo : lookAt;
        glow = lerp(glow, 1.6, raise);
        if (offerT > OFFER) { offerT = -1; flower.visible = false; }
      }
      if (pickT >= 0) {
        pickT += dt;
        const reach = envelope(pickT, 0.3, 1.2, 1.4, 2.2), hold = envelope(pickT, 1.6, 2.6, 4.6, 5.6);
        if (pickT > 1.35 && acorn && !held) { held = acorn; R.wr.add(held); held.position.set(0, -0.42, 0.05); held.rotation.set(0, 0, 0); }
        leanT = lerp(lerp(leanT, 0.55, reach), 0.1, hold);
        rsx = lerp(lerp(rsx, -0.85, reach), -1.2, hold); rsz = lerp(rsz, 0.45, hold); rel = lerp(lerp(rel, -0.08, reach), -2.15, hold); rwr = lerp(rwr, -0.4, hold);
        curl = lerp(curl, 0.95, Math.max(reach * 0.5, hold));
        lookAt = null;
        glow = lerp(glow, 1.3 + Math.sin(pickT * 6) * 0.25, hold);
        if (pickT > PICK) {
          pickT = -1;
          // it sets the acorn down at its feet, among the flowers
          if (held) { g.attach(held); held.position.set(0.15, 0.13 / SCALE, 1.4); held.rotation.set(0, 0, 0.3); held.scale.setScalar(1 / SCALE); held = null; }
          acorn = null;
        }
      }
      // turn the twist and lean through springs so every change eases in and settles
      twist.rotation.y = sp.twist.update(twistT, dt);
      lean.rotation.x = sp.lean.update(leanT, dt);
      // the foxsquirrels' perches stay level however far it bends
      for (const p of perches) p.rotation.x = -lean.rotation.x;
      R.sh.rotation.x = sp.rsx.update(rsx, dt); R.sh.rotation.z = sp.rsz.update(rsz, dt);
      R.el.rotation.x = sp.rel.update(rel, dt); R.wr.rotation.x = sp.rwr.update(rwr, dt);
      L.sh.rotation.x = sp.lsx.update(lsx, dt); L.sh.rotation.z = sp.lsz.update(lsz, dt); L.el.rotation.x = sp.lel.update(lel, dt);
      const c = sp.curl.update(curl, dt);
      for (const a of arms) for (const f of a.fingers) { f.a.rotation.x = -c * 0.6; f.b.rotation.x = -c * 0.8; }
      // head: follows a watched point, or tilts curiously at the acorn in its hand
      const [yaw, pitch] = look.update(head, lookAt, dt);
      const tilt = pickT > 2.4 && pickT < 4.8 ? Math.sin((pickT - 2.4) * 2.6) * 0.35 : 0;
      const free = pickT < 0 && offerT < 0 ? cov : 0;
      head.rotation.set(pitch + (pickT > 1.6 && pickT < 5 ? 0.35 : 0) + (lookAt ? 0 : 0.25 * (1 - free)), yaw + Math.sin(t * 1.25) * 0.75 * free, tilt + Math.sin(t * 2.5) * 0.12 * free);
      // the knees give a little when it bends
      const l = lean.rotation.x;
      for (const leg of legs) { leg.hip.position.y = 1.55 - l * 0.08; leg.hip.rotation.x = -0.18 - l * 0.25; leg.knee.rotation.x = 0.36 + l * 0.35; leg.ankle.rotation.x = -0.18 - l * 0.1; }
      hips.position.y = 1.5 - l * 0.08;
      const k = sp.glow.update(glow, dt);
      m.eye.color.setRGB(1.1 * k, 0.82 * k, 0.48 * k);
    },
  };
  return robot;
}

// ---------------- the fallen robot ----------------

/** One piece of a robot as plain meshes. */
function part(name: string) {
  const o = new THREE.Group();
  for (const x of modelParts(name, ROBOT_LOOK, FEEL)) o.add(new THREE.Mesh(x.geometry, x.material));
  return o;
}

/** An arm as groups that can be posed once: shoulder, elbow, wrist and fingers. */
function fallenArm(side: number) {
  const sh = part('robot_upper'), el = part('robot_fore'), wr = part('robot_palm');
  el.position.y = -UPPER; sh.add(el); wr.position.y = -FORE; el.add(wr);
  const fingers = FINGERS.map((f) => {
    const a = part('robot_finger'), b = part('robot_fingertip');
    a.position.set(f.x * side, -0.26, f.z); a.rotation.set(0, f.turn, f.splay * side); wr.add(a);
    b.position.y = -FINGER; a.add(b);
    return { a, b };
  });
  return { sh, el, wr, fingers };
}

/**
 * A robot that fell long ago and lies on its side in the grass: moss over its back, grass and flowers
 * growing out of it, its head resting on the ground, one arm out straight and the other raised into a crook
 * that holds a nest. Static: merge it with the rest of the scenery. Local +x runs from its feet to its head.
 * Returns where the nest and other perches are, for the birds.
 */
export function makeFallenRobot(rng: Rng) {
    const g = new THREE.Group();
  // the body on its side, sunk into the turf
  const body = part('robot_body');
  body.rotation.set(0.25, 0, -Math.PI / 2 + 0.06);
  body.position.set(0, 0.45, 0);
  g.add(body);
  // the head has rolled forward onto the ground beside the neck, its eye dark
  const head = new THREE.Group(); head.position.set(3.0, 0.32, 0.45); head.rotation.set(0.4, -0.9, 0.5); g.add(head);
  head.add(part('robot_head'));
  // one arm stretched out along the grass
  const a1 = fallenArm(1);
  a1.sh.position.set(1.95, 0.35, 0.8); a1.sh.rotation.set(-Math.PI / 2 + 0.1, 0.3, 0); a1.el.rotation.x = -0.15; a1.wr.rotation.x = 0.2;
  for (const f of a1.fingers) { f.a.rotation.x = -0.5; f.b.rotation.x = -0.9; }
  g.add(a1.sh);
  // the other reaching back along the ground with its forearm raised, making a crook for the nest
  const a2 = fallenArm(-1);
  a2.sh.position.set(1.95, 1.3, -0.2); a2.sh.rotation.set(1.77, 0, 0); a2.el.rotation.x = 1.57; a2.wr.rotation.x = 0.3;
  for (const f of a2.fingers) { f.a.rotation.x = -0.9; f.b.rotation.x = -1.1; }
  g.add(a2.sh);
  // legs bent at the knee, half in the ground
  for (const [x, z, k] of [[-0.1, 0.42, 0.3], [-0.05, -0.4, 0.15]] as const) {
    const hip = new THREE.Group(); hip.position.set(x, 0.35, z); hip.rotation.set(0, z * 0.5, -Math.PI / 2 + 0.12); g.add(hip);
    hip.add(part('robot_thigh'));
    const knee = new THREE.Group(); knee.position.y = -0.78; knee.rotation.z = k; hip.add(knee);
    knee.add(part('robot_shin'));
    const foot = part('robot_foot'); foot.position.y = -0.72; knee.add(foot);
  }
  // moss over everything that faces the sky
  g.updateMatrixWorld(true);
  const tops: Array<[number, number, number, number]> = [[0.5, 1.42, 0.1, 0.72], [1.3, 1.45, 0.25, 0.62], [2.1, 1.2, -0.05, 0.5], [-0.05, 1.05, 0.3, 0.5], [0.9, 1.25, 0.7, 0.5], [3.0, 0.68, 0.45, 0.3], [1.0, 1.25, -0.65, 0.45], [2.3, 0.95, 0.9, 0.32]];
  for (const [x, y, z, r] of tops) {
    const moss = part('robot_moss');
    moss.position.set(x, y, z); moss.scale.set(r * 2.7, r * 2, r * rng.range(2.1, 3));
    moss.rotation.copy(lying(new THREE.Vector3(rng.range(-0.3, 0.3), 1, rng.range(-0.3, 0.3)), rng.range(0, TAU)));
    g.add(moss);
  }
  // the nest in the crook of the raised arm, and a second one on its hip
  const nests = [new THREE.Vector3(1.95, 1.72, -1.5), new THREE.Vector3(0.9, 1.52, -0.1)];
  for (const n of nests) {
    const nest = part('robot_nest'); nest.position.copy(n); nest.scale.setScalar(1.2); g.add(nest);
  }
  // where birds sit: on the nests, the head and the stretched-out hand
  const perches = [nests[0].clone().add(new THREE.Vector3(0, 0.12, 0)), nests[1].clone().add(new THREE.Vector3(0, 0.12, 0)), new THREE.Vector3(3.0, 0.8, 0.45), new THREE.Vector3(1.95, 3.3, -1.3)];
  return { group: g, perches, nests };
}
