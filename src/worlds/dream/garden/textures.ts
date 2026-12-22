import * as THREE from 'three';
import { Painter } from '../../../engine/Paint';
import { Rng, TAU, fbm } from '../../../engine/math';
import { css } from '../../ghibli/characterTextures';

/*
 * Painted textures for Totoro's garden: lit paper screens, the washing on the line, the spinning top's
 * bands, the moon, the notes of the ocarinas, rice seedlings, corn, morning mist and soil.
 */

const cache = new Map<string, THREE.Texture>();
const once = (key: string, make: () => THREE.Texture) => { let t = cache.get(key); if (!t) { t = make(); cache.set(key, t); } return t; };

/** A lit paper sliding screen (shoji): warm paper in a grid of dark wooden bars, brighter in the middle. */
export function shojiGlow() {
  return once('shoji', () => {
    const p = new Painter(128, 256, 401);
    const g = p.g;
    const gr = g.createRadialGradient(64, 140, 10, 64, 140, 170);
    gr.addColorStop(0, '#fff2cc'); gr.addColorStop(0.6, '#f6d898'); gr.addColorStop(1, '#d8a868');
    g.fillStyle = gr; g.fillRect(0, 0, 128, 256);
    // a shadow on the paper: someone's lamp and a low table inside
    g.fillStyle = 'rgba(120,70,30,0.18)'; g.beginPath(); g.ellipse(70, 200, 34, 12, 0, 0, TAU); g.fill();
    g.fillStyle = '#3a2618';
    for (let x = 0; x <= 128; x += 32) g.fillRect(x - 3, 0, 6, 256);
    for (let y = 0; y <= 256; y += 36) g.fillRect(0, y - 3, 128, 6);
    g.fillRect(0, 0, 128, 8); g.fillRect(0, 248, 128, 8);
    return p.texture({ wrap: false });
  });
}

/** A lit window pane with a four-light frame, for the annex. */
export function windowGlow() {
  return once('window', () => {
    const p = new Painter(128, 128, 402);
    const g = p.g;
    const gr = g.createRadialGradient(64, 70, 6, 64, 70, 90);
    gr.addColorStop(0, '#fff0c0'); gr.addColorStop(1, '#e0a050');
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    // a desk lamp and a stack of books on the sill: the father working late
    g.fillStyle = 'rgba(90,50,20,0.35)'; g.fillRect(20, 92, 46, 16); g.fillRect(76, 70, 8, 38); g.beginPath(); g.ellipse(80, 66, 18, 8, 0, 0, TAU); g.fill();
    g.fillStyle = '#f4f0e6';
    g.fillRect(0, 0, 128, 10); g.fillRect(0, 118, 128, 10); g.fillRect(0, 0, 10, 128); g.fillRect(118, 0, 10, 128);
    g.fillRect(59, 0, 10, 128); g.fillRect(0, 59, 128, 10);
    return p.texture({ wrap: false });
  });
}

