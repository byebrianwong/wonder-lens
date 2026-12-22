import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { cloudNoiseTexture } from '../../../engine/Noise3D';

/*
 * The midnight sky over the garden: stars of many sizes with the Milky Way across them, and banks of cumulus lit
 * by the moon.
 *
 * The clouds are volumetric, but they are marched only once, into a picture of the whole sky (azimuth across,
 * height up), the first time the sky is drawn. A small survey of the sky comes first and finds the stretch of each
 * ray that has cloud on it, so the fine march skips clear air. How long that takes also decides how big the picture
 * is, so a fast graphics card gets sharp clouds and a slow one does not keep the rider waiting. The game draws one
 * frame of everything while the loading card is up (Renderer.precompileShadows), so all this happens before the ride
 * starts. After that a cloud costs a few texture reads. The picture holds how much moonlight and how much sky light
 * each cloud scatters, not colours, so it still follows the lighting keys.
 */

const TOP = 0.95; // radians above the horizon the picture reaches
const STRIP = 64; // how many pixels of its width are drawn at a time
const SMALL = 1536; // its width on a slow machine

const BAKE_FRAG = /* glsl */ `
  uniform highp sampler3D tNoise; uniform vec3 uMoon; uniform sampler2D tSurvey; varying vec2 vUv;
  const float R0 = 1400.0; // a small planet (km), so the cloud layer curves down to the horizon soon enough
  const float BASE = 1.0, TOPS = 10.4;
  // no mip level: there is none to pick inside a march, and working one out costs as much as the read
  vec4 noise(vec3 p) { return textureLod(tNoise, p, 0.0); }
  float base(vec3 p) { return noise(p).r; }
  // height above the ground, 0 at the foot of the clouds and 1 at the highest top
  #ifndef RING
  #define RING vec2(8.0, 23.0)
  #define COVER 0.0
  #define SEED vec3(0.0)
  #endif
  float level(vec3 p) { return (length(p + vec3(0.0, R0, 0.0)) - R0 - BASE) / (TOPS - BASE); }
  float gap; // how far outside a cloud the last sample was, roughly in km
  float crease; // how deep in a crease between two billows it was, 0..1
  const float BULGE = 0.15; // how far the billows can stand out from the plain shape
  // detail: 1 with the billows, 0 the plain shape, -1 the plain shape swollen by as much as any billow could
  float density(vec3 p, float detail) {
    float h = level(p);
    gap = 0.8;
    if (h < 0.0 || h > 1.0) return 0.0;
    // where clouds stand: heaps in a wide ring round the valley, with clear sky overhead, and low ones under the moon
    float r = length(p.xz);
    float knots = noise(vec3(p.zx * 0.041 + 0.12, 0.13) + SEED).r;
    float cover = noise(vec3(p.xz * 0.0135 + 0.37, 0.77) + SEED).r * 0.66 + knots * 0.34 + COVER;
    cover -= 0.55 * (1.0 - smoothstep(RING.x, RING.y, r)) - 0.06 * smoothstep(20.0, 45.0, r);
    float tower = smoothstep(0.36, 0.72, cover);
    float under = smoothstep(0.86, 0.99, dot(p.xz, normalize(uMoon.xz)) / max(r, 0.01));
    float top = mix(0.16, 1.0, tower * tower) * mix(0.62, 1.0, smoothstep(0.38, 0.6, knots)) * (1.0 - 0.62 * under);
    gap = 0.45;
    if (h > top * 1.15) return 0.0;
    float k = h / top;
    float shape = base(p * 0.095 + 0.4) * 0.6 + base(p * 0.23) * 0.4;
    // flat underneath, widest a little way up, heaped and narrowing towards the top
    float s = tower * 0.82 + shape * 1.4 - 0.93 - 0.7 * k * k * k - 0.35 * (1.0 - smoothstep(0.0, 0.07, h / 0.6))
      - 1.0 * (1.0 - smoothstep(7.0, 12.0, r)); // none so near that the march would start inside it
    if (detail < -0.5) s += BULGE;
    gap = clamp((-s - (detail > 0.5 ? BULGE : 0.0)) * 0.7, 0.0, 0.8); // (walls are steep: longer steps would jump into them)
    // billows on billows: round lobes of four sizes with sharp creases between them
    // (deep inside, where the cloud is solid whatever the creases take off, there is no need for them)
    crease = 0.3;
    if (detail > 0.5 && s > -BULGE && s < 0.4) {
      crease = 1.0 - noise(p * 0.15).g * 0.56 - noise(p * 0.4 + 0.3).g * 0.29 - noise(p * 1.05 + 0.6).g * 0.11 - noise(p * 2.7 + 0.1).g * 0.04;
      s -= (crease - 0.45) * (0.42 + 0.2 * min(k, 1.0));
      gap = max(-s * 0.6, 0.0);
    }
    return clamp(s * 15.0, 0.0, 1.0);
  }
  void main() {
    float az = (vUv.x - 0.5) * 6.2831853, el = pow(vUv.y, 1.5) * ${TOP.toFixed(2)};
    vec3 d = vec3(sin(az) * cos(el), sin(el), -cos(az) * cos(el));
    // where the ray enters and leaves the cloud layer (nothing stands nearer than 8 km)
    float b = R0 * d.y, t0 = -b + sqrt(b * b + 2.0 * R0 * BASE + BASE * BASE), t1 = -b + sqrt(b * b + 2.0 * R0 * TOPS + TOPS * TOPS);
    t0 = max(t0, 8.0); t1 = min(t1, t0 + 46.0);
  #ifdef SURVEY
    // where the first and the last cloud on this ray could be
    float first = 1e3, last = 0.0;
    for (float t = t0; t < t1; ) {
      if (density(d * t, -1.0) > 0.0) { first = min(first, t); last = t; }
      t += max(gap, 0.2);
    }
    gl_FragColor = vec4(first, last, 0.0, 1.0);
  #else
    // the widest stretch found round here
    float first = 1e3, last = 0.0;
    vec2 cell = 1.0 / vec2(textureSize(tSurvey, 0));
    for (int i = 0; i < 9; i++) {
      vec2 s = texture2D(tSurvey, vUv + (vec2(i % 3, i / 3) - 1.0) * cell).xy;
      first = min(first, s.x); last = max(last, s.y);
    }
    t0 = max(t0, first - 0.35); t1 = min(t1, last + 0.35);
    float mu = dot(d, uMoon);
    // strong forward scattering for silver edges near the moon, plus some light back the way it came
    float phase = 0.6 + 0.34 * (1.0 - 0.49) / pow(1.49 - 1.4 * mu, 1.5) + 0.2 * max(-mu, 0.0);
    float T = 1.0, lit = 0.0, amb = 0.0, dist = 0.0;
    // short steps inside a cloud and close to one, long ones through clear air
    float t = t0 + FINE * (0.6 + t0 * 0.03) * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
    float step0 = 0.0; bool inside = false;
    for (int i = 0; i < STEPS; i++) {
      if (t > t1) break;
      vec3 p = d * t;
      float den = density(p, 1.0);
      if (den > 0.0 && !inside) {
        // just stepped into a cloud: go back to where its surface is, so it is not smeared over the length of a step
        float out0 = t - step0, in0 = t;
        // (density is long, and every place that calls it adds a copy to the compiled shader: hence the small loops)
        for (int k = 0; k < 4; k++) {
          float m = k < 3 ? 0.5 * (out0 + in0) : in0, c = density(d * m, 1.0);
          if (k == 3) den = c; else if (c > 0.0) in0 = m; else out0 = m;
        }
        t = in0; p = d * t;
      }
      inside = den > 0.0;
      float dt = max(gap, FINE * (0.6 + t * 0.03)), fold = crease;
      t += dt; step0 = dt;
      if (!inside) continue;
      // how much cloud stands between here and the moon, and between here and the open sky
      float od = 0.0, over = 0.0;
      for (int k = 0; k < 7; k++) {
        if (k < 5 && od >= 3.0) continue;
        float s = k < 5 ? 0.05 * pow(2.1, float(k)) : k == 5 ? 0.25 : 0.6;
        float c = density(p + (k < 5 ? uMoon * s * 1.45 : vec3(0.0, k == 5 ? 0.22 : 0.8, 0.0)), k < 3 || k == 5 ? 1.0 : 0.0) * s;
        if (k < 5) od += c; else over += c;
      }
      float a = 1.0 - exp(-den * dt * 11.0);
      float h = clamp(level(p), 0.0, 1.0);
      // light straight through, and light that has bounced about more and more on the way
      float beam = 0.66 * exp(-od * 8.0) + 0.42 * exp(-od * 1.9) + 0.09 * exp(-od * 0.35);
      lit += T * a * beam * phase * (1.0 - 0.45 * fold);
      amb += T * a * mix(0.45, 1.0, sqrt(h)) * (0.35 + 0.65 * exp(-over * 1.6)) * (1.25 - 0.75 * fold);
      dist += T * a * t;
      T *= 1.0 - a;
      if (T < 0.03) break;
    }
    // what is left of a ray that was stopped early counts as cloud too
    if (T < 0.03) { float full = 1.0 / (1.0 - T); lit *= full; amb *= full; dist *= full; T = 0.0; }
    // thin streaks of ice cloud high above it all
    float cs = min(9.5 / max(d.y, 0.02), 90.0);
    vec2 cp = d.xz * cs;
    float wisp = noise(vec3(cp.x * 0.006 + cp.y * 0.004, cp.y * 0.021, 0.4)).r * 0.6 + noise(vec3(cp.x * 0.017 + cp.y * 0.02, cp.y * 0.07, 0.9)).r * 0.4;
    float ci = smoothstep(0.5, 0.8, wisp) * smoothstep(0.32, 0.6, noise(vec3(cp * 0.0041 + 0.5, 0.2)).r) * 0.34 * smoothstep(0.03, 0.2, d.y);
    lit += T * ci * (0.45 + 0.4 * phase); amb += T * ci; dist += T * ci * 30.0; T *= 1.0 - ci;
    // far clouds sink into the haze
    float far = exp(-max(dist / max(1.0 - T, 1e-3) - 14.0, 0.0) * 0.021);
    gl_FragColor = vec4(lit * far, amb, far, 1.0 - T);
  #endif
  }
`;

