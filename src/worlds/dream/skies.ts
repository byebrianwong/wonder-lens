import * as THREE from 'three';
import { smoothstep } from '../../engine/math';
import type { Sky } from '../../engine/Sky';
import { buildMoon } from './garden/clouds';
import { buildNightSky, type NightSky } from './garden/nightSky';

/*
 * The clouds, stars and moon of the scenes after the garden.
 *
 * Three pictures of volumetric cloud cover the whole ride: the garden's night sky, one made for a low sun, and the
 * wall of cloud all round the calm eye where Laputa floats, lit by a high morning sun (it also stands behind the
 * meadow). Each is turned so its light comes from where the scene's sun or moon stands, and some scenes mirror it, so
 * the same picture does not look like the same sky twice. The colours follow the lighting keys.
 */

/** Light from the low sun the day picture is made for: about 10 degrees up, dead ahead. */
const LOW_SUN = new THREE.Vector3(0, 0.18, -1).normalize();
/** The high morning sun over Laputa (as in the lighting keys). */
const HIGH_SUN = new THREE.Vector3(0.36, 0.84, -0.41).normalize();

interface Stretch {
  /** ride z: fades in from `a` to `b`, out from `c` to `d` */
  a: number; b: number; c: number; d: number;
  kind: 'night' | 'day' | 'eye';
  flip?: boolean;
  amount: number;
  sun: number; sky: number; knee: number; over: number; white?: number;
}
const STRETCHES: Stretch[] = [
  // over the fields: in under the white wash of the dive, out in the wood
  { a: -251, b: -253, c: -640, d: -700, kind: 'night', amount: 1, sun: 0.62, sky: 1.45, knee: 0.6, over: 0.3 },
  // above the clouds at sunrise, until the storm closes in
  { a: -915, b: -917, c: -1120, d: -1200, kind: 'day', amount: 1, sun: 0.62, sky: 0.8, knee: 0.75, over: 0.25 },
  // the calm eye inside the storm
  { a: -1230, b: -1232, c: -1504, d: -1506, kind: 'eye', amount: 1, sun: 0.6, sky: 1.15, knee: 0.62, over: 0.28, white: 0.38 },
  // the meadow at golden hour, the clouds standing up behind the peaks
  { a: -1507, b: -1509, c: -1778, d: -1784, kind: 'eye', flip: true, amount: 1, sun: 0.78, sky: 1.05, knee: 0.7, over: 0.26, white: 0.3 },
  // dusk behind the bathhouse; gone by the boiler room
  { a: -1786, b: -1792, c: -1990, d: -2030, kind: 'day', amount: 0.96, sun: 0.9, sky: 0.9, knee: 0.6, over: 0.3 },
  // the night sea
  { a: -2050, b: -2052, c: -2394, d: -2396, kind: 'night', flip: true, amount: 1, sun: 0.7, sky: 1.5, knee: 0.6, over: 0.3 },
  // home at dawn
  { a: -2397, b: -2399, c: -9998, d: -9999, kind: 'day', flip: true, amount: 0.95, sun: 0.7, sky: 0.8, knee: 0.8, over: 0.3 },
];

/** A strip of the later skies is drawn once in this many frames. */
const EVERY = 8;

export interface Skies {
  /** the garden's own scene draws this one until the dive */
  night: NightSky;
  group: THREE.Group;
  update(z: number, t: number, camPos: THREE.Vector3, sky: Sky['uniforms'], haze: THREE.Color): void;
}

export function buildSkies(moonDir: THREE.Vector3, o: { lowDetail: boolean; still: boolean }): Skies {
  const group = new THREE.Group();
  const width = o.lowDetail || o.still ? 1536 : undefined;
  const night = buildNightSky(moonDir, { width, still: o.still });
  const day = buildNightSky(LOW_SUN, { width, most: 4096, still: o.still, stars: false, look: { ring: [9, 26], cover: -0.02, seed: 0.23 } });
  const eye = buildNightSky(HIGH_SUN, { width, most: 4096, still: o.still, stars: false, look: { ring: [9, 19], cover: 0.16, seed: 0.61 } });
  const moon = buildMoon(3.4);
  group.add(night.group, day.group, eye.group, moon.group);
  day.opacity = 0; eye.opacity = 0; moon.opacity = 0;

  // The two later pictures are made during the garden: begun in the first frame, while the ride is still starting, then
  // a strip at a time. An empty mesh that is always "drawn" gives the renderer to do it with.
  if (!o.still) {
    const nothing = new THREE.BufferGeometry();
    nothing.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0], 3));
    nothing.setDrawRange(0, 0);
    const helper = new THREE.Mesh(nothing, new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false }));
    helper.frustumCulled = false;
    let frame = 0;
    helper.onBeforeRender = (r) => {
      // (the garden's sky goes first: it finds out how big a picture this machine can take)
      if (!night.width) return;
      const step = frame++;
      if (step > 1 && step % EVERY) return;
      const done = step === 1 ? eye.prepare(r, night.width) : day.prepare(r, night.width) && eye.prepare(r, night.width);
      if (done && step > 1) helper.visible = false;
    };
    group.add(helper);
  }
  return {
    night, group,
    update(z, t, camPos, sky, haze) {
      // (the garden sets its own night sky and moon as long as its scenery shows)
      const garden = z > STRETCHES[0].a;
      moon.group.visible = false;
      day.opacity = 0; eye.opacity = 0;
      if (garden) {
        night.face(moonDir);
        Object.assign(night.gain, { sun: 0.62, sky: 1.45, knee: 0.6, over: 0.3, white: 0 });
        return;
      }
      night.opacity = 0;
      for (const s of STRETCHES) {
        const k = s.amount * smoothstep(s.a, s.b, z) * (1 - smoothstep(s.c, s.d, z));
        if (k <= 0.004) continue;
        const it = s.kind === 'night' ? night : s.kind === 'day' ? day : eye;
        it.opacity = k;
        it.face(sky.sunDir.value, s.flip);
        Object.assign(it.gain, { sun: s.sun, sky: s.sky, knee: s.knee, over: s.over, white: s.white ?? 0 });
        it.update(t, camPos, sky, haze);
        if (s.kind === 'night') { moon.opacity = k; moon.update(camPos, sky.sunDir.value); }
      }
    },
  };
}
