import * as THREE from 'three';
import type { ExclusionMask } from '../../../engine/Ground';
import { Rng, TAU } from '../../../engine/math';

/*
 * The midnight garden's ground, close up: a trodden dirt lane with two wheel ruts, a strip of weeds between them,
 * stones pressed into it and rainwater standing in the low places; and between the grass blades, thatch and
 * leaf litter. Both are painted once with their relief in the alpha channel, and the shader blends them by that
 * relief, so grass creeps over the edge of the lane in tufts instead of fading across it.
 */

/** Paint a tiling picture whose alpha is its height, from strokes given as colour plus height. */
function reliefTexture(size: number, seed: number, base: { rgb: [number, number, number]; h: number }, paint: (mark: (x: number, y: number, rx: number, ry: number, rot: number, rgb: [number, number, number], a: number, h: number, dome?: boolean) => void, rng: Rng) => void) {
  const canvas = () => { const c = document.createElement('canvas'); c.width = c.height = size; return c.getContext('2d', { willReadFrequently: true })!; };
  const col = canvas(), hgt = canvas();
  col.fillStyle = `rgb(${base.rgb.join(',')})`; col.fillRect(0, 0, size, size);
  const bh = Math.round(base.h * 255);
  hgt.fillStyle = `rgb(${bh},${bh},${bh})`; hgt.fillRect(0, 0, size, size);
  const rng = new Rng(seed);
  paint((x, y, rx, ry, rot, rgb, a, h, dome) => {
    const v = Math.round(h * 255), r = Math.max(rx, ry);
    for (const ox of [-size, 0, size]) for (const oy of [-size, 0, size]) {
      if (x + ox + r < 0 || x + ox - r > size || y + oy + r < 0 || y + oy - r > size) continue;
      for (const g of [col, hgt]) {
        g.save(); g.translate(x + ox, y + oy); g.rotate(rot); g.scale(rx, ry);
        if (dome) {
          // rounded: lit on one side in colour, domed in height
          const gr = g.createRadialGradient(-0.25, -0.3, 0.05, 0, 0, 1);
          const at = (k: number, al: number) => (g === col ? `rgba(${rgb.map((c) => Math.round(c * k)).join(',')},${al})` : `rgba(${Math.round(v * k)},${Math.round(v * k)},${Math.round(v * k)},${al})`);
          gr.addColorStop(0, at(1.08, a)); gr.addColorStop(0.7, at(0.92, a)); gr.addColorStop(0.95, at(0.62, a)); gr.addColorStop(1, at(0.5, 0));
          g.fillStyle = gr;
        } else g.fillStyle = g === col ? `rgba(${rgb.join(',')},${a})` : `rgba(${v},${v},${v},${a})`;
        g.beginPath(); g.arc(0, 0, 1, 0, TAU); g.fill(); g.restore();
      }
    }
  }, rng);
  const a = col.getImageData(0, 0, size, size).data, b = hgt.getImageData(0, 0, size, size).data;
  const data = new Uint8Array(size * size * 4);
  for (let i = 0; i < size * size; i++) { data[i * 4] = a[i * 4]; data[i * 4 + 1] = a[i * 4 + 1]; data[i * 4 + 2] = a[i * 4 + 2]; data[i * 4 + 3] = b[i * 4]; }
  const t = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = true; t.anisotropy = 8;
  t.needsUpdate = true;
  return t;
}

const vary = (rng: Rng, c: [number, number, number], k: number): [number, number, number] => {
  const v = rng.range(1 - k, 1 + k);
  return [Math.min(255, Math.round(c[0] * v * rng.range(0.97, 1.03))), Math.min(255, Math.round(c[1] * v)), Math.min(255, Math.round(c[2] * v * rng.range(0.95, 1.05)))];
};

