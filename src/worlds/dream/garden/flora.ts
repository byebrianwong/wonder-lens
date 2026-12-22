import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { foliageTime } from '../../../engine/Foliage';
import { Rng, TAU, lerp } from '../../../engine/math';
import type { Placement } from '../../../engine/Builders';

/*
 * Small things that make the midnight garden's ground read as a real place: silver grass with feathery plumes that
 * glow with the moon behind them, low broad-leaved weeds along the lane, stones, and fireflies that blink.
 */

const canvas = (w: number, h: number) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c.getContext('2d')!; };
const texture = (g: CanvasRenderingContext2D) => { const t = new THREE.CanvasTexture(g.canvas); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };

let plumeCache: THREE.Texture | null = null;
/** A plume of silver grass: a drooping stem with hundreds of fine hairs. The stem's foot is at the bottom. */
function plumeTexture() {
  if (plumeCache) return plumeCache;
  const W = 256, H = 512, g = canvas(W, H), rng = new Rng(971);
  g.lineCap = 'round';
  for (let s = 0; s < 7; s++) {
    // several spikelets fan out of the top of the stem and droop to one side
    const lean = (s - 2.4) * 15 + rng.range(-5, 5), len = rng.range(260, 360), drop = rng.range(40, 90);
    const at = (t: number): [number, number] => [W * 0.42 + lean * t * 1.5 + drop * t * t, H * 0.66 - len * t * (1 - 0.2 * t)];
    for (let i = 0; i < 300; i++) {
      const t = rng.next(), [x, y] = at(t), k = rng.range(12, 30) * (1 - 0.5 * t);
      const v = Math.round(rng.range(178, 246));
      g.strokeStyle = `rgba(${v},${Math.round(v * 0.95)},${Math.round(v * 0.86)},${rng.range(0.45, 0.95)})`; g.lineWidth = rng.range(0.9, 1.9);
      const a = -Math.PI / 2 + rng.range(-0.75, 0.9);
      g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + Math.cos(a) * k * 0.6, y + Math.sin(a) * k * 0.6, x + Math.cos(a) * k + 5, y + Math.sin(a) * k + 5); g.stroke();
    }
  }
  g.strokeStyle = '#b8a670'; g.lineWidth = 4;
  g.beginPath(); g.moveTo(W * 0.4, H); g.quadraticCurveTo(W * 0.4, H * 0.8, W * 0.44, H * 0.55); g.stroke();
  return plumeCache = texture(g);
}

let weedCache: THREE.Texture | null = null;
/** A broad leaf seen from above, ribbed, its foot at the bottom. */
function weedTexture() {
  if (weedCache) return weedCache;
  const S = 128, g = canvas(S, S);
  const shape = () => { g.beginPath(); g.moveTo(S / 2, S); g.bezierCurveTo(S * 0.05, S * 0.72, S * 0.08, S * 0.2, S / 2, 2); g.bezierCurveTo(S * 0.92, S * 0.2, S * 0.95, S * 0.72, S / 2, S); };
  shape(); g.fillStyle = '#5c8438'; g.fill();
  g.save(); shape(); g.clip();
  g.fillStyle = 'rgba(20,40,10,0.2)'; g.fillRect(S / 2, 0, S / 2, S);
  for (let i = -3; i <= 3; i++) { g.strokeStyle = i ? 'rgba(200,225,150,0.16)' : 'rgba(220,240,170,0.4)'; g.lineWidth = i ? 1.5 : 3; g.beginPath(); g.moveTo(S / 2, S); g.quadraticCurveTo(S / 2 + i * 22, S * 0.5, S / 2 + i * 5, 4); g.stroke(); }
  g.restore();
  return weedCache = texture(g);
}