/** The family's washing pegged on a line: sheets, a white shirt, Satsuki's yellow blouse, Mei's pink dress. */
export function laundryTexture() {
  return once('laundry', () => {
    const p = new Painter(512, 128, 403);
    const g = p.g, rng = p.rng;
    g.clearRect(0, 0, 512, 128);
    const items: Array<[string, 'sheet' | 'shirt' | 'dress', number]> = [
      ['#f2efe6', 'sheet', 92], ['#f4d24a', 'shirt', 50], ['#f0a8bc', 'dress', 44], ['#f6f4ee', 'shirt', 54], ['#d86a3a', 'sheet', 40],
      ['#e8eef4', 'sheet', 80], ['#f0a8bc', 'shirt', 34], ['#f4f0e8', 'sheet', 60],
    ];
    let x = 6;
    for (const [col, kind, w] of items) {
      if (x + w > 506) break;
      g.fillStyle = col;
      const h = kind === 'sheet' ? rng.range(90, 118) : kind === 'dress' ? 84 : 64;
      if (kind === 'sheet') {
        g.beginPath(); g.moveTo(x, 4); g.lineTo(x + w, 4);
        for (let k = 8; k >= 0; k--) g.lineTo(x + (w * k) / 8, h + Math.sin(k * 1.7) * 4);
        g.closePath(); g.fill();
      } else {
        // a shirt or dress hung by the shoulders: sleeves out, body down
        const sl = kind === 'dress' ? 8 : 14;
        g.beginPath(); g.moveTo(x + 6, 4); g.lineTo(x + w - 6, 4); g.lineTo(x + w + sl - 6, 22); g.lineTo(x + w - 10, 26);
        g.lineTo(x + w - (kind === 'dress' ? 2 : 10), h); g.lineTo(x + (kind === 'dress' ? 2 : 10), h); g.lineTo(x + 10, 26); g.lineTo(x - sl + 6, 22); g.closePath(); g.fill();
      }
      // folds and a shadow at the hem
      for (let k = 0; k < 4; k++) { g.fillStyle = 'rgba(0,0,0,0.07)'; g.fillRect(x + rng.range(4, w - 8), 8, rng.range(3, 6), h - 12); }
      g.fillStyle = 'rgba(0,0,0,0.12)'; g.fillRect(x, h - 8, w, 6);
      // pegs
      g.fillStyle = '#c8a878'; g.fillRect(x + 4, 0, 4, 10); g.fillRect(x + w - 8, 0, 4, 10);
      x += w + rng.range(8, 16);
    }
    return p.texture({ wrap: false });
  });
}

/** A painted wooden spinning top (koma) for a lathe: bands of red, green and plain wood. v runs down the profile. */
export function komaTexture() {
  return once('koma', () => {
    const p = new Painter(256, 256, 404).fill('#d8a868');
    const g = p.g;
    const bands: Array<[number, number, string]> = [[0, 0.1, '#8a5a30'], [0.1, 0.22, '#c8302a'], [0.22, 0.27, '#f2e2b8'], [0.27, 0.4, '#2f7a4a'], [0.4, 0.46, '#f2e2b8'],
      [0.46, 0.58, '#c8302a'], [0.58, 0.7, '#e0b070'], [0.7, 0.8, '#2a4a8a'], [0.8, 1, '#b07a44']];
    for (const [a, b, c] of bands) { g.fillStyle = c; g.fillRect(0, a * 256, 256, (b - a) * 256); }
    p.lines({ n: 40, colors: ['rgba(80,40,10,0.5)', 'rgba(255,230,190,0.5)'], alpha: [0.08, 0.2], width: [1, 2], wobble: 1 });
    // a soft sheen down one side
    const gr = g.createLinearGradient(0, 0, 256, 0);
    gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(0.3, 'rgba(255,255,255,0.18)'); gr.addColorStop(0.45, 'rgba(255,255,255,0)'); gr.addColorStop(1, 'rgba(0,0,0,0.1)');
    g.fillStyle = gr; g.fillRect(0, 0, 256, 256);
    return p.texture();
  });
}