let dirtCache: THREE.Texture | null = null, thatchCache: THREE.Texture | null = null;
/** Packed earth with grit and small stones. */
export function dirtTexture() {
  return dirtCache ??= reliefTexture(512, 881, { rgb: [118, 98, 74], h: 0.42 }, (mark, rng) => {
    const S = 512;
    for (let i = 0; i < 70; i++) mark(rng.range(0, S), rng.range(0, S), rng.range(30, 90), rng.range(20, 60), rng.range(0, 3), vary(rng, rng.chance(0.5) ? [96, 78, 58] : [138, 116, 88], 0.08), 0.22, rng.range(0.25, 0.6));
    for (let i = 0; i < 1500; i++) mark(rng.range(0, S), rng.range(0, S), rng.range(2, 9), rng.range(1.5, 6), rng.range(0, 3), vary(rng, rng.chance(0.55) ? [94, 76, 56] : [146, 124, 96], 0.12), 0.4, rng.range(0.3, 0.55));
    for (let i = 0; i < 2600; i++) mark(rng.range(0, S), rng.range(0, S), rng.range(0.8, 2.2), rng.range(0.8, 1.8), 0, vary(rng, rng.chance(0.5) ? [70, 58, 44] : [170, 154, 128], 0.15), 0.75, rng.range(0.35, 0.65));
    for (let i = 0; i < 150; i++) { const r = rng.range(3, 6.5); mark(rng.range(0, S), rng.range(0, S), r, r * rng.range(0.65, 0.95), rng.range(0, 3), vary(rng, [142, 136, 126], 0.18), 1, rng.range(0.6, 0.78), true); }
    for (let i = 0; i < 22; i++) { const r = rng.range(8, 15); mark(rng.range(0, S), rng.range(0, S), r, r * rng.range(0.65, 0.9), rng.range(0, 3), vary(rng, [130, 128, 124], 0.16), 1, rng.range(0.78, 0.98), true); }
  });
}
/** What lies under and between long grass: matted old stems, new shoots, a few fallen leaves. */
export function thatchTexture() {
  return thatchCache ??= reliefTexture(512, 882, { rgb: [54, 66, 30], h: 0.3 }, (mark, rng) => {
    const S = 512;
    for (let i = 0; i < 60; i++) mark(rng.range(0, S), rng.range(0, S), rng.range(26, 70), rng.range(18, 50), rng.range(0, 3), vary(rng, rng.chance(0.5) ? [38, 48, 24] : [78, 92, 42], 0.1), 0.3, rng.range(0.15, 0.5));
    for (let pass = 0; pass < 3; pass++) for (let i = 0; i < 1500; i++) {
      const c: [number, number, number] = rng.chance(0.2) ? [146, 130, 80] : [[58, 76, 30], [84, 108, 42], [112, 138, 56]][pass] as [number, number, number];
      mark(rng.range(0, S), rng.range(0, S), rng.range(9, 24), rng.range(0.9, 1.9), rng.range(0, TAU), vary(rng, c, 0.2), 0.8, 0.3 + pass * 0.2 + rng.range(0, 0.15));
    }
    for (let i = 0; i < 46; i++) { const r = rng.range(6, 11); mark(rng.range(0, S), rng.range(0, S), r, r * 0.5, rng.range(0, TAU), vary(rng, rng.chance(0.6) ? [128, 92, 48] : [96, 112, 46], 0.18), 0.95, rng.range(0.75, 0.95), true); }
  });
}

/**
 * The garden's ground material. `roads` is the painted mask of bare earth (0 on it), `grass` the mask of where
 * long grass grows (1 there). `laneGlsl` is an expression for the lane's centre x at a world z called `wz`. `lit` is
 * a wall of lit paper screens facing +x: its light falls on the ground in front of it.
 */
