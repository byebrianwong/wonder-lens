import * as THREE from 'three';
import { model, type Look } from '../engine/Models';

/** Every Blender model in plain colours, for /gallery.html?w=models: a row for each kit. */
const wood = 0x7a4a28, iron = 0x2a2a2c, brass = 0xd8a848;
const LOOKS: Record<string, Record<string, Look>> = {
  furniture: {
    chair_bistro: { frame: 0x9a6232, seat: 0xb8382c, trim: 0xe8d8b0 },
    table_bistro: { top: 0xeee6d6, band: brass, iron },
    stool_bar: { seat: 0x8a1a18, metal: brass },
    banquette: { leather: 0x2a5a3a, wood: 0x4a2a18, metal: brass },
    bar_front: { wood: 0x5a2416, panel: 0x6a2a18, trim: 0x7a3820, top: 0xd0c8b8, metal: brass },
    backbar_a: { wood: 0x5a2a18, back: 0x3a1a10, trim: brass, glass1: 0x1e3a22, glass2: 0x4a2410, glass3: 0xa8b8a0, glass4: 0x7a1a1a, label1: 0xf0e6cc, label2: 0xd8a848, cap1: 0x8a1a1a, cap2: 0x1a1a1a },
    cup: { china: 0xf4efe4, coffee: 0x3a1c0c, metal: 0xc8c4bc },
    wine: { glass: 0x1e3a22, label: 0xf0e6cc, cap: 0x8a1a1a, wine: 0x5a0a14, clear: 0xd8e0dc },
    palm_pot: { pot: 0xb06a3a, earth: 0x3a2418, stem: 0x5a7a34, leaf: 0x3f7a34 },
    coat_stand: { wood },
    globe_lamp: { metal: brass, globe: 0xfff0c8 },
  },
};

/** One kit in rows; `far` shows the simple versions. */
export function modelRow(kit: string, far = 0) {
  const g = new THREE.Group();
  const box = new THREE.Box3();
  let x = 0, z = 0;
  for (const [name, look] of Object.entries(LOOKS[kit])) {
    const m = model(name, look, 1, { far, receiveShadow: true });
    box.setFromObject(m);
    if (box.isEmpty()) continue;
    m.position.set(x - box.min.x, name === 'globe_lamp' ? 1.3 : 0, z);
    x += box.max.x - box.min.x + 0.25;
    g.add(m);
    if (x > 5.2) { x = 0; z += 1.9; }
  }
  g.children.forEach((c) => { c.position.x -= 2.6; });
  return g;
}
export const MODEL_KITS = Object.keys(LOOKS);
