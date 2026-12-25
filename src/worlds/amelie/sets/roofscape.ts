import * as THREE from 'three';
import { Painter } from '../../../engine/Paint';
import { Rng, TAU } from '../../../engine/math';
import { css, zinc } from '../textures';

/*
 * Surfaces of the city seen from above: zinc that reflects the sunset, streets with pavements and pools of lamplight,
 * and the bare end walls of houses with their patched plaster and faded painted advertisements.
 */

/** The evening sky as polished things see it: blue-grey overhead, peach at the horizon, bright round the sun. */
function eveningSky() {
  const W = 256, H = 128;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d')!;
  const v = g.createLinearGradient(0, 0, 0, H);
  v.addColorStop(0, '#7f9cae'); v.addColorStop(0.3, '#b7a6a8'); v.addColorStop(0.46, '#f2b488'); v.addColorStop(0.5, '#ffc890');
  v.addColorStop(0.53, '#6a5248'); v.addColorStop(1, '#3a302e');
  g.fillStyle = v; g.fillRect(0, 0, W, H);
  // the sun stands low, ahead and to the right (the direction in the world's lighting keys)
  const sx = (Math.atan2(-0.88, 0.45) / TAU + 0.5) * W, sy = H * 0.46;
  const r = g.createRadialGradient(sx, sy, 2, sx, sy, 60);
  r.addColorStop(0, 'rgba(255,244,214,1)'); r.addColorStop(0.2, 'rgba(255,214,150,0.8)'); r.addColorStop(1, 'rgba(255,190,130,0)');
  g.fillStyle = r; g.fillRect(0, 0, W, H * 0.52);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.mapping = THREE.EquirectangularReflectionMapping;
  return t;
}

let zincCache: THREE.MeshStandardMaterial | undefined;
/** Zinc sheet with standing seams that catches the light of the evening sky. */
export function sunsetZinc() {
  const map = zinc(23);
  zincCache ??= new THREE.MeshStandardMaterial({ map, bumpMap: map, bumpScale: 2.5, color: 0xe4ecf2, metalness: 0.55, roughness: 0.42, envMap: eveningSky(), envMapIntensity: 1.25 });
  return zincCache;
}

/** Size of one tile of streets: a street every 68 units across the ride and every 75 along it, as the city grid leaves them. */
const TILE_X = 68, TILE_Z = 75;

/** Streets, pavements and courtyards under the roofs, with the light of the lamps on them. */
export function cityGround(y: number) {
  const W = 1024, H = 1024, sx = W / TILE_X, sz = H / TILE_Z;
  const p = new Painter(W, H, 401).fill('#8a7666'), e = new Painter(W, H, 1).fill('#000');
  const g = p.g, eg = e.g, rng = p.rng;
  // courtyards: setts, a few planted beds
  for (let i = 0; i < 1500; i++) { g.fillStyle = css(0x8a7666, rng.range(0.82, 1.12)); g.fillRect(rng.range(0, W), rng.range(0, H), rng.range(8, 26), rng.range(6, 16)); }
  for (let i = 0; i < 12; i++) { g.fillStyle = rng.pick(['#5a7038', '#66803e']); g.fillRect(rng.range(200, 860), rng.range(200, 860), rng.range(30, 90), rng.range(30, 80)); }
  // the streets run through the middle of the tile
  const cx = W / 2, cz = H / 2, pave = 6.8, road = 4.7;
  const cross = (half: number, color: string) => { g.fillStyle = color; g.fillRect(cx - half * sx, 0, half * 2 * sx, H); g.fillRect(0, cz - half * 0.92 * sz, W, half * 0.92 * 2 * sz); };
  cross(pave + 0.15, '#5e5048'); cross(pave, '#b8a690'); cross(road + 0.25, '#d8c8ae'); cross(road, '#5c5654');
  p.dabs({ n: 160, colors: ['#4a4444', '#6e6662'], r: [6, 34], alpha: [0.05, 0.12] });
  // broken lines down the middle, and zebra crossings where the streets meet
  g.fillStyle = 'rgba(240,232,214,0.75)';
  for (let k = 0; k < H; k += 60) if (Math.abs(k - cz) > 130) g.fillRect(cx - 1.5, k, 3, 30);
  for (let k = 0; k < W; k += 60) if (Math.abs(k - cx) > 130) g.fillRect(k, cz - 1.5, 30, 3);
  for (const s of [-1, 1]) for (let k = -4; k <= 4; k++) {
    g.fillRect(cx + k * 15 - 4, cz + s * 92 - 17, 8, 34);
    g.fillRect(cx + s * 98 - 18, cz + k * 13 - 4, 36, 7);
  }
  // pools of light
  const pool = (x: number, z: number) => { const r = eg.createRadialGradient(x, z, 0, x, z, 62); r.addColorStop(0, 'rgba(255,190,110,0.75)'); r.addColorStop(0.4, 'rgba(230,140,70,0.28)'); r.addColorStop(1, 'rgba(200,110,50,0)'); eg.fillStyle = r; eg.fillRect(x - 62, z - 62, 124, 124); };
  for (let k = 0; k < 4; k++) for (const s of [-1, 1]) { pool(cx + s * 6 * sx, (k + 0.5) * H / 4); pool((k + 0.5) * W / 4, cz + s * 5.5 * sz); }
  const map = p.texture({ repeat: [1, 1] }), glow = e.texture({ repeat: [1, 1] });
  const NX = 8, NZ = 6;
  const geo = new THREE.PlaneGeometry(TILE_X * NX, TILE_Z * NZ);
  const uv = geo.attributes.uv as THREE.BufferAttribute;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * NX, uv.getY(i) * NZ);
  geo.rotateX(-Math.PI / 2);
  const m = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ map, emissive: 0xffffff, emissiveMap: glow, emissiveIntensity: 0.9 }));
  // a street runs along x = -3 and one crosses at z = -604; the middle of a tile is half a tile from the plane's own middle
  m.position.set(-3 + TILE_X / 2, y, -604 - TILE_Z / 2 - TILE_Z);
  return m;
}

