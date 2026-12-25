import * as THREE from 'three';
import { ABURAYA_LOOK } from '../worlds/ghibli/bathhouse';
import { HAKU_LOOK } from '../worlds/ghibli/haku';
import { MASK_LOOK, RADISH_LOOK } from '../worlds/ghibli/spirits';
import { ROBOT_LOOK } from '../worlds/dream/laputa/robot';
import { ROOM_LOOK } from '../worlds/dream/howl/room';
import { WORKS } from '../worlds/dream/howl/castle';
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
  cafe: {
    coffee_machine: { body: 0x8a1c18, metal: 0xc8c4bc, trim: brass, dark: 0x1c1a18, wood, china: 0xf4efe4 },
    counter_case: { wood: 0x6a3420, trim: 0x8a4a2c, top: 0xe0d6c4, metal: brass, china: 0xf4efe4, crust: 0xc8843a, fruit: 0xb01828 },
    cafe_window: { wood, trim: 0x9a6232 },
    beam: { wood, metal: brass },
  },
  room: {
    bookcase: { wood: 0x6a3c24, back: 0x4a2a18, trim: 0x86502e, book1: 0x7a2420, book2: 0x2f5a44, book3: 0xb88a48, book4: 0x34466a, gilt: brass, jar: 0x3a7a80 },
    tv_set: { wood: 0x6a3c24, panel: 0x86502e, metal: 0xc8c4bc, dark: 0x1c1a18 },
    quilt: { cloth: 0xb83028, sheet: 0xf4ead8 },
    window_leaf: { paint: 0xf4ead8, metal: brass },
    curtain_pole: { metal: brass },
  },
  home: {
    wardrobe: { wood: 0x7a4428, trim: 0x945832, panel: 0x86502e, metal: brass },
    dresser: { wood: 0x7a4428, panel: 0x945832, top: 0x5e3420, metal: brass, glass: 0xc8d0cc },
    nightstand: { wood: 0x7a4428, panel: 0x945832, top: 0x5e3420, metal: brass },
    bed_iron: { iron, metal: brass, sheet: 0xf0e6d4, pillow: 0xf8f2e4 },
    armchair: { cloth: 0x3f6a4a, seat: 0x4c7a56, trim: brass, wood },
    sofa: { cloth: 0x9a2a28, seat: 0xb03632, trim: brass, wood },
    radiator: { iron: 0xe8dcc0, metal: brass },
    vase: { vase: 0x2f6a7a, stem: 0x4a7a34, bloom1: 0xe8405a, bloom2: 0xf6d050, bloom3: 0xf4f0f0, heart: 0xe8a830 },
    table_lamp: { base: 0x2f6a5a, shade: 0xf0dcb0, lining: 0xfff4d8, trim: brass },
    skirting: { wood }, cornice: { plaster: 0xf0e6d4 },
  },
  street: {
    lamp_post: { iron: 0x24382e, glass: 0xffe8b0 },
    bollard: { iron: 0x4a3226 },
    bench_park: { wood: 0x8a6238, iron: 0x24382e },
    crate: { wood: 0xb88a54, trim: 0x9a6e40 },
    barrel: { wood: 0x9a6a3a, iron: 0x3a3a3c },
    luggage: { leather: 0x8a4a24, cloth: 0x4a6a5a, leather2: 0xb8864a, trim: 0x5a3018, metal: brass },
    trolley: { wood: 0x8a6238, iron: 0x2a3a34, metal: brass, leather: 0x8a4a24, cloth: 0x7a2a2a, leather2: 0xb8864a, trim: 0x5a3018 },
    tub_tree: { wood: 0x3a6a4a, trim: 0x2e5a3c, earth: 0x3a2418, stem: 0x6a4a30, leaf: 0x4a8a3a },
    bucket_flowers: { metal: 0xa8b0b4, stem: 0x4a7a34, bloom: 0xe8405a },
  },
  roofs: {
    chimney_wall: { wall: 0xd8c4a0, brick: 0xa85a3c, cap: 0xe8dcc4, pot: 0xc06a40, metal: 0x6a7476 },
    chimney_small: { brick: 0xa85a3c, cap: 0xe8dcc4, pot: 0xc06a40, metal: 0x6a7476 },
    dormer: { zinc: 0x9aa6aa, frame: 0xf2e6cc, glass: 0xffc870, iron },
    skylight: { zinc: 0x9aa6aa, glass: 0xffc870 },
    roof_vents: { metal: 0x8a9496 },
    aerial: { metal: 0x3a3c3e },
    terrace: { wood: 0x9a6a44, iron, paint: 0x2f5a4a, pot: 0xb86a44, leaf: 0x4a7a3a, bloom: 0xd8323a },
    car: { paint: 0xc8302a, glass: 0x2a3438, metal: 0xc8ccd0, dark: 0x1c1c1e },
  },
  land: {
    ...Object.fromEntries(['boulder_a', 'boulder_b', 'boulder_c', 'slab_a', 'crag_a'].map((n) => [n, { rock: 0xa89a88 }])),
    ...Object.fromEntries(['saguaro_a', 'saguaro_b', 'saguaro_c', 'barrel_cactus'].map((n) => [n, { green: 0x4a8a5a, flower: 0xf8e8c0 }])),
    ...Object.fromEntries(['boulder_a_snow', 'boulder_b_snow', 'boulder_c_snow', 'crag_a_snow'].map((n) => [n, { rock: 0x9890ae, snow: 0xf8f6fc }])),
    log: { bark: 0x7a5a40, cut: 0xd8b488 },
  },
  castle: Object.fromEntries(['hull', 'top', 'thigh', 'shin', 'foot'].map((n) => [`castle_${n}`, { ...WORKS, glow: 0xffc870 }])),
  spirits: { noface_cloak: { cloak: 0x15161f }, noface_mask: MASK_LOOK, noface_arm: { arm: 0x15161e, hand: 0x2e2e3a }, radish_body: RADISH_LOOK, radish_arm: RADISH_LOOK },
  robot: Object.fromEntries(['body', 'head', 'upper', 'fore', 'palm', 'finger', 'fingertip', 'thigh', 'shin', 'foot', 'moss', 'moss_small', 'nest'].map((n) => [`robot_${n}`, ROBOT_LOOK])),
  howl: { howl_room: { ...ROOM_LOOK, glow: 0xffc870 }, howl_door: ROOM_LOOK },
  aburaya: Object.fromEntries(['roofs', 'timber', 'porch', 'lamp', 'tubs'].map((n) => [`aburaya_${n}`, ABURAYA_LOOK])),
  haku: { haku_head: HAKU_LOOK, haku_leg: HAKU_LOOK, haku_shin: HAKU_LOOK },
  totoro: Object.fromEntries(['body', 'arm', 'foot', 'ear'].flatMap((n) => [`totoro_${n}`, `totoro_${n}_small`]).map((n) => [n, { fur: 0x8b9098, belly: 0xeae5d6, mark: 0x64686e, claw: 0xf2efe6, nose: 0x23242b }])),
  catbus: Object.fromEntries(['body', 'head', 'whiskers', 'teeth', 'teeth_low', 'ear', 'eye', 'leg', 'tail', 'mouse', 'sign'].map((n) => [`catbus_${n}`, {
    fur: 0xe09a3c, stripe: 0x8a4a1c, under: 0xa8622a, cream: 0xf2dcae, inner: 0xe8b48c, dark: 0x3a2216, whisker: 0x3a2a20, nose: 0x8a3a2c, mouth: 0x5a1418, tooth: 0xf6f0dc,
    seat: 0xd98a3a, mouse: 0x9c9890, pink: 0xe0a49a, wood, trim: 0x8a5c36, tin: 0x4a3a34, metal: brass, glow: 0xfff0a0, amber: 0xf0a020, pupil: 0x1a1008, shine: 0xffffff, lamp: 0xff5a4a,
  }])),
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
