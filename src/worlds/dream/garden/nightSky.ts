import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { cloudNoiseTexture } from '../../../engine/Noise3D';

/*
 * The midnight sky over the garden: stars of many sizes with the Milky Way across them, and banks of cumulus lit
 * by the moon.
 *
 * The clouds are volumetric, but they are marched only once, into a picture of the whole sky (azimuth across,
 * height up), the first time the sky is drawn. A small survey of the sky comes first and finds the stretch of each
 * ray that has cloud on it, so the fine march skips clear air. The game draws one frame of everything while the loading card is
 * up (Renderer.precompileShadows), so that happens before the ride starts. After that a cloud costs one texture
 * read. The picture holds how much moonlight and how much sky light each cloud scatters, not colours, so it still
 * follows the lighting keys.
 */

const TOP = 0.95; // radians above the horizon the picture reaches

const BAKE_FRAG = /* glsl */ `
  uniform highp sampler3D tNoise; uniform vec3 uMoon; uniform sampler2D tSurvey; varying vec2 vUv;
  const float R0 = 1400.0; // a small planet (km), so the cloud layer curves down to the horizon soon enough
  const float BASE = 1.0, TOPS = 7.6;
  // no mip level: there is none to pick inside a march, and working one out costs as much as the read
  vec4 noise(vec3 p) { return textureLod(tNoise, p, 0.0); }
  float base(vec3 p) { return noise(p).r; }
  // height above the ground, 0 at the foot of the clouds and 1 at the highest top
  float level(vec3 p) { return (length(p + vec3(0.0, R0, 0.0)) - R0 - BASE) / (TOPS - BASE); }
  float gap; // how far outside a cloud the last sample was, roughly in km
  float density(vec3 p, float detail) {
    float h = level(p);
    gap = 0.8;
    if (h < 0.0 || h > 1.0) return 0.0;
    // where clouds stand: heaps in a wide ring round the valley, with clear sky overhead, and low ones under the moon
    float r = length(p.xz);
    float cover = noise(vec3(p.xz * 0.0135 + 0.37, 0.77)).r * 0.66 + noise(vec3(p.zx * 0.041 + 0.12, 0.13)).r * 0.34;
    cover -= 0.6 * (1.0 - smoothstep(9.0, 17.0, r)) - 0.05 * smoothstep(20.0, 45.0, r);
    float tower = smoothstep(0.4, 0.66, cover);
    float under = smoothstep(0.86, 0.99, dot(p.xz, normalize(uMoon.xz)) / max(r, 0.01));
    float top = mix(0.16, 1.0, tower * tower) * (1.0 - 0.62 * under);
    gap = 0.45;
    if (h > top * 1.15) return 0.0;
    float k = h / top;
    float shape = base(p * 0.095 + 0.4) * 0.55 + base(p * 0.23) * 0.3 + base(p * 0.55 + 0.7) * 0.15;
    // flat underneath, widest a little way up, heaped and narrowing towards the top
    float s = tower * 0.75 + shape * 0.95 - 0.74 - 0.5 * k * k - 0.35 * (1.0 - smoothstep(0.0, 0.07, h / 0.6))
      - 0.9 * (1.0 - smoothstep(9.2, 11.5, r)); // none so near that the march would start inside it
    // (deep inside, where the cloud is at its thickest whatever the detail takes off, there is no need for it)
    if (detail > 0.5 && s > -0.12 && s < 0.34) s -= (noise(p * 0.62).g * 0.11 + noise(p * 1.7).g * 0.05) * (0.35 + 0.65 * min(k, 1.0));
    gap = clamp(-s * 2.2, 0.0, 0.8);
    return clamp(s * 6.0, 0.0, 1.0);
  }
  void main() {
    float az = (vUv.x - 0.5) * 6.2831853, el = pow(vUv.y, 1.5) * ${TOP.toFixed(2)};
    vec3 d = vec3(sin(az) * cos(el), sin(el), -cos(az) * cos(el));
    // where the ray enters and leaves the cloud layer (nothing stands nearer than 9 km)
    float b = R0 * d.y, t0 = -b + sqrt(b * b + 2.0 * R0 * BASE + BASE * BASE), t1 = -b + sqrt(b * b + 2.0 * R0 * TOPS + TOPS * TOPS);
    t0 = max(t0, 9.0); t1 = min(t1, t0 + 46.0);
  #ifdef SURVEY
    // where the first and the last cloud on this ray are; without the fine detail, which only ever eats into a cloud
    float first = 1e3, last = 0.0;
    for (float t = t0; t < t1; ) {
      if (density(d * t, 0.0) > 0.0) { first = min(first, t); last = t; }
      t += max(gap * 0.7, 0.3);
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
    t0 = max(t0, first - 0.8); t1 = min(t1, last + 0.8);
    float mu = dot(d, uMoon);
    // strong forward scattering for silver edges near the moon, plus some light back the way it came
    float phase = 0.6 + 0.34 * (1.0 - 0.49) / pow(1.49 - 1.4 * mu, 1.5) + 0.2 * max(-mu, 0.0);
    float T = 1.0, lit = 0.0, amb = 0.0, dist = 0.0;
    // short steps inside a cloud and close to one, long ones through clear air
    float t = t0 + FINE * (0.7 + t0 * 0.022) * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
    for (int i = 0; i < STEPS; i++) {
      if (t > t1) break;
      vec3 p = d * t;
      float den = density(p, 1.0);
      float dt = max(gap, FINE * (0.7 + t * 0.022));
      t += dt;
      if (den <= 0.0) continue;
      // how much cloud stands between here and the moon
      float od = 0.0;
      for (int k = 0; k < 5 && od < 4.0; k++) { float s = 0.13 * pow(1.9, float(k)); od += density(p + uMoon * s * 1.4, k < 2 ? 1.0 : 0.0) * s; }
      float a = 1.0 - exp(-den * dt * 3.4);
      float h = clamp(level(p), 0.0, 1.0);
      // light straight through, light that has bounced about, and a darker skin where the cloud faces the light
      float beam = exp(-od * 2.4) + 0.26 * exp(-od * 0.6);
      lit += T * a * beam * phase * (1.0 - 0.5 * exp(-den * 3.0) * (1.0 - max(mu, 0.0)));
      amb += T * a * mix(0.45, 1.0, sqrt(h)) * (0.6 + 0.4 * exp(-od));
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
  uniform sampler2D tClouds; uniform highp sampler3D tNoise; uniform vec3 uMoonCol; uniform vec3 uAmb; uniform vec3 uHaze; uniform float uAmount; uniform float uDrift; varying vec3 vDir;
  void main() {
    vec3 d = normalize(vDir);
    if (d.y < 0.0) discard;
    float el = asin(clamp(d.y, 0.0, 1.0));
    // the picture is coarser than the screen: a small ragged shift of where it is read gives its edges finer wisps
    vec2 rag = texture(tNoise, d * 9.0).rg + 0.6 * texture(tNoise, d * 23.0 + 0.3).rg - 0.8;
    vec2 at = vec2(atan(d.x, -d.z) / 6.2831853 + 0.5 + uDrift, pow(el / ${TOP.toFixed(2)}, 1.0 / 1.5)) + rag * vec2(0.0011, 0.0055);
    vec4 c = texture2D(tClouds, vec2(fract(at.x), clamp(at.y, 0.0, 1.0)));
    c.rga *= 1.0 - smoothstep(${(TOP - 0.3).toFixed(2)}, ${TOP.toFixed(2)}, el);
    if (c.a < 0.004) discard;
    vec3 col = uMoonCol * c.r + uAmb * c.g;
    col = mix(uHaze * c.a, col, clamp(c.b, 0.0, 1.0));
    // stay under the bloom threshold
    float l = max(col.r, max(col.g, col.b));
    col *= l > 0.6 ? (0.6 + 0.3 * (1.0 - exp(-(l - 0.6) / 0.3))) / l : 1.0;
    gl_FragColor = vec4(col, c.a) * uAmount;
  }
`;