/** The bare end of a house: patched plaster, lines of flues going up to the chimneys, a few small windows. */
export function partyWall(color: number, seed: number) {
  // one tile is three bays wide and two storeys high, like the facades
  const W = 384, H = 324;
  const p = new Painter(W, H, seed).fill(css(color, 0.94)), e = new Painter(W, H, 1).fill('#000');
  const g = p.g, rng = p.rng;
  p.dabs({ n: 90, colors: [css(color, 1.07), css(color, 0.82), css(color, 0.9, 0xb07848, 0.3)], r: [12, 46], alpha: [0.08, 0.2], squash: 0.7 });
  // patches of newer render, and one where the bricks show
  for (let i = 0; i < 3; i++) { g.globalAlpha = 0.45; g.fillStyle = css(color, rng.range(0.84, 1.1)); g.fillRect(rng.range(0, W - 90), rng.range(0, H - 90), rng.range(40, 90), rng.range(30, 80)); g.globalAlpha = 1; }
  const bx = rng.range(20, W - 90), by = rng.range(20, H - 70);
  for (let r = 0; r < 7; r++) for (let c = 0; c < 5; c++) if (rng.chance(0.75)) { g.fillStyle = css(0xb06a48, rng.range(0.8, 1.1)); g.fillRect(bx + c * 13 + (r % 2 ? 6 : 0), by + r * 6, 12, 5); }
  // flues
  for (const x of [W * 0.3, W * 0.36, W * 0.72]) { g.fillStyle = 'rgba(60,40,30,0.18)'; g.fillRect(x, 0, 3, H); g.fillStyle = 'rgba(255,240,215,0.16)'; g.fillRect(x + 3, 0, 9, H); }
  for (let i = 0; i < 10; i++) { const x = rng.range(0, W), h = rng.range(40, 160), y = rng.range(0, H - h); const v = g.createLinearGradient(0, y, 0, y + h); v.addColorStop(0, 'rgba(50,34,28,0.22)'); v.addColorStop(1, 'rgba(50,34,28,0)'); g.fillStyle = v; g.fillRect(x, y, rng.range(3, 10), h); }
  // one small window
  const wx = W * 0.5, wy = H * 0.3, on = rng.chance(0.5);
  g.fillStyle = css(color, 1.12); g.fillRect(wx - 5, wy - 5, 40, 58);
  g.fillStyle = on ? '#ffd08a' : '#46504e'; g.fillRect(wx, wy, 30, 48);
  g.fillStyle = '#f0e6d0'; g.fillRect(wx + 13, wy, 4, 48); g.fillRect(wx, wy + 22, 30, 3);
  if (on) { e.g.fillStyle = '#e0a058'; e.g.fillRect(wx, wy, 13, 48); e.g.fillRect(wx + 17, wy, 13, 48); }
  return new THREE.MeshLambertMaterial({ map: p.texture({ repeat: [1, 1] }), emissive: 0xffffff, emissiveMap: e.texture({ repeat: [1, 1] }), emissiveIntensity: 0.9 });
}

