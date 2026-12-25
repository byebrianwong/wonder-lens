import * as THREE from 'three';

/*
 * Rooms whose light is worked out ahead of time in Blender (scripts/bake/) and stored as two small pictures in
 * src/bakes/: `<room>.light.webp`, the light that reaches every wall, floor and ceiling (lamps, sky, and what bounces
 * between surfaces), and `<room>.room.webp`, a view all round from the middle of the room, which polished things reflect.
 *
 * The sun itself is left out of the light picture. It stays a live light, so it still casts the moped's and the
 * characters' shadows. The hemisphere light and the lamps' point lights are switched off on baked materials, because the
 * picture already holds them.
 *
 * Load the pictures before building the world (`WorldDef.bakes`). Without them the materials fall back to the live lights.
 */

const FILES = import.meta.glob<string>('../bakes/*.webp', { query: '?url', import: 'default', eager: true });
/** brightest value each picture can hold (LIGHT_MAX and ROOM_MAX in scripts/bake/bake.py) */
const LIGHT_MAX = 6, ROOM_MAX = 4;
/** width and height of the light picture, and how many of its pixels cover one unit of wall */
export const LIGHT_SIZE = 1024;
const DENSITY = 11;

export interface Bake {
  light: THREE.Texture; room: THREE.Texture;
  /** the light of one lamp on its own (`<room>.lamp.webp`), for a lamp that can be switched off */
  lamp?: THREE.Texture;
  /** how bright that lamp is now, 0..1 */
  lampOn: { value: number };
}
const bakes = new Map<string, Bake>();
const loading = new Map<string, Promise<void>>();

/** Fetch the light pictures of some rooms. Rooms already here cost nothing; one that fails is left to the live lights. */
export async function loadBakes(names: readonly string[] = []) {
  await Promise.all(names.map((n) => {
    let p = loading.get(n);
    if (!p) {
      p = read(n).catch((e) => { loading.delete(n); console.warn(`[bakes] ${n} did not load`, e); });
      loading.set(n, p);
    }
    return p;
  }));
}
export const bake = (name: string) => bakes.get(name);

async function read(name: string) {
  const get = async (kind: string) => {
    const url = FILES[`../bakes/${name}.${kind}.webp`];
    if (!url) throw new Error(`no ${name}.${kind}.webp`);
    return new THREE.TextureLoader().loadAsync(url);
  };
  const [light, room] = await Promise.all([get('light'), get('room')]);
  const lamp = FILES[`../bakes/${name}.lamp.webp`] ? await get('lamp') : undefined;
  room.colorSpace = THREE.SRGBColorSpace;
  for (const t of [light, lamp]) {
    if (!t) continue;
    t.colorSpace = THREE.SRGBColorSpace;
    t.channel = 1;
    t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; // (its patches lie side by side, and would bleed)
  }
  room.mapping = THREE.EquirectangularReflectionMapping;
  bakes.set(name, { light, room, lamp, lampOn: { value: 1 } });
}

/** The room a picture was taken in: reflections are shifted as if they came from its walls. */
export interface RoomBox { min: THREE.Vector3; max: THREE.Vector3; eye: THREE.Vector3 }

export interface BakedOpts extends THREE.MeshStandardMaterialParameters {
  /** the surface has its own patch in the light picture (see `layLight`); otherwise it is lit by the view all round */
  patch?: boolean;
  /** how much stronger than the world's sun the sun is in here (as it was for the light picture) */
  sun?: number;
  /** how much of the sun shines back off the surface, 0..1; turn it down where the sun is low and ahead, or it dazzles */
  glint?: number;
  /** wood grain laid on by world position, for models without texture coordinates */
  grain?: THREE.Texture;
}

