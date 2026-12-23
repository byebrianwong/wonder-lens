import * as THREE from 'three';
import type { RideState } from './types';

export interface PoseDef { label: string; mult: number; }
export type Rarity = 'common' | 'rare' | 'legendary';

export interface SubjectSpec {
  id: string;
  name: string;
  /** which film they are from */
  from: string;
  group: THREE.Object3D;
  /** approximate radius for framing */
  radius: number;
  /** base points */
  base: number;
  rarity?: Rarity;
  /** shown in the field guide */
  hint?: string;
  poses?: Record<string, PoseDef>;
  /** local-space offset of the photographic centre */
  centerOffset?: THREE.Vector3;
  /** returns world-space forward direction, used for the facing bonus */
  facing?: () => THREE.Vector3;
  /** reaction when an item lands within `dist`; return true if it reacted */
  onItem?: (pos: THREE.Vector3, dist: number) => boolean;
  /** reaction to the call; return true if it reacted */
  onCall?: (dist: number) => boolean;
  update?: (dt: number, ride: RideState) => void;
  /** max distance at which a photo of it counts */
  maxDistance?: number;
  /** distance within which item / call reactions trigger */
  reactRange?: number;
  /**
   * A group spread over an area (a flock, a school, a troop). Thrown items aimed at it come down on the
   * ground among them instead of at their middle, and never hit them in mid-air.
   */
  crowd?: boolean;
  /** a thrown item that hits it directly is swallowed instead of bouncing off */
  swallows?: boolean;
  /**
   * A secret subject: it only appears when the rider does something earlier in the ride. The photo book
   * shows it as an unknown entry, with its hint hidden, until it has been photographed once.
   */
  secret?: boolean;
  /**
   * Returns true for about 1.5 s before a timed special moment that happens by itself (one the rider does
   * not cause), such as a character rising or a castle coming into view. The game shows a small sparkle
   * at the subject and plays a soft sound, so the rider knows to get the camera ready.
   */
  cue?: () => boolean;
}

const tmp = new THREE.Vector3();
/** seconds a subject ignores further thrown items after reacting to one, so a quick second throw doesn't restart its animation */
const ITEM_COOLDOWN = 1.2;

export class Subject {
  readonly id: string;
  readonly name: string;
  readonly from: string;
  readonly group: THREE.Object3D;
  readonly radius: number;
  readonly base: number;
  readonly rarity: Rarity;
  readonly hint: string;
  readonly poses: Record<string, PoseDef>;
  readonly maxDistance: number;
  readonly reactRange: number;
  readonly crowd: boolean;
  readonly swallows: boolean;
  readonly secret: boolean;
  pose = 'idle';
  poseTimer = 0;
  private centerOffset: THREE.Vector3;
  private spec: SubjectSpec;
  private itemCd = 0;
  /** last frame's screen visibility, used by the HUD to show names */
  visible = false;
  /** set by the world when the subject is active in the scene */
  active = true;

  constructor(spec: SubjectSpec) {
    this.spec = spec;
    this.id = spec.id; this.name = spec.name; this.from = spec.from; this.group = spec.group;
    this.radius = spec.radius; this.base = spec.base; this.rarity = spec.rarity ?? 'common';
    this.hint = spec.hint ?? '';
    this.poses = { idle: { label: '', mult: 1 }, ...(spec.poses ?? {}) };
    this.centerOffset = spec.centerOffset ?? new THREE.Vector3();
    this.maxDistance = spec.maxDistance ?? 220;
    this.reactRange = spec.reactRange ?? 14;
    this.crowd = spec.crowd ?? false;
    this.swallows = spec.swallows ?? false;
    this.secret = spec.secret ?? false;
  }

  /** true for a moment before a timed special moment (see SubjectSpec.cue) */
  get cueing() { return this.active && !!this.spec.cue?.(); }

  get reactsToItems() { return !!this.spec.onItem; }
  get reactsToCall() { return !!this.spec.onCall; }
  /** true when a thrown item would make it react right now */
  get itemReady() { return this.active && !!this.spec.onItem && this.itemCd <= 0; }

  center(out = new THREE.Vector3()) {
    this.group.updateWorldMatrix(true, false);
    return out.copy(this.centerOffset).applyMatrix4(this.group.matrixWorld);
  }
  /** The photographic centre dropped to the height of the group's origin: the ground a crowd stands on. */
  groundPoint(out = new THREE.Vector3()) {
    this.center(out);
    out.y = this.group.matrixWorld.elements[13];
    return out;
  }
  facing(): THREE.Vector3 | null {
    if (this.spec.facing) return this.spec.facing();
    return null;
  }
  setPose(name: string, seconds = 0) {
    if (!this.poses[name]) return;
    this.pose = name;
    this.poseTimer = seconds;
  }
  get poseMult() { return this.poses[this.pose]?.mult ?? 1; }
  get poseLabel() { return this.poses[this.pose]?.label ?? ''; }

  update(dt: number, ride: RideState) {
    if (this.poseTimer > 0) {
      this.poseTimer -= dt;
      if (this.poseTimer <= 0) { this.poseTimer = 0; this.pose = 'idle'; }
    }
    this.itemCd = Math.max(0, this.itemCd - dt);
    this.spec.update?.(dt, ride);
  }
  /** A thrown item landed at `pos`: react if it is close enough. */
  tryItem(pos: THREE.Vector3): boolean {
    if (!this.itemReady) return false;
    const d = this.center(tmp).distanceTo(pos);
    if (d > this.reactRange) return false;
    return this.reactToItem(pos, d);
  }
  /** A thrown item struck the subject in mid-air. */
  hitByItem(pos: THREE.Vector3): boolean {
    if (!this.itemReady) return false;
    return this.reactToItem(pos, 0);
  }
  private reactToItem(pos: THREE.Vector3, d: number) {
    const reacted = this.spec.onItem!(pos, d);
    if (reacted) this.itemCd = ITEM_COOLDOWN;
    return reacted;
  }
  /** Make it react as if an item had landed on it, or as if it had heard the call, however far away the player is. */
  cause(by: 'item' | 'call', pos = this.center()): boolean {
    if (!this.active) return false;
    if (by === 'call') return !!this.spec.onCall?.(0);
    return !!this.spec.onItem && this.reactToItem(pos, 0);
  }
  tryCall(from: THREE.Vector3, range: number): boolean {
    if (!this.active || !this.spec.onCall) return false;
    const d = this.center(tmp).distanceTo(from);
    if (d > range) return false;
    return this.spec.onCall(d);
  }
}