/** Painted advertisements for shops that never were. */
export function wallAd(kind: 'chocolat' | 'savon' | 'cafe') {
  const W = 448, H = 512;
  const p = new Painter(W, H, { chocolat: 421, savon: 422, cafe: 423 }[kind]);
  const g = p.g;
  g.textAlign = 'center'; g.textBaseline = 'middle';
  const word = (s: string, y: number, size: number, fill: string, shade?: string, font = 'Georgia, serif') => {
    g.font = `bold ${size}px ${font}`;
    const k = Math.min(1, (W - 50) / g.measureText(s).width);
    g.save(); g.translate(W / 2, y); g.scale(k, 1);
    if (shade) { g.fillStyle = shade; g.fillText(s, 5, 5); }
    g.fillStyle = fill; g.fillText(s, 0, 0); g.restore();
  };
  const frame = (bg: string, line: string) => { g.fillStyle = bg; g.fillRect(0, 0, W, H); g.strokeStyle = line; g.lineWidth = 9; g.strokeRect(18, 18, W - 36, H - 36); g.lineWidth = 3; g.strokeRect(31, 31, W - 62, H - 62); };
  if (kind === 'chocolat') {
    frame('#2c5548', '#eed49a');
    word('CHOCOLAT', 100, 78, '#f4e2b4', '#16302a'); word('Luneau', 182, 82, '#f0b04a', '#16302a', 'Georgia, serif');
    // a steaming cup
    g.fillStyle = '#f4ead4'; g.beginPath(); g.moveTo(140, 290); g.lineTo(300, 290); g.quadraticCurveTo(292, 392, 220, 396); g.quadraticCurveTo(148, 392, 140, 290); g.fill();
    g.strokeStyle = '#f4ead4'; g.lineWidth = 13; g.beginPath(); g.arc(306, 326, 26, -1.3, 1.6); g.stroke();
    g.fillStyle = '#5a2e1c'; g.beginPath(); g.ellipse(220, 291, 76, 11, 0, 0, TAU); g.fill();
    g.fillStyle = '#f4ead4'; g.beginPath(); g.ellipse(220, 404, 112, 13, 0, 0, TAU); g.fill();
    g.lineWidth = 6; g.globalAlpha = 0.7; for (const x of [190, 222, 254]) { g.beginPath(); g.moveTo(x, 274); g.bezierCurveTo(x - 16, 258, x + 16, 246, x, 228); g.stroke(); } g.globalAlpha = 1;
    word('LE MEILLEUR DU MATIN', 455, 30, '#f4e2b4');
  } else if (kind === 'savon') {
    frame('#d8a03c', '#8a2a20');
    word('SAVON', 104, 104, '#8a2a20', '#f6dfa4'); 
    g.fillStyle = '#f8ecd0'; g.beginPath(); for (let k = 0; k < 10; k++) { const a = -Math.PI / 2 + (k / 10) * TAU, r = k % 2 ? 46 : 104; g.lineTo(W / 2 + Math.cos(a) * r, 268 + Math.sin(a) * r); } g.fill();
    g.fillStyle = 'rgba(248,236,208,0.75)'; for (const [x, y, r] of [[90, 340, 22], [360, 200, 26], [345, 350, 16], [100, 210, 14]]) { g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); }
    word("L'ÉTOILE", 418, 82, '#8a2a20', '#f6dfa4');
  } else {
    frame('#a83a2c', '#f2dcae');
    word('Café', 112, 112, '#f6e2b4', '#5c1a16'); word('DU PETIT JOUR', 200, 52, '#f6e2b4', '#5c1a16');
    // a rising sun
    g.save(); g.beginPath(); g.rect(50, 230, W - 100, 180); g.clip();
    g.fillStyle = '#e8a848'; for (let k = 0; k < 13; k++) { const a = Math.PI + (k / 12) * Math.PI; g.beginPath(); g.moveTo(W / 2, 410); g.lineTo(W / 2 + Math.cos(a - 0.06) * 260, 410 + Math.sin(a - 0.06) * 260); g.lineTo(W / 2 + Math.cos(a + 0.06) * 260, 410 + Math.sin(a + 0.06) * 260); g.fill(); }
    g.fillStyle = '#f6d486'; g.beginPath(); g.arc(W / 2, 410, 84, 0, TAU); g.fill(); g.restore();
    word('RUE DES ABEILLES', 452, 34, '#f6e2b4');
  }
  // weather: flaking, streaks, and edges worn back to the plaster
  const rng = new Rng(77);
  g.globalCompositeOperation = 'destination-out';
  for (let i = 0; i < 900; i++) { g.globalAlpha = rng.range(0.15, 0.6); g.beginPath(); g.ellipse(rng.range(0, W), rng.range(0, H), rng.range(1, 9), rng.range(1, 6), rng.range(0, 3), 0, TAU); g.fill(); }
  for (let i = 0; i < 26; i++) { g.globalAlpha = rng.range(0.08, 0.22); g.fillRect(rng.range(0, W), rng.range(-60, H * 0.6), rng.range(4, 22), rng.range(120, 360)); }
  g.globalAlpha = 0.16; g.fillRect(0, 0, W, H);
  g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  return new THREE.MeshLambertMaterial({ map: p.texture({ wrap: false }), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 });
}