/** A material lit by a room's pictures and the live sun. */
export function bakedMaterial(name: string, box: RoomBox, o: BakedOpts) {
  const { patch = false, sun = 1, glint = 1, grain, ...rest } = o;
  const b = bakes.get(name);
  const m = new THREE.MeshStandardMaterial(rest);
  m.userData.baked = patch ? name : undefined;
  if (b) {
    m.envMap = b.room;
    m.envMapIntensity = ROOM_MAX * (rest.envMapIntensity ?? 1);
    if (patch) { m.lightMap = b.light; m.lightMapIntensity = LIGHT_MAX * (rest.lightMapIntensity ?? 1); }
  }
  m.onBeforeCompile = (sh) => {
    let f = sh.fragmentShader;
    if (b) {
      Object.assign(sh.uniforms, { roomMin: { value: box.min }, roomMax: { value: box.max }, roomEye: { value: box.eye }, sunGain: { value: sun }, sunGlint: { value: glint } });
      f = f.replace('#include <envmap_physical_pars_fragment>', `uniform vec3 roomMin; uniform vec3 roomMax; uniform vec3 roomEye; uniform float sunGain; uniform float sunGlint;\n${THREE.ShaderChunk.envmap_physical_pars_fragment.replace(
        'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );', /* glsl */ `
          reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );
          {
            // where the reflected ray meets the room's walls, seen from where the picture was taken
            vec3 at = clamp( cameraPosition - ( vec4( vViewPosition, 0.0 ) * viewMatrix ).xyz, roomMin + 0.02, roomMax - 0.02 );
            vec3 far = max( ( roomMax - at ) / reflectVec, ( roomMin - at ) / reflectVec );
            reflectVec = normalize( at + reflectVec * min( min( far.x, far.y ), far.z ) - roomEye );
          }`)}`)
        .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin
          .replace('#if ( NUM_POINT_LIGHTS > 0 ) && defined( RE_Direct )', '#if 0')
          .replace('#if ( NUM_HEMI_LIGHTS > 0 )', '#if 0')
          .replace('getDirectionalLightInfo( directionalLight, directLight );', 'getDirectionalLightInfo( directionalLight, directLight ); directLight.color *= sunGain;'));
      f = f.replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directSpecular *= sunGlint;');
      const lamp = patch && b.lamp;
      if (lamp) {
        Object.assign(sh.uniforms, { lampMap: { value: lamp }, lampOn: b.lampOn });
        f = f.replace('#include <common>', '#include <common>\nuniform sampler2D lampMap; uniform float lampOn;');
      }
      if (patch) f = f.replace('#include <lights_fragment_maps>', /* glsl */ `
        #include <lights_fragment_maps>
        iblIrradiance = vec3( 0.0 );
        ${lamp ? `irradiance += texture2D( lampMap, vLightMapUv ).rgb * ${LIGHT_MAX.toFixed(1)} * lampOn;` : ''}
        // corners the light does not reach do not shine either
        radiance *= smoothstep( 0.0, 1.1, dot( irradiance, vec3( 0.333 ) ) );`);
    }
    if (grain) {
      sh.uniforms.grainMap = { value: grain };
      f = f.replace('#include <common>', '#include <common>\nuniform sampler2D grainMap;')
        .replace('#include <roughnessmap_fragment>', /* glsl */ `
          #include <roughnessmap_fragment>
          {
            vec3 gp = cameraPosition - ( vec4( vViewPosition, 0.0 ) * viewMatrix ).xyz;
            vec3 gn = abs( ( vec4( normalize( vNormal ), 0.0 ) * viewMatrix ).xyz );
            vec2 guv = gn.y > 0.7 ? gp.xz : vec2( gn.x > gn.z ? gp.z : gp.x, gp.y );
            float gv = texture2D( grainMap, guv * vec2( 0.9, 0.35 ) ).g;
            diffuseColor.rgb *= 0.55 + 0.9 * gv;
            roughnessFactor = clamp( roughnessFactor + ( 0.5 - gv ) * 0.35, 0.08, 1.0 );
          }`);
    }
    sh.fragmentShader = f;
  };
  const key = `baked${b ? 1 : 0}${patch ? 1 : 0}${grain ? 1 : 0}${patch && b?.lamp ? 1 : 0}`;
  m.customProgramCacheKey = () => key;
  return m;
}