const DOME_VERT = /* glsl */ `
  varying vec3 vDir;
  void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
`;

const STAR_FRAG = /* glsl */ `
  uniform float uTime; uniform vec3 uMoon; uniform float uAmount; uniform highp sampler3D tNoise; varying vec3 vDir;
  vec3 h33(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
  // one layer of stars: at most one to a cell, each with its own size, colour and twinkle
  vec3 stars(vec3 d, float n, float keep, float size) {
    vec3 q = d * n, id = floor(q);
    vec3 r = h33(id + n);
    if (r.x > keep) return vec3(0.0);
    vec3 c = (id + 0.25 + 0.5 * h33(id + 7.7)) / n;
    float a = distance(d, normalize(c)) * n;
    float mag = pow(fract(r.x * 97.1), 5.0) * 1.6 + 0.16;
    float tw = 0.72 + 0.28 * sin(uTime * (1.3 + r.y * 3.0) + r.z * 40.0);
    vec3 tint = mix(vec3(0.7, 0.82, 1.0), vec3(1.0, 0.86, 0.7), smoothstep(0.55, 1.0, r.y));
    return tint * mag * tw * exp(-a * a / (size * size)) ;
  }
  void main() {
    vec3 d = normalize(vDir);
    if (d.y < -0.02) discard;
    // the Milky Way: a band of haze with dark lanes, thick with faint stars
    vec3 axis = normalize(vec3(0.62, 0.42, 0.3));
    float band = dot(d, axis);
    float n1 = texture(tNoise, d * 0.55).r, n2 = texture(tNoise, d * 1.7 + 0.3).r;
    float way = exp(-pow((band + (n1 - 0.5) * 0.12) / 0.17, 2.0));
    float lane = smoothstep(0.35, 0.62, n2) * exp(-pow((band + (n1 - 0.5) * 0.3) / 0.06, 2.0));
    vec3 col = mix(vec3(0.10, 0.13, 0.24), vec3(0.24, 0.2, 0.24), n2) * way * (0.35 + 0.9 * n1) * (1.0 - 0.75 * lane) * 0.55;
    col += stars(d, 34.0, 0.10, 0.034) * 2.6;
    col += stars(d, 78.0, 0.12, 0.075) * 1.1;
    col += stars(d, 165.0, 0.05 + 0.24 * way * (1.0 - lane), 0.16) * 0.55;
    // the moon washes out the stars near it, and the air near the horizon dims them
    float md = max(dot(d, uMoon), 0.0);
    col *= (1.0 - 0.92 * pow(md, 9.0)) * smoothstep(0.0, 0.3, d.y);
    gl_FragColor = vec4(col * uAmount, 1.0);
  }
`;

