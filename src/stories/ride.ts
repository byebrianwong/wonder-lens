import * as THREE from 'three';
import { Renderer } from '../engine/Renderer';
import { viewFrom } from '../engine/Detail';
import { AudioEngine } from '../engine/Audio';
import type { Input } from '../engine/Input';
import { CameraRig } from '../game/CameraRig';
import { Ride } from '../game/Ride';
import { applyLighting, emptyLightingState } from '../game/lighting';
import type { BuiltWorld, WorldDef } from '../game/types';
import { holdStage, releaseStage, STAGE_SIZE, STEP } from './stage';

/*
 * A whole world, seen from the rider's seat at one point on the ride.
 *
 * This runs the same pieces as Game.ts (world, ride, camera rig, lighting) but with no
 * player, no sound and no clock: the ride is parked at a fixed spot, the world runs for a
 * fixed number of 1/60 s steps so animals and weather settle, and one frame is drawn.
 */

export interface RideViewOptions {
  /** index into the world's `captions`; the ride parks just after that story beat */
  beat: number;
  /** how far past the beat to park, as a fraction of the ride */
  after?: number;
  /** seconds the world runs before the picture */
  settle?: number;
}

const drawn = new WeakMap<HTMLElement, Promise<void>>();

/** Resolves once a ride view's canvas has its picture. Stories await this in `play`, and Chromatic waits for `play`. */
export function whenDrawn(root: HTMLElement): Promise<void> {
  const canvas = root.querySelector('canvas');
  return (canvas && drawn.get(canvas)) || Promise.resolve();
}

/** An input that never has anything pressed, for the camera rig. */
const stillInput = { consume: () => ({ dx: 0, dy: 0, wheel: 0 }), down: () => false } as unknown as Input;

export function rideView(def: WorldDef, o: RideViewOptions): HTMLElement {
  releaseStage();
  const canvas = document.createElement('canvas');
  canvas.style.width = `${STAGE_SIZE.width}px`;
  canvas.style.height = `${STAGE_SIZE.height}px`;
  canvas.style.display = 'block';
  const renderer = new Renderer(canvas, { size: STAGE_SIZE, pixelRatio: 1, preserveDrawingBuffer: true });

  const rig = new CameraRig(def.fov, renderer.aspect);
  const audio = new AudioEngine(); // never started, so it makes no sound
  const world = def.build({ audio, camera: rig.camera, lowDetail: false, focusCaption: o.beat });
  const ride = new Ride(world.curve, world.speed, world.vehicle);
  const beat = world.captions[Math.min(o.beat, world.captions.length - 1)];
  const u = Math.min(0.995, beat[0] + (o.after ?? 0.012));
  ride.speedTarget = 0; // parked
  ride.state.s = ride.length * u;

  const light = emptyLightingState();
  let t = 0;
  const step = () => {
    t += STEP;
    ride.update(STEP);
    world.update(STEP, ride.state);
    for (const s of world.subjects) s.update(STEP, ride.state);
    rig.update(STEP, stillInput, world.cameraAnchor, t);
    world.lighting(ride.state.u, light);
    applyLighting(light, world, renderer, ride.state.position);
    world.sky.update(rig.camera.position, t);
  };
  step();
  aimAtSubject(world, rig);
  const steps = Math.round((o.settle ?? 1) / STEP);
  for (let i = 1; i < steps; i++) step();

  // models and trees choose their near or far version first, so the trimming works on the copies that will be drawn
  viewFrom(rig.camera);
  trimScenery(world, rig.camera);
  trimCasters(world, rig.camera);
  trimShaders(world);
  renderer.setScene(world.scene, rig.camera);
  // The first frame compiles every shader, which takes seconds in a software renderer.
  // Draw it after the story has rendered, so it counts against the play step's time instead.
  let disposed = false;
  drawn.set(canvas, new Promise<void>((resolve) => setTimeout(() => { if (!disposed) { bakeSky(world, renderer, rig.camera); renderer.render(t); } resolve(); }, 0)));

  holdStage(() => { disposed = true; world.dispose(); renderer.dispose(); });
  return canvas;
}

/** What the camera can see, and the way the sun's light falls. */
function sight(world: BuiltWorld, camera: THREE.Camera) {
  world.scene.updateMatrixWorld();
  camera.updateMatrixWorld();
  const view = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
  const down = world.sun.target.getWorldPosition(new THREE.Vector3()).sub(world.sun.getWorldPosition(new THREE.Vector3())).normalize();
  return { view, down };
}