/** The full moon: pale gold with soft grey seas, edged so it reads as a ball. */
export function moonTexture() {
  return once('moon', () => {
    const S = 512;
    const p = new Painter(S, S, 405);
    const g = p.g;
    const R = S * 0.46, rng = new Rng(77);
    // the seas: a few big soft patches that merge, with ragged shores
    const seas = Array.from({ length: 11 }, () => { const a = rng.range(0, TAU), d = Math.sqrt(rng.next()) * 0.66; return { x: Math.cos(a) * d - 0.12, y: Math.sin(a) * d - 0.12, r: rng.range(0.14, 0.34) }; });
    const craters = Array.from({ length: 240 }, () => { const a = rng.range(0, TAU), d = Math.sqrt(rng.next()) * 0.97; return { x: Math.cos(a) * d, y: Math.sin(a) * d, r: 0.008 + 0.05 * Math.pow(rng.next(), 5), k: rng.range(0.4, 1) }; });
    // two young craters throw bright rays
    const rays = [{ x: -0.12, y: 0.7, r: 0.05, n: 13 }, { x: -0.5, y: -0.08, r: 0.032, n: 9 }];
    // each crater a bright rim round a hollow, lit from one side; drawn only over the pixels it covers
    const pits = new Float32Array(S * S);
    for (const q of craters) {
      const at = (w: number) => Math.min(S - 1, Math.max(0, Math.floor(w * R + S / 2)));
      for (let y = at(q.y - q.r * 1.35); y <= at(q.y + q.r * 1.35); y++) for (let x = at(q.x - q.r * 1.35); x <= at(q.x + q.r * 1.35); x++) {
        const dx = (x + 0.5 - S / 2) / R - q.x, dy = (y + 0.5 - S / 2) / R - q.y, d = Math.hypot(dx, dy) / q.r;
        if (d < 1.35) pits[y * S + x] += q.k * (0.16 * Math.exp(-Math.pow((d - 0.95) / 0.16, 2)) - 0.1 * Math.max(0, 1 - d) + 0.07 * (dx + dy) / q.r * Math.max(0, 1 - d));
      }
    }
    const img = g.createImageData(S, S);
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const u = (x + 0.5 - S / 2) / R, v = (y + 0.5 - S / 2) / R, rr = Math.hypot(u, v), i = (y * S + x) * 4;
      if (rr > 1.004) continue;
      // wrap the detail round the ball
      const f = rr > 0.001 ? Math.asin(Math.min(1, rr)) / rr : 1, bu = u * f, bv = v * f;
      const n = fbm(bu * 3.2 + 9, bv * 3.2 + 4, 5), fine = fbm(bu * 14 + 2, bv * 14 + 31, 4);
      let sea = 0;
      for (const s of seas) sea = Math.max(sea, 1 - Math.hypot(u - s.x, v - s.y) / s.r + (n - 0.5) * 1.5);
      sea = Math.min(1, Math.max(0, sea * 2.4));
      let c = 1.02 - 0.34 * sea * (0.75 + 0.5 * n) + (fine - 0.5) * 0.22 + pits[y * S + x];
      for (const q of rays) {
        const dx = u - q.x, dy = v - q.y, d = Math.hypot(dx, dy), a = Math.atan2(dy, dx);
        c += Math.pow(Math.max(0, Math.cos(a * q.n + Math.sin(a * 3) * 2)), 6) * 0.16 * Math.exp(-d * 3.2) * (0.5 + fine) + 0.22 * Math.exp(-Math.pow(d / q.r, 2));
      }
      // a full moon hardly darkens towards its edge
      c *= 0.82 + 0.18 * Math.sqrt(Math.max(0, 1 - rr * rr));
      const e = Math.min(1, Math.max(0, (1.002 - rr) * R * 0.7));
      img.data[i] = Math.min(255, 247 * c); img.data[i + 1] = Math.min(255, 240 * c); img.data[i + 2] = Math.min(255, (220 + 14 * sea) * c); img.data[i + 3] = 255 * e;
    }
    g.putImageData(img, 0, 0);
    const t = p.texture({ wrap: false });
    return t;
  });
}

/** A soft round glow, white in the middle, for halos (tint it with the material colour). */
export function haloTexture() {
  return once('halo', () => {
    const S = 128;
    const p = new Painter(S, S, 406);
    const g = p.g;
    g.clearRect(0, 0, S, S);
    const gr = g.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S / 2);
    gr.addColorStop(0, 'rgba(255,255,255,0.9)'); gr.addColorStop(0.25, 'rgba(255,255,255,0.35)'); gr.addColorStop(0.6, 'rgba(255,255,255,0.08)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr; g.fillRect(0, 0, S, S);
    return p.texture({ wrap: false });
  });
}