const CLOUD_FRAG = /* glsl */ `
  uniform sampler2D tClouds; uniform highp sampler3D tNoise; uniform vec3 uMoonCol; uniform vec3 uAmb; uniform vec3 uHaze; uniform float uAmount; uniform float uDrift; uniform vec2 uTexel; uniform vec2 uTurn; uniform vec2 uCap; varying vec3 vDir;
  void main() {
    vec3 d = normalize(vDir);
    if (d.y < 0.0) discard;
    float el = asin(clamp(d.y, 0.0, 1.0));
    // where the picture is coarser than the screen, a ragged shift of a texel or two gives its edges finer wisps
    vec2 rag = texture(tNoise, d * 9.0).rg + 0.6 * texture(tNoise, d * 23.0 + 0.3).rg - 0.8;
    vec2 at = vec2((atan(d.x, -d.z) - uTurn.x) * uTurn.y / 6.2831853 + 0.5 + uDrift, pow(el / ${TOP.toFixed(2)}, 1.0 / 1.5)) + rag * uTexel * 2.2;
    vec4 c = texture2D(tClouds, vec2(fract(at.x), clamp(at.y, 0.0, 1.0)));
    c.rga *= 1.0 - smoothstep(${(TOP - 0.3).toFixed(2)}, ${TOP.toFixed(2)}, el);
    if (c.a < 0.004) discard;
    vec3 col = uMoonCol * c.r + uAmb * c.g;
    col = mix(uHaze * c.a, col, clamp(c.b, 0.0, 1.0));
    // stay under the bloom threshold
    float l = max(col.r, max(col.g, col.b));
    col *= l > uCap.x ? (uCap.x + uCap.y * (1.0 - exp(-(l - uCap.x) / uCap.y))) / l : 1.0;
    gl_FragColor = vec4(col, c.a) * uAmount;
  }
`;

