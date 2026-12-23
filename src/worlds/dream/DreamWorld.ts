import * as THREE from 'three';
import type { BuiltWorld, RideState, WorldContext, WorldDef } from '../../game/types';
import { Subject } from '../../game/Subject';
import { makeLighting, type LightKey } from '../../game/lighting';
import { Sky } from '../../engine/Sky';
import { Rng, clamp, damp, lerp, smoothstep } from '../../engine/math';
import { sphere, toon } from '../../engine/Builders';
import { foliageTime } from '../../engine/Foliage';
import { COVERS, SETS, SET_ORDER, makeCurve, makeRoad, mountAtZ, speedAtZ, type MountKind, type SetId } from './layout';
import { FILMS, Lens, LightPool, cue, inZ, type BuiltSet, type ScreenFx, type SetContext } from './common';
import { buildCatbusMount } from './mount';
import { buildGarden } from './sets/garden';
import { buildFields } from './sets/fields';
import { buildForest } from './sets/forest';
import { buildSky } from './sets/sky';
import { buildLaputa } from './sets/laputa';
import { buildMeadow } from './sets/meadow';
import { buildBathhouse } from './sets/bathhouse';
import { buildHaku } from './sets/haku';
import { buildHome } from './sets/home';
import { filmStills } from './stills';
import { CLOUD_SEA } from './garden/layout';
import { SKY_SEA } from './sky/cloudSea';
import { EYE_SEA } from './laputa/clouds';
import { FALL_SEA } from './haku/sea';
import { buildSkies } from './skies';

/** What the destination board on the Catbus says in each scene (the rider reads it from behind). */
const SIGNS: Record<SetId, string> = {
  garden: 'THE TREE TOP', fields: 'OVER THE FIELDS', forest: 'FOREST SPIRIT', sky: 'THE SKY', laputa: 'LAPUTA',
  meadow: "HOWL'S MEADOW", bathhouse: 'THE BATHHOUSE', haku: 'THE BATHHOUSE', home: 'HOME',
};

/** The closing shot's timing, in seconds after it starts: trot ahead, turn round, (grin), turn back, reach the hilltop. */
const OFF = { trot: 1.6, turn: 2.3, unturn: 3.8, back: 4.5, top: 9 };

/** Stretches (in z) where the mount is off the ground: it banks into turns and floats a little. */
const AIR: Array<[number, number]> = [[-196, -334], [-920, -1298], [-1452, -1562], [-2052, -2480]];
const inAir = (z: number) => AIR.some(([a, b]) => z <= a && z > b);

/** The Catbus's arrival at the start, keyed to the rider's z so speeding up never breaks it. */
const ARRIVE = {
  run0: 59.5, run1: 51.5, grin: 50.8, turn0: 48.6, turn1: 46.2, rise0: 47.2, rise1: 43.2, board: 40,
  curve: new THREE.CubicBezierCurve3(new THREE.Vector3(104, 0, -64), new THREE.Vector3(78, 0, 4), new THREE.Vector3(24, 0, 24), new THREE.Vector3(0, 0, 40)),
};