/** Sway in the wind from `foliageTime`, more towards the tip (uv.y). `amount` is in units at the tip. */
function swaying(m: THREE.MeshLambertMaterial, amount: number, through: number) {
  m.onBeforeCompile = (sh) => {
    sh.uniforms.foliageTime = foliageTime;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float foliageTime; varying float vUp;')
      .replace('#include <begin_vertex>', /* glsl */ `#include <begin_vertex>
        vUp = position.y;
        #ifdef USE_INSTANCING
          vec3 at = instanceMatrix[3].xyz;
          float gust = 0.55 + 0.45 * sin(foliageTime * 0.7 - at.x * 0.09 + at.z * 0.06);
          float k = max(position.y, 0.0); k = k * k * ${amount.toFixed(3)};
          transformed.x += k * (gust * 0.9 + 0.25 * sin(foliageTime * 2.3 + at.x * 1.7 + at.z));
          transformed.z += k * 0.35 * sin(foliageTime * 1.6 + at.z * 1.3);
        #endif`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vUp;')
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(mix(normal, (viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz, 0.6));')
      .replace('#include <lights_lambert_pars_fragment>', /* glsl */ `#include <lights_lambert_pars_fragment>
        void RE_Direct_Sway(const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight) {
          RE_Direct_Lambert(directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);
          float behind = pow(clamp(dot(-geometryViewDir, directLight.direction), 0.0, 1.0), 3.0);
          reflectedLight.directDiffuse += directLight.color * BRDF_Lambert(material.diffuseColor) * behind * ${through.toFixed(2)};
        }
        #undef RE_Direct
        #define RE_Direct RE_Direct_Sway`);
  };
  m.customProgramCacheKey = () => `garden-sway-${amount}-${through}`;
  return m;
}

function instances(geo: THREE.BufferGeometry, mat: THREE.Material, pl: Placement[], color?: (i: number, c: THREE.Color) => void) {
  const im = new THREE.InstancedMesh(geo, mat, Math.max(1, pl.length));
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), c = new THREE.Color();
  pl.forEach((e, i) => {
    im.setMatrixAt(i, m.compose(p.set(e.x, e.y, e.z), q.setFromAxisAngle(up, e.rot), s.setScalar(e.scale)));
    if (color) { color(i, c); im.setColorAt(i, c); }
  });
  im.count = pl.length;
  im.computeBoundingSphere();
  im.receiveShadow = true;
  return im;
}

/** Clumps of silver grass: long arching leaves and a few tall plumed stems in each. */
export function silverGrass(pl: Placement[], rng: Rng) {
  const group = new THREE.Group();
  const stems: THREE.BufferGeometry[] = [], leaves: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * TAU + rng.range(-0.4, 0.4), h = rng.range(1.55, 2.25), tilt = rng.range(0.06, 0.2);
    for (const turn of [0, Math.PI / 2]) {
      const g = new THREE.PlaneGeometry(0.72, h, 1, 5).translate(0.07, h / 2, 0).rotateY(turn);
      stems.push(g.rotateZ(-tilt).rotateY(a).translate(Math.cos(a) * 0.14, 0, -Math.sin(a) * 0.14));
    }
  }
  for (let i = 0; i < 34; i++) {
    const a = rng.range(0, TAU), len = rng.range(0.9, 1.7), out = rng.range(0.4, 1.0), w = rng.range(0.018, 0.032);
    const g = new THREE.PlaneGeometry(1, 1, 1, 6).translate(0, 0.5, 0);
    const pos = g.attributes.position as THREE.BufferAttribute;
    for (let v = 0; v < pos.count; v++) {
      const t = pos.getY(v), side = pos.getX(v);
      pos.setXYZ(v, out * t * t * len * 0.75, len * t * (1 - 0.42 * out * t), side * w * 2 * (1 - t * t * 0.95));
    }
    g.computeVertexNormals();
    leaves.push(g.rotateY(a));
  }
  const plume = swaying(new THREE.MeshLambertMaterial({ map: plumeTexture(), alphaTest: 0.4, alphaToCoverage: true, side: THREE.DoubleSide, color: 0xb4ac98 }), 0.045, 1.7);
  const blade = swaying(new THREE.MeshLambertMaterial({ color: 0x5f7a3c, side: THREE.DoubleSide }), 0.05, 1.2);
  const a = instances(mergeGeometries(stems)!, plume, pl), b = instances(mergeGeometries(leaves)!, blade, pl);
  a.castShadow = true;
  group.add(a, b);
  return group;
}

/** Tufts of short grass, for the lane's edges and the strip between its ruts. */
export function tufts(pl: Placement[], rng: Rng) {
  const parts: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 13; i++) {
    const a = rng.range(0, TAU), len = rng.range(0.1, 0.26), out = rng.range(0.3, 1.0), w = rng.range(0.007, 0.013), foot = rng.range(0, 0.07);
    const g = new THREE.PlaneGeometry(1, 1, 1, 2).translate(0, 0.5, 0);
    const pos = g.attributes.position as THREE.BufferAttribute, col = new Float32Array(pos.count * 3);
    for (let v = 0; v < pos.count; v++) {
      const t = pos.getY(v), side = pos.getX(v);
      pos.setXYZ(v, foot + out * t * t * len * 0.8, len * t * (1 - 0.35 * out * t), side * w * 2 * (1 - t * t * 0.92));
      col.fill(lerp(0.3, 1, t), v * 3, v * 3 + 3);
    }
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    g.computeVertexNormals();
    parts.push(g.rotateY(a));
  }
  const mat = swaying(new THREE.MeshLambertMaterial({ color: 0x66803c, vertexColors: true, side: THREE.DoubleSide }), 0.3, 1.1);
  const v = new Rng(975);
  return instances(mergeGeometries(parts)!, mat, pl, (_, c) => c.setHSL(0.22 + v.range(-0.06, 0.05), 0.25, v.range(0.6, 1)));
}