/**
 * Leave out what this one picture cannot show: grass blades out of view, and copies in an instanced mesh (trees, plants)
 * that are out of view and whose shadow falls out of view too. three.js draws an instanced mesh as a whole, and the
 * shadow map holds everything round the rider, so many of the leaves drawn in a wood are behind the camera.
 */
function trimScenery(world: BuiltWorld, camera: THREE.PerspectiveCamera) {
  const { view, down } = sight(world, camera);
  const ball = new THREE.Sphere(), at = new THREE.Matrix4(), tint = new THREE.Color();
  // outside one side of the view, and its shadow does not head back towards that side
  const unseen = (shadow: boolean) => view.planes.some((p) => p.distanceToPoint(ball.center) < -ball.radius && !(shadow && p.normal.dot(down) > 0));
  world.scene.traverseVisible((o) => {
    (o.userData.still as ((c: THREE.Camera) => void) | undefined)?.(camera);
    const mesh = o as THREE.InstancedMesh;
    // (one that is never culled, or has a shader of its own, may draw outside its bounds)
    if (!mesh.isInstancedMesh || !mesh.frustumCulled || (mesh.material as THREE.ShaderMaterial).isShaderMaterial || Object.values(mesh.geometry.attributes).some((a) => (a as THREE.InstancedBufferAttribute).isInstancedBufferAttribute)) return;
    if (!mesh.geometry.boundingSphere) mesh.geometry.computeBoundingSphere();
    let n = 0;
    for (let i = 0; i < mesh.count; i++) {
      mesh.getMatrixAt(i, at);
      ball.copy(mesh.geometry.boundingSphere!).applyMatrix4(at).applyMatrix4(mesh.matrixWorld);
      ball.radius = ball.radius * 1.1 + 0.5; // (for wind, and the soft edge of a shadow)
      if (unseen(mesh.castShadow)) continue;
      if (n !== i) {
        mesh.setMatrixAt(n, at);
        if (mesh.instanceColor) { mesh.getColorAt(i, tint); mesh.setColorAt(n, tint); }
      }
      n++;
    }
    if (n === mesh.count) return;
    mesh.count = n;
    if (!n) mesh.visible = false;
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  });
}

/**
 * Bake the sky, in a world that has a baked one, before the picture is begun. It is made when it is first about to be
 * drawn, which in the picture itself is after the water that mirrors it. This draws the scene from too far off to see
 * anything but the sky, into a single pixel. The shadow map is drawn along with it and kept, since nothing moves after.
 */
function bakeSky(world: BuiltWorld, renderer: Renderer, camera: THREE.Camera) {
  const r = renderer.renderer, target = renderer.composer.renderTarget1, before = r.getRenderTarget();
  const far = camera.clone();
  far.position.y = 1e6;
  target.scissor.set(0, 0, 1, 1);
  target.scissorTest = true;
  r.setRenderTarget(target);
  r.render(world.scene, far);
  r.setRenderTarget(before);
  r.shadowMap.autoUpdate = false;
  target.scissorTest = false;
  target.scissor.set(0, 0, target.width, target.height);
}

/**
 * Cast only the shadows that can fall inside the picture. A caster is left out when all of it stands outside one side of
 * the view and the light leads no nearer to that side. (On the tree top, the crown's dome is behind the camera and casts
 * backwards; its shadow alone took over a second to draw.) `trimScenery` does the same for the copies in instanced meshes.
 */
function trimCasters(world: BuiltWorld, camera: THREE.Camera) {
  const { view, down } = sight(world, camera);
  const sides = view.planes.filter((p) => p.normal.dot(down) <= 0);
  const v = new THREE.Vector3();
  world.scene.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh || !mesh.castShadow || !mesh.frustumCulled || (o as THREE.InstancedMesh).isInstancedMesh || (o as THREE.SkinnedMesh).isSkinnedMesh) return;
    const at = mesh.geometry.attributes.position;
    let outside = sides;
    for (let i = 0; i < at.count; i++) {
      v.fromBufferAttribute(at, i).applyMatrix4(mesh.matrixWorld);
      outside = outside.filter((p) => p.distanceToPoint(v) < 0);
      if (!outside.length) return;
    }
    mesh.castShadow = false;
  });
}