function build(ctx: WorldContext): BuiltWorld {
  const rng = new Rng(19880416);
  const scene = new THREE.Scene();
  const curve = makeCurve();
  const road = makeRoad(curve);
  const lights = new LightPool(scene, 4);
  const K = (z: number) => road.u(z);

  // ---------- sky, sun, fog ----------
  const sky = new Sky(1400);
  scene.add(sky.mesh);
  scene.fog = new THREE.FogExp2(0x1a2a40, 0.006);
  const sun = new THREE.DirectionalLight(0xb8c8ff, 0.9);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.near = 20; sun.shadow.camera.far = 420;
  sun.shadow.camera.left = -60; sun.shadow.camera.right = 60; sun.shadow.camera.top = 60; sun.shadow.camera.bottom = -60;
  sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.03;
  scene.add(sun, sun.target);
  const hemi = new THREE.HemisphereLight(0x4a6aa0, 0x1a2418, 0.9);
  scene.add(hemi);

  // ---------- screen effects: sets ask each frame, the strongest request wins ----------
  const fxState = { flash: 0, flashColor: new THREE.Color(1, 1, 1), wash: 0, washColor: new THREE.Color(1, 1, 1) };
  const fx: ScreenFx = {
    flash(a, c) { if (a > fxState.flash) { fxState.flash = a; fxState.flashColor.set(c ?? 0xffffff); } },
    wash(a, c) { if (a > fxState.wash) { fxState.wash = a; fxState.washColor.set(c ?? 0xffffff); } },
  };

  // ---------- the vehicle: an empty group the ride moves; the Catbus rides in it ----------
  const vehicle = new THREE.Group();
  // the vehicle's rotation before this frame's bank, for sets that place things in the unbanked frame
  vehicle.userData.unbanked = new THREE.Quaternion();
  scene.add(vehicle);
  const mount = buildCatbusMount();
  vehicle.add(mount.root);
  const cameraAnchor = new THREE.Object3D();
  cameraAnchor.rotation.y = Math.PI;
  vehicle.add(cameraAnchor);
  const lens = new Lens();
  cameraAnchor.add(lens.mesh);

  // ---------- the scenes ----------
  // the moon as it stands over the garden: the night sky's clouds are lit from there
  const skies = buildSkies(new THREE.Vector3(-0.38, 0.42, -0.82).normalize(), { lowDetail: ctx.lowDetail, still: ctx.focusCaption !== undefined });
  scene.add(skies.group);
  const sctx: SetContext = { skies, rng, road, lights, camera: ctx.camera, lowDetail: ctx.lowDetail, still: ctx.focusCaption !== undefined, scene, mount, fx, vehicle };
  // ---------- story beats (built before the scenes: a ride view uses one to decide what to build) ----------
  const captions: Array<[number, string]> = [
    [0.003, "Totoro's garden, at midnight"],
    [K(-40), 'The tree that grew in one night'],
    [K(-178), 'Above the clouds, on the tree top'],
    [K(-262), 'Over the fields on the power lines'],
    [K(-640), "The Forest Spirit's wood, before dawn"],
    [K(-950), 'Above the clouds at sunrise'],
    [K(-1262), "Laputa, inside the Dragon's Nest"],
    [K(-1545), "Howl's meadow"],
    [K(-1806), 'The bathhouse, as the lanterns come on'],
    [K(-2068), "On Haku's back"],
    [K(-2445), 'Home, at dawn'],
  ];

  // A Storybook ride view sees one point of the ride, so it builds only the scenes that can be drawn there
  // (a scene is drawn from up to 460 units before its stretch to 340 after it, the fields from 70 before); the game
  // builds them all.
  const focus = ctx.focusCaption !== undefined ? curve.getPointAt(clamp(captions[Math.min(ctx.focusCaption, captions.length - 1)][0] + 0.012, 0, 1)).z : null;
  const near = (id: SetId) => focus === null || (focus <= SETS[id].z0 + (id === 'fields' ? 80 : 460) && focus >= SETS[id].z1 - 340);
  const skip = (id: SetId): BuiltSet => ({ id, group: new THREE.Group(), show: [2, 2], occluders: [], subjects: [], water: -Infinity, floor: () => 0, update() { /* not built */ } });
  const builders: Record<SetId, (c: SetContext) => BuiltSet> = {
    garden: buildGarden, fields: buildFields, forest: buildForest, sky: buildSky, laputa: buildLaputa,
    meadow: buildMeadow, bathhouse: buildBathhouse, haku: buildHaku, home: buildHome,
  };
  const sets = Object.fromEntries(SET_ORDER.map((id) => [id, near(id) ? builders[id](sctx) : skip(id)])) as Record<SetId, BuiltSet>;
  const list = SET_ORDER.map((id) => sets[id]);
  for (const s of list) scene.add(s.group);
  const setAt = (z: number) => list.find((s) => inZ(z, SETS[s.id])) ?? (z > SETS.garden.z0 ? sets.garden : sets.home);
  let current: BuiltSet = sets.garden;

  // ---------- the Catbus as a photo subject: when it comes for you, and when it runs off at the end ----------
  const catbusForward = () => new THREE.Vector3(0, 0, 1).applyQuaternion(mount.catbus.group.getWorldQuaternion(new THREE.Quaternion()));
  let kind: MountKind = 'foot';
  const catbusSubject = new Subject({
    id: 'catbus', name: 'The Catbus', from: FILMS.totoro, group: mount.catbus.group, radius: 4.5, base: 1300, rarity: 'legendary',
    hint: 'It comes running across the fields to fetch you at the very start, and runs off home at the very end. Play the ocarina while it waits for you and it grins.',
    poses: { grin: { label: 'Grinning at you', mult: 1.8 }, home: { label: 'Running home', mult: 1.4 } },
    centerOffset: new THREE.Vector3(0, 2.3, 1.2), facing: catbusForward, maxDistance: 180,
    onCall: () => { if (kind !== 'foot' && kind !== 'free') return false; mount.catbus.grin(); catbusSubject.setPose('grin', 3); return true; },
  });
  const subjects: Subject[] = [catbusSubject, ...list.flatMap((s) => s.subjects)];
  // Only the scenes on show can hide anything. Their land overlaps along the ride (the home valley's hills reach back
  // under Howl's meadow), and a scene's moving stand-ins wait at the origin until it starts.
  const occluders: THREE.Object3D[] = [];

  // ---------- light and colour along the ride ----------
  // Night keys follow Haku's night sea: blue fill from below as well as above (not green), so shadows stay deep
  // blue and readable, and a brighter cool moon so lit shapes stand clear of them.
  const NIGHT = { skyTop: 0x0a1838, skyMid: 0x203a6c, skyBottom: 0x3c5c86, fog: 0x263c58, hemiSky: 0x6a8cd8, hemiGround: 0x22304e, sunColor: 0xc8d6ff };
  const GARDEN = {
    skyTop: 0x0a1430, skyMid: 0x1c3560, skyBottom: 0x3a5a80, fog: 0x24405c, hemiSky: 0x6f92cc, hemiGround: 0x2a3432, sunColor: 0xcfdcff,
    sunDir: [-0.38, 0.42, -0.82] as [number, number, number], sunIntensity: 4.2, hemiIntensity: 2.0, stars: 0, moon: 0.34, exposure: 1.4, bloom: 0.4, saturation: 0.86, tint: 0xdce6ff,
    sunGlow: 0, sunSize: 0, horizonHeight: 0.1, ao: 0.9, fineGrain: 1, contrast: 0.25,
  };
  /** where the garden's light hands over to the rest of the ride's: inside the cloud, under a white screen */
  const DIVE = -252;
  const OVER_CLOUD = { ...NIGHT, fog: 0x243c60, fogDensity: 0.003, sunDir: [-0.3, 0.36, -0.88] as [number, number, number], sunIntensity: 2.7, hemiIntensity: 4.4, stars: 1, moon: 1, exposure: 1.4, bloom: 0.46, saturation: 0.78, tint: 0xb8ceff, sunGlow: 0, sunSize: 0, horizonHeight: 0.08 };
  const gardenKeys: LightKey[] = [
    // Totoro's garden at midnight. A strong moon ahead and to the left, little fill, and air you can see: mist on
    // the meadow, shadows of the wood reaching across it. See engine/Atmosphere.ts.
    { u: 0, ...GARDEN, fogDensity: 0.0052, mist: 0.0085, mistTop: 2.6 },
    { u: K(-30), ...GARDEN, fogDensity: 0.005, mist: 0.0085, mistTop: 2.8 },
    { u: K(-90), ...GARDEN, fogDensity: 0.004, mist: 0.006, mistTop: 6, hemiIntensity: 3, ao: 0.6 },
    // above the clouds on the treetop: clearer air, so the sea of cloud and the moon read
    { u: K(-120), ...GARDEN, fogDensity: 0.003, sunDir: [-0.35, 0.4, -0.85], mist: 0.0028, mistTop: 12, hemiIntensity: 3.6, ao: 0.5 },
    // inside the crown there is only what the leaves let through
    { u: K(-152), ...GARDEN, fogDensity: 0.0025, sunDir: [-0.32, 0.375, -0.87], mist: 0.001, mistTop: 12, cloudLayer: 0.7, hemiIntensity: 4.6, ao: 0.45 },
    { u: K(-170), ...GARDEN, fogDensity: 0.0022, sunDir: [-0.3, 0.36, -0.88], cloudLayer: 1, hemiIntensity: 2.6, ao: 0.6 },
    { u: K(-242), ...GARDEN, fogDensity: 0.0024, sunDir: [-0.3, 0.36, -0.88], cloudLayer: 1, hemiIntensity: 2.6, ao: 0.6 },
    // the dive: this gives way to the ride's own keys while the screen is white
    { u: K(DIVE), ...OVER_CLOUD },
  ];
  const FIELDS = {
    ...GARDEN, sunDir: [-0.25, 0.32, -0.92] as [number, number, number], sunIntensity: 4.6, hemiIntensity: 3.8, moon: 0.3, exposure: 1.5, bloom: 0.44, saturation: 0.88,
    ao: 0.7, contrast: 0.12,
  };
  const FALL = {
    skyTop: 0x060a26, skyMid: 0x182654, skyBottom: 0x3a4a7a, fog: 0x1c2a50, fogDensity: 0.0028, sunDir: [-0.2, 0.34, -0.92] as [number, number, number], sunColor: 0xb8caf0, sunIntensity: 1.05, hemiSky: 0x4a5c94, hemiGround: 0x141a30, hemiIntensity: 1.0, stars: 0, moon: 0.3, exposure: 1.16, bloom: 0.54, saturation: 1.06, tint: 0xeef2ff, sunGlow: 0, sunSize: 0, horizonHeight: 0.08, ao: 0.5, fineGrain: 1, contrast: 0.2, mist: 0.0003, mistTop: 5,
  };
  const keys: LightKey[] = [
    { u: K(-232), ...FIELDS, fogDensity: 0.003, mist: 0.004, mistTop: 5 },
    // over the rice fields: the moon on the water
    { u: K(-340), ...FIELDS, fogDensity: 0.0036, mist: 0.0045, mistTop: 5 },
    { u: K(-580), ...FIELDS, fog: 0x264250, fogDensity: 0.0046, hemiIntensity: 4.6, exposure: 1.7, tint: 0xdaeaf2, mist: 0.005, mistTop: 6 },
    // the Forest Spirit's wood: teal mist before dawn
    { u: K(-640), skyTop: 0x12283a, skyMid: 0x30565e, skyBottom: 0x648684, fog: 0x3a6062, fogDensity: 0.01, sunDir: [-0.2, 0.5, -0.84], sunColor: 0xb0d8d8, sunIntensity: 1.3, hemiSky: 0x80c0b4, hemiGround: 0x2c4430, hemiIntensity: 2.6, stars: 0.5, moon: 0.5, exposure: 1.4, bloom: 0.5, saturation: 1, tint: 0xe8fff4, sunGlow: 0, sunSize: 0, horizonHeight: 0.1, ao: 0.65, fineGrain: 1, contrast: 0.12, mist: 0.012, mistTop: 9 },
    { u: K(-760), skyTop: 0x1a2e40, skyMid: 0x426470, skyBottom: 0x949098, fog: 0x466a6a, fogDensity: 0.008, sunDir: [0.3, 0.2, -0.93], sunColor: 0xc8d0e0, sunIntensity: 1.2, hemiSky: 0x84b8ae, hemiGround: 0x2c4030, hemiIntensity: 2.2, stars: 0.25, moon: 0.2, exposure: 1.32, bloom: 0.5, saturation: 1.02, tint: 0xf0fff4, sunGlow: 0.2, sunSize: 0.02, horizonHeight: 0.1, ao: 0.65, fineGrain: 1, contrast: 0.12, mist: 0.012, mistTop: 9 },
    // first light at the spirit pool
    { u: K(-860), skyTop: 0x2a4a6a, skyMid: 0x7a8a9a, skyBottom: 0xe0a8a0, fog: 0x7a8c8c, fogDensity: 0.0075, sunDir: [0.45, 0.08, -0.89], sunColor: 0xffc0a0, sunIntensity: 1.2, hemiSky: 0x9ab8b0, hemiGround: 0x2a3424, hemiIntensity: 1.3, stars: 0, moon: 0, exposure: 1.08, bloom: 0.45, saturation: 1.1, tint: 0xfff4ec, sunGlow: 0.45, sunSize: 0.03, horizonHeight: 0.1, ao: 0.65, fineGrain: 1, contrast: 0.12, mist: 0.01, mistTop: 6 },
    // above the clouds at sunrise, the sun low ahead and to the right
    { u: K(-946), skyTop: 0x3a62b0, skyMid: 0xd0a4b0, skyBottom: 0xf8c094, fog: 0xe4b4a4, fogDensity: 0.0026, sunDir: [0.5, 0.08, -0.86], sunColor: 0xffb878, sunIntensity: 2.0, hemiSky: 0xc0b8d0, hemiGround: 0x8a6a6a, hemiIntensity: 1.0, exposure: 0.82, bloom: 0.3, saturation: 1.14, tint: 0xfff0e4, sunGlow: 0.55, sunSize: 0.014, horizonHeight: 0.06, ao: 0.3, fineGrain: 1, contrast: 0.15, cloudLayer: 1 },
    { u: K(-1120), skyTop: 0x3a68b8, skyMid: 0xc4a8b4, skyBottom: 0xf8c89c, fog: 0xdcbcac, fogDensity: 0.0026, sunDir: [0.5, 0.14, -0.85], sunColor: 0xffc080, sunIntensity: 2.0, hemiSky: 0xc0c0d8, hemiGround: 0x8a7070, hemiIntensity: 1.0, exposure: 0.82, bloom: 0.3, saturation: 1.12, tint: 0xfff0e4, sunGlow: 0.5, sunSize: 0.014, horizonHeight: 0.06, ao: 0.3, fineGrain: 1, contrast: 0.15, cloudLayer: 1 },
    // the storm wall darkens everything as it looms
    { u: K(-1205), skyTop: 0x3a4a6a, skyMid: 0x6a7080, skyBottom: 0x8a8a90, fog: 0x5a6070, fogDensity: 0.004, sunDir: [0.5, 0.2, -0.84], sunColor: 0xd0c0b0, sunIntensity: 1.0, hemiSky: 0x8a90a0, hemiGround: 0x4a4a50, hemiIntensity: 1.0, exposure: 1.0, bloom: 0.55, saturation: 1.0, tint: 0xf4f4f8, sunGlow: 0.2, sunSize: 0.03, horizonHeight: 0.06, ao: 0.3, fineGrain: 1, contrast: 0.15, cloudLayer: 1 },
    // Laputa in the calm eye: clear morning blue
    { u: K(-1252), skyTop: 0x2460cc, skyMid: 0x78b0e8, skyBottom: 0xc4dcee, fog: 0x9cc0e8, fogDensity: 0.0034, sunDir: [0.36, 0.84, -0.41], sunColor: 0xfff0d8, sunIntensity: 2.75, hemiSky: 0xbcdcff, hemiGround: 0x6a7a58, hemiIntensity: 1.05, exposure: 0.86, bloom: 0.25, saturation: 1.1, tint: 0xf0f6ff, sunGlow: 0.45, sunSize: 0.03, horizonHeight: 0.06, cloudShadow: 0.25, ao: 0.8, fineGrain: 1, contrast: 0.12, cloudLayer: 1 },
    { u: K(-1470), skyTop: 0x2460cc, skyMid: 0x78b0e8, skyBottom: 0xc4dcee, fog: 0x9cc0e8, fogDensity: 0.0034, sunDir: [0.36, 0.84, -0.41], sunColor: 0xfff0d8, sunIntensity: 2.75, hemiSky: 0xbcdcff, hemiGround: 0x6a7a58, hemiIntensity: 1.05, exposure: 0.86, bloom: 0.25, saturation: 1.1, tint: 0xf0f6ff, sunGlow: 0.45, sunSize: 0.03, horizonHeight: 0.06, cloudShadow: 0.25, ao: 0.8, fineGrain: 1, contrast: 0.12, cloudLayer: 1 },
    // Howl's meadow at golden hour, the sun ahead and to the left
    { u: K(-1530), skyTop: 0x3a78c8, skyMid: 0xa8d0e8, skyBottom: 0xffe2b4, fog: 0xead8b8, fogDensity: 0.0022, sunDir: [-0.55, 0.28, -0.79], sunColor: 0xffd090, sunIntensity: 2.2, hemiSky: 0xc8e0e8, hemiGround: 0x6a7a40, hemiIntensity: 0.9, exposure: 0.95, bloom: 0.32, saturation: 1.14, tint: 0xfff4e0, sunGlow: 0.4, sunSize: 0.0018, horizonHeight: 0.08, cloudShadow: 0.3, ao: 0.8, fineGrain: 1, contrast: 0.2, mist: 0.001, mistTop: 7 },
    { u: K(-1740), skyTop: 0x3a70c0, skyMid: 0xb8c8d8, skyBottom: 0xffd09a, fog: 0xe8c8a0, fogDensity: 0.0024, sunDir: [-0.55, 0.2, -0.81], sunColor: 0xffc070, sunIntensity: 2.1, hemiSky: 0xc8d8e0, hemiGround: 0x6a6a40, hemiIntensity: 0.9, exposure: 0.95, bloom: 0.34, saturation: 1.14, tint: 0xfff0dc, sunGlow: 0.4, sunSize: 0.0018, horizonHeight: 0.08, cloudShadow: 0.25, ao: 0.8, fineGrain: 1, contrast: 0.2, mist: 0.001, mistTop: 7 },
    // inside the castle the light outside goes to dusk, so the far side of the door opens on evening
    { u: K(-1792), skyTop: 0x1c1c44, skyMid: 0x6a4070, skyBottom: 0xf08850, fog: 0x7a4a5a, fogDensity: 0.0036, sunDir: [0.25, 0.05, -0.97], sunColor: 0xff8848, sunIntensity: 1.2, hemiSky: 0x9a7aa0, hemiGround: 0x3a2420, hemiIntensity: 1.6, exposure: 1.06, bloom: 0.55, saturation: 1.12, tint: 0xfff0e4, sunGlow: 0.8, sunSize: 0.05, horizonHeight: 0.08, ao: 0.8, fineGrain: 1, contrast: 0.15, mist: 0.0005, mistTop: 6 },
    // the bathhouse: dusk, then night falls as the lanterns come on
    { u: K(-1880), skyTop: 0x101436, skyMid: 0x3a2c5a, skyBottom: 0xb05a48, fog: 0x4a3446, fogDensity: 0.004, sunDir: [0.25, 0.0, -0.97], sunColor: 0xff7040, sunIntensity: 0.5, hemiSky: 0x6a6aa0, hemiGround: 0x2a1a1a, hemiIntensity: 2.2, stars: 0.5, exposure: 1.3, bloom: 0.55, saturation: 1.12, tint: 0xfff0e4, sunGlow: 0.5, sunSize: 0.03, horizonHeight: 0.08, ao: 0.8, fineGrain: 1, contrast: 0.08, mist: 0.003, mistTop: 6 },
    // the boiler room: deep under the bathhouse, lit by the furnace
    { u: K(-1985), skyTop: 0x080a20, skyMid: 0x141838, skyBottom: 0x2a2a4a, fog: 0x2a1a12, fogDensity: 0.006, sunDir: [-0.2, 0.5, -0.84], sunColor: 0x9aa8d0, sunIntensity: 0.3, hemiSky: 0xd09a70, hemiGround: 0x4a2c1c, hemiIntensity: 2.1, stars: 0.8, moon: 0.8, exposure: 1.45, bloom: 0.6, saturation: 1.12, tint: 0xfff0e0, sunGlow: 0, sunSize: 0, horizonHeight: 0.08, ao: 0.6, fineGrain: 1, contrast: 0.05 },
    // on Haku's back over the night sea, the moon ahead
    { u: K(-2070), skyTop: 0x060a26, skyMid: 0x14204a, skyBottom: 0x2c3c6c, fog: 0x162244, fogDensity: 0.0032, sunDir: [-0.2, 0.34, -0.92], sunColor: 0xb8caf0, sunIntensity: 1.05, hemiSky: 0x4a5c94, hemiGround: 0x141a30, hemiIntensity: 1.0, stars: 0, moon: 0.3, exposure: 1.14, bloom: 0.52, saturation: 1.06, tint: 0xeef2ff, sunGlow: 0, sunSize: 0, horizonHeight: 0.08, ao: 0.5, fineGrain: 1, contrast: 0.2, mist: 0.0006, mistTop: 5 },
    // the floor of cloud comes in under the flash as the dragon turns into a boy
    { u: K(-2297), ...FALL }, { u: K(-2304), ...FALL, cloudLayer: 1 }, { u: K(-2330), ...FALL, cloudLayer: 1 },
    // home at dawn: peach and gold, the sun rising ahead and to the right
    { u: K(-2412), skyTop: 0x5a8ccc, skyMid: 0xc8c4d0, skyBottom: 0xf4cca8, fog: 0xe0c8b8, fogDensity: 0.003, sunDir: [0.55, 0.1, -0.83], sunColor: 0xffc890, sunIntensity: 2.0, hemiSky: 0xd0e0e8, hemiGround: 0x6a7a4a, hemiIntensity: 1.0, exposure: 0.9, bloom: 0.3, saturation: 1.14, tint: 0xfff4e4, sunGlow: 0.28, sunSize: 0.0018, horizonHeight: 0.08, ao: 0.8, fineGrain: 1, contrast: 0.2, mist: 0.0018, mistTop: 4 },
    { u: 1, skyTop: 0x5a92d0, skyMid: 0xc4d0dc, skyBottom: 0xf4d4b4, fog: 0xe2ccbc, fogDensity: 0.0024, sunDir: [0.55, 0.14, -0.82], sunColor: 0xffd098, sunIntensity: 2.0, hemiSky: 0xd0e0e8, hemiGround: 0x6a7a4a, hemiIntensity: 1.0, exposure: 0.92, bloom: 0.3, saturation: 1.14, tint: 0xfff4e4, sunGlow: 0.28, sunSize: 0.0018, horizonHeight: 0.08, cloudShadow: 0.2, ao: 0.8, fineGrain: 1, contrast: 0.2, mist: 0.0014, mistTop: 5 },
  ];
  const gardenLight = makeLighting(gardenKeys), rideLight = makeLighting(keys), uDive = K(DIVE);
  const lighting: BuiltWorld['lighting'] = (u, out) => (u < uDive ? gardenLight : rideLight)(u, out);

  // ---------- per-frame state ----------
  const ridePos = new THREE.Vector3(), lastPos = new THREE.Vector3();
  let havePos = false;
  const tan = new THREE.Vector3(), prevTan = new THREE.Vector3(0, 0, -1);
  let bank = 0, grinDone = false, grinBye = false, freeT = -1, freeYaw = Math.PI, freePitch = 0, climbLift = 0;
  const mInv = new THREE.Matrix4(), mW = new THREE.Matrix4(), qW = new THREE.Quaternion(), pW = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1);
  const yAxis = new THREE.Vector3(0, 1, 0);
  const camPos = new THREE.Vector3(), lookPick = new THREE.Vector3(), lookTarget = new THREE.Vector3();
  let lookT = 0, lookHave = false;
  const runOff = new THREE.CubicBezierCurve3(new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3());

  /** Put the Catbus at a world position and heading, whatever the vehicle is doing. */
  const placeCatbusWorld = (p: THREE.Vector3, yaw: number) => {
    vehicle.updateMatrixWorld(true);
    mInv.copy(vehicle.matrixWorld).invert();
    mW.compose(p, qW.setFromAxisAngle(yAxis, yaw), one).premultiply(mInv);
    mW.decompose(mount.root.position, mount.root.quaternion, pW);
  };

  /** The Catbus's head turns towards the most interesting subject nearby, re-picked twice a second. */
  const pickLook = (dt: number) => {
    lookT -= dt;
    if (lookT > 0) return;
    lookT = 0.5;
    ctx.camera.getWorldPosition(camPos);
    let best = 0;
    lookHave = false;
    for (const s of subjects) {
      if (!s.active || s === catbusSubject) continue;
      s.center(lookPick);
      const d = lookPick.distanceTo(camPos);
      if (d > 70 || d < 4) continue;
      const ahead = lookPick.clone().sub(camPos).normalize().dot(tan);
      if (ahead < 0.2) continue;
      const score = (s.base / 1000) * (1 - d / 70) * (s.pose !== 'idle' ? 1.6 : 1);
      if (score > best) { best = score; lookTarget.copy(lookPick); lookHave = true; }
    }
  };

  const world: BuiltWorld = {
    get cloudLayer() { const z = ridePos.z; return z > -600 ? CLOUD_SEA : z > -1230 ? SKY_SEA : z > -1800 ? EYE_SEA : FALL_SEA; },
    // the mist and cloud are laid over the finished frame, so they have to give way to a wash or a flash themselves
    get airFade() { return 1 - Math.max(fxState.wash, fxState.flash); },
    scene, curve, speed: 14, vehicle, cameraAnchor, subjects, occluders, sky, sun, hemi, lighting,
    get waterLevel() { return current.water; },
    groundHeight: (x, z) => current.floor(x, z),
    speedAt: (u) => speedAtZ(curve.getPointAt(clamp(u, 0, 1)).z),
    filmStills: filmStills(K, () => sky.uniforms.moonDir.value),
    chains: list.flatMap((s) => s.chains ?? []),
    makeProjectile: () => {
      // an acorn: a nut with a little cap
      const g = new THREE.Group();
      const nut = sphere(0.13, toon(0x9a6a3a), 0, 0, 0, 10, 8);
      nut.scale.set(1, 1.25, 1);
      const cap = sphere(0.14, toon(0x5a4028), 0, 0.12, 0, 10, 6);
      cap.scale.set(1, 0.55, 1);
      g.add(nut, cap);
      return g;
    },
    ambience: {
      root: 60, scale: [0, 2, 4, 5, 7, 9, 11], chords: [[0, 4, 7], [-3, 0, 4], [-7, -3, 0], [-5, -1, 2]], padWave: 'triangle', padLevel: 0.05,
      melody: 'musicbox', melodyInterval: 1.5, melodyDensity: 0.6, melodyLevel: 0.15, chordSeconds: 8, vehicle: 'none',
    },
    env(u) {
      const z = curve.getPointAt(clamp(u, 0, 1)).z;
      const w = (a: number, b: number, c: number, d: number) => (z > a || z < d ? 0 : z > b ? smoothstep(a, b, z) : z > c ? 1 : 1 - smoothstep(c, d, z));
      const night = w(70, 60, -600, -640) + 0.6 * w(-1950, -1990, -2380, -2400);
      const air = w(-200, -230, -330, -350) + w(-930, -950, -1190, -1210) + w(-2090, -2110, -2380, -2400);
      const storm = w(-1180, -1205, -1236, -1252);
      const birds = 0.25 * w(-840, -880, -900, -920) + 0.45 * w(-1250, -1270, -1500, -1510) + 0.5 * w(-1520, -1540, -1745, -1760) + 0.55 * w(-2420, -2450, -2700, -2720);
      return {
        wind: 0.1 + 0.4 * air + 0.9 * storm + 0.15 * w(-1250, -1260, -1460, -1470),
        // the storm, and the shower over the bus stop in the fields
        rain: 0.8 * storm + 0.5 * w(-480, -496, -540, -556),
        sea: 0.12 * w(-750, -770, -860, -870) + 0.15 * w(-1630, -1645, -1710, -1720) + 0.3 * w(-2100, -2120, -2290, -2300),
        birds,
        crickets: 0.32 * night,
      };
    },
    captions,
    update(dt, ride) {
      const t = ride.time, u = ride.u, z = ride.position.z;
      foliageTime.value = t;
      fxState.flash = 0; fxState.wash = 0;
      ridePos.copy(ride.position);
      tan.copy(ride.tangent).setY(0).normalize();
      current = setAt(z);
      kind = mountAtZ(z);

      // ---- banking into turns, floating a little in the air (before the scenes update, so they see the final vehicle) ----
      const turn = dt > 0 ? (prevTan.x * tan.z - prevTan.z * tan.x) / dt : 0;
      prevTan.copy(tan);
      const air = inAir(z);
      const limit = kind === 'haku' ? 0.42 : air ? 0.3 : 0.08;
      bank = damp(bank, clamp(-turn * (air ? 3.2 : 1.2), -limit, limit), 2.5, dt);
      if (air && kind !== 'fall') vehicle.position.y += Math.sin(t * 1.2) * 0.1;
      (vehicle.userData.unbanked as THREE.Quaternion).copy(vehicle.quaternion);
      vehicle.rotateZ(bank);
      vehicle.updateMatrixWorld(true);

      // ---- scenes; a hidden scene's subjects are switched off so they cannot be photographed ----
      for (const s of list) {
        const on = u >= s.show[0] && u <= s.show[1];
        s.group.visible = on;
        if (on) s.update(dt, t, ride);
        else for (const sub of s.subjects) sub.active = false;
      }
      occluders.length = 0;
      for (const s of list) if (s.group.visible) occluders.push(...s.occluders);
      ctx.camera.getWorldPosition(camPos);
      skies.update(z, t, camPos, sky.uniforms, (scene.fog as THREE.FogExp2).color);
      lights.update(u, t);
      if (kind !== 'haku' && kind !== 'fall') mount.setSign(SIGNS[current.id]);

      // ---- the Catbus ----
      const cb = mount.catbus;
      const moved = havePos && lastPos.distanceTo(ridePos) < 30 ? lastPos.distanceTo(ridePos) : 0;
      lastPos.copy(ridePos); havePos = true;
      mount.root.visible = kind === 'foot' || kind === 'catbus' || kind === 'free';
      catbusSubject.active = kind === 'foot' || kind === 'free';
      const seat = mount.seat;
      const anchor = cameraAnchor.position;
      if (kind === 'foot') {
        // it comes running in across the field, stops facing you and grins, turns round, and you climb on
        const to = ARRIVE.curve.v3;
        let yaw = 0, running = false, stride = 0;
        if (z > ARRIVE.run1) {
          const k = smoothstep(ARRIVE.run0, ARRIVE.run1, z);
          const e = 1 - (1 - k) * (1 - k);
          const p = ARRIVE.curve.getPointAt(e);
          const dir = ARRIVE.curve.getTangentAt(Math.min(e, 0.999));
          yaw = lerp(Math.atan2(dir.x, dir.z), 0, smoothstep(0.75, 1, e));
          p.y = current.floor(p.x, p.z);
          stride = mount.root.userData.lastP ? (mount.root.userData.lastP as THREE.Vector3).distanceTo(p) : 0;
          mount.root.userData.lastP = p.clone();
          running = k < 0.97;
          placeCatbusWorld(p, yaw);
        } else {
          yaw = Math.PI * smoothstep(ARRIVE.turn0, ARRIVE.turn1, z);
          placeCatbusWorld(pW.set(to.x, road.at(to.z).y, to.z), yaw);
          if (!grinDone && z < ARRIVE.grin) { grinDone = true; cb.grin(); catbusSubject.setPose('grin', 3); }
        }
        if (z > ARRIVE.run0 + 1) grinDone = false;
        cb.running = running;
        cb.stride = stride;
        // it sweeps its tail aside while you climb on over its back
        cb.tailAside = smoothstep(47.6, 46.4, z) * (1 - smoothstep(42.4, 40.6, z));
        ctx.camera.getWorldPosition(camPos);
        cb.lookTarget = z < ARRIVE.run1 + 2 && z > ARRIVE.turn0 ? camPos : null;
        const b = smoothstep(ARRIVE.rise0, ARRIVE.rise1, z);
        anchor.set(0, lerp(1.45, seat.y, b), lerp(0, seat.z, smoothstep(ARRIVE.rise0, ARRIVE.board, z)));
        cameraAnchor.rotation.set(0, Math.PI, 0);
        freeT = -1;
      } else if (kind === 'catbus') {
        // the ride keeps the camera nearly level on slopes; tilt the Catbus's body the rest of the way,
        // so its paws stay on a steep branch or a dive points its nose down
        const flat = Math.hypot(ride.tangent.x, ride.tangent.z);
        const extra = Math.atan2(ride.tangent.y, flat) - Math.atan2(ride.tangent.y * 0.35, flat);
        mount.root.position.set(0, 0, 0);
        mount.tilt(-extra * 0.9);
        // nose up, the head rises into the view: lift the seat with it
        climbLift = damp(climbLift, Math.max(0, Math.sin(extra * 0.9)) * 3.2, 4, dt);
        mount.root.userData.lastP = null;
        cb.running = true;
        cb.stride = moved;
        cb.tailAside = 0;
        pickLook(dt);
        cb.lookTarget = lookHave ? lookTarget : null;
        anchor.set(0, seat.y + climbLift + cb.lift * 0.3 + (current.bump?.(z) ?? 0), seat.z);
        cameraAnchor.rotation.set(0, Math.PI, 0);
        freeT = -1;
      } else if (kind === 'haku') {
        anchor.set(0, 1.25, 0);
        cameraAnchor.rotation.set(0, Math.PI, 0);
      } else if (kind === 'fall') {
        // falling: the view tips down a little and turns slowly
        anchor.set(0, 0, 0);
        const f = smoothstep(-2302, -2330, z);
        cameraAnchor.rotation.set(-0.18 * f + Math.sin(t * 0.4) * 0.03 * f, Math.PI + Math.sin(t * 0.23) * 0.08 * f, Math.sin(t * 0.31) * 0.06 * f, 'YXZ');
      } else {
        // the closing shot: the Catbus runs on ahead and away over the hill; the camera rises behind it
        if (freeT < 0) {
          freeT = 0; freeYaw = Math.PI; freePitch = 0; grinBye = false;
          const p0 = ridePos.clone();
          runOff.v0.copy(p0); runOff.v1.set(p0.x, p0.y, p0.z - 60); runOff.v2.set(p0.x + 26, p0.y + 10, p0.z - 120); runOff.v3.set(p0.x + 70, p0.y + 26, p0.z - 200);
          mount.root.userData.lastP = p0.clone();
        }
        freeT += dt;
        // It trots on ahead, stops, turns round to grin goodbye, then bounds up the hill (the home scene
        // shapes the hill to this curve) and on up off the top into the morning sky. The album opens about
        // ten seconds after this starts.
        const T = OFF;
        const ahead = 0.13; // how far along the curve it stops to look back (the ride is still moving the camera forward)
        let e: number;
        if (freeT < T.trot) e = ahead * smoothstep(0, T.trot, freeT);
        else if (freeT < T.back) e = ahead;
        else e = ahead + (1 - ahead) * smoothstep(T.back, T.top, freeT) * 0.55 + (1 - ahead) * clamp((freeT - T.back) / (T.top - T.back), 0, 1) * 0.45;
        const p = runOff.getPointAt(Math.min(e, 1));
        const dir = runOff.getTangentAt(Math.min(e, 0.999));
        if (freeT > T.top) {
          const s = (freeT - T.top) * (16 + (freeT - T.top) * 5);
          dir.setY(0).normalize();
          p.addScaledVector(dir, s).y += s * 0.55;
        }
        let yaw = Math.atan2(dir.x, dir.z);
        const turned = freeT < T.trot ? 0 : freeT < T.turn ? smoothstep(T.trot, T.turn, freeT) : freeT < T.unturn ? 1 : 1 - smoothstep(T.unturn, T.back, freeT);
        if (turned > 0) {
          // turn round towards the camera, the short way
          ctx.camera.getWorldPosition(camPos);
          const toCam = Math.atan2(camPos.x - p.x, camPos.z - p.z);
          let dy = toCam - yaw;
          while (dy > Math.PI) dy -= Math.PI * 2;
          while (dy < -Math.PI) dy += Math.PI * 2;
          yaw += dy * turned;
        }
        cb.running = freeT < T.trot || freeT > T.unturn;
        cb.stride = (mount.root.userData.lastP as THREE.Vector3).distanceTo(p);
        (mount.root.userData.lastP as THREE.Vector3).copy(p);
        placeCatbusWorld(p, yaw);
        if (!grinBye && freeT > T.turn - 0.2) { grinBye = true; cb.grin(); catbusSubject.setPose('grin', 2.6); }
        if (freeT > T.back && catbusSubject.pose === 'idle') catbusSubject.setPose('home', 8);
        cb.lookTarget = turned > 0.5 ? camPos : null;
        const c = smoothstep(0, 7, freeT);
        anchor.set(0, seat.y + c * 9, seat.z - c * 7);
        // the camera turns to follow the Catbus as it runs off
        vehicle.updateMatrixWorld(true);
        lookPick.copy(p).y += 2.5;
        vehicle.worldToLocal(lookPick).sub(anchor);
        const wantYaw = Math.atan2(-lookPick.x, -lookPick.z), wantPitch = Math.atan2(lookPick.y, Math.hypot(lookPick.x, lookPick.z));
        const f = smoothstep(0, 2.5, freeT);
        freeYaw = damp(freeYaw, lerp(Math.PI, wantYaw < 0 ? wantYaw + Math.PI * 2 : wantYaw, f), 2, dt);
        freePitch = damp(freePitch, lerp(0, clamp(wantPitch, -0.3, 0.35), f), 2, dt);
        cameraAnchor.rotation.set(freePitch, freeYaw, 0, 'YXZ');
      }
      cb.update(dt, t);

      // ---- screen covers between scenes, plus whatever the sets asked for ----
      for (const c of COVERS) {
        const k = cue(u, K(c.a), K(c.b), K(c.c), K(c.d));
        if (k > 0) fx.wash(k, c.color);
      }
      lens.set({ iris: 1, flash: fxState.flash, flashColor: fxState.flashColor, wash: fxState.wash, washColor: fxState.washColor });
    },
    onItemLand(pos) { current.onItemLand?.(pos); },
    onCall(_pos, ride) { current.onCall?.(ride); },
    dispose() {
      scene.traverse((o) => {
        const m = o as THREE.Mesh;
        if (m.geometry) m.geometry.dispose();
        const mat = m.material as THREE.Material | THREE.Material[] | undefined;
        if (Array.isArray(mat)) mat.forEach((x) => x.dispose()); else mat?.dispose();
      });
    },
  };
  return world;
}

export const DreamWorld: WorldDef = {
  id: 'dream',
  title: 'Catbus to Anywhere',
  subtitle: 'Studio Ghibli',
  blurb: "Ride on the Catbus's back through one night of a dream: up the tree that grows in Totoro's garden, along the power lines, through the Forest Spirit's wood, into the storm to Laputa, through Howl's door to the bathhouse, and on Haku's back home by dawn.",
  vehicleName: 'The Catbus',
  itemName: 'acorn',
  callName: 'ocarina',
  callKind: 'ocarina',
  accent: '#e8a040',
  accent2: '#2a4a7a',
  fov: 70,
  build,
};

export type { RideState };
