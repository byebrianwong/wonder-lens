import * as THREE from 'three';
import type { Placement } from './Builders';
import { placeModel, type ModelOpts } from './Models';

export interface RockOpts extends ModelOpts {
  /** the shapes to pick from, in turn; tall ones are taken where a placement's `tall` is above 1.15 */
  kinds?: string[];
  tallKinds?: string[];
  /** colour of the snow lying on the tops; needs the `_snow` shapes */
  snow?: THREE.ColorRepresentation;
}

/**
 * Boulders from the `land` kit, a different shape for each neighbour. A shape is about 1.2 across at scale 1 and sits
 * on the ground. With `snow`, the same shapes come with a cap of snow.
 */
export function placeRocks(at: Array<Placement & { tall?: number }>, color: THREE.ColorRepresentation, o: RockOpts = {}) {
  const { kinds = ['boulder_a', 'boulder_b', 'boulder_c', 'slab_a'], tallKinds = ['crag_a', 'boulder_c'], snow, ...opts } = o;
  const g = new THREE.Group();
  const by = new Map<string, Placement[]>();
  at.forEach((p, i) => {
    const from = (p.tall ?? 1) > 1.15 ? tallKinds : kinds;
    const k = from[i % from.length];
    by.set(k, [...(by.get(k) ?? []), p]);
  });
  for (const [k, list] of by) g.add(placeModel(snow === undefined ? k : `${k}_snow`, snow === undefined ? { rock: color } : { rock: color, snow }, list, { rim: 0.15, receiveShadow: true, ...opts }));
  return g;
}