/**
 * Leave out of the shaders what this one picture has no use for. Compiling them is most of the work in a software
 * renderer, and three.js gives every lit material the code for every light and for shadows. The game keeps all of it,
 * because lights come on and things move into the shade later, and that must not compile a shader mid-ride.
 */
function trimShaders(world: BuiltWorld) {
  // the light a lamp gives while it is off
  world.scene.traverse((o) => { const l = o as THREE.PointLight; if (l.isPointLight && l.intensity === 0) l.visible = false; });

  // shadows, on materials worn only by things that take none or stand outside the part of the world that has them
  // (materials that would share a shader keep doing so: two shorter shaders take longer than one)
  world.scene.updateMatrixWorld();
  world.sun.shadow.camera.updateProjectionMatrix(); // (three.js does this only when it first draws the shadows)
  world.sun.shadow.updateMatrices(world.sun);
  const reach = world.sun.shadow.getFrustum();
  const kinds = new Map<string, { shaded: boolean; materials: Set<THREE.Material> }>();
  world.scene.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.material) return;
    const shaded = o.receiveShadow && (!mesh.isMesh || reach.intersectsObject(o));
    const im = o as THREE.InstancedMesh, skin = (o as THREE.SkinnedMesh).isSkinnedMesh;
    for (const m of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) {
      if ((m as THREE.ShaderMaterial).isShaderMaterial) continue;
      const s = m as THREE.MeshStandardMaterial;
      const kind = [m.type, m.side, m.alphaTest > 0, m.alphaToCoverage, m.vertexColors, s.fog, s.flatShading, !!s.map, !!s.alphaMap, !!s.normalMap, !!s.emissiveMap, im.isInstancedMesh, !!im.instanceColor, skin, m.customProgramCacheKey()].join();
      const k = kinds.get(kind) ?? { shaded: false, materials: new Set() };
      k.shaded ||= shaded; k.materials.add(m);
      kinds.set(kind, k);
    }
  });
  const keep = new Set([...kinds.values()].filter((k) => k.shaded).flatMap((k) => [...k.materials]));
  for (const m of new Set([...kinds.values()].flatMap((k) => [...k.materials]))) {
    if (keep.has(m)) continue;
    const change = m.onBeforeCompile, key = m.customProgramCacheKey();
    m.onBeforeCompile = (shader, r) => {
      change.call(m, shader, r);
      shader.vertexShader = `#undef USE_SHADOWMAP\n${shader.vertexShader}`;
      shader.fragmentShader = `#undef USE_SHADOWMAP\n${shader.fragmentShader}`;
    };
    m.customProgramCacheKey = () => `${key}|no shadows`;
  }
}

/**
 * Turn the camera toward the most interesting subject ahead, scored the way the game's idle
 * "tour guide" camera does (Game.autoCamera), so each picture has something in it.
 * Unlike the game, it ignores anything more than 75 degrees off the direction of travel:
 * from a parked vehicle those views are mostly the vehicle's own walls.
 */
function aimAtSubject(world: BuiltWorld, rig: CameraRig) {
  const cam = rig.camera;
  const toLocal = world.cameraAnchor.getWorldQuaternion(new THREE.Quaternion()).invert();
  const p = new THREE.Vector3();
  let best: { yaw: number; pitch: number } | null = null;
  let bestScore = 0;
  for (const s of world.subjects) {
    if (!s.active) continue;
    s.center(p);
    const d = p.distanceTo(cam.position);
    if (d > Math.min(s.maxDistance * 0.7, 150) || d < 7) continue;
    const local = p.sub(cam.position).applyQuaternion(toLocal);
    const yaw = Math.atan2(-local.x, -local.z);
    if (Math.abs(yaw) > THREE.MathUtils.degToRad(75)) continue;
    const score = (s.base / 1000) * (1 - d / 160);
    if (score > bestScore) { bestScore = score; best = { yaw, pitch: Math.atan2(local.y, Math.hypot(local.x, local.z)) }; }
  }
  if (!best) return;
  rig.yaw = rig.yawT = best.yaw;
  rig.pitch = rig.pitchT = THREE.MathUtils.clamp(best.pitch, rig.pitchMin, rig.pitchMax);
}