/**
 * Give every flat face of some boxes (and flat shapes, which face +z) that looks into a room its own patch of the
 * light picture (texture coordinates `uv1`). Faces that look elsewhere take the `outside` material. The same boxes in the same order always get the same
 * patches, so the picture made by scripts/bake/ fits; if a room's walls change, bake it again.
 */
export function layLight(boxes: Array<THREE.Mesh<THREE.BoxGeometry | THREE.ShapeGeometry, THREE.Material>>, room: RoomBox, outside: (m: THREE.Material) => THREE.Material) {
  /** `at` says where each of the face's vertices is on it, 0..1 from its lower left */
  const faces: Array<{ w: number; h: number; uv: THREE.BufferAttribute; first: number; at: Array<[number, number]> }> = [];
  const corners: Array<[number, number]> = [[0, 1], [1, 1], [0, 0], [1, 0]];
  const p = new THREE.Vector3(), n = new THREE.Vector3();
  const grown = new THREE.Box3(room.min, room.max).expandByScalar(0.35);
  for (const mesh of boxes) {
    const pos = mesh.geometry.attributes.position, nor = mesh.geometry.attributes.normal;
    const uv = new THREE.BufferAttribute(new Float32Array(pos.count * 2), 2);
    mesh.geometry.setAttribute('uv1', uv);
    if (mesh.geometry.type === 'ShapeGeometry') {
      mesh.geometry.computeBoundingBox();
      const { min, max } = mesh.geometry.boundingBox!, w = max.x - min.x, h = max.y - min.y;
      faces.push({ w, h, uv, first: 0, at: Array.from({ length: pos.count }, (_, i) => [(pos.getX(i) - min.x) / w, (pos.getY(i) - min.y) / h]) });
      continue;
    }
    const { width: w, height: h, depth: d } = (mesh.geometry as THREE.BoxGeometry).parameters;
    const inner = mesh.material, outer = outside(inner);
    const sizes = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
    // each face of a BoxGeometry is four vertices of its own: top left, top right, bottom left, bottom right
    (mesh as THREE.Mesh).material = sizes.map(([fw, fh], i) => {
      p.set(0, 0, 0);
      for (let k = 0; k < 4; k++) p.add(n.fromBufferAttribute(pos, i * 4 + k));
      p.multiplyScalar(0.25).add(mesh.position).addScaledVector(n.fromBufferAttribute(nor, i * 4), 0.3);
      if (!grown.containsPoint(p)) return outer;
      faces.push({ w: fw, h: fh, uv, first: i * 4, at: corners });
      return inner;
    });
  }
  // rows of patches, tallest first, each with a border of two pixels
  const sized = faces.map((f, i) => {
    const turn = f.h > f.w;
    return { ...f, i, turn, pw: Math.max(2, Math.ceil((turn ? f.h : f.w) * DENSITY)), ph: Math.max(2, Math.ceil((turn ? f.w : f.h) * DENSITY)) };
  }).sort((a, b) => b.ph - a.ph || b.pw - a.pw || a.i - b.i);
  let x = 0, y = 0, row = 0;
  for (const f of sized) {
    if (x + f.pw + 4 > LIGHT_SIZE) { x = 0; y += row; row = 0; }
    if (y + f.ph + 4 > LIGHT_SIZE) { console.warn('[bakes] the light picture is full'); break; }
    row = Math.max(row, f.ph + 4);
    f.at.forEach(([u, v], k) => f.uv.setXY(f.first + k, (x + 2 + (f.turn ? v : u) * f.pw) / LIGHT_SIZE, (y + 2 + (f.turn ? u : v) * f.ph) / LIGHT_SIZE));
    x += f.pw + 4;
  }
}
