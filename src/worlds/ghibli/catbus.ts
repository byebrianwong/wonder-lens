import * as THREE from 'three';
import { canvasTexture } from '../../engine/Builders';
import { modelParts } from '../../engine/Models';
import { skinModels, type Piece, type Weigh } from '../../engine/SkinModel';
import { Rig, band, Spring, LookAt, envelope, easeInOut, type JointSpec } from '../../engine/Rig';
import { clamp, damp, lerp } from '../../engine/math';
import type { Character } from './character';

export interface Catbus extends Character {
  /** false while it waits at a stop: the legs come to rest */
  running: boolean;
  /** distance moved this frame in world units; the legs step in time with it */
  stride: number;
  /** a world point for the head to turn towards, or null */
  lookTarget: THREE.Vector3 | null;
  /** when true the head turns towards `lookTarget` even while running (a ridden Catbus looking at the sights) */
  lookWhileRunning: boolean;
  /** the destination board on top of the head */
  sign: THREE.Group;
  /** 0 to 1: sweeps the tail aside and down, out of the way of someone climbing on at the back */
  tailAside: number;
  /** how far the body is lifted by the gallop this frame */
  readonly lift: number;
  grin(): void;
}

/** the coat and the rest of its plain colours; the lights have a material of their own */
const COAT = {
  fur: 0xdf9c48, stripe: 0x86481e, under: 0xa8622a, cream: 0xf6e4bc, inner: 0xf2b89a, dark: 0x3a2216, whisker: 0x3a2a20, nose: 0x8a3a2c,
  mouth: 0x5a1418, tooth: 0xf6f0dc, mouse: 0x9c9890, pink: 0xe0a49a, wood: 0x6a4428, trim: 0x8a5c36, tin: 0x4a3a34, metal: 0xc89a4a,
};
const bright = (c: number, k: number) => new THREE.Color(c).multiplyScalar(k);
const WINDOW = { glow: bright(0xffc060, 1.35) }, TAIL_LIGHT = { lamp: bright(0xff3a28, 2.4) };
const EYE = { glow: bright(0xfff07a, 1.15), amber: bright(0xf09a18, 0.9), pupil: bright(0x140c06, 1), shine: bright(0xffffff, 1.6) };

/** The line of the closed mouth on the head, by the angle round the face (mouth_line in scripts/blender/kits/catbus.py). */
const MOUTH_TO = 1.22;
const mouthLine = (th: number) => -0.5 + 0.42 * (th / MOUTH_TO) ** 2;

const HEAD = new THREE.Vector3(0, 2.15, 3.55);
const TAIL = new THREE.Vector3(0, 2.6, -3.55);
const JOINTS = 6; // in the tail