/** A musical note with a soft glow round it, white so it can be tinted. */
export function noteTexture() {
  return once('note', () => {
    const S = 64;
    const p = new Painter(S, S, 407);
    const g = p.g;
    g.clearRect(0, 0, S, S);
    const gr = g.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S / 2);
    gr.addColorStop(0, 'rgba(255,255,255,0.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr; g.fillRect(0, 0, S, S);
    g.fillStyle = '#ffffff'; g.strokeStyle = '#ffffff'; g.lineWidth = 4;
    g.beginPath(); g.ellipse(24, 44, 9, 7, -0.4, 0, TAU); g.fill();
    g.beginPath(); g.moveTo(32, 42); g.lineTo(32, 12); g.quadraticCurveTo(40, 18, 46, 26); g.stroke();
    return p.texture({ wrap: false });
  });
}

/** A clump of young rice: thin upright blades on a transparent card (base at the bottom). */
export function riceTexture() {
  return once('rice', () => {
    const p = new Painter(64, 128, 408);
    const g = p.g, rng = p.rng;
    g.clearRect(0, 0, 64, 128);
    g.lineCap = 'round';
    for (let i = 0; i < 16; i++) {
      const x0 = 32 + rng.range(-5, 5), lean = rng.range(-22, 22), h = rng.range(70, 124);
      g.strokeStyle = css(0x6aa040, rng.range(0.75, 1.25)); g.lineWidth = rng.range(2, 3.5);
      g.beginPath(); g.moveTo(x0, 128); g.quadraticCurveTo(x0 + lean * 0.3, 128 - h * 0.6, x0 + lean, 128 - h); g.stroke();
    }
    return p.texture({ wrap: false });
  });
}

/** A corn plant on a card: a tall stalk with long arching leaves, a cob and a tassel. Base at the bottom. */
export function cornTexture() {
  return once('corn', () => {
    const p = new Painter(128, 256, 409);
    const g = p.g, rng = p.rng;
    g.clearRect(0, 0, 128, 256);
    g.lineCap = 'round';
    g.strokeStyle = '#7a9a40'; g.lineWidth = 6;
    g.beginPath(); g.moveTo(64, 256); g.lineTo(62, 26); g.stroke();
    for (let i = 0; i < 9; i++) {
      const y = 230 - i * 22, s = i % 2 ? 1 : -1, len = rng.range(40, 58);
      g.strokeStyle = css(0x5f8a30, rng.range(0.85, 1.2)); g.lineWidth = rng.range(5, 8);
      g.beginPath(); g.moveTo(63, y); g.quadraticCurveTo(63 + s * len * 0.7, y - 30, 63 + s * len, y + rng.range(-4, 14)); g.stroke();
    }
    g.fillStyle = '#e8c860'; g.beginPath(); g.ellipse(72, 128, 7, 18, 0.25, 0, TAU); g.fill();
    g.fillStyle = '#9ab050'; g.beginPath(); g.ellipse(70, 132, 6, 18, 0.35, 0, TAU); g.fill();
    g.strokeStyle = '#d8b860'; g.lineWidth = 2;
    for (let i = 0; i < 7; i++) { g.beginPath(); g.moveTo(62, 28); g.lineTo(62 + rng.range(-16, 16), rng.range(4, 14)); g.stroke(); }
    return p.texture({ wrap: false });
  });
}

/** Climbing beans or cucumbers on a bamboo frame: leafy vines on a card. Base at the bottom. */
export function vineTexture() {
  return once('vine', () => {
    const p = new Painter(128, 128, 410);
    const g = p.g, rng = p.rng;
    g.clearRect(0, 0, 128, 128);
    g.strokeStyle = '#c8b478'; g.lineWidth = 4;
    for (const x of [16, 64, 112]) { g.beginPath(); g.moveTo(x, 128); g.lineTo(x, 8); g.stroke(); }
    g.beginPath(); g.moveTo(8, 12); g.lineTo(120, 12); g.stroke();
    for (let i = 0; i < 60; i++) {
      const x = rng.range(8, 120), y = rng.range(14, 126);
      g.fillStyle = css(0x4f8a34, rng.range(0.7, 1.25));
      g.beginPath(); g.ellipse(x, y, rng.range(5, 9), rng.range(4, 7), rng.range(0, 3), 0, TAU); g.fill();
    }
    for (let i = 0; i < 10; i++) { g.fillStyle = rng.chance(0.5) ? '#f2d040' : '#3f7a2a'; g.beginPath(); g.ellipse(rng.range(14, 114), rng.range(30, 110), 3, rng.chance(0.5) ? 8 : 3, 0, 0, TAU); g.fill(); }
    return p.texture({ wrap: false });
  });
}