export function nightGround(o: { roads: ExclusionMask; grass: ExclusionMask; laneGlsl: string; lit: { x: number; z0: number; z1: number } }) {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, metalness: 0 });
  const rect = (e: ExclusionMask) => new THREE.Vector4(e.xMin, e.zMin, e.w * e.res, e.h * e.res);
  const uniforms = {
    uDirt: { value: dirtTexture() }, uThatch: { value: thatchTexture() },
    uRoadMap: { value: o.roads.texture() }, uRoadInfo: { value: rect(o.roads) },
    uGrassMap: { value: o.grass.texture() }, uGrassInfo: { value: rect(o.grass) },
    uSkyLow: { value: new THREE.Color(0x2c4a78) }, uLit: { value: new THREE.Vector3(o.lit.x, o.lit.z0, o.lit.z1) },
  };
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vGW;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvGW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', /* glsl */ `#include <common>
        varying vec3 vGW; uniform sampler2D uDirt; uniform sampler2D uThatch; uniform sampler2D uRoadMap; uniform vec4 uRoadInfo; uniform sampler2D uGrassMap; uniform vec4 uGrassInfo; uniform vec3 uSkyLow; uniform vec3 uLit;
        float gWet = 0.0; vec2 gSlope = vec2(0.0); float gReliefK = 0.0;
        float gh2(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
        float gn2(vec2 p) { vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
          return mix(mix(gh2(i), gh2(i + vec2(1.0, 0.0)), u.x), mix(gh2(i + vec2(0.0, 1.0)), gh2(i + vec2(1.0, 1.0)), u.x), u.y); }
        // a mask read outside its own rectangle counts as open ground
        float maskAt(sampler2D t, vec4 r, vec2 p, float off) { vec2 q = (p - r.xy) / r.zw; return q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0 ? off : texture2D(t, q).r; }`)
      .replace('#include <color_fragment>', /* glsl */ `#include <color_fragment>
        {
          vec2 p = vGW.xz; float wz = p.y; float eye = distance(cameraPosition, vGW);
          float macro = gn2(p * 0.09), mid = gn2(p * 0.55 + 7.0);
          // ---- bare earth ----
          vec4 dA = texture2D(uDirt, p * 0.42), dB = texture2D(uDirt, p.yx * 0.137 + 0.31);
          vec3 dirt = mix(dA.rgb, dB.rgb, 0.4) * mix(0.74, 1.12, macro);
          float dirtH = dA.a * 0.65 + dB.a * 0.35;
          float road = 1.0 - maskAt(uRoadMap, uRoadInfo, p, 1.0);
          // the lane: a rut under each wheel, weeds down the middle
          float across = p.x - (${o.laneGlsl});
          float wob = (gn2(vec2(wz * 0.3, 3.0)) - 0.5) * 0.3;
          float onLane = 1.0 - smoothstep(1.3, 1.9, abs(across));
          float rut = exp(-pow((abs(across + wob) - 0.78) / 0.24, 2.0)) * onLane;
          float strip = exp(-pow((across + wob * 1.6) / (0.16 + 0.2 * gn2(vec2(wz * 0.9, 5.0))), 2.0)) * onLane * smoothstep(0.4, 0.62, gn2(vec2(p.x * 2.1, wz * 0.55) + 11.0));
          dirt *= 1.0 - 0.3 * rut;
          float low = rut * 0.55 + (0.5 - dirtH) * 0.7 + (macro - 0.5) * 0.5;
          gWet = smoothstep(0.32, 0.54, low + smoothstep(0.52, 0.8, mid) * 0.34) * smoothstep(0.45, 0.62, gn2(p * 0.17 + 21.0)) * mix(0.55, 1.0, onLane);
          // ---- under the grass ----
          vec4 tA = texture2D(uThatch, p * 0.62), tB = texture2D(uThatch, p.yx * 0.11 + 0.17);
          float thatchH = tA.a * 0.6 + tB.a * 0.4;
          vec3 thatch = mix(tA.rgb, tB.rgb, 0.45);
          float grown = maskAt(uGrassMap, uGrassInfo, p, 0.0);
          // Near the eye the blades themselves are drawn and the ground between their roots is in deep shade. Past
          // where they stop, the ground takes over their colour, so the field runs on without an edge.
          vec3 field = diffuseColor.rgb * (0.7 + 0.9 * dot(thatch, vec3(0.8, 1.1, 0.7))) * mix(0.7, 1.05, mid) * mix(0.62, 1.0, smoothstep(6.0, 40.0, eye));
          float blades = grown * (1.0 - smoothstep(26.0, 62.0, eye));
          vec3 green = mix(field, mix(field, thatch * 0.8, 0.65) * 0.32, blades);
          // ---- the edge of the lane, by relief: whichever stands higher shows ----
          float r = clamp(road - strip * 0.5, 0.0, 1.0);
          float w = smoothstep(-0.12, 0.12, (r - 0.5) * 1.5 + (dirtH - thatchH) * 0.55 + (mid - 0.5) * 0.35);
          diffuseColor.rgb = mix(green * (1.0 - 0.45 * strip), dirt * 0.62, w);
          gWet *= w;
          diffuseColor.rgb *= 1.0 - 0.55 * gWet;
          // the slope of the relief along world x and z, for the light: read a little way off in each direction
          // (these reads are half of what the ground costs, so only where they count for something)
          const float E = 0.006;
          vec2 dirtX = (p + vec2(E, 0.0)) * 0.42, dirtZ = (p + vec2(0.0, E)) * 0.42, thatchX = (p + vec2(E, 0.0)) * 0.62, thatchZ = (p + vec2(0.0, E)) * 0.62;
          gReliefK = (1.0 - smoothstep(14.0, 50.0, eye)) * (1.0 - smoothstep(0.3, 0.75, gWet));
          if (gReliefK > 0.0) {
            if (w > 0.0) gSlope += vec2(texture2D(uDirt, dirtX).a - dA.a, texture2D(uDirt, dirtZ).a - dA.a) / E * 0.075 * w;
            if (w < 1.0) gSlope += vec2(texture2D(uThatch, thatchX).a - tA.a, texture2D(uThatch, thatchZ).a - tA.a) / E * 0.009 * (1.0 - w);
          }
        }`)
      .replace('#include <roughnessmap_fragment>', /* glsl */ `#include <roughnessmap_fragment>
        roughnessFactor = mix(roughnessFactor, 0.3, smoothstep(0.25, 0.8, gWet));`)
      .replace('#include <normal_fragment_maps>', /* glsl */ `#include <normal_fragment_maps>
        if (gReliefK > 0.001) {
          vec3 tilt = (viewMatrix * vec4(-gSlope.x, 0.0, -gSlope.y, 0.0)).xyz;
          normal = normalize(normal + tilt * gReliefK);
        }`)
      .replace('#include <opaque_fragment>', /* glsl */ `
        {
          // standing water mirrors the sky low down, more of it at a glancing angle
          vec3 V = normalize(cameraPosition - vGW);
          float wet = smoothstep(0.3, 0.85, gWet);
          // the moon on wet ground glitters; it never flares
          vec3 spec = reflectedLight.directSpecular; float sl = max(spec.r, max(spec.g, spec.b));
          outgoingLight -= spec * (1.0 - 1.0 / (1.0 + sl * 5.0));
          outgoingLight += wet * mix(0.12, 0.9, pow(1.0 - clamp(V.y, 0.0, 1.0), 3.0)) * uSkyLow;
          // light from the paper screens: brightest under the eaves' edge, gone by the lane
          float dx = vGW.x - uLit.x, along = clamp(vGW.z, uLit.y, uLit.z) - vGW.z;
          float reach = dx > 0.0 ? 1.0 / (1.0 + (dx * dx + along * along) * 0.075) : 0.0;
          outgoingLight += diffuseColor.rgb * vec3(1.0, 0.58, 0.24) * 1.45 * reach * smoothstep(0.0, 1.6, dx) * (1.0 - smoothstep(8.0, 17.0, length(vec2(dx, along))));
        }
        #include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'garden-ground-v3';
  return m;
}