export interface NightSky {
  group: THREE.Group;
  /** fades the whole sky, 0..1 */
  opacity: number;
  /** `sky` colours come from the world's sky dome each frame */
  update(t: number, camPos: THREE.Vector3, sky: { midColor: { value: THREE.Color }; topColor: { value: THREE.Color }; sunColor: { value: THREE.Color }; sunDir: { value: THREE.Vector3 } }, haze: THREE.Color): void;
}

/** `moon` is the direction the clouds are lit from; `width` the size of the cloud picture. */
export function buildNightSky(moon: THREE.Vector3, width = 2048): NightSky {
  const group = new THREE.Group();
  const height = Math.round(width / 5);
  const target = new THREE.WebGLRenderTarget(width, height, { type: THREE.HalfFloatType, depthBuffer: false, wrapS: THREE.RepeatWrapping, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
  const noise = cloudNoiseTexture();
  const dome = new THREE.SphereGeometry(1250, 40, 20);
  const starU = { uTime: { value: 0 }, uMoon: { value: moon.clone() }, uAmount: { value: 1 }, tNoise: { value: noise } };
  const cloudU = {
    tClouds: { value: target.texture }, tNoise: { value: noise }, uMoonCol: { value: new THREE.Color() }, uAmb: { value: new THREE.Color() }, uHaze: { value: new THREE.Color() }, uAmount: { value: 1 }, uDrift: { value: 0 },
  };
  const common = { side: THREE.BackSide, depthWrite: false, transparent: true, fog: false } as const;
  const stars = new THREE.Mesh(dome, new THREE.ShaderMaterial({ ...common, uniforms: starU, vertexShader: DOME_VERT, fragmentShader: STAR_FRAG, blending: THREE.AdditiveBlending }));
  const clouds = new THREE.Mesh(dome, new THREE.ShaderMaterial({ ...common, uniforms: cloudU, vertexShader: DOME_VERT, fragmentShader: CLOUD_FRAG, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor }));
  // behind the moon (-900) and in front of it
  stars.renderOrder = -950; clouds.renderOrder = -890;
  stars.frustumCulled = clouds.frustumCulled = false;
  group.add(stars, clouds);

  let baked = false;
  stars.onBeforeRender = (r) => {
    if (baked) return;
    baked = true;
    const survey = new THREE.WebGLRenderTarget(512, 128, { type: THREE.HalfFloatType, depthBuffer: false, wrapS: THREE.RepeatWrapping, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    const pass = (defines: Record<string, number | string>) => new THREE.ShaderMaterial({
      defines, uniforms: { tNoise: { value: noise }, uMoon: { value: moon.clone().normalize() }, tSurvey: { value: null as THREE.Texture | null } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: BAKE_FRAG, depthTest: false, depthWrite: false, toneMapped: false,
    });
    const find = pass({ SURVEY: 1 }), mat = pass({ STEPS: 200, FINE: '0.13' });
    mat.uniforms.tSurvey.value = survey.texture;
    const quad = new FullScreenQuad(find);
    const prev = r.getRenderTarget();
    const shadows = r.shadowMap.autoUpdate;
    r.shadowMap.autoUpdate = false;
    r.setRenderTarget(survey);
    quad.render(r);
    quad.material = mat;
    // in strips, so no single draw keeps the GPU busy for long
    const strips = 16;
    target.scissorTest = true;
    for (let i = 0; i < strips; i++) {
      const x0 = Math.floor((width * i) / strips), x1 = Math.floor((width * (i + 1)) / strips);
      target.scissor.set(x0, 0, x1 - x0, height);
      r.setRenderTarget(target);
      quad.render(r);
    }
    target.scissorTest = false;
    r.setRenderTarget(prev);
    r.shadowMap.autoUpdate = shadows;
    quad.dispose(); mat.dispose(); find.dispose(); survey.dispose();
  };

  return {
    group,
    get opacity() { return cloudU.uAmount.value; },
    set opacity(v: number) { cloudU.uAmount.value = v; starU.uAmount.value = v; group.visible = v > 0.004; },
    update(t, camPos, sky, haze) {
      group.position.copy(camPos);
      starU.uTime.value = t;
      cloudU.uDrift.value = t * 0.00012;
      cloudU.uMoonCol.value.copy(sky.sunColor.value).multiplyScalar(0.62);
      cloudU.uAmb.value.copy(sky.midColor.value).lerp(sky.topColor.value, 0.3).multiplyScalar(1.45);
      cloudU.uHaze.value.copy(haze);
    },
  };
}