/**
 * GLSL for water that mirrors the clouds: `skyPicture(dir)` gives what the picture shows in a direction (colour times
 * cover, and the cover). Use it with a sky's `picture` uniforms.
 */
export const GLSL_SKY_PICTURE = /* glsl */ `
  uniform sampler2D tPicture; uniform vec3 uPicSun; uniform vec3 uPicSky; uniform vec3 uPicHaze; uniform vec2 uPicTurn; uniform vec2 uPicCap; uniform float uPicDrift; uniform float uPicAmount;
  vec4 skyPicture(vec3 d) {
    float el = asin(clamp(d.y, 0.0, 1.0));
    vec2 at = vec2((atan(d.x, -d.z) - uPicTurn.x) * uPicTurn.y / 6.2831853 + 0.5 + uPicDrift, pow(el / ${TOP.toFixed(2)}, 1.0 / 1.5));
    vec4 c = textureLod(tPicture, vec2(fract(at.x), clamp(at.y, 0.0, 1.0)), 0.0);
    c.rga *= 1.0 - smoothstep(${(TOP - 0.3).toFixed(2)}, ${TOP.toFixed(2)}, el);
    vec3 col = mix(uPicHaze * c.a, uPicSun * c.r + uPicSky * c.g, clamp(c.b, 0.0, 1.0));
    float l = max(col.r, max(col.g, col.b));
    col *= l > uPicCap.x ? (uPicCap.x + uPicCap.y * (1.0 - exp(-(l - uPicCap.x) / uPicCap.y))) / l : 1.0;
    return vec4(col, c.a) * uPicAmount;
  }
`;

