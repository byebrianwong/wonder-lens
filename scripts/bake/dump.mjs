// Writes a room's triangles, as the game builds them, for scripts/bake/bake.py to light.
// usage: npm run dev, then: node scripts/bake/dump.mjs <world> <group name> <ride z> <out.json>
// Same needs as scripts/shoot.mjs (Playwright; BASE for another port).
import { writeFileSync } from 'node:fs';
const pw = await import(process.env.PLAYWRIGHT ?? 'playwright').catch(() => import('/opt/node-tools/node_modules/playwright/index.mjs'));
const [, , world, group, z, out] = process.argv;
const base = process.env.BASE ?? 'http://localhost:5173/shot.html';
const browser = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage();
page.on('pageerror', (e) => console.error(e.message));
await page.goto(`${base}?w=${world}&z=${z}&W=320&H=180&bakes=0`, { timeout: 120000 });
await page.waitForFunction(() => window.__done, null, { timeout: 300000, polling: 500 });
const data = await page.evaluate((name) => {
  const { world } = window.__shot;
  const root = world.scene.getObjectByName(name);
  const people = new Set(world.subjects.map((s) => s.group));
  const means = new Map();
  /** average colour of a texture, linear */
  const mean = (t) => {
    if (!t?.image) return [1, 1, 1];
    if (!means.has(t.uuid)) {
      const c = document.createElement('canvas'); c.width = c.height = 32;
      const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(t.image, 0, 0, 32, 32);
      const d = g.getImageData(0, 0, 32, 32).data, s = [0, 0, 0];
      for (let i = 0; i < d.length; i += 4) for (let k = 0; k < 3; k++) { const v = d[i + k] / 255; s[k] += (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4) / 1024; }
      means.set(t.uuid, s);
    }
    return means.get(t.uuid);
  };
  // kind 0: solid, 1: gives light, 2: a surface with a patch in the light picture
  const parts = [[], [], []].map(() => ({ pos: [], col: [], uv: [] }));
  const M = world.scene.matrixWorld.constructor;
  const add = (mesh, mat, matrix) => {
    const g = mesh.geometry, p = g.attributes.position, c = mat.vertexColors && g.attributes.color, uv = g.attributes.uv1;
    if (mat.transparent) return;
    const kind = mat.type === 'MeshBasicMaterial' ? 1 : mat.userData.baked && uv ? 2 : 0;
    const base = mean(mat.map), tint = mat.color ?? { r: 1, g: 1, b: 1 };
    const out = parts[kind], v = p.clone(); v.applyMatrix4(matrix);
    const n = g.index ? g.index.count : p.count;
    for (let i = 0; i < n; i++) {
      const k = g.index ? g.index.getX(i) : i;
      out.pos.push(v.getX(k), v.getY(k), v.getZ(k));
      out.col.push(tint.r * base[0] * (c ? c.getX(k) : 1), tint.g * base[1] * (c ? c.getY(k) : 1), tint.b * base[2] * (c ? c.getZ(k) : 1));
      if (kind === 2) out.uv.push(uv.getX(k), uv.getY(k));
    }
  };
  const walk = (o) => {
    if (people.has(o) || o.userData.noBake) return;
    if (o.layersOf) { // copies of a model: every one of them, in full
      for (const m of o.layersOf[0]) for (const at of o.copies) add(m, m.material, new M().multiplyMatrices(o.matrixWorld, at));
      return;
    }
    if (o.isInstancedMesh) { const at = new M(); for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, at); add(o, o.material, new M().multiplyMatrices(o.matrixWorld, at)); } }
    else if (o.isMesh && o.visible && !Array.isArray(o.material)) add(o, o.material, o.matrixWorld);
    o.children.forEach(walk);
  };
  walk(root);
  const pack = (a) => { const b = new Uint8Array(new Float32Array(a).buffer); let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s); };
  return parts.map((p) => ({ count: p.pos.length / 9, pos: pack(p.pos), col: pack(p.col), uv: pack(p.uv) }));
}, group);
writeFileSync(out, JSON.stringify(data));
console.log(`${out}: ${data.map((p) => p.count).join(' + ')} triangles (solid, lights, patches)`);
await browser.close();