/** Low rosettes of broad leaves. */
export function weeds(pl: Placement[], rng: Rng) {
  const parts: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 8; i++) {
    const len = rng.range(0.16, 0.27), g = new THREE.PlaneGeometry(len * 0.62, len, 2, 3).translate(0, len / 2, 0);
    const pos = g.attributes.position as THREE.BufferAttribute;
    // each leaf lies out from the middle, lifting and then drooping, cupped along its rib
    for (let v = 0; v < pos.count; v++) { const x = pos.getX(v), t = pos.getY(v) / len; pos.setXYZ(v, x, 0.02 + len * (0.75 * t - 0.55 * t * t) + Math.abs(x) * 0.35, len * t); }
    g.computeVertexNormals();
    parts.push(g.rotateY((i / 8) * TAU + rng.range(-0.3, 0.3)));
  }
  const mat = new THREE.MeshLambertMaterial({ map: weedTexture(), alphaTest: 0.5, side: THREE.DoubleSide });
  const v = new Rng(973);
  return instances(mergeGeometries(parts)!, mat, pl, (_, c) => c.setHSL(0.22 + v.range(-0.05, 0.03), 0.18, v.range(0.36, 0.62)));
}

/** Loose stones, half sunk in the earth. */
export function stones(pl: Placement[], map: THREE.Texture) {
  const group = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({ map, roughness: 0.82 });
  const v = new Rng(977);
  for (let k = 0; k < 3; k++) {
    const g = new THREE.IcosahedronGeometry(0.5, 2);
    const pos = g.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
      const b = 1 + 0.16 * Math.sin(x * 5.1 + k * 2) * Math.cos(z * 4.3 + k) + 0.1 * Math.sin(y * 9 + x * 6 + k * 3);
      pos.setXYZ(i, x * b * (1.1 + 0.2 * k), y * b * 0.62, z * b);
    }
    g.computeVertexNormals();
    const m = instances(g, mat, pl.filter((_, i) => i % 3 === k), (_, c) => c.setHSL(0.09 + v.range(-0.03, 0.06), 0.06, v.range(0.5, 0.95)));
    m.castShadow = true;
    group.add(m);
  }
  return group;
}

/**
 * Fireflies that stay in their own patch of the garden and blink slowly, most of them in step with their
 * neighbours. Each is a small hot core in a soft halo.
 */
export function fireflySwarm(at: THREE.Vector3[], seed: number) {
  const rng = new Rng(seed);
  const seeds = new Float32Array(at.length * 3);
  for (let i = 0; i < seeds.length; i++) seeds[i] = rng.next();
  const geo = new THREE.BufferGeometry().setFromPoints(at);
  geo.setAttribute('aSeed', new THREE.BufferAttribute(seeds, 3));
  const u = { uTime: foliageTime, uAmount: { value: 1 } };
  const mat = new THREE.ShaderMaterial({
    uniforms: u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: /* glsl */ `
      attribute vec3 aSeed; uniform float uTime; varying float vGlow;
      void main() {
        float t = uTime * (0.35 + aSeed.x * 0.3);
        vec3 p = position + vec3(sin(t + aSeed.y * 40.0) * 1.7 + sin(t * 2.3 + aSeed.z * 9.0) * 0.4, sin(t * 1.3 + aSeed.x * 30.0) * 0.45, cos(t * 0.9 + aSeed.z * 50.0) * 1.7);
        // two seconds dark, two seconds rising and falling; swarms drift in and out of step across the field
        float ph = fract(uTime * 0.24 + position.x * 0.011 + position.z * 0.007 + aSeed.y * 0.3);
        vGlow = pow(sin(3.14159 * clamp(ph * 1.7, 0.0, 1.0)), 1.6);
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        float d = -mv.z;
        vGlow *= smoothstep(1.2, 4.0, d);
        gl_PointSize = clamp(projectionMatrix[1][1] * 210.0 / max(d, 1.0) * (0.75 + aSeed.x * 0.5), 3.5, 46.0);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */ `
      uniform float uAmount; varying float vGlow;
      void main() {
        float r = length(gl_PointCoord - 0.5) * 2.0;
        float core = exp(-r * r * 55.0), halo = pow(max(1.0 - r, 0.0), 2.6) * 0.16;
        vec3 c = vec3(1.0, 1.0, 0.62) * core * 3.0 + vec3(0.62, 1.0, 0.2) * halo * 1.4;
        gl_FragColor = vec4(c * vGlow * uAmount, 1.0);
      }`,
  });
  const points = new THREE.Points(geo, mat);
  geo.computeBoundingSphere(); geo.boundingSphere!.radius += 4;
  return { points, set amount(v: number) { u.uAmount.value = v; points.visible = v > 0.01; } };
}