const WHITE = new THREE.Color(1, 1, 1);

export interface NightSky {
  group: THREE.Group;
  /** the uniforms `GLSL_SKY_PICTURE` needs; they follow this sky by themselves */
  picture: Record<string, THREE.IUniform>;
  /** how wide the picture is in pixels; 0 until it is begun */
  readonly width: number;
  /**
   * Draws the next strip of the picture ahead of time, so the sky does not hold up the frame it first shows in. The first call
   * also compiles its shaders. True once the picture is complete.
   */
  prepare(r: THREE.WebGLRenderer, width: number): boolean;
  /** fades the whole sky, 0..1 */
  opacity: number;
  /**
   * Turns the whole picture so the light it was made for comes from `dir`, and with `flip` mirrors it about that
   * direction, so one picture can stand over several scenes without looking like the same sky.
   */
  face(dir: THREE.Vector3, flip?: boolean): void;
  /** how much of the sun's or moon's light, and of the sky's, the clouds show; the brightness they level off at; and how far
   *  their shade goes from the sky's blue to white (0..1) */
  gain: { sun: number; sky: number; knee: number; over: number; white: number };
  /** `sky` colours come from the world's sky dome each frame */
  update(t: number, camPos: THREE.Vector3, sky: { midColor: { value: THREE.Color }; topColor: { value: THREE.Color }; sunColor: { value: THREE.Color }; sunDir: { value: THREE.Vector3 } }, haze: THREE.Color): void;
}

/** Where the clouds stand, when it is not the garden's sky. */
export interface CloudLook {
  /** clear sky overhead: none nearer than the first (km), as many as there will be from the second on */
  ring: [number, number];
  /** more (above 0) or fewer (below 0) of them, about -0.2 to 0.2 */
  cover: number;
  /** another arrangement */
  seed: number;
}

/**
 * `moon` is the direction the clouds are lit from (the sun, for a day sky: leave the `stars` out). `width` is the size of the cloud picture; left out, it depends on
 * how fast the machine is: a full-HD screen shows about 4800 pixels to the whole circle, and a zoomed view more.
 * `most` caps that size, to spare memory. `still` draws only the parts of the sky the camera has looked at, for a single picture from a slow renderer.
 */