/** Soft drifting mist: tileable cloudy alpha, white. */
export function mistTexture() {
  return once('mist', () => {
    const S = 256;
    const c = document.createElement('canvas'); c.width = c.height = S;
    const g = c.getContext('2d')!;
    const img = g.createImageData(S, S);
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      // tile the noise by blending four shifted samples
      const u = x / S, v = y / S;
      const n = (fx: number, fy: number) => fbm(fx * 6, fy * 6, 4);
      const a = n(u, v) * (1 - u) * (1 - v) + n(u - 1, v) * u * (1 - v) + n(u, v - 1) * (1 - u) * v + n(u - 1, v - 1) * u * v;
      const k = Math.max(0, Math.min(1, (a - 0.36) * 2.6));
      const i = (y * S + x) * 4;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = 255; img.data[i + 3] = Math.round(k * 255);
    }
    g.putImageData(img, 0, 0);
    const t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    return t;
  });
}

/** Dark tilled soil with furrows and a few stones, tiling. */
export function soilTexture() {
  return once('soil', () => {
    const p = new Painter(128, 128, 411).fill('#4a3424');
    p.dabs({ n: 120, colors: ['#5a4030', '#3a281c', '#64483a'], r: [2, 7], alpha: [0.3, 0.7] });
    p.lines({ n: 8, colors: ['#2a1c12'], alpha: [0.35, 0.5], width: [3, 5], wobble: 2 });
    p.dabs({ n: 30, colors: ['#8a7a6a', '#a09080'], r: [1, 2.5], alpha: [0.5, 0.8] });
    return p.texture({ repeat: [1, 1] });
  });
}

/** A young seedling on a card: a pale stem with two round seed leaves and a first true leaf. Base at the bottom. */
export function sproutTexture() {
  return once('sprout', () => {
    const p = new Painter(64, 128, 412);
    const g = p.g;
    g.clearRect(0, 0, 64, 128);
    g.strokeStyle = '#a8c070'; g.lineWidth = 4; g.lineCap = 'round';
    g.beginPath(); g.moveTo(32, 128); g.quadraticCurveTo(28, 90, 32, 52); g.stroke();
    const leaf = (x: number, y: number, rx: number, ry: number, rot: number, col: string) => {
      g.fillStyle = col; g.beginPath(); g.ellipse(x, y, rx, ry, rot, 0, TAU); g.fill();
      g.strokeStyle = 'rgba(40,80,20,0.45)'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(x - Math.cos(rot) * rx * 0.8, y - Math.sin(rot) * rx * 0.8); g.lineTo(x + Math.cos(rot) * rx * 0.8, y + Math.sin(rot) * rx * 0.8); g.stroke();
    };
    leaf(18, 54, 15, 8, -0.35, '#6ab840');
    leaf(46, 54, 15, 8, 0.35, '#7cc84a');
    leaf(32, 26, 9, 18, 0.1, '#5aa83a');
    return p.texture({ wrap: false });
  });
}

/** White in the middle fading to black at the edges of a rounded square: an alpha map for soft-edged patches. */
export function softEdgeTexture() {
  return once('softEdge', () => {
    const S = 128;
    const c = document.createElement('canvas'); c.width = c.height = S;
    const g = c.getContext('2d')!;
    const img = g.createImageData(S, S);
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const u = Math.abs(x / (S - 1) * 2 - 1), v = Math.abs(y / (S - 1) * 2 - 1);
      const d = Math.pow(Math.pow(u, 4) + Math.pow(v, 4), 0.25);
      const a = Math.max(0, Math.min(1, (1 - d) / 0.45));
      const k = a * a * (3 - 2 * a);
      const i = (y * S + x) * 4;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = Math.round(k * 255); img.data[i + 3] = 255;
    }
    g.putImageData(img, 0, 0);
    return new THREE.CanvasTexture(c);
  });
}

