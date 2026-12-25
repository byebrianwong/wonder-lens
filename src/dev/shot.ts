import * as THREE from 'three';
import { Renderer } from '../engine/Renderer';
import { AudioEngine } from '../engine/Audio';
import type { Input } from '../engine/Input';
import { CameraRig } from '../game/CameraRig';
import { Ride } from '../game/Ride';
import { applyLighting, emptyLightingState } from '../game/lighting';
import { WORLDS } from '../worlds';
import { captionIndexAtZ, makeCurve } from '../worlds/anderson/layout';
import { loadModels } from '../engine/Models';
import { loadBakes } from '../engine/Baked';
import { setDetail } from '../engine/Detail';

/*
 * Dev-only snapshot page: open /shot.html while the dev server runs. It builds a world, parks the ride at one
 * point, runs it for a few seconds and draws one frame, then sets `window.__done` to the build time, draw
 * calls, triangles, active subjects and caption. scripts/shoot.mjs drives it from Playwright and saves PNGs.
 * Params:
 *  w=<world id>  u=<0..1> | z=<z on path> | beat=<caption index>&after=<du>
 *  yaw, pitch (degrees, relative to the rider's view), settle (s), fov
 *  cam=x,y,z&look=x,y,z (free camera instead of the rider's seat)
 *  focus=<caption index> (build only the scenes near that story beat), low=1 (the low-detail build)
 *  detail=<k> (scales the distances at which models and trees swap to simpler versions; 100 = never)
 *  W, H (pixels); act=<fn name on window> optional
 * `window.__again('z=..&yaw=..')` takes another picture of the same built world.
 */