export function buildNightSky(moon: THREE.Vector3, o: { width?: number; most?: number; still?: boolean; stars?: boolean; look?: CloudLook } = {}): NightSky {
  const group = new THREE.Group();
  const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false, wrapS: THREE.RepeatWrapping, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
  const noise = cloudNoiseTexture();
  const dome = new THREE.SphereGeometry(1250, 40, 20);
  const starU = { uTime: { value: 0 }, uMoon: { value: moon.clone() }, uAmount: { value: 1 }, tNoise: { value: noise } };
  const cloudU = {
    tClouds: { value: target.texture }, tNoise: { value: noise }, uMoonCol: { value: new THREE.Color() }, uAmb: { value: new THREE.Color() }, uHaze: { value: new THREE.Color() }, uAmount: { value: 1 }, uDrift: { value: 0 }, uTexel: { value: new THREE.Vector2() },
    uTurn: { value: new THREE.Vector2(0, 1) }, uCap: { value: new THREE.Vector2(0.6, 0.3) },
  };
  const common = { side: THREE.BackSide, depthWrite: false, transparent: true, fog: false } as const;
  const stars = new THREE.Mesh(dome, new THREE.ShaderMaterial({ ...common, uniforms: starU, vertexShader: DOME_VERT, fragmentShader: STAR_FRAG, blending: THREE.AdditiveBlending }));
  const clouds = new THREE.Mesh(dome, new THREE.ShaderMaterial({ ...common, uniforms: cloudU, vertexShader: DOME_VERT, fragmentShader: CLOUD_FRAG, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor }));
  // behind the moon (-900) and in front of it
  stars.renderOrder = -950; clouds.renderOrder = -890;
  stars.frustumCulled = clouds.frustumCulled = false;
  group.add(clouds);
  if (o.stars !== false) group.add(stars);
  const az0 = Math.atan2(moon.x, -moon.z);
  const gain = { sun: 0.62, sky: 1.45, knee: 0.6, over: 0.3, white: 0 };

  /** Finds where the clouds are and how big the picture will be; gives back the function that draws one strip of it. */
  const begin = (r: THREE.WebGLRenderer, width = 0) => {
    const survey = new THREE.WebGLRenderTarget(512, 128, { type: THREE.HalfFloatType, depthBuffer: false, wrapS: THREE.RepeatWrapping, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    const f = (v: number) => v.toFixed(4), L = o.look;
    const look: Record<string, string> = L ? { RING: `vec2(${f(L.ring[0])}, ${f(L.ring[1])})`, COVER: f(L.cover), SEED: `vec3(${f(L.seed)}, ${f(L.seed * 1.7)}, ${f(L.seed * 0.6)})` } : {};
    const pass = (defines: Record<string, number | string>) => new THREE.ShaderMaterial({
      defines: { ...defines, ...look }, uniforms: { tNoise: { value: noise }, uMoon: { value: moon.clone().normalize() }, tSurvey: { value: null as THREE.Texture | null } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: BAKE_FRAG, depthTest: false, depthWrite: false, toneMapped: false,
    });
    const find = pass({ SURVEY: 1 });
    const quad = new FullScreenQuad(find);
    const wait = () => r.readRenderTargetPixels(survey, 0, 0, 1, 1, new Uint16Array(4));
    if (!width) {
      // the first draw compiles the shader; the second is timed, and the picture takes about 100 times as long at 6144
      survey.scissorTest = true; survey.scissor.set(0, 0, 1, 1); r.setRenderTarget(survey);
      quad.render(r); wait();
      survey.scissorTest = false;
    }
    const t0 = performance.now();
    r.setRenderTarget(survey);
    quad.render(r);
    if (!width) {
      wait();
      const ms = performance.now() - t0;
      width = Math.min(ms < 8 ? 6144 : ms < 30 ? 4096 : SMALL, o.most ?? 6144);
    }
    const height = Math.round(width / 5);
    target.setSize(width, height);
    target.scissorTest = true;
    cloudU.uTexel.value.set(1 / width, 1 / height);
    // the finest steps are worth taking only where the picture is big enough to show them
    const mat = pass({ STEPS: 260, FINE: width > 2048 ? '0.045' : '0.075' });
    mat.uniforms.tSurvey.value = survey.texture;
    quad.material = mat;
    // in strips, so no single draw keeps the GPU busy for long
    const strips = Math.ceil(width / STRIP);
    return {
      strips, wait, large: width > SMALL,
      draw(i: number) {
        const x0 = Math.floor((width * i) / strips), x1 = Math.floor((width * (i + 1)) / strips);
        target.scissor.set(x0, 0, x1 - x0, height);
        r.setRenderTarget(target);
        quad.render(r);
      },
      end() { target.scissorTest = false; quad.dispose(); mat.dispose(); find.dispose(); survey.dispose(); },
    };
  };

  /** Which strips the camera can see any of. */
  const ray = new THREE.Vector3(), eye = new THREE.Vector3();
  const seen = (camera: THREE.Camera, strips: number) => {
    const out = new Set<number>();
    eye.setFromMatrixPosition(camera.matrixWorld);
    for (let y = -8; y <= 8; y++) for (let x = -24; x <= 24; x++) {
      ray.set(x / 24, y / 8, 0.5).unproject(camera).sub(eye).normalize();
      const at = ((Math.atan2(ray.x, -ray.z) - cloudU.uTurn.value.x) * cloudU.uTurn.value.y) / (Math.PI * 2) + 0.5;
      // (a little to both sides, for the drift and the ragged edges)
      for (const m of [-0.012, 0, 0.012]) out.add(Math.floor((((at + m) % 1) + 1) % 1 * strips) % strips);
    }
    return out;
  };

  let bake: ReturnType<typeof begin> | null = null, left: Set<number> | null = null;
  const all = (n: number) => new Set(Array.from({ length: n }, (_, i) => i));
  /** Runs `job`, which draws into targets of its own, in the middle of another render. */
  const aside = (r: THREE.WebGLRenderer, job: () => void) => {
    const prev = r.getRenderTarget(), shadows = r.shadowMap.autoUpdate;
    r.shadowMap.autoUpdate = false;
    job();
    r.setRenderTarget(prev);
    r.shadowMap.autoUpdate = shadows;
  };
  // (made when the clouds are first about to be drawn; the stars, where there are any, are drawn before them)
  (o.stars === false ? clouds : stars).onBeforeRender = (r, _scene, camera) => {
    if (left && !left.size) return;
    aside(r, () => drawPicture(r, camera));
  };
  const drawPicture = (r: THREE.WebGLRenderer, camera: THREE.Camera) => {
    bake ??= begin(r, o.width);
    left ??= all(bake.strips);
    const t0 = performance.now();
    for (const i of o.still ? seen(camera, bake.strips) : [...left]) {
      if (!left.delete(i)) continue;
      bake.draw(i);
      // the timing can be wrong (some browsers round the clock): when a large picture turns out slow, make a small one
      if (o.width || !bake.large || left.size % 8 || left.size < bake.strips / 2) continue;
      bake.wait();
      if (performance.now() - t0 < 1500) continue;
      bake.end();
      bake = begin(r, SMALL);
      left = all(bake.strips);
      for (const k of [...left]) if (left.delete(k)) bake.draw(k);
      break;
    }
    if (!left.size) bake.end();
  };

  const picture = {
    tPicture: cloudU.tClouds, uPicSun: cloudU.uMoonCol, uPicSky: cloudU.uAmb, uPicHaze: cloudU.uHaze, uPicTurn: cloudU.uTurn,
    uPicCap: cloudU.uCap, uPicDrift: cloudU.uDrift, uPicAmount: cloudU.uAmount,
  };
  return {
    group, gain, picture,
    get width() { return left ? target.width : 0; },
    prepare(r, width) {
      if (left && !left.size) return true;
      aside(r, () => {
        bake ??= begin(r, o.width ?? Math.min(width, o.most ?? width));
        left ??= all(bake.strips);
        const [next] = left;
        left.delete(next);
        bake.draw(next);
        if (!left.size) bake.end();
      });
      return !left!.size;
    },
    face(dir, flip = false) {
      const s = flip ? -1 : 1;
      cloudU.uTurn.value.set(Math.atan2(dir.x, -dir.z) - s * az0, s);
      starU.uMoon.value.copy(dir).normalize();
    },
    get opacity() { return cloudU.uAmount.value; },
    set opacity(v: number) { cloudU.uAmount.value = v; starU.uAmount.value = v; group.visible = v > 0.004; },
    update(t, camPos, sky, haze) {
      group.position.copy(camPos);
      starU.uTime.value = t;
      cloudU.uDrift.value = t * 0.00012;
      cloudU.uMoonCol.value.copy(sky.sunColor.value).multiplyScalar(gain.sun);
      cloudU.uAmb.value.copy(sky.midColor.value).lerp(sky.topColor.value, 0.3).lerp(WHITE, gain.white).multiplyScalar(gain.sky);
      cloudU.uCap.value.set(gain.knee, gain.over);
      cloudU.uHaze.value.copy(haze);
    },
  };
}
