import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { cloudNoiseTexture } from './Noise3D';

/**
 * Air and contact shading, worked out from the depth buffer at half resolution:
 *
 *  - ambient occlusion: corners, the roots of grass and the undersides of eaves get less sky light;
 *  - mist: a layer of haze lying on the ground, lit by the sun or moon through the real shadow map, so trees and
 *    posts cut shafts through it;
 *  - a cloud layer: a slab of volumetric cloud (a sea of cloud seen from above), lit by the same light.
 *
 * A lighting key asks for each one (`ao`, `mist`, `cloudLayer`), and all three default to 0. With all of them at
 * 0 the pass does not run and the picture is exactly what it would be without it.
 *
 * One half-size target holds everything: red the occlusion, green the light scattered towards the eye, blue how
 * much the air hides what is behind it, alpha the distance (for joining it to the full-size picture without
 * halos round edges). `ATMOSPHERE_COMPOSITE` is the GLSL that joins it.
 */

/**
 * A slab of cloud in the world. `hole` keeps an ellipse clear (a hill or a tree standing up through it). `banks` piles
 * the cloud up on both sides, between `from` and `to` metres left and right of the hole, by `rise` (0..1) of the slab.
 */
export interface CloudLayer {
  bottom: number;
  top: number;
  hole: { x: number; z: number; rx: number; rz: number };
  banks?: { from: number; to: number; rise: number };
  /** distance over which it thins out beyond 200 m, so a day scene's far cloud sinks into the haze (left out: it does not) */
  fade?: number;
  /** how much lower (0..1 of the slab) the heaps stay between the `banks`, for a lane to ride along */
  lane?: number;
  /** the colour of its shade (left out: the haze's) */
  shade?: THREE.Color;
  /** how strongly the light shows on it (left out: 1) */
  gain?: number;
}

const VERT = /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 1.0, 1.0); }`;

const MAIN_FRAG = /* glsl */ `
  uniform sampler2D tDepth; uniform mat4 uProj; uniform mat4 uProjInv; uniform mat4 uCamWorld;
  uniform vec2 uTexel; uniform float uTime;
  uniform float uAo; uniform float uAoNear; uniform float uMist; uniform float uMistTop; uniform float uCloud;
  uniform vec3 uSunDir; uniform sampler2DShadow tShadow; uniform mat4 uShadowMatrix; uniform float uHasShadow;
  uniform float uSteps;
  uniform vec4 uLayer; uniform vec4 uHole; uniform vec3 uBanks; uniform highp sampler3D tNoise;
  varying vec2 vUv;

  float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
  // One pixel of the full-size depth buffer, and the point seen at it. A half-size pixel's centre falls exactly on a corner
  // between four full-size ones, so the pixel is picked here and its own centre used: left to the sampler, rounding
  // picks a different row now and then, and flat ground gets stripes.
  ivec2 pixelAt(vec2 uv) { ivec2 size = textureSize(tDepth, 0); return clamp(ivec2(floor(uv * vec2(size) + 0.01)), ivec2(0), size - 1); }
  vec3 viewPos(vec2 uv) {
    ivec2 at = pixelAt(uv);
    vec4 v = uProjInv * vec4((vec2(at) + 0.5) / vec2(textureSize(tDepth, 0)) * 2.0 - 1.0, texelFetch(tDepth, at, 0).r * 2.0 - 1.0, 1.0);
    return v.xyz / v.w;
  }

  // Occlusion from points round this one on the depth buffer (after McGuire's scalable ambient obscurance).
  float occlusion(vec3 P, float jitter) {
    // the surface normal from whichever neighbours lie on the same surface
    vec3 l = P - viewPos(vUv - vec2(uTexel.x, 0.0)), r = viewPos(vUv + vec2(uTexel.x, 0.0)) - P;
    vec3 b = P - viewPos(vUv - vec2(0.0, uTexel.y)), t = viewPos(vUv + vec2(0.0, uTexel.y)) - P;
    vec3 N = cross(abs(l.z) < abs(r.z) ? l : r, abs(b.z) < abs(t.z) ? b : t);
    float nl = length(N);
    if (nl < 1e-9) return 1.0;
    N /= nl;
    const float R = 1.3;
    float px = clamp(R * uProj[1][1] * 0.5 / max(-P.z, 0.1), 0.004, 0.16);
    float aspect = uTexel.x / uTexel.y;
    float sum = 0.0;
    float n = floor(11.0 * uSteps + 0.5);
    for (int i = 0; i < 11; i++) {
      if (float(i) >= n) break;
      float f = (float(i) + jitter) / n;
      float a = (float(i) * 0.618034 * 3.0 + jitter) * 6.2831853;
      vec3 v = viewPos(vUv + vec2(cos(a) * aspect, sin(a)) * px * f) - P;
      float vv = dot(v, v), vn = dot(v, N) - 0.02 - 0.0012 * -P.z;
      float w = max(1.0 - vv / (R * R), 0.0);
      sum += w * w * w * max(vn, 0.0) / (vv + 0.02);
    }
    return clamp(1.0 - sum * 0.42 * 11.0 / n, 0.0, 1.0);
  }

  float sunlight(vec3 p) {
    if (uHasShadow < 0.5) return 1.0;
    vec4 s = uShadowMatrix * vec4(p, 1.0);
    vec3 c = s.xyz / s.w;
    vec2 e = abs(c.xy - 0.5);
    if (max(e.x, e.y) > 0.5 || c.z > 1.0) return 1.0;
    // ease back to full light towards the edge of the shadow map, so its border does not show in the air
    return mix(texture(tShadow, vec3(c.xy, c.z - 0.0015)), 1.0, smoothstep(0.4, 0.5, max(e.x, e.y)));
  }

  float mistAt(vec3 p) {
    float h = exp(-max(p.y, 0.0) / uMistTop);
    float n = texture(tNoise, vec3(p.x * 0.011 + uTime * 0.006, p.y * 0.03, p.z * 0.011 + uTime * 0.003)).r;
    return uMist * h * smoothstep(0.22, 0.72, n) * 1.9;
  }

