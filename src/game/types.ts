import * as THREE from 'three';
import type { AmbienceProfile, AudioEngine, EnvLevels } from '../engine/Audio';
import type { Sky } from '../engine/Sky';
import type { Subject } from './Subject';
import type { Chain } from './Chains';
import type { Kit } from '../engine/Models';

export interface RideState {
  /** progress 0..1 along the path */
  u: number;
  /** distance travelled */
  s: number;
  /** current speed multiplier relative to base */
  speedMult: number;
  position: THREE.Vector3;
  tangent: THREE.Vector3;
  /** seconds since the ride started */
  time: number;
}

export interface LightingState {
  skyTop: THREE.Color;
  skyMid: THREE.Color;
  skyBottom: THREE.Color;
  fog: THREE.Color;
  fogDensity: number;
  sunDir: THREE.Vector3;
  sunColor: THREE.Color;
  sunIntensity: number;
  hemiSky: THREE.Color;
  hemiGround: THREE.Color;
  hemiIntensity: number;
  stars: number;
  moon: number;
  exposure: number;
  bloom: number;
  saturation: number;
  tint: THREE.Color;
  sunGlow: number;
  sunSize: number;
  horizonHeight: number;
  /** strength of drifting cloud shadows on the ground, 0..1 */
  cloudShadow: number;
  /** contact shading, 0..1 (see engine/Atmosphere.ts; it and the three below are off at 0) */
  ao: number;
  /** thickness of the mist lying on the ground (about 0.004 thin, 0.02 thick) and the height it thins over */
  mist: number;
  mistTop: number;
  /** how much of the scene's volumetric cloud layer is there, 0..1 */
  cloudLayer: number;
  /** 1 scales the film grain with the brightness, so dark pictures stay clean */
  fineGrain: number;
  /** extra contrast round mid grey, 0..1 */
  contrast: number;
}

export interface WorldContext {
  audio: AudioEngine;
  camera: THREE.PerspectiveCamera;
  /** true when running the low-detail profile */
  lowDetail: boolean;
  /**
   * Optional, set only by Storybook's ride views: the index of the caption the view will be parked just after.
   * A large world may skip building the parts of the ride far from it, so the view loads faster. The game
   * never sets it.
   */
  focusCaption?: number;
}

export interface BuiltWorld {
  scene: THREE.Scene;
  curve: THREE.CatmullRomCurve3;
  /** base speed in units per second */
  speed: number;
  vehicle: THREE.Group;
  cameraAnchor: THREE.Object3D;
  subjects: Subject[];
  /** large meshes that can hide a subject from the camera */
  occluders: THREE.Object3D[];
  sky: Sky;
  sun: THREE.DirectionalLight;
  hemi: THREE.HemisphereLight;
  lighting(u: number, out: LightingState): void;
  env(u: number): Partial<EnvLevels>;
  ambience: AmbienceProfile;
  /** ground height under a point, used for thrown items */
  groundHeight(x: number, z: number): number;
  /** water level or -Infinity */
  waterLevel: number;
  /** Optional: how much of the mist, cloud and contact shading to show (1 = all), for a world that washes the screen out. */
  readonly airFade?: number;
  /** Optional: contact shading fades out nearer to the eye than this many metres (the rider's own vehicle). */
  readonly aoNear?: number;
  /** Optional: where the volumetric cloud layer lies, for lighting keys that set `cloudLayer`. */
  cloudLayer?: import('../engine/Atmosphere').CloudLayer;
  makeProjectile(): THREE.Object3D;
  update(dt: number, ride: RideState): void;
  onItemLand(pos: THREE.Vector3): void;
  onCall(pos: THREE.Vector3, ride: RideState): void;
  /** text shown at story beats: [u, text] */
  captions: Array<[number, string]>;
  /**
   * Optional: when the rider turns to look behind, the camera leans out over the side by `out` units and
   * rises by `up`, so the vehicle hides less of the view. The lean starts once the turn passes `from`
   * radians (default 1.4) and is full at the turn limit.
   */
  lookBackLean?: { out: number; up: number; from?: number };
  /**
   * Optional: a speed multiplier along the ride (u in 0..1), on top of `speed` and the rider's own faster or
   * slower. Below 1 the ride lingers (a small room, a character worth watching); above 1 it rushes (a flight).
   * Keep it between about 0.4 and 1.6, and change it gently: the ride eases towards it, but a sudden step
   * still reads as a jolt.
   */
  speedAt?(u: number): number;
  /**
   * Optional: how loud the vehicle's own sound is along the ride (0..1, default 1), for a world whose rider
   * changes vehicle (the train's clatter stops while the rider is on a toboggan).
   */
  vehicleAt?(u: number): number;
  /**
   * Optional: famous shots from the films. A photo that matches one gets a "Film still" bonus, and the
   * photo book lists each still with a hint until it has been matched.
   */
  filmStills?: FilmStill[];
  /** Optional: how its characters set each other off when one reacts to a thrown item (see Chains.ts). */
  chains?: Chain[];
  dispose(): void;
}

/**
 * A famous frame from a film that the rider can recreate. A photo matches when every listed subject is in
 * it and every optional condition holds. The first subject in `subjects` is the main one.
 */
export interface FilmStill {
  id: string;
  /** the still's name, shown as the bonus and in the photo book, for example 'The Catbus arrives' */
  name: string;
  /** the film it is from */
  from: string;
  /** where and when to look, shown in the photo book until the still is matched */
  hint: string;
  /** points added to the photo when it matches */
  bonus: number;
  /** ids of subjects that must all be in the photo */
  subjects: string[];
  /** the pose the main subject must be in */
  pose?: string;
  /** range of the main subject's size in the frame, as a share of the frame height (SubjectShot.size) */
  size?: [number, number];
  /** stretch of the ride (u, 0..1) the photo must be taken in */
  u?: [number, number];
  /** any further test, for example that the camera looks up at the subject */
  test?: (photo: import('./Photo').PhotoResult, camera: THREE.PerspectiveCamera) => boolean;
}

export interface WorldDef {
  id: string;
  title: string;
  subtitle: string;
  /** one sentence for the home screen */
  blurb: string;
  vehicleName: string;
  itemName: string;
  callName: string;
  callKind: 'ocarina' | 'whistle' | 'accordion';
  accent: string;
  accent2: string;
  /** camera field of view default */
  fov: number;
  /**
   * Optional: a character from the world who asks for three photos before each ride. The requests are
   * shown on the loading card, in the HUD during the ride and in the album afterwards.
   */
  requester?: Requester;
  /**
   * The still of the world on the home screen (see src/worlds/index.ts). `focus` is the subject's place
   * across the picture, as a CSS object-position: a narrow window crops the picture around it.
   */
  cover?: { src: string; focus: string };
  /** Blender model kits the world uses (src/engine/Models.ts); load them before calling `build` */
  models?: readonly Kit[];
  /** rooms with light baked in Blender (src/engine/Baked.ts); load them before calling `build` */
  bakes?: readonly string[];
  build(ctx: WorldContext): BuiltWorld;
}

/** A character who asks the rider for photos (see WorldDef.requester). */
export interface Requester {
  /** the character's name, for example 'Granny' */
  name: string;
  /** one line in the character's voice, shown above the requests */
  greeting: string;
}