/** The Catbus. Its pieces are modelled in Blender (the `catbus` kit); here they are put on a skeleton and moved. */
export function makeCatbus(): Catbus {
  const g = new THREE.Group();
  // eyes, windows and tail lights: plain light, bright enough to bloom
  const lamp = new THREE.MeshBasicMaterial({ color: 0xffffff, vertexColors: true });

  // ----- skeleton: a spine that flexes as it gallops, the head and its jaw, six pairs of legs, the tail -----
  const legs = [-1, 1].flatMap((side) => Array.from({ length: 6 }, (_, i) => ({ side, i, z: i * 1.1 - 2.75, id: `${side < 0 ? 'l' : 'r'}${i}`, lift: 0 })));
  const at = (v: THREE.Vector3, x = 0, y = 0, z = 0): [number, number, number] => [v.x + x, v.y + y, v.z + z];
  const joints: JointSpec[] = [
    { name: 'root', at: [0, 0, 0] },
    { name: 'mid', parent: 'root', at: [0, 2.0, 0] },
    { name: 'back', parent: 'mid', at: [0, 2.0, -2.4] },
    { name: 'front', parent: 'mid', at: [0, 2.0, 2.2] },
    { name: 'head', parent: 'front', at: [0, 2.15, 3.4] },
    { name: 'jaw', parent: 'head', at: at(HEAD, 0, -0.1, -0.35) },
  ];
  for (const s of [-1, 1]) {
    joints.push({ name: `ear${s}`, parent: 'head', at: at(HEAD, s * 0.86, 0.93, -0.12) });
    joints.push({ name: `eye${s}`, parent: 'head', at: at(HEAD, s * 0.67, 0.36, 1.07) });
    joints.push({ name: `mouse${s}`, parent: 'back', at: [s * 0.8, 2.98, -3.3] });
  }
  for (const l of legs) {
    const hip: [number, number, number] = [l.side * 0.98, 1.22, l.z];
    joints.push({ name: `hip${l.id}`, parent: l.z > 1.2 ? 'front' : l.z < -1.2 ? 'back' : 'mid', at: hip });
    joints.push({ name: `knee${l.id}`, parent: `hip${l.id}`, at: [hip[0], hip[1] - 0.62, hip[2]] });
    joints.push({ name: `paw${l.id}`, parent: `knee${l.id}`, at: [hip[0], hip[1] - 1.12, hip[2]] });
  }
  for (let i = 0; i < JOINTS; i++) joints.push({ name: `tail${i}`, parent: i ? `tail${i - 1}` : 'back', at: at(TAIL, 0, i * 0.5) });
  const rig = new Rig(g, joints);
  const B = rig.bones;

  // ----- how each piece bends -----
  const spine: Weigh = (p) => {
    const front = band(p.z, 0.4, 2.6), back = 1 - band(p.z, -2.6, -0.4);
    return [['front', front], ['back', back], ['mid', Math.max(0, 1 - front - back)]];
  };
  // everything under the mouth's line opens with the jaw, less and less towards the back of the cheeks
  const jaw: Weigh = (p) => {
    const x = p.x - HEAD.x, y = p.y - HEAD.y, z = p.z - HEAD.z;
    const th = Math.abs(Math.atan2(x, z));
    const w = band(mouthLine(Math.min(th, MOUTH_TO)) - y, -0.012, 0.012 + Math.max(0, th - MOUTH_TO + 0.35) * 0.9) * (1 - band(th, 1.0, 1.75));
    return [['jaw', w], ['head', 1 - w]];
  };
  const pieces: Piece[] = [
    { model: 'catbus_body', look: { ...COAT, seat: 0xc06a2c }, lights: WINDOW, at: [0, 0, 0], joint: spine },
    { model: 'catbus_head', look: COAT, at: at(HEAD), joint: jaw },
    { model: 'catbus_whiskers', look: COAT, at: at(HEAD), joint: 'head' },
    { model: 'catbus_teeth', look: COAT, at: at(HEAD), joint: 'head' },
    { model: 'catbus_teeth_low', look: COAT, at: at(HEAD), joint: 'jaw' },
    { model: 'catbus_tail', look: COAT, at: at(TAIL), joint: (p) => {
      const k = clamp((p.y - TAIL.y) / 0.5 - 0.5, 0, JOINTS - 1), i = Math.min(JOINTS - 2, Math.floor(k));
      return [[`tail${i}`, 1 - (k - i)], [`tail${i + 1}`, k - i]];
    } },
  ];
  for (const s of [-1, 1]) {
    pieces.push({ model: 'catbus_ear', look: COAT, at: rigAt(joints, `ear${s}`), mirror: s < 0, joint: `ear${s}` });
    pieces.push({ model: 'catbus_eye', look: {}, lights: EYE, at: rigAt(joints, `eye${s}`), turn: new THREE.Euler(-0.05, s * 0.3, 0), joint: `eye${s}` });
    pieces.push({ model: 'catbus_mouse', look: COAT, lights: TAIL_LIGHT, at: rigAt(joints, `mouse${s}`), scale: 1.15, joint: `mouse${s}` });
  }
  for (const l of legs) pieces.push({ model: 'catbus_leg', look: COAT, at: rigAt(joints, `hip${l.id}`), joint: (p) => {
    const y = p.y - 1.22, knee = 1 - band(y, -0.74, -0.5), paw = 1 - band(y, -1.08, -0.96);
    return [[`hip${l.id}`, 1 - knee], [`knee${l.id}`, knee * (1 - paw)], [`paw${l.id}`, knee * paw]];
  } });
  skinModels(rig, pieces, { rim: 0.4, self: 0.08, lamp });

  // ----- the destination board on top -----
  const signTex = canvasTexture(256, 96, (c, w, h) => {
    c.fillStyle = '#f4efe4'; c.fillRect(0, 0, w, h);
    c.fillStyle = '#1f2a4a'; c.font = 'bold 60px serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('めい', w / 2, h / 2 + 4);
  });
  const sign = new THREE.Group();
  for (const part of modelParts('catbus_sign', COAT)) sign.add(new THREE.Mesh(part.geometry, part.material));
  const face = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 0.4), new THREE.MeshBasicMaterial({ map: signTex, color: new THREE.Color(1.15, 1.12, 1.05) }));
  face.position.z = 0.26;
  sign.add(face);
  sign.position.set(0, 3.6 - 2.0, 0);
  B.front.add(sign);

  for (const l of legs) B[`hip${l.id}`].rotation.z = l.side * 0.12;
  const ears = [B['ear-1'], B.ear1], eyes = [B['eye-1'], B.eye1];
  const tailSegs = Array.from({ length: JOINTS }, (_, i) => B[`tail${i}`]);
  const mice = [B['mouse-1'], B.mouse1].map((m) => ({ m, y: m.position.y }));

  // ----- animation -----
  const sp = {
    // how hard it is running: 0 standing, about 1 at ride speed
    move: new Spring(0, 1.6, 0.9),
    // nose down when it slows, nose up when it speeds away; loosely damped so it rocks and settles
    pitch: new Spring(0, 1.3, 0.35),
    // leaning into a turn
    roll: new Spring(0, 1.2, 0.6),
    headX: new Spring(0, 3, 0.6), headZ: new Spring(0, 2, 0.7),
    // the tail swings forward when it stops and out to the side in a turn, a little after the body
    tailX: new Spring(0, 1.1, 0.3), tailZ: new Spring(0, 1.0, 0.35),
    grin: new Spring(0, 3.2, 0.45),
    aside: new Spring(0, 1.4, 0.8),
  };
  const earSp = [new Spring(0, 5, 0.3), new Spring(0, 5, 0.3)];
  const look = new LookAt(0.6, 0.25);
  const fwd = new THREE.Vector3();
  const STANCE = 0.62; // share of each step the paw spends on the ground
  let gait = 0, grinT = 0, heading = NaN, speed = 0, lastSpeed = 0, accel = 0;
  let blinkIn = 2.5, blinkSince = 9, earIn = 1.5, shiftIn = 1.2, shiftT = -1, shiftLeg = 0;
  let seed = 7;
  const rand = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  const ch: Catbus = {
    group: g, running: true, stride: 0, lookTarget: null, lookWhileRunning: false, sign, tailAside: 0,
    get lift() { return B.root.position.y; },
    grin() { grinT = 3; },
    update(dt, t) {
      dt = Math.max(dt, 1e-4);
      // how far it turned this frame: turning on the spot moves the paws as well
      g.updateWorldMatrix(true, false);
      fwd.set(0, 0, 1).transformDirection(g.matrixWorld);
      const h = Math.atan2(fwd.x, fwd.z);
      let turn = Number.isNaN(heading) ? 0 : Math.atan2(Math.sin(h - heading), Math.cos(h - heading));
      heading = h;
      if (Math.abs(turn) > 0.4) turn = 0; // it was put somewhere new, not turned
      const travel = Math.min(1.5, (ch.running ? ch.stride : 0) + Math.abs(turn) * 2.4);
      speed = damp(speed, travel / dt, 6, dt);
      accel = damp(accel, (speed - lastSpeed) / dt, 5, dt);
      lastSpeed = speed;
      const move = clamp(sp.move.update(clamp(speed / 9, 0, 1.15), dt), 0, 1.2);
      const m1 = Math.min(1, move);
      // one full stepping cycle per 4.5 units travelled, so the paws don't slide
      gait += (travel / 4.5) * Math.PI * 2;

      // ---- legs: a wave of steps runs from the front pair to the back, the two sides half a step apart ----
      // On the ground the paw sweeps back under the body and the knee gives under the weight; then it lifts,
      // swings forward and reaches. The paw stays flat on the ground and curls as it lifts.
      const a = Math.min(1, move * 1.6);
      if (move < 0.08) {
        // standing: now and then one paw lifts and is put down again, as a cat shifts its weight
        shiftIn -= dt;
        if (shiftIn <= 0 && shiftT < 0) { shiftT = 0; shiftLeg = Math.floor(rand() * legs.length); shiftIn = 1.4 + rand() * 2.6; }
      }
      if (shiftT >= 0) { shiftT += dt; if (shiftT > 0.5) shiftT = -1; }
      for (const l of legs) {
        const ph = gait - l.i * 0.95 + (l.side > 0 ? Math.PI : 0);
        const p = (((ph / (Math.PI * 2)) % 1) + 1) % 1;
        let hip: number, knee: number, curl = 0;
        if (p < STANCE) {
          const k = p / STANCE;
          hip = lerp(-0.5, 0.48, k);
          knee = 0.18 + 0.28 * Math.sin(k * Math.PI);
        } else {
          const k = (p - STANCE) / (1 - STANCE);
          hip = lerp(0.48, -0.5, easeInOut(k));
          knee = 0.2 + 1.25 * Math.sin(k * Math.PI);
          curl = 0.7 * Math.sin(k * Math.PI);
        }
        // standing: the front legs reach a little forward and the back ones back, so it stands square
        const restHip = (2.5 - l.i) * -0.035, restKnee = 0.14;
        l.lift = l === legs[shiftLeg] ? envelope(shiftT, 0, 0.15, 0.25, 0.5) : 0;
        const amp = Math.min(1.1, move);
        const hx = lerp(restHip, hip * amp, a) - l.lift * 0.25;
        const kx = lerp(restKnee, lerp(0.18, knee, amp), a) + l.lift * 0.9;
        B[`hip${l.id}`].rotation.x = hx;
        B[`knee${l.id}`].rotation.x = kx;
        B[`paw${l.id}`].rotation.x = -(hx + kx) * (1 - l.lift) + curl * a + l.lift * 0.5;
      }

      // ---- body: it rides up twice a step, rolls with each pair of steps, and a slow wave runs down the spine ----
      const bob = (1 - Math.cos(gait * 2)) * 0.5;
      B.root.position.y = bob * 0.17 * m1;
      B.mid.position.y = rig.restPos('mid').y + Math.sin(t * 1.7) * 0.022 * (1 - m1); // breathing while it waits
      B.front.rotation.x = Math.sin(gait * 2 + 0.4) * 0.05 * m1;
      B.back.rotation.x = Math.sin(gait * 2 - 1.2) * 0.05 * m1;
      B.mid.rotation.z = Math.sin(gait) * 0.035 * m1;
      // weight: braking tips it nose down and it rocks back level; speeding off sits it back on its haunches
      // It tips about its front paws when it brakes (the back end comes up) and about its back paws when it
      // sets off, so no paw sinks into the ground.
      const lean = sp.pitch.update(clamp(-accel * 0.008, -0.06, 0.075), dt);
      const pivot = lean > 0 ? 2.75 : -2.85;
      const turnRate = turn / dt;
      const roll = sp.roll.update(clamp(-turnRate * Math.min(speed, 14) * 0.006, -0.1, 0.1), dt);
      B.root.rotation.set(lean, 0, roll);
      B.root.position.y += pivot * Math.sin(lean);
      B.root.position.z = pivot * (1 - Math.cos(lean));

      // ---- head: held steady against the bobbing body, like a cat's; looks at things; tips back to grin ----
      grinT = Math.max(0, grinT - dt);
      const open = clamp(sp.grin.update(grinT > 0.3 ? 1 : 0, dt), 0, 1.25);
      const [ly, lp] = look.update(B.head, ch.running && !ch.lookWhileRunning ? null : ch.lookTarget, dt);
      const steady = -B.front.rotation.x - lean * 0.7 + Math.sin(gait * 2 + 0.9) * 0.025 * m1;
      B.head.rotation.set(sp.headX.update(steady - open * 0.1, dt) + lp, ly, sp.headZ.update(Math.sin(t * 0.7) * 0.05 * (1 - m1 * 0.6) - roll * 0.5, dt));

      // ---- ears: laid back and fluttering in the wind of running; upright and twitching when it waits ----
      earIn -= dt;
      if (earIn <= 0) { earIn = 1.5 + rand() * 3.5; if (move < 0.5) earSp[rand() < 0.5 ? 0 : 1].v -= 6; }
      ears.forEach((e, i) => {
        const flutter = (Math.sin(t * 13 + i * 1.7) * 0.05 + Math.sin(t * 7.3 + i) * 0.03) * m1;
        const back = earSp[i].update(0.38 * m1 - open * 0.15, dt);
        const s = i === 0 ? -1 : 1;
        e.rotation.x = -0.1 - back + flutter + Math.sin(t * 1.3 + i) * 0.04 * (1 - m1);
        e.rotation.z = -s * (0.3 + back * 0.35);
      });

      // ---- eyes: a quick blink every few seconds, wide open when it grins ----
      blinkIn -= dt; blinkSince += dt;
      if (blinkIn <= 0) { blinkIn = 2.5 + rand() * 4; blinkSince = 0; }
      const shut = envelope(blinkSince, 0, 0.06, 0.1, 0.2);
      for (const e of eyes) { e.scale.y = (1 - 0.88 * shut) * (1 + 0.1 * open); e.scale.x = 1 + 0.06 * open; }

      // ---- tail: streams out behind when running and curls lazily when waiting, and swings after the body ----
      const tx = sp.tailX.update(clamp(accel * 0.02, -0.5, 0.35), dt);
      const tz = sp.tailZ.update(clamp(turnRate * 0.35, -0.6, 0.6), dt);
      const aside = sp.aside.update(ch.tailAside, dt);
      tailSegs.forEach((s, i) => {
        const w = i / (tailSegs.length - 1);
        if (i > 0) s.rotation.x = damp(s.rotation.x, move * 0.06 - (1 - m1) * 0.22 + Math.sin(t * 3 - i * 0.7) * 0.05 + tx * 0.18 * (0.5 + w) + aside * 0.12, 6, dt);
        else s.rotation.x = -0.75 - aside * 0.5;
        s.rotation.z = Math.sin(t * (2 + m1 * 4) - i * 0.6) * (0.12 + 0.1 * (1 - m1)) * (1 - aside * 0.6) + tz * 0.14 * (0.4 + w) + aside * (i === 0 ? 1.1 : 0.22);
      });
      mice.forEach((m, i) => { m.m.position.y = m.y + Math.abs(Math.sin(gait + i)) * 0.05 * m1; });

      // ---- the grin: the jaw drops with a little overshoot, holds, and shuts again ----
      B.jaw.rotation.x = open * 0.24;
    },
  };
  return ch;
}

/** Where a joint is at rest, in the Catbus's own space. */
const rigAt = (joints: JointSpec[], name: string) => joints.find((j) => j.name === name)!.at;