#ifdef CLOUD
  float gap;  // how far the march can go from the last sample before it could meet cloud, in metres
  float form; // the last sample before it was made into a density: above 0 inside the cloud, below 0 outside
  float slope; // how steeply the ray being marched climbs or falls, 0..1
  float fold; // how deep in a crease between two billows it was, 0..1
  // away: how far off the sample is, which decides the billows it gets; negative asks for the plain shape
  float cloudAt(vec3 p, float away) {
    fold = 0.45; gap = 2.0; form = -0.2;
    float h = (p.y - uLayer.x) / (uLayer.y - uLayer.x);
    if (h < 0.0 || h > 1.0) return 0.0;
    vec3 q = vec3(p.x + uTime * 0.55, p.y * 1.25, p.z + uTime * 0.25);
    float big = textureLod(tNoise, vec3(q.xz * 0.00235, 0.31).xzy, 0.0).r;
    float n = textureLod(tNoise, q * 0.0092, 0.0).r;
    // a level floor of cloud with rounded heaps standing up out of it where the big noise is high
    float side = smoothstep(uBanks.x, uBanks.y, abs(p.x - uHole.x));
    float topH = min(mix(0.3, 1.0 - uLayer.w * (1.0 - side), smoothstep(0.36, 0.66, big)) + uBanks.z * side, 1.0);
    float shape = n * 0.62 + big * 0.38 - 0.27 - 0.5 * smoothstep(topH * 0.3, topH, h) - 0.25 * (1.0 - smoothstep(0.0, 0.14, h));
    vec2 hd = (p.xz - uHole.xy) / uHole.zw;
    shape -= 1.0 - smoothstep(0.86, 1.12, length(hd) + (n - 0.5) * 0.35);
    // billows on billows: round lobes about 14, 5, 2 and 0.8 m across with creases between them. Each size gives way
    // before it gets too small to see, where it would only be grain. (None deep inside, where the cloud is solid
    // whatever they take off.)
    float room = away >= 0.0 ? 0.12 : 0.0;
    // the shape changes quickly with height and slowly along the level, so a flat ray can take long steps
    float rate = 0.03 + slope * 0.036 / topH;
    gap = max(-shape - room, 0.0) / rate;
    if (away >= 0.0 && shape > -room && shape < 0.3) {
      vec4 w = vec4(0.46, 0.3, 0.19, 0.12) * (1.0 - smoothstep(vec4(500.0, 130.0, 45.0, 14.0), vec4(900.0, 330.0, 120.0, 42.0), vec4(away)));
      // the bigger ones first; the smaller ones only where they can still decide something
      float mean = 0.52, lobes = (textureLod(tNoise, q * 0.0105, 0.0).g - mean) * w.x;
      if (w.y > 0.0) lobes += (textureLod(tNoise, q * 0.028 + 0.3, 0.0).g - mean) * w.y;
      if (abs(shape + lobes * 0.52) < 0.09) {
        if (w.z > 0.0) lobes += (textureLod(tNoise, q * 0.07 + 0.6, 0.0).g - mean) * w.z;
        if (w.w > 0.0) lobes += (textureLod(tNoise, q * 0.17 + 0.1, 0.0).g - mean) * w.w;
      }
      fold = 0.45 - lobes;
      shape += lobes * 0.52;
      gap = max(-shape, 0.0) / (rate + dot(w, vec4(0.03, 0.08, 0.19, 0.45)));
    }
    form = shape;
    return clamp(shape * 9.0, 0.0, 1.0);
  }