/**
 * Camphor bark, tiling (one tile wraps 6 units round and 6 along): warm dark brown, cut into long braided
 * ridges by deep furrows, with soft green moss in the furrows and pale grey-green lichen spots.
 */
export function camphorBark() {
  return once('camphorBark', () => {
    const S = 1024;
    const p = new Painter(S, S, 413).fill('#54361f');
    const g = p.g, rng = p.rng;
    p.dabs({ n: 90, colors: ['#66442a', '#4a2e1b', '#6e4a2e'], r: [50, 150], alpha: [0.2, 0.4], squash: 2.5 });
    // tall plates that braid as they run along the branch, each lighter in its middle and split by cracks
    const col = (c: number[], k: number, a = 1) => `rgba(${c.map((v) => Math.round(Math.min(255, v * k))).join(',')},${a})`;
    for (let i = 0; i < 520; i++) {
      const x0 = rng.range(0, S), y0 = rng.range(0, S), len = rng.range(60, 210), w = rng.range(13, 30), ph = Math.round(x0 / 60) * 1.3;
      const base = rng.pick([[138, 96, 60], [124, 84, 52], [150, 106, 66], [108, 74, 46], [128, 100, 72]]), k = rng.range(0.8, 1.12);
      for (const ox of [0, S, -S]) for (const oy of [0, S, -S]) {
        if (x0 + ox < -60 || x0 + ox > S + 60 || y0 + oy < -20 || y0 + oy - len > S + 20) continue;
        for (const [shrink, tone] of [[1, 0.5], [0.8, 0.82], [0.5, 1.1]] as const) {
          g.fillStyle = col(base, k * tone, 0.85);
          g.beginPath();
          const n = 8;
          const at = (t: number, s: number): [number, number] => {
            const y = y0 - len * t, half = w * 0.5 * shrink * Math.pow(Math.sin(Math.PI * (0.06 + 0.88 * t)), 0.5);
            // the sway repeats every tile, so the plates line up across its edge
            return [x0 + ox + Math.sin((y / S) * Math.PI * 4 + ph) * 16 + s * half + Math.sin(t * 21 + i) * 1.8, y + oy];
          };
          for (let q = 0; q <= n; q++) g.lineTo(...at(q / n, -1));
          for (let q = n; q >= 0; q--) g.lineTo(...at(q / n, 1));
          g.fill();
        }
      }
    }
    p.lines({ n: 46, colors: ['#1c0e07', '#24140b'], alpha: [0.4, 0.7], width: [3, 7], vertical: true, wobble: 16 });
    // short cracks across the plates
    for (let i = 0; i < 420; i++) {
      const x = rng.range(0, S), y = rng.range(0, S), l = rng.range(8, 22);
      g.strokeStyle = `rgba(26,14,7,${rng.range(0.4, 0.75)})`; g.lineWidth = rng.range(1.2, 2.6);
      g.beginPath(); g.moveTo(x, y); g.lineTo(x + l * 0.5, y + rng.range(-4, 4)); g.lineTo(x + l, y + rng.range(-5, 5)); g.stroke();
    }
    p.lines({ n: 40, colors: ['#c09060', '#a87c4e'], alpha: [0.12, 0.26], width: [1.2, 3], vertical: true, wobble: 14 });
    // moss in soft patches, lichen in small pale spots
    p.dabs({ n: 260, colors: ['#4f7a2c', '#5f8a34', '#6a9a3a', '#3f6424'], r: [6, 30], alpha: [0.14, 0.4], squash: 2 });
    p.dabs({ n: 420, colors: ['#a8b48c', '#bcc4a0', '#94a882'], r: [2, 9], alpha: [0.25, 0.6] });
    return p.texture({ repeat: [1, 1] });
  });
}