const q = new URLSearchParams(location.search);
const W = +(q.get('W') ?? 1280), H = +(q.get('H') ?? 720);
const canvas = document.getElementById('c') as HTMLCanvasElement;
canvas.style.width = `${W}px`; canvas.style.height = `${H}px`;
const renderer = new Renderer(canvas, { size: { width: W, height: H }, pixelRatio: 1, preserveDrawingBuffer: true });
const def = WORLDS.find((w) => w.id === (q.get('w') ?? 'anderson'))!;
const rig = new CameraRig(+(q.get('fov') ?? def.fov), renderer.aspect);
const audio = new AudioEngine();
setDetail(+(q.get('detail') ?? (q.get('low') === '1' ? 0.6 : 1)));
await Promise.all([loadModels(def.models ?? []), q.get('bakes') === '0' ? null : loadBakes(def.bakes)]);
const t0 = performance.now();
let focusCaption = q.has('beat') ? +q.get('beat')! : undefined;
if (def.id === 'anderson' && focusCaption === undefined && q.get('all') !== '1') {
  if (q.has('z')) focusCaption = captionIndexAtZ(+q.get('z')!);
  else if (q.has('u')) focusCaption = captionIndexAtZ(makeCurve().getPointAt(+q.get('u')!).z);
}
// for any world: focus=<caption index> builds only the scenes near that story beat, without moving the ride there
if (q.has('focus')) focusCaption = +q.get('focus')!;
renderer.fx.air.low = q.get('low') === '1';
const world = def.build({ audio, camera: rig.camera, lowDetail: q.get('low') === '1', focusCaption });
const buildMs = performance.now() - t0;
const ride = new Ride(world.curve, world.speed, world.vehicle);
if (world.speedAt) ride.profile = world.speedAt.bind(world);
const STEP = 1 / 60;
const still = { consume: () => ({ dx: 0, dy: 0, wheel: 0 }), down: () => false } as unknown as Input;
const light = emptyLightingState();
let t = 0;
/** Park the ride where the params say, and run it for a while. */
const run = (q: URLSearchParams) => {
  let u = 0;
  if (q.has('u')) u = +q.get('u')!;
  else if (q.has('beat')) u = world.captions[+q.get('beat')!][0] + +(q.get('after') ?? 0.012);
  else if (q.has('z')) {
    const z = +q.get('z')!;
    let lo = 0, hi = 1;
    for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (world.curve.getPointAt(m).z > z) lo = m; else hi = m; }
    u = (lo + hi) / 2;
  }
  const settle = +(q.get('settle') ?? 1);
  const moving = q.get('moving') === '1';
  // back the ride up so it arrives at u after `settle` seconds when moving
  ride.speedTarget = moving ? 1 : 0;
  ride.state.s = ride.length * u - (moving ? world.speed * settle : 0);
  ride.state.time = moving ? 10 : 0;
  rig.yaw = rig.yawT = THREE.MathUtils.degToRad(+(q.get('yaw') ?? 0));
  rig.pitch = rig.pitchT = THREE.MathUtils.degToRad(+(q.get('pitch') ?? 0));
  const steps = Math.max(1, Math.round(settle / STEP));
  for (let i = 0; i < steps; i++) step(q);
};
/** Dev helper: which parts of the picture cost draw calls (by photo subject where there is one, else by place in the tree). */
(window as unknown as { __calls: unknown }).__calls = (sortBy: "calls" | "tris" = "calls") => {
  const owner = new Map<THREE.Object3D, string>();
  for (const s of world.subjects) owner.set(s.group, s.id);
  const frustum = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(rig.camera.projectionMatrix, rig.camera.matrixWorldInverse));
  const rows = new Map<string, { calls: number; shadow: number; tris: number }>();
  world.scene.traverseVisible((o) => {
    const m = o as THREE.Mesh;
    if (!(m.isMesh || (o as THREE.Points).isPoints || (o as THREE.Sprite).isSprite) || !m.layers.test(rig.camera.layers)) return;
    if (m.frustumCulled && !frustum.intersectsObject(m)) return;
    let name = '', path: string[] = [];
    for (let p: THREE.Object3D | null = o; p && p !== world.scene; p = p.parent) { if (owner.has(p)) { name = owner.get(p)!; break; } path.unshift(p.name || String(p.parent?.children.indexOf(p))); }
    const key = name || path.slice(0, 4).join('/');
    const r = rows.get(key) ?? { calls: 0, shadow: 0, tris: 0 };
    r.calls++; if (m.castShadow) r.shadow++;
    r.tris += (m.geometry.index?.count ?? m.geometry.attributes.position?.count ?? 0) / 3 * ((m as THREE.InstancedMesh).isInstancedMesh ? (m as THREE.InstancedMesh).count : 1);
    rows.set(key, r);
  });
  return [...rows].sort((a, b) => (sortBy === "tris" ? b[1].tris - a[1].tris : b[1].calls - a[1].calls)).slice(0, 40).map(([k, r]) => `${r.calls} calls (${r.shadow} cast) ${Math.round(r.tris)} tris  ${k}`);
};
const step = (q: URLSearchParams) => {
  const free = q.get('cam');
  t += STEP;
  ride.update(STEP);
  world.update(STEP, ride.state);
  for (const s of world.subjects) s.update(STEP, ride.state);
  rig.update(STEP, still, world.cameraAnchor, t);
  if (free) {
    const [x, y, z] = free.split(',').map(Number);
    rig.camera.position.set(x, y, z);
    const [lx, ly, lz] = (q.get('look') ?? '0,0,0').split(',').map(Number);
    rig.camera.lookAt(lx, ly, lz);
  }
  world.lighting(ride.state.u, light);
  applyLighting(light, world, renderer, free ? rig.camera.position : ride.state.position);
  world.sky.update(rig.camera.position, t);
};
run(q);
renderer.setScene(world.scene, rig.camera);
// for profiling from a test driver: what is drawn, and from where
(window as unknown as { __shot: unknown }).__shot = { world, camera: rig.camera };
const draw = () => {
  // count what the scene itself costs (the composer's passes would hide it)
  const gl = renderer.renderer;
  gl.info.autoReset = false; gl.info.reset();
  gl.render(world.scene, rig.camera);
  const info = { render: { calls: gl.info.render.calls, triangles: gl.info.render.triangles } };
  gl.info.autoReset = true;
  const r0 = performance.now();
  renderer.render(t);
  (window as unknown as { __done: unknown }).__done = {
    buildMs: Math.round(buildMs), renderMs: Math.round(performance.now() - r0), u: ride.state.u, z: ride.state.position.z,
    calls: info.render.calls, tris: info.render.triangles, active: world.subjects.filter((s) => s.active).map((s) => s.id).join(','),
    caption: world.captions.filter((c) => c[0] <= ride.state.u).pop()?.[1],
  };
};
setTimeout(draw, 0);
// another picture from the same page, without building the world again: the params that place the ride and camera
(window as unknown as { __again: unknown }).__again = (query: string) => { run(new URLSearchParams(query)); draw(); };