#endif

  void main() {
    float jitter = ign(gl_FragCoord.xy);
    float d = texelFetch(tDepth, pixelAt(vUv), 0).r;
    vec3 P = viewPos(vUv);
    bool isSky = d > 0.999995;
    float ao = 1.0;
    if (uAo > 0.001 && !isSky && -P.z < 120.0) ao = mix(1.0, occlusion(P, jitter), uAo * (1.0 - smoothstep(70.0, 120.0, -P.z)) * smoothstep(uAoNear * 0.45, uAoNear + 0.001, -P.z));

    vec3 ro = uCamWorld[3].xyz;
    vec3 wp = (uCamWorld * vec4(P, 1.0)).xyz;
    vec3 rd = wp - ro;
    float len = length(rd); rd /= len;
    float mu = dot(rd, uSunDir);
    float light = 0.0, trans = 1.0;

    if (uMist > 0.00005) {
      float g = 0.72;
      float phase = 0.35 + 0.9 * (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * mu, 1.5) * 0.25;
      float L = min(len, 95.0);
      float n = floor(18.0 * uSteps + 0.5);
      float dt = L / n;
      for (int i = 0; i < 18; i++) {
        if (float(i) >= n) break;
        vec3 p = ro + rd * (float(i) + jitter) * dt;
        float a = 1.0 - exp(-mistAt(p) * dt);
        light += trans * a * sunlight(p) * phase;
        trans *= 1.0 - a;
      }
      // Beyond that the same mist in one sum, in drifts: from high up it fills the low ground between the hills.
      // A ray that leaves the world's ground (nothing drawn there) still meets it.
      float far = min(isSky ? 1600.0 : len, 1600.0);
      if (far > L) {
        float y0 = max(ro.y + rd.y * L, 0.0), y1 = max(ro.y + rd.y * far, 0.0);
        float dy = abs(rd.y);
        // the stretch of the ray above y 0, where the mist thins with height, then the stretch that runs on level
        float od = dy > 1e-4 ? uMistTop * abs(exp(-y0 / uMistTop) - exp(-y1 / uMistTop)) / dy : (far - L) * exp(-y0 / uMistTop);
        if (rd.y < 0.0) od += max(far - max(-ro.y / rd.y, L), 0.0);
        float at = clamp(rd.y < -1e-4 ? (uMistTop * 0.6 - ro.y) / rd.y : far, L, far);
        vec2 q = (ro.xz + rd.xz * at) * 0.0021 + uTime * 0.0004;
        float n = texture(tNoise, vec3(q, 0.62)).r * 0.6 + texture(tNoise, vec3(q.yx * 3.3, 0.18)).r * 0.4;
        float a = 1.0 - exp(-uMist * od * smoothstep(0.24, 0.62, n) * 1.3);
        light += trans * a * phase * mix(0.6, 1.15, smoothstep(0.35, 0.7, n));
        trans *= 1.0 - a;
      }
    }

  #ifdef CLOUD
    {
      // where the ray is inside the slab
      float inv = 1.0 / (abs(rd.y) < 1e-4 ? 1e-4 : rd.y);
      float a0 = (uLayer.x - ro.y) * inv, a1 = (uLayer.y - ro.y) * inv;
      float t0 = max(min(a0, a1), 0.0), t1 = min(max(a0, a1), min(isSky ? 1500.0 : len, 1500.0));
      if (t1 > t0) {
        const float n = 64.0;
        float g = 0.55;
        float phase = 0.62 + (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * mu, 1.5) * 0.3;
        float t = t0 + jitter * min(0.5 + t0 * 0.01, t1 - t0), went = 0.0, was = -0.2, depth = 1.0;
        bool inside = false;
        slope = abs(rd.y);
        for (int i = 0; i < 64; i++) {
          if (t > t1) break;
          float den = 0.0, at = t;
          // (cloudAt is long, and every place that calls it adds a copy to the compiled shader: hence the small loops)
          for (int k = 0; k < 2; k++) {
            float c = cloudAt(ro + rd * at, at);
            if (k == 0) {
              den = c;
              if (den <= 0.0 || inside || i == 0) break;
              // just stepped into a cloud: go back to about where its surface is, so it is not smeared over a step's length
              at = t - went * form / max(form - was, 1e-3) * 0.9;
            } else if (c > 0.0) { t = at; den = c; } else { t = mix(at, t, 0.4); den *= 0.5; }
          }
          vec3 p = ro + rd * t;
          was = form;
          inside = den > 0.0;
          // short steps inside, and as long as the clear air allows outside
          depth = inside ? depth * 1.25 : 1.0;
          float dt = inside ? (0.35 + t * 0.009) / uSteps * depth : max(gap, min((0.5 + t * 0.013) / uSteps, 2.0 + t * 0.045 / uSteps));
          // from half way on, never so short that the steps left could not reach the end (each a little longer than the last)
          float left = max(n - 2.0 - float(i), 1.0);
          if (!inside && left < n * 0.5) { float tt = max(t, 1.0); dt = max(dt, tt * (pow(max(t1 / tt, 1.0), 1.0 / left) - 1.0)); }
          if (inside) {
            float soft = fold;
            float shade = uSteps > 0.9 ? 0.0 : den * 1.2;
            for (int k = uSteps > 0.9 ? 0 : 1; k < 3; k++) {
              // how far towards the light, how much detail, and how much cloud it stands for
              vec3 s = k == 0 ? vec3(1.4, t, 1.6) : k == 1 ? vec3(4.5, t * 2.0 + 30.0, 4.0) : vec3(13.0, -1.0, 9.0);
              shade += cloudAt(p + uSunDir * s.x, s.y) * s.z;
            }
            float h = clamp((p.y - uLayer.x) / (uLayer.y - uLayer.x), 0.0, 1.0);
            // light through the cloud towards the light, plus what bounces about inside it; creases get less of both
            float lit = 0.8 * exp(-shade * 0.6) + 0.26 * exp(-shade * 0.13) + 0.04;
            lit *= phase * mix(0.55, 1.0, smoothstep(0.0, 0.5, h)) * (1.35 - 0.95 * soft);
            float a = (1.0 - exp(-den * dt * 1.0 * uCloud)) * exp(-max(t - 200.0, 0.0) * uLayer.z);
            light += trans * a * lit;
            trans *= 1.0 - a;
            if (trans < 0.04) break;
          }
          // look once more right in front of whatever the ray ends on
          if (t + dt > t1 && t < t1 - 1.0) dt = t1 - t - 0.1;
          t += dt; went = dt;
        }
        if (trans < 0.04) { light /= 1.0 - trans; trans = 0.0; }
        else if (t < t1 - 1.0) {
          // out of steps in thin cloud: such a ray is skimming the tops, and would meet one sooner or later. Say it
          // does at the height of the lower ones, lighter where a heap stands and darker in the hollows.
          float to = clamp((mix(uLayer.x, uLayer.y, 0.4) - ro.y) * inv, t, t1);
          cloudAt(ro + rd * to, to);
          float here = exp(-max(to - 200.0, 0.0) * uLayer.z);
          light += trans * here * phase * (0.42 + 1.1 * clamp(form, -0.22, 0.22) - 0.5 * (fold - 0.45));
          trans *= 1.0 - here;
        }
      }
    }
  #endif
    gl_FragColor = vec4(ao, light, 1.0 - trans, isSky ? 4000.0 : -P.z);
  }
