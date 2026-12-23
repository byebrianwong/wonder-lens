import { starsFor, type PhotoResult } from './Photo';
import type { Subject } from './Subject';

/*
 * Chain reactions: a character that reacts to a thrown item sets off another, which sets off the next.
 *
 * A world lists its chains (BuiltWorld.chains). Each is a small web of links from one subject to another, not
 * a fixed order, so where the item lands decides how the chain runs and how long it gets: near the start of
 * the web it runs through everyone, further in it is shorter. Only thrown items start or join a chain; the
 * call makes everyone near react at the same moment, which is no chain.
 *
 * While a chain runs, and for HOLD seconds after its last link, a photo with any of its characters in it
 * earns a bonus that grows with the links so far. So the player chooses between an early photo and waiting
 * for a longer chain.
 */

/** One way a reaction passes from one subject to another. */
export interface ChainLink {
  from: Subject;
  to: Subject;
  /**
   * Called when `from` has reacted. Starts whatever carries the reaction over (sprites running, petals on the
   * wind) and returns the seconds until `to` reacts, or null if it cannot get there now.
   */
  lead: () => number | null;
  /** Make `to` react. Returns false if it cannot; the chain then stops along this link. */
  react: () => boolean;
}

export interface Chain {
  id: string;
  /** shown in the HUD while it runs, and in the album */
  name: string;
  /** which film it is from */
  from: string;
  /** how to set it off, shown in the album until the player has done it */
  hint: string;
  links: ChainLink[];
}

/** A chain as it is running now. */
export interface LiveChain {
  chain: Chain;
  /** the subjects that have reacted, in order */
  members: Subject[];
  /** how many it can reach from here, counting those that have reacted */
  of: number;
  /** seconds left to take a photo of it; it only runs down when no further link is on its way */
  left: number;
}

/** What a photo of a running chain earned. */
export interface ChainHit { id: string; name: string; links: number; bonus: number; }

/** seconds a chain stays on after its last link, so there is time to photograph it */
export const HOLD = 3.5;

const BONUS = [0, 0, 300, 700, 1200, 1800];
/** Points for a photo of a chain with this many characters in it. One character is no chain. */
export const chainBonus = (links: number) => BONUS[Math.min(links, BONUS.length - 1)];

/** Every subject in a chain, in the order its links name them. */
export function chainSubjects(chain: Chain): Subject[] {
  const set = new Set<Subject>();
  for (const l of chain.links) { set.add(l.from); set.add(l.to); }
  return [...set];
}

export class ChainRunner {
  live: LiveChain | null = null;
  /** the longest each chain has got this ride, by chain id */
  readonly longest = new Map<string, number>();
  private chains: readonly Chain[];
  private pending: Array<{ link: ChainLink; t: number }> = [];
  /** links that could not be followed this time */
  private dead = new Set<ChainLink>();

  constructor(chains: readonly Chain[]) { this.chains = chains; }

  /** The subjects about to join, for the HUD to point at. */
  get next(): Subject[] { return this.pending.map((p) => p.link.to); }

  /** A thrown item made these subjects react: join them to the running chain, or start the longest one they can. */
  hit(reacted: readonly Subject[]) {
    if (this.live) {
      const mine = new Set(chainSubjects(this.live.chain));
      const joining = reacted.filter((s) => mine.has(s));
      for (const s of joining) this.join(s);
      if (joining.length || this.pending.length) return;
    }
    let best: { chain: Chain; s: Subject; n: number } | null = null;
    for (const chain of this.chains) for (const s of reacted) {
      const n = this.reach(chain, [s]).size;
      if (n >= 2 && n > (best?.n ?? 0)) best = { chain, s, n };
    }
    if (!best) return;
    this.dead.clear();
    this.pending.length = 0;
    this.live = { chain: best.chain, members: [], of: best.n, left: HOLD };
    const mine = new Set(chainSubjects(best.chain));
    this.join(best.s);
    for (const s of reacted) if (mine.has(s)) this.join(s);
  }

  /** Run the chain on. Returns the subjects that joined it this frame. */
  update(dt: number): Subject[] {
    const live = this.live;
    if (!live) return [];
    const joined: Subject[] = [];
    for (const p of this.pending) p.t -= dt;
    for (const p of this.pending.filter((x) => x.t <= 0)) {
      this.pending.splice(this.pending.indexOf(p), 1);
      const to = p.link.to;
      if (live.members.includes(to)) continue;
      if (to.active && p.link.react()) { this.join(to); joined.push(to); }
      else this.dead.add(p.link);
    }
    live.of = this.reach(live.chain, live.members).size;
    if (!this.pending.length && (live.left -= dt) <= 0) this.live = null;
    return joined;
  }

  private join(s: Subject) {
    const live = this.live!;
    if (live.members.includes(s)) return;
    live.members.push(s);
    live.left = HOLD;
    this.pending = this.pending.filter((p) => p.link.to !== s);
    const id = live.chain.id, n = live.members.length;
    if (n >= 2 && n > (this.longest.get(id) ?? 0)) this.longest.set(id, n);
    for (const link of live.chain.links) {
      const to = link.to;
      if (link.from !== s || !to.active || live.members.includes(to) || this.pending.some((p) => p.link.to === to)) continue;
      const t = link.lead();
      if (t === null) this.dead.add(link);
      else this.pending.push({ link, t });
    }
    live.of = this.reach(live.chain, live.members).size;
  }

  /** Everyone a chain could run through from these subjects, counting only those in the scene now. */
  private reach(chain: Chain, from: readonly Subject[]) {
    const seen = new Set(from.filter((s) => chain.links.some((l) => l.from === s || l.to === s)));
    const running = this.live?.chain === chain;
    for (let grew = true; grew;) {
      grew = false;
      for (const l of chain.links) {
        if (!seen.has(l.from) || seen.has(l.to) || !l.to.active || (running && this.dead.has(l))) continue;
        seen.add(l.to); grew = true;
      }
    }
    return seen;
  }
}

/** Give a photo the running chain's bonus, if the chain has two links or more and any of its characters is in the photo. */
export function applyChain(photo: PhotoResult, live: LiveChain | null) {
  const links = live?.members.length ?? 0;
  if (!live || links < 2 || !photo.shots.some((s) => live.members.includes(s.subject))) return photo;
  const bonus = chainBonus(links);
  photo.chain = { id: live.chain.id, name: live.chain.name, links, bonus };
  photo.total += bonus;
  photo.bonuses.unshift(`Chain ×${links}`);
  photo.stars = Math.max(photo.stars, starsFor(photo.total, photo.primary!.subject.base));
  return photo;
}