`;

/** A 4x4 blur that stays on one surface: it removes the grain of the jittered samples. */
const BLUR_FRAG = /* glsl */ `
  uniform sampler2D tIn; uniform vec2 uTexel; uniform float uCrisp; varying vec2 vUv;
  void main() {
    vec4 c = texture2D(tIn, vUv);
    vec3 sum = vec3(0.0); vec2 ws = vec2(0.0);
    float tol = 0.06 * c.a + 0.15;
    for (int y = -2; y < 2; y++) for (int x = -2; x < 2; x++) {
      vec4 s = texture2D(tIn, vUv + (vec2(float(x), float(y)) + 0.5) * uTexel);
      float w = 1.0 / (1.0 + pow(abs(s.a - c.a) / tol, 2.0) * 4.0);
      // the cloud layer has little grain, and shapes worth keeping: blend only what is already alike
      float v = w / (1.0 + uCrisp * pow((s.g - c.g) / (0.03 + 0.1 * c.g), 2.0));
      sum += s.rgb * vec3(w, v, v); ws += vec2(w, v);
    }
    gl_FragColor = vec4(sum / ws.xyy, c.a);
  }
`;

/**
 * Joins the half-size result to the full-size picture. Needs `tAir`, `uAirTexel`, `uAirSun`, `uAirSky` and a
 * linear view distance `z` for the pixel.
 */
export const ATMOSPHERE_COMPOSITE = /* glsl */ `
  uniform sampler2D tAir; uniform vec2 uAirTexel; uniform vec3 uAirSun; uniform vec3 uAirSky; uniform float uAirOn; uniform float uAirFade;
  vec3 atmosphere(vec3 col, vec2 uv, float z) {
    // of the four nearest half-size texels, trust the ones at this pixel's distance
    vec2 f = uv / uAirTexel - 0.5; vec2 b = (floor(f) + 0.5) * uAirTexel; f = fract(f);
    vec4 s0 = texture2D(tAir, b), s1 = texture2D(tAir, b + vec2(uAirTexel.x, 0.0)), s2 = texture2D(tAir, b + vec2(0.0, uAirTexel.y)), s3 = texture2D(tAir, b + uAirTexel);
    vec4 w = vec4((1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y) + 0.01;
    w /= 0.02 + abs(vec4(s0.a, s1.a, s2.a, s3.a) - z) / (0.04 * z + 0.1);
    vec3 a = (s0.rgb * w.x + s1.rgb * w.y + s2.rgb * w.z + s3.rgb * w.w) / (w.x + w.y + w.z + w.w);
    // things that glow are not darkened by occlusion
    float glow = smoothstep(0.7, 1.4, max(col.r, max(col.g, col.b)));
    vec3 lit = col * mix(a.r, 1.0, glow);
    return mix(col, lit * (1.0 - a.b) + uAirSky * a.b + uAirSun * a.g, uAirFade);
  }
`;

export class Atmosphere {
  ao = 0;
  /** contact shading fades out nearer than this, so the rider's own vehicle, right in front of the lens, keeps its colour */
  aoNear = 0;
  mist = 0;
  /** height over which the mist thins to about a third */
  mistTop = 4;
  cloud = 0;
  layer: CloudLayer | null = null;
  /** fewer samples, for slow machines: softer and a little grainier */
  low = false;
  sun: THREE.DirectionalLight | null = null;
  readonly output: THREE.WebGLRenderTarget;
  private raw: THREE.WebGLRenderTarget;
  /** without a sea of cloud in it, and with: marching the cloud is most of the shader, so scenes with none do without */
  private main: THREE.ShaderMaterial;
  private cloudy: THREE.ShaderMaterial;
  private blur: THREE.ShaderMaterial;
  private quad = new FullScreenQuad();

  constructor() {
    const rt = () => new THREE.WebGLRenderTarget(2, 2, { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false });
    this.raw = rt(); this.output = rt();
    this.main = new THREE.ShaderMaterial({
      uniforms: {
        tDepth: { value: null }, uSteps: { value: 1 }, uProj: { value: new THREE.Matrix4() }, uProjInv: { value: new THREE.Matrix4() }, uCamWorld: { value: new THREE.Matrix4() },
        uTexel: { value: new THREE.Vector2() }, uTime: { value: 0 }, uAo: { value: 0 }, uAoNear: { value: 0 }, uMist: { value: 0 }, uMistTop: { value: 4 }, uCloud: { value: 0 },
        uSunDir: { value: new THREE.Vector3(0, 1, 0) }, tShadow: { value: null }, uShadowMatrix: { value: new THREE.Matrix4() }, uHasShadow: { value: 0 },
        uLayer: { value: new THREE.Vector4(0, 1, 0, 0) }, uHole: { value: new THREE.Vector4(0, 0, 1, 1) }, uBanks: { value: new THREE.Vector3(0, 1, 0) }, tNoise: { value: null },
      },
      vertexShader: VERT, fragmentShader: MAIN_FRAG, depthTest: false, depthWrite: false, toneMapped: false,
    });
    this.cloudy = new THREE.ShaderMaterial({
      defines: { CLOUD: 1 }, uniforms: this.main.uniforms,
      vertexShader: VERT, fragmentShader: MAIN_FRAG, depthTest: false, depthWrite: false, toneMapped: false,
    });
    this.blur = new THREE.ShaderMaterial({
      uniforms: { tIn: { value: this.raw.texture }, uTexel: { value: new THREE.Vector2() }, uCrisp: { value: 0 } },
      vertexShader: VERT, fragmentShader: BLUR_FRAG, depthTest: false, depthWrite: false, toneMapped: false,
    });
  }

  get on() { return this.ao > 0.002 || this.mist > 0.00005 || (this.cloud > 0.002 && !!this.layer); }

  /** Work out the air for the frame whose depth is `depth`. `w`, `h` are the full picture's size in pixels. */
  render(r: THREE.WebGLRenderer, depth: THREE.Texture, camera: THREE.PerspectiveCamera, w: number, h: number, time: number, sunDir: THREE.Vector3) {
    const hw = Math.max(1, Math.ceil(w / 2)), hh = Math.max(1, Math.ceil(h / 2));
    if (this.raw.width !== hw || this.raw.height !== hh) { this.raw.setSize(hw, hh); this.output.setSize(hw, hh); }
    const u = this.main.uniforms;
    u.tDepth.value = depth;
    u.uProj.value.copy(camera.projectionMatrix); u.uProjInv.value.copy(camera.projectionMatrixInverse); u.uCamWorld.value.copy(camera.matrixWorld);
    u.uTexel.value.set(1 / hw, 1 / hh); this.blur.uniforms.uTexel.value.set(1 / hw, 1 / hh);
    u.uTime.value = time; u.uSteps.value = this.low ? 0.55 : 1;
    u.uAo.value = this.ao; u.uAoNear.value = this.aoNear; u.uMist.value = this.mist; u.uMistTop.value = this.mistTop; u.uCloud.value = this.layer ? this.cloud : 0;
    u.uSunDir.value.copy(sunDir).normalize();
    u.tNoise.value = cloudNoiseTexture();
    const map = this.sun?.shadow.map?.depthTexture ?? null;
    u.tShadow.value = map; u.uHasShadow.value = map ? 1 : 0;
    this.blur.uniforms.uCrisp.value = u.uCloud.value;
    if (this.sun) u.uShadowMatrix.value.copy(this.sun.shadow.matrix);
    if (this.layer) {
      const L = this.layer;
      u.uLayer.value.set(L.bottom, L.top, L.fade ? 1 / L.fade : 0, L.lane ?? 0); u.uHole.value.set(L.hole.x, L.hole.z, L.hole.rx, L.hole.rz);
      u.uBanks.value.set(L.banks?.from ?? 0, L.banks?.to ?? 1, L.banks?.rise ?? 0);
    }
    const prev = r.getRenderTarget();
    this.quad.material = u.uCloud.value > 0.002 ? this.cloudy : this.main; r.setRenderTarget(this.raw); this.quad.render(r);
    this.quad.material = this.blur; r.setRenderTarget(this.output); this.quad.render(r);
    r.setRenderTarget(prev);
  }

  /** Compile the shaders now, so the first mist or cloud of a ride does not hold up a frame. The sun's shadow map must exist. */
  warm(r: THREE.WebGLRenderer) {
    const map = this.sun?.shadow.map?.depthTexture;
    if (!map) return; // (a shadow sampler with nothing in it is a WebGL error)
    this.main.uniforms.tShadow.value = map;
    const prev = r.getRenderTarget();
    r.setRenderTarget(this.raw);
    for (const m of [this.main, this.cloudy]) { this.quad.material = m; this.quad.render(r); }
    r.setRenderTarget(this.output);
    this.quad.material = this.blur; this.quad.render(r);
    r.setRenderTarget(prev);
  }

  dispose() { this.raw.dispose(); this.output.dispose(); this.main.dispose(); this.cloudy.dispose(); this.blur.dispose(); this.quad.dispose(); }
}
