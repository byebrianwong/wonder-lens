"""
The working parts of Howl's castle: everything that stands out from its painted walls (src/worlds/dream/howl/castle.ts).
`castle_hull` and `castle_top` are in the castle's own space (its front faces +z and the ground is y 0), and lie on the
boxes built there: overlapping riveted plates, pipes and gears on the hull; beams, windows, shutters and roof tiles on the
houses. The timber lines up with the frames painted by `timberWall` in howl/paint.ts, which repeat every 4 units. The leg
pieces hang from their joints along -y.
"""
import math

import numpy as np

from pelt import Pelt, ball_rays, rows_faces, unit

X, Y, Z = np.eye(3)


class Frame:
    """A place on a wall: `o` is its corner, `r` runs along it, `u` up it, and `n` out of it."""

    def __init__(self, o, r, u):
        self.o, self.r, self.u = np.array(o, float), unit(np.array(r, float)), unit(np.array(u, float))
        self.n = np.cross(self.r, self.u)

    def __call__(self, x, y, z=0.0):
        return self.o + self.r * x + self.u * y + self.n * z

    def at(self, x, y, z=0.0, turn=0.0, tip=0.0):
        """A frame of its own at a spot on this one, turned in the wall and tipped out of it."""
        r = self.r * math.cos(turn) + self.u * math.sin(turn)
        u = self.u * math.cos(turn) - self.r * math.sin(turn)
        return Frame(self(x, y, z), r, u * math.cos(tip) + self.n * math.sin(tip))


class Works(Pelt):
    def box(self, slot, f, w, h, d, grey=1.0):
        """A block standing on a frame: centred on it, `d` thick outwards."""
        q = [(sx * w / 2, sy * h / 2, z) for z in (0, d) for sy in (-1, 1) for sx in (-1, 1)]
        c = np.array([f(*k) for k in q])
        v, n, t = [], [], []
        for a, b, cc, dd in ((4, 5, 7, 6), (1, 3, 7, 5), (0, 4, 6, 2), (2, 6, 7, 3), (0, 1, 5, 4)):
            k = len(v)
            fn = unit(np.cross(c[b] - c[a], c[cc] - c[a]))
            v += [c[a], c[b], c[cc], c[dd]]
            n += [fn] * 4
            t += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        self.put(v, t, slot, np.array(n), np.full(len(v), grey))

    def bar(self, slot, a, b, w, d, n, grey=1.0):
        """A beam from a to b, lying on a surface that faces `n`."""
        a, b = np.array(a, float), np.array(b, float)
        u = unit(b - a)
        self.box(slot, Frame((a + b) / 2, np.cross(u, n), u), w, np.linalg.norm(b - a), d, grey)

    def plate(self, slot, f, w, h, puff=0.12, edge=0.1, grey=1.0, rivets=True):
        """A sheet of iron, centred on a frame: it swells in the middle and has a turned-in edge and rivets round it."""
        k = 5
        s = np.linspace(-1, 1, k)
        U, V = np.meshgrid(s, s)
        z = edge + puff * (1 - U ** 2) * (1 - V ** 2)
        v = [f(u * w / 2, y * h / 2, zz) for u, y, zz in zip(U.ravel(), V.ravel(), z.ravel())]
        nx, ny = 2 * U * (1 - V ** 2) * puff / (w / 2), 2 * V * (1 - U ** 2) * puff / (h / 2)
        n = unit(f.n + nx.reshape(-1, 1) * f.r + ny.reshape(-1, 1) * f.u)
        t = [(j * k + i, j * k + i + 1, j * k + k + i + 1, j * k + k + i) for j in range(k - 1) for i in range(k - 1)]
        self.put(v, t, slot, n, np.full(k * k, grey))
        for sx, sy, r in ((0, -1, 0), (1, 0, 1), (0, 1, 2), (-1, 0, 3)):
            a = {0: ((-1, -1), (1, -1)), 1: ((1, -1), (1, 1)), 2: ((1, 1), (-1, 1)), 3: ((-1, 1), (-1, -1))}[r]
            c = [f(a[0][0] * w / 2, a[0][1] * h / 2, -0.05), f(a[1][0] * w / 2, a[1][1] * h / 2, -0.05), f(a[1][0] * w / 2, a[1][1] * h / 2, edge), f(a[0][0] * w / 2, a[0][1] * h / 2, edge)]
            self.put(c, [(0, 1, 2), (0, 2, 3)], slot, np.tile(f.r * sx + f.u * sy, (4, 1)), np.full(4, grey * 0.7))
        if rivets:
            for x in np.linspace(-1, 1, max(2, int(w / 0.75) + 1)):
                for y in (-1, 1):
                    self.rivet(f(x * (w / 2 - 0.13), y * (h / 2 - 0.13), edge), f.n)
            for y in np.linspace(-1, 1, max(2, int(h / 0.75) + 1))[1:-1]:
                for x in (-1, 1):
                    self.rivet(f(x * (w / 2 - 0.13), y * (h / 2 - 0.13), edge), f.n)

    def rivet(self, at, n, r=0.075, slot='rivet'):
        n = unit(np.array(n, float))
        s = unit(np.cross(n, Y if abs(n[1]) < 0.9 else X))
        t = np.cross(n, s)
        a = np.arange(5) / 5 * math.tau
        ring = np.outer(np.cos(a), s) + np.outer(np.sin(a), t)
        self.put(np.concatenate([at + ring * r, [at + n * r * 0.75]]), [(i, (i + 1) % 5, 5) for i in range(5)], slot, np.concatenate([unit(ring + n * 0.6), [n]]), solid=False)

    def ring(self, slot, at, n, r, thick, seg=22, tube=7):
        """A round rim."""
        n = unit(np.array(n, float))
        s = unit(np.cross(n, Y if abs(n[1]) < 0.9 else X))
        t = np.cross(n, s)
        a = np.linspace(0, math.tau, seg + 1)
        self.tube(slot, np.array(at, float) + (np.outer(np.cos(a), s) + np.outer(np.sin(a), t)) * r, thick, tube)

    def rod(self, slot, a, b, r0, r1=None, seg=10, grey=1.0, caps=True):
        a, b = np.array(a, float), np.array(b, float)
        w = unit(b - a)
        s = unit(np.cross(w, Y if abs(w[1]) < 0.9 else X))
        t = np.cross(w, s)
        q = np.arange(seg) / seg * math.tau
        d = np.outer(np.cos(q), s) + np.outer(np.sin(q), t)
        r1 = r0 if r1 is None else r1
        slope = (r0 - r1) / max(1e-6, np.linalg.norm(b - a))
        self.put(np.concatenate([a + d * r0, b + d * r1]), rows_faces(seg, 1)[:, ::-1], slot, np.tile(unit(d + w * slope), (2, 1)), np.full(seg * 2, grey))
        if caps:
            for c, r, k in ((a, r0, -1), (b, r1, 1)):
                f = [(i, (i + 1) % seg, seg)[::k] for i in range(seg)]
                self.put(np.concatenate([c + d * r, [c]]), f, slot, np.tile(w * k, (seg + 1, 1)), np.full(seg + 1, grey * 0.9), solid=False)

    def pipe(self, slot, pts, r, flanges=True):
        """A pipe with round elbows, and a collar at each joint."""
        p = [np.array(k, float) for k in pts]
        path = [p[0]]
        for a, b, c in zip(p, p[1:], p[2:]):
            d0, d1 = unit(a - b), unit(c - b)
            for t in np.linspace(0, 1, 6):
                path.append(b + d0 * r * 2.4 * (1 - t) ** 2 + d1 * r * 2.4 * t ** 2)
        path.append(p[-1])
        self.tube(slot, path, r, 9, solid=True)
        if flanges:
            for a, b in zip(p, p[1:]):
                L, w = np.linalg.norm(b - a), unit(b - a)
                for k in (r * 3.2, L - r * 3.2):
                    if L > r * 8:
                        self.rod('rivet', a + w * (k - r * 0.25), a + w * (k + r * 0.25), r * 1.32, seg=10)

    def gear(self, slot, at, n, r, teeth, thick=0.35, turn=0.0):
        f = Frame(at, unit(np.cross(Y if abs(n[1]) < 0.9 else X, n)), Y if abs(n[1]) < 0.9 else Z)
        a = np.arange(teeth * 4) / (teeth * 4) * math.tau + turn
        rad = np.where(np.arange(teeth * 4) % 4 < 2, r, r * 0.84)
        rim = [f(math.cos(q) * k, math.sin(q) * k, thick) for q, k in zip(a, rad)]
        hub = [f(math.cos(q) * r * 0.62, math.sin(q) * r * 0.62, thick) for q in a]
        m = len(a)
        self.put(rim + hub, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], slot, np.tile(f.n, (2 * m, 1)))
        low = [f(math.cos(q) * k, math.sin(q) * k, 0) for q, k in zip(a, rad)]
        self.put(low + rim, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], slot, np.tile([unit(f.r * math.cos(q) + f.u * math.sin(q)) for q in a], (2, 1)), np.full(2 * m, 0.8))
        for k in range(5):
            q = k / 5 * math.tau + turn
            self.bar(slot, f(math.cos(q) * r * 0.15, math.sin(q) * r * 0.15, thick * 0.3), f(math.cos(q) * r * 0.68, math.sin(q) * r * 0.68, thick * 0.3), r * 0.16, thick * 0.5, f.n)
        self.rod('brass', f(0, 0, 0), f(0, 0, thick * 1.5), r * 0.22, r * 0.18)

    def porthole(self, at, n, r):
        self.ring('brass', np.array(at) + unit(np.array(n, float)) * 0.08, n, r, r * 0.17)
        n = unit(np.array(n, float))
        s = unit(np.cross(n, Y))
        a = np.arange(16) / 16 * math.tau
        d = np.outer(np.cos(a), s) + np.outer(np.sin(a), np.cross(n, s))
        self.put(np.concatenate([at + d * r + n * 0.06, [at + n * 0.1]]), [(i, (i + 1) % 16, 16) for i in range(16)], 'glow', np.tile(n, (17, 1)), solid=False)
        for k in range(8):
            q = k / 8 * math.tau
            self.rivet(at + (s * math.cos(q) + np.cross(n, s) * math.sin(q)) * r * 1.32 + n * 0.05, n, 0.06)

    # ----- roofs -----
    def tile(self, slot, f, w, h, round_=0.0, thick=0.09, grey=1.0):
        """One roof tile. The frame is at the middle of its lower edge, `u` runs up the roof."""
        k = 4 if round_ else 2
        x = np.linspace(-1, 1, k + 1)
        lift = round_ * np.sqrt(np.clip(1 - x ** 2, 0, 1))
        lo = [f(a * w / 2, 0, thick + z) for a, z in zip(x, lift)]
        hi = [f(a * w / 2, h, 0.02 + z * 0.8) for a, z in zip(x, lift)]
        n = [unit(f.n + f.r * a * (0.75 if round_ else 0.06)) for a in x]
        m = k + 1
        self.put(lo + hi, [(i, i + 1, m + i + 1, m + i) for i in range(k)], slot, np.array(n * 2), np.concatenate([np.full(m, grey), np.full(m, grey * 0.62)]))
        under = [f(a * w / 2, 0.02, -0.02) for a in x]
        self.put(under + lo, [(i, i + 1, m + i + 1, m + i) for i in range(k)], slot, np.tile(-f.u, (2 * m, 1)), np.full(2 * m, grey * 0.72), solid=False)

    def roof(self, slots, f, w, h, tw, th, round_=0.0, taper=0.0):
        """Rows of tiles up a slope from a frame at its lower left corner; `taper` draws both ends in towards the top."""
        rng = self.rng
        rows = max(1, int(round(h / th)))
        for j in range(rows):
            y = j * h / rows
            inset = taper * y / h
            span = w - 2 * inset
            n = max(1, int(round(span / tw)))
            off = 0.5 * (j % 2) if not round_ else 0
            for i in range(n):
                x = inset + (i + 0.5 + (off if i < n - 1 else 0)) * span / n
                self.tile(slots[rng.integers(len(slots))], f.at(x, y, 0.02, rng.normal(0, 0.03), rng.normal(0, 0.02)), span / n * 0.97, h / rows * 1.22, round_, 0.1 + 0.03 * rng.random(), rng.uniform(0.86, 1.08))

    def cone(self, slots, at, r, h, rows, tw):
        """Slates round a cone, from its foot; and a ball and spike on its tip."""
        at, slope = np.array(at, float), math.hypot(r, h)
        for j in range(rows):
            t = j / rows
            rr = r * (1 - t) + 0.05
            n = max(5, int(round(math.tau * rr / tw)))
            for i in range(n):
                a = (i + 0.5 * (j % 2)) / n * math.tau
                out = np.array([math.sin(a), 0, math.cos(a)])
                f = Frame(at + out * rr + Y * h * t, np.array([math.cos(a), 0, -math.sin(a)]), -out * r / slope + Y * h / slope)
                self.tile(slots[self.rng.integers(len(slots))], f, math.tau * rr / n * 0.98, slope / rows * 1.22, 0, 0.1, self.rng.uniform(0.84, 1.1))
        self.ring('iron2', at, Y, r + 0.02, 0.11, 26, 6)

    def finial(self, at, s=1.0):
        at = np.array(at, float)
        self.rod('brass', at, at + Y * 0.9 * s, 0.09 * s, 0.03 * s, 7)
        self.ball('brass', at + Y * 0.3 * s, (0.2 * s,) * 3, 10, 7)

    # ----- timber walls -----
    def wall(self, f, w, h, shutter, lit=True, flowers=True):
        """Beams, windows and shutters in relief over a wall painted by timberWall; `f` is its lower left corner."""
        rng = self.rng
        for x in list(np.arange(0, w - 0.3, 4)) + [w - 0.02]:
            self.bar('beam', f(min(x + 0.02, w - 0.12), 0), f(min(x + 0.02, w - 0.12), h), 0.42, 0.17, f.n, rng.uniform(0.9, 1.08))
        for y0 in np.arange(0, h, 4):
            for y, t in ((y0 + 1.42, 0.24), (y0 + 3.92, 0.24)):
                if y < h - 0.1:
                    self.bar('beam', f(0, y), f(w, y), t, 0.14, f.n, rng.uniform(0.9, 1.08))
            for x0 in np.arange(0, w - 1.2, 4):
                for a, b in ((0.24, 1.44), (3.76, 2.56)):
                    if x0 + max(a, b) < w:
                        self.bar('beam', f(x0 + a, y0 + 1.35), f(x0 + b, y0 + 0.03), 0.19, 0.1, f.n)
                if x0 + 2.75 > w or y0 + 3.45 > h:
                    continue
                c = f.at(x0 + 2, y0 + 2.6)
                for s in (-1, 1):
                    self.box('sill', c.at(s * 0.64, 0), 0.16, 1.66, 0.2)
                    self.box('sill', c.at(0, s * 0.78), 1.42, 0.16, 0.2)
                    # shutters, not quite folded back
                    if x0 + 2 + s * 1.35 < w:
                        swing = rng.uniform(0.12, 0.4)
                        r = unit(f.r * math.cos(swing) + f.n * math.sin(swing) * s)
                        leaf = Frame(c(s * 0.74, 0, 0.12) + r * s * 0.32, r, f.u)
                        self.box(shutter, leaf, 0.6, 1.52, 0.07, rng.uniform(0.9, 1.05))
                        for k in (-0.5, 0, 0.5):
                            self.box(shutter, leaf.at(0, k, 0.07), 0.5, 0.12, 0.05, 0.8)
                self.box('sill', c.at(0, 0, 0.0), 0.08, 1.5, 0.1)
                self.box('sill', c.at(0, 0.1, 0.0), 1.2, 0.08, 0.1)
                self.box('sill', c.at(0, -0.93, 0.0), 1.66, 0.13, 0.42)
                if flowers:
                    self.box('beam', c.at(0, -0.74, 0.14), 1.3, 0.28, 0.3)
                    for k in range(11):
                        p = c(rng.uniform(-0.6, 0.6), -0.5 + rng.uniform(-0.12, 0.12), 0.3 + rng.uniform(-0.14, 0.18))
                        self.ball('leaf' if k < 5 else ('flower1' if k % 2 else 'flower2'), p, (0.13, 0.11, 0.13) if k < 5 else (0.085,) * 3, 6, 4, solid=False)

    def house(self, x0, x1, y0, y1, z0, z1, faces, shutter):
        w, d, h = x1 - x0, z1 - z0, y1 - y0
        at = {'+z': Frame((x0, y0, z1), X, Y), '-z': Frame((x1, y0, z0), -X, Y), '+x': Frame((x1, y0, z1), -Z, Y), '-x': Frame((x0, y0, z0), Z, Y)}
        for k in faces:
            self.wall(at[k], d if 'x' in k else w, h, shutter)

    def slab(self, slots, c, half, axis, turn, tw, th, round_, high):
        """Tiles over a lean-to roof: a slab with its middle at c, turned about the x or z axis. `high` is its upper side (1 or -1)."""
        c = np.array(c, float)
        if axis == 'z':
            e = np.array([math.cos(turn), math.sin(turn), 0]) * high
            r = Z * high * -1
            w, h = half[2] * 2, half[0] * 2
        else:
            e = np.array([0, -math.sin(turn), math.cos(turn)]) * high
            r = X * high * -1
            w, h = half[0] * 2, half[2] * 2
        n = np.cross(r, e)
        if n[1] < 0:
            r, n = -r, -n
        self.roof(slots, Frame(c - e * h / 2 - r * w / 2 + n * 0.14, r, e), w, h, tw, th, round_)


TILES, SLATES, IRON = ('tile1', 'tile2', 'tile3'), ('slate1', 'slate2'), ('iron', 'iron2', 'rust', 'rust2')


def hull():
    m = Works('castle_hull', 7)
    rng = m.rng
    front = Frame((0, 0, 17.72), X, Y)
    # ----- the face: plates like the scales of a cheek, either side of the door -----
    for s in (-1, 1):
        for j, y in enumerate((4.9, 7.0, 9.1, 11.2)):
            for i, x in enumerate((4.55, 6.5, 7.75)):
                w = (2.3, 2.1, 1.3)[i]
                m.plate(IRON[rng.integers(4)], front.at(s * (x + 0.1 * rng.normal()), y + 0.08 * rng.normal(), 0.02 + 0.05 * ((i + j) % 2), rng.normal(0, 0.035), -0.05), w, 2.3, 0.1, 0.1, rng.uniform(0.85, 1.1))
        # jowls that hang below, and a heavy brow over each eye, tipped like a frown
        m.plate('rust', front.at(s * 6.2, 3.7, 0.05, s * 0.12, -0.12), 4.0, 1.5, 0.3, 0.14)
        for k in range(3):
            m.plate(('iron', 'iron2', 'iron')[k], front.at(s * (4.7 + (k - 1) * 1.25), 15.72 - 0.1 * abs(k - 1), 0.25, -s * 0.2, 0.75), 1.45, 1.3, 0.12, 0.12)
        for k in range(12):
            a = k / 12 * math.tau
            m.rivet(front(s * 4.7 + math.cos(a) * 1.32, 14.0 + math.sin(a) * 1.32, 0.22), Z, 0.1)
        m.ring('iron2', front(s * 4.7, 14.0, 0.02), Z, 1.72, 0.16, 28, 6)
        # the lit glass of the eye, behind its bars
        m.rod('glow', front(s * 4.7, 14.0, -0.1), front(s * 4.7, 14.0, 0.05), 1.2, seg=24)
        # ear-like funnels at the corners
        m.pipe('copper', [(s * 8.5, 12.5, 16.9), (s * 10.0, 12.5, 16.9), (s * 10.0, 14.6, 16.9)], 0.3)
        m.rod('copper', (s * 10.0, 14.5, 16.9), (s * 10.0, 15.5, 16.9), 0.32, 0.85, 14)
    # the door's arch: wedge-shaped stones of iron with a crest on top
    for k in range(13):
        a = math.pi * (k + 0.5) / 13
        p = np.array([math.cos(a) * 3.45, 11.6 + math.sin(a) * 1.85, 17.72])
        n = unit(np.array([math.cos(a) / 3.45, math.sin(a) / 1.85, 0]))
        m.box('iron2' if k % 2 else 'iron', Frame(p, np.cross(n, Z), n), 0.86, 0.72, 0.34, rng.uniform(0.88, 1.08))
    for s in (-1, 1):
        for y in np.arange(5.95, 11.5, 0.95):
            m.box('iron2' if int(y * 2) % 2 else 'iron', front.at(s * 3.48, y + 0.1), 0.66, 0.9, 0.34, rng.uniform(0.88, 1.08))
    # rings and struts on the pipe of a nose
    for z, r in ((17.9, 0.74), (18.35, 0.64), (18.7, 0.64)):
        m.rod('iron2', (0, 13.3, z), (0, 13.3, z + 0.16), r, seg=16)
    # teeth: a row of iron tusks under the lip
    for i in range(9):
        x = (i - 4) * 1.02
        m.rod('ivory', (x, 3.75, 18.5), (x * 1.02, 2.85 - 0.25 * (i % 2), 18.85), 0.3, 0.05, 8)
    m.plate('iron', Frame((0, 4.3, 19.0), X, Y), 9.3, 1.3, 0.16, 0.1)

    # ----- the sides: sheets lapped over each other, like patched armour -----
    for s in (-1, 1):
        side = Frame((s * 7.62, 0, 0), -Z * s, Y)
        for j, y in enumerate((5.7, 8.2, 10.7, 13.1)):
            for i in range(11):
                z = -16.6 + i * 3.05 + 1.2 * (j % 2)
                if z > 14.6 or rng.random() < 0.06:
                    continue
                m.plate(IRON[rng.integers(4)], side.at(-s * z, y + rng.normal(0, 0.12), 0.02 + 0.1 * rng.random(), rng.normal(0, 0.045), rng.normal(-0.04, 0.03)), rng.uniform(2.7, 3.5), rng.uniform(2.3, 2.8), 0.14, 0.1, rng.uniform(0.8, 1.12), rivets=j != 0)
        # eaves of small plates along the top edge, and a gutter pipe under them
        for i in range(17):
            m.plate(IRON[(i * 3) % 4], Frame((s * 7.95, 15.0, -16.8 + i * 1.95), -Z * s, Y).at(0, 0, 0.02, rng.normal(0, 0.05), -0.25), 1.85, 1.15, 0.08, 0.08, rng.uniform(0.85, 1.1), rivets=False)
        # ribs under the belly
        for z in np.arange(-15, 15, 3.0):
            a = np.linspace(0, math.pi / 2, 7)
            m.tube('iron2', np.stack([s * np.sin(a) * 5.8, 4.5 - np.cos(a) * 2.5, np.full(7, z)], 1), 0.2, 6)
        # the works round each hip: a gear behind the joint, with a smaller one driving it
        for z in (-9, 9):
            m.gear('iron2', (s * 7.85, 4.7, z), (s, 0, 0), 2.25, 16, 0.3)
            m.gear('brass', (s * 7.9, 7.35, z - 1.75), (s, 0, 0), 1.0, 10, 0.4, 0.2)
            m.ring('iron', (s * 8.75, 4.7, z), (s, 0, 0), 1.72, 0.18, 22, 6)
    # portholes where the sides are clear
    for z in (-1.8, 12.6):
        m.porthole(np.array((-7.95, 13.0, z)), (-1, 0, 0), 0.62)
    for z in (1.6, -7.0):
        m.porthole(np.array((7.95, 13.0, z)), (1, 0, 0), 0.62)
    # pipes: along the flanks, up over the edge and into the houses
    m.pipe('copper', [(-8.5, 6.2, 11.5), (-8.5, 6.2, -5.5), (-8.5, 14.4, -5.5), (-8.5, 14.4, -7.2), (-7.0, 14.4, -7.2)], 0.24)
    m.pipe('iron2', [(-8.45, 5.2, -5.2), (-8.45, 5.2, 13.4), (-8.45, 12.2, 13.4), (-7.0, 12.2, 13.4)], 0.3)
    m.pipe('copper', [(8.5, 11.8, 13.6), (8.5, 11.8, 2.2), (8.5, 16.6, 2.2), (6.5, 16.6, 2.2)], 0.26)
    m.pipe('rust', [(8.6, 6.2, -7.2), (8.6, 6.2, -17.0), (8.6, 10.6, -17.0), (6.0, 10.6, -17.0)], 0.34)
    m.pipe('copper', [(8.5, 7.6, -14.2), (8.5, 11.9, -14.2), (8.5, 11.9, -7.0), (8.5, 9.0, -7.0)], 0.2)
    m.pipe('iron2', [(-9.6, 10.3, -9.5), (-9.6, 12.2, -9.5), (-7.0, 12.2, -9.5)], 0.28)
    # dials and a valve wheel on the boiler, which gets staves and rivets
    for k in range(18):
        a = k / 18 * math.tau
        o = np.array([math.cos(a), math.sin(a), 0])
        for z in (-15.2, -11.5, -7.8):
            m.rivet(np.array((-9.6, 8.0, z)) + o * 2.56, o, 0.09)
    m.ball('rust2', (-9.6, 8.0, -7.4), (2.35, 2.35, 0.9), 20, 10)
    m.ball('rust2', (-9.6, 8.0, -15.7), (2.35, 2.35, 0.9), 20, 10)
    for k, (y, r) in enumerate(((8.9, 0.5), (7.6, 0.36))):
        m.ring('brass', (-9.6 + 0.5 * k, y, -6.55), Z, r, 0.08, 18, 6)
        m.rod('ivory', (-9.6 + 0.5 * k, y, -6.7), (-9.6 + 0.5 * k, y, -6.52), r, seg=16)
    m.ring('red', (-10.6, 7.9, -6.6), Z, 0.55, 0.08, 18, 6)
    for k in range(3):
        a = k / 3 * math.pi
        d = np.array([math.cos(a), math.sin(a), 0]) * 0.55
        m.rod('red', np.array((-10.6, 7.9, -6.6)) - d, np.array((-10.6, 7.9, -6.6)) + d, 0.05, seg=5)
    # the gun turret: staves, hoops and slates; slates on the corner towers
    for k in range(16):
        a = k / 16 * math.tau
        o = np.array([math.sin(a), 0, math.cos(a)])
        m.plate(IRON[k % 4], Frame(np.array((9.8, 10.5, -3.5)) + o * 2.42, np.array([math.cos(a), 0, -math.sin(a)]), Y), 0.92, 5.4, 0.06, 0.08, rng.uniform(0.85, 1.08), rivets=False)
    for y in (7.7, 10.4, 13.3):
        m.ring('iron2', (9.8, y, -3.5), Y, 2.6, 0.17, 26, 6)
    m.cone(SLATES, (9.8, 13.95, -3.5), 3.05, 2.45, 6, 0.75)
    m.finial((9.8, 16.3, -3.5), 1.2)
    for s in (-1, 1):
        m.cone(SLATES, (s * 8.0, 15.95, 15.0), 2.25, 2.65, 6, 0.62)
        for y in (6.5, 9.4, 12.3, 15.2):
            m.ring('iron2', (s * 8.0, y, 15.0), Y, 1.8, 0.15, 22, 6)
        for k in range(5):
            m.box('dark', Frame((s * 9.62 + 0.0, 10.9, 15.0), -Z * s, Y).at(0, -3.6 + 0 * k, 0.12), 0.26, 1.2, 0.05)
    # the houses hung on the sides
    m.house(-11.4, -7.6, 7.2, 12.8, 1.5, 9.5, ('-x', '+z', '-z'), 'green')
    m.slab(TILES, (-9.8, 13.7, 5.5), (2.6, 0.13, 4.6), 'z', 0.4, 0.62, 0.62, 0.13, 1)
    m.house(7.6, 10.6, 5.6, 10.8, 5, 12, ('+x', '+z', '-z'), 'red')
    m.slab(SLATES, (9.3, 11.5, 8.5), (2.0, 0.13, 4.0), 'z', -0.45, 0.62, 0.55, 0, -1)
    m.finish(reach=0.9, dark=0.42, rays=14)


def top():
    m = Works('castle_top', 9)
    rng = m.rng
    # ----- the house on the forehead: beams, a tiled gable roof, barge boards, a window in the gable -----
    m.house(-6.6, 6.6, 15.4, 20.8, 8.5, 16.2, ('+z', '+x', '-x', '-z'), 'green')
    half, rise, z0, z1 = 7.2, 4.4, 12.35 - 4.45, 12.35 + 4.45
    ang = math.atan2(rise, half)
    for s in (-1, 1):
        up = np.array([-s * math.cos(ang), math.sin(ang), 0])
        r = -Z * s
        n = np.cross(r, up)
        o = np.array([s * (half + 0.15), 20.72, z0 if s < 0 else z1]) + n * 0.17
        m.roof(TILES, Frame(o, r, up), z1 - z0, math.hypot(half, rise) + 0.15, 0.6, 0.72, 0.14)
        for z in (z0 - 0.05, z1 + 0.05):
            m.bar('beam', (s * (half + 0.3), 20.5, z), (0, 25.2, z), 0.3, 0.42, n)
    for z in np.arange(z0 + 0.3, z1, 0.62):
        m.rod('tile2', (0, 25.42, z - 0.36), (0, 25.36, z + 0.36), 0.27, 0.23, 8, rng.uniform(0.88, 1.08))
    m.finial((0, 25.5, z1 - 0.1), 1.3)
    gable = Frame((0, 20.8, 16.2), X, Y)
    for a, b in (((-6.4, 0.1), (6.4, 0.1)), ((-3.0, 0.1), (-3.0, 2.4)), ((3.0, 0.1), (3.0, 2.4)), ((-2.9, 0.3), (-0.6, 3.6)), ((2.9, 0.3), (0.6, 3.6))):
        m.bar('beam', gable(*a, 0.02), gable(*b, 0.02), 0.32, 0.18, Z)
    m.porthole(gable(0, 1.7, 0.05), Z, 0.7)
    # brackets under the overhanging floor
    for x in np.arange(-6, 6.1, 2.0):
        m.bar('beam', (x, 15.35, 16.15), (x, 16.1, 17.1), 0.25, 0.25, unit(np.array([0, 1, -1.0])))
    m.bar('beam', (-6.8, 15.5, 16.25), (6.8, 15.5, 16.25), 0.4, 0.3, Z)

    # ----- the round tower: plates in rings, hoops, a ladder, a ring of little windows, slates -----
    c = np.array([-3.2, 0, -3.5])
    for j, y in enumerate((16.6, 19.4, 22.3, 25.4 + 3.0)):
        for k in range(12):
            a = (k + 0.5 * (j % 2)) / 12 * math.tau
            o = np.array([math.sin(a), 0, math.cos(a)])
            m.plate(IRON[rng.integers(4)], Frame(c + o * (3.28 if y < 25 else 3.12) + Y * y, np.array([math.cos(a), 0, -math.sin(a)]), Y).at(0, 0, 0.0, rng.normal(0, 0.03)), 1.8, 2.7 if y < 25 else 1.9, 0.12, 0.08, rng.uniform(0.82, 1.1), rivets=y > 20)
    for i in range(8):
        a = -0.6 + i * 0.75
        o = np.array([math.sin(a), 0, math.cos(a)])
        m.ring('brass', c + o * 3.4 + Y * 26.6, o, 0.6, 0.11, 16, 6)
    for k in range(20):
        a = k / 20 * math.tau
        o = np.array([math.sin(a), 0, math.cos(a)])
        m.bar('beam', c + o * 3.1 + Y * 29.3, c + o * 3.75 + Y * 30.35, 0.2, 0.2, o)
    m.cone(SLATES, c + Y * 30.4, 4.05, 6.65, 13, 0.68)
    # two dormers in the cone
    for a in (0.35, 2.6, 4.4):
        o, r = np.array([math.sin(a), 0, math.cos(a)]), np.array([math.cos(a), 0, -math.sin(a)])
        f = Frame(c + o * 3.05 + Y * 31.75, r, Y)
        m.box('wall', f.at(0, 0, -1.2), 1.15, 1.3, 1.55)
        m.box('glow', f.at(0, -0.05, 0.36), 0.6, 0.75, 0.03)
        for s in (-1, 1):
            m.box('beam', f.at(s * 0.42, 0, 0.33), 0.2, 1.3, 0.12)
            sl = Frame(f(s * 0.86, 0.5, -1.2), r * 0 + o, unit(np.cross(o, r) * 0 + Y * 0.62 - r * s))
            fr = Frame(f(s * 0.86, 0.5, 0.6 if s > 0 else -1.4), -o if s > 0 else o, unit(Y * 0.75 - r * s))
            m.roof(TILES, fr, 2.0, 1.15, 0.5, 0.4, 0)
    # the lantern room on top
    for k in range(8):
        a = k / 8 * math.tau
        o = np.array([math.sin(a), 0, math.cos(a)])
        m.box('glow', Frame(c + o * 1.06 + Y * 37.7, np.array([math.cos(a), 0, -math.sin(a)]), Y), 0.42, 1.1, 0.05)
        m.rod('iron2', c + o * 1.2 + Y * 36.7 + 0, c + o * 1.15 + Y * 38.9, 0.07, seg=5)
    for y in (36.75, 38.85):
        m.ring('brass', c + Y * y, Y, 1.22, 0.12, 20, 6)
    # rungs up the back of the tower
    for s in (-1, 1):
        m.rod('iron2', c + np.array([-3.65, 15.6, s * 0.4]), c + np.array([-3.45, 29.4, s * 0.4]), 0.06, seg=5)
    for y in np.arange(16, 29.2, 0.6):
        m.rod('iron2', c + np.array([-3.6, y, -0.4]), c + np.array([-3.6, y, 0.4]), 0.045, seg=4, caps=False)

    # ----- the tall house on the right: beams, and a hipped roof of slates -----
    m.house(0.8, 7.4, 15.4, 22.6, -9, 2.5, ('+x', '+z', '-z', '-x'), 'red')
    hx, hz, hy = 3.68, 6.08, 4.0
    mid = np.array([4.1, 22.6, -3.25])
    for r, out, w, d in ((X, Z, hx * 2, hz), (-X, -Z, hx * 2, hz), (-Z, X, hz * 2, hx), (Z, -X, hz * 2, hx)):
        up = unit(-out * d + Y * hy)
        m.roof(SLATES, Frame(mid + out * d - r * w / 2 + np.cross(r, up) * 0.03, r, up), w, math.hypot(d, hy) * 0.98, 0.62, 0.6, 0, taper=w / 2 * 0.97)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.rod('iron2', mid + (sx * hx, 0.1, sz * hz), mid + (0, hy + 0.1, 0), 0.13, seg=6)
    m.finial(mid + (0, hy, 0), 1.6)

    # ----- the low house at the back left -----
    m.house(-7.2, -1.0, 15.4, 19.6, -17.5, -9.5, ('-x', '-z', '+x'), 'green')
    m.slab(TILES, (-4.1, 20.4, -13.5), (3.6, 0.14, 4.6), 'x', -0.28, 0.62, 0.7, 0.13, 1)

    # ----- odds and ends: chimney pots and hoops, pipes, a skylight, washing-line posts, crates -----
    for x, y, z, r, brick in ((-5.4, 28.2, 10.4, 0.75, 1), (5.6, 31.5, -1.6, 0.6, 0), (-0.4, 33.8, -6.4, 0.7, 1), (6.3, 29.6, -8.2, 0.5, 0), (-5.6, 25.6, -15.0, 0.65, 1)):
        for k in (1.4, 3.4):
            m.ring('iron2', (x, y - k, z), Y, r * 1.08, 0.1, 16, 6)
        if brick:
            for k in range(8):
                a = k / 8 * math.tau
                m.box('brick', Frame((x + math.sin(a) * r * 1.32, y - 0.35, z + math.cos(a) * r * 1.32), (math.cos(a), 0, -math.sin(a)), Y), r * 0.95, 0.34, 0.16, rng.uniform(0.85, 1.1))
            m.rod('pot', (x, y + 0.2, z), (x, y + 0.75, z), r * 0.8, r * 0.62, 12)
        else:
            m.rod('iron', (x, y + 0.2, z), (x, y + 0.5, z), r * 1.35, r * 1.0, 12)
            for k in range(3):
                a = k / 3 * math.tau
                m.rod('iron2', (x + math.sin(a) * r, y + 0.2, z + math.cos(a) * r), (x + math.sin(a) * r, y + 1.0, z + math.cos(a) * r), 0.05, seg=4)
            m.rod('iron', (x, y + 0.95, z), (x, y + 1.45, z), r * 1.6, 0.05, 12)
    m.pipe('copper', [(7.7, 15.5, 7.4), (7.7, 18.8, 7.4), (7.7, 18.8, 2.0), (7.7, 24.0, 2.0), (6.0, 24.0, 2.0)], 0.24)
    m.pipe('iron2', [(-7.0, 16.6, 8.0), (-7.0, 16.6, 1.2), (-5.4, 16.6, 1.2), (-5.4, 23.0, 0.4), (-4.4, 23.0, -1.6)], 0.27)
    m.pipe('copper', [(0.2, 15.5, 5.2), (0.2, 20.0, 5.2), (0.2, 20.0, 1.0), (-1.6, 20.0, -0.6)], 0.22)
    m.rod('copper', (3.6, 15.4, 5.4), (3.6, 18.2, 5.4), 1.15, seg=18)
    m.ball('copper', (3.6, 18.2, 5.4), (1.15, 0.7, 1.15), 18, 10)
    for y in (15.9, 17.0, 18.1):
        m.ring('brass', (3.6, y, 5.4), Y, 1.18, 0.09, 20, 6)
    m.gear('brass', (3.6, 17.0, 6.6), Z, 0.7, 9, 0.2)
    for x, z, s in ((-6.2, 5.6, 0.9), (-5.2, 6.4, 0.7), (6.6, 4.4, 0.8), (-6.4, -7.6, 1.0)):
        for y in (0,) if s < 0.9 else (0, 1):
            f = Frame((x + 0.1 * y, 15.4 + s * (y + 0.5) * 0.98, z), unit(np.array([1, 0, 0.3 * (y + 1)])), Y)
            m.box('crate', Frame(f(0, 0, -s / 2), f.r, f.u), s, s, s, rng.uniform(0.85, 1.05))
    # rail posts along the roof's edge
    for s in (-1, 1):
        for z in np.arange(-17.5, 8, 1.7):
            m.rod('iron2', (s * 7.7, 15.4, z), (s * 7.7, 16.5, z), 0.06, seg=5)
            m.ball('brass', (s * 7.7, 16.55, z), (0.11,) * 3, 7, 5, solid=False)
        m.rod('iron2', (s * 7.7, 16.4, -17.5), (s * 7.7, 16.4, 7.7), 0.05, seg=5)
    m.finish(reach=0.9, dark=0.42, rays=14)


def legs():
    # the thigh: an iron drum that narrows, hooped and riveted, with a piston down its back
    m = Works('castle_thigh', 11)
    m.rod('iron', (0, 0.6, 0), (0, -7.7, 0), 1.3, 0.82, 18)
    m.ball('iron2', (0, 0.1, 0), (1.55, 1.55, 1.55), 20, 12)
    for y in (-1.6, -3.4, -5.2, -7.0):
        r = 1.3 - 0.48 * (0.6 - y) / 8.3
        m.ring('iron2', (0, y, 0), Y, r + 0.02, 0.14, 22, 6)
        for k in range(12):
            a = k / 12 * math.tau
            o = np.array([math.sin(a), 0, math.cos(a)])
            m.rivet(o * (r + 0.02) + Y * (y - 0.45), o, 0.075)
    for k in range(6):
        a = (k + 0.5) / 6 * math.tau
        o, r = np.array([math.sin(a), 0, math.cos(a)]), np.array([math.cos(a), 0, -math.sin(a)])
        m.plate(('rust', 'iron2', 'rust2')[k % 3], Frame(o * 1.1 + Y * -2.5, r, unit(Y * 8 + o * 0.45)), 1.0, 1.5, 0.05, 0.1, rivets=False)
        m.plate(('iron2', 'rust', 'iron')[k % 3], Frame(o * 0.98 + Y * -4.3, r, unit(Y * 8 + o * 0.45)), 0.9, 1.5, 0.05, 0.1, rivets=False)
    m.rod('brass', (0, -0.9, -1.65), (0, -4.2, -1.45), 0.34, seg=12)
    m.rod('ivory', (0, -4.2, -1.45), (0, -7.4, -0.95), 0.17, seg=10)
    for y, z in ((-0.9, -1.65), (-4.2, -1.45)):
        m.ring('iron2', (0, y, z), Y, 0.36, 0.09, 14, 6)
    m.ball('brass', (0, -8.2, 0), (1.12, 1.12, 1.12), 18, 12)
    for s in (-1, 1):
        m.rod('iron2', (s * 0.8, -8.2, 0), (s * 1.3, -8.2, 0), 0.6, 0.5, 12)
    m.finish(reach=0.7, dark=0.45, rays=14)

    # the shank: a bird's, with lapped scutes down the front and small scales behind
    m = Works('castle_shin', 13)
    m.rod('scale2', (0, 0.2, 0), (0, -8.8, 0), 0.7, 0.5, 14, 0.8)
    rows = 17
    for j in range(rows):
        t = (j + 0.5) / rows
        y, r = -0.2 - 8.4 * t, 0.74 - 0.2 * t
        for k in range(9):
            a = (k + 0.5 * (j % 2)) / 9 * math.tau
            o = np.array([math.sin(a), 0, math.cos(a)])
            big = max(0.0, math.cos(a))
            f = Frame(o * r + Y * (y - 0.32), np.array([-math.cos(a), 0, math.sin(a)]) * -1, unit(Y * 1 - o * 0.16))
            m.tile('scale1' if (j + k) % 3 else 'scale2', f, math.tau * r / 9 * (0.98 + 0.12 * big), 0.72, 0.07 + 0.07 * big, 0.07, m.rng.uniform(0.86, 1.1))
    m.finish(reach=0.35, dark=0.55, rays=12)

    # the foot, from the ankle: three long toes forward and one back, with scutes and hooked claws
    m = Works('castle_foot', 15)
    m.ball('scale2', (0, -0.3, 0.25), (1.0, 0.62, 1.2), 18, 12)
    m.ball('scale1', (0, 0.05, -0.05), (0.78, 0.7, 0.78), 16, 10)
    for a, L, r, back in ((-0.55, 3.0, 0.42, 0), (0, 3.7, 0.46, 0), (0.55, 3.0, 0.42, 0), (0, 1.9, 0.34, 1)):
        d = np.array([math.sin(a), 0, math.cos(a) * (-1 if back else 1)])
        p0 = np.array([0, -0.45, -0.2 if back else 0.6])
        p2 = p0 + d * L
        p2[1] = -0.78
        p1 = p0 * 0.55 + p2 * 0.45 + Y * 0.45
        t = np.linspace(0, 1, 13)[:, None]
        path = p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t ** 2
        # knuckles
        rad = r * (1 - 0.5 * t[:, 0]) * (1 + 0.1 * np.sin(t[:, 0] * math.pi * 6))
        m.tube('scale2', path, rad, 10, solid=True)
        side = np.cross(Y, d)
        for i in range(1, 12):
            w = unit(path[min(i + 1, 12)] - path[i - 1])
            n = np.cross(w, side)
            n = n if n[1] > 0 else -n
            # (each scute's lower edge points to the claw)
            m.tile('scale1', Frame(path[i] + n * rad[i] * 0.72 + w * 0.12, np.cross(-w, n), -w), rad[i] * 1.75, L / 12 * 1.35, rad[i] * 0.32, 0.05, m.rng.uniform(0.88, 1.08))
        q = np.linspace(0, 1, 7)[:, None]
        c = p2 + d * r * 0.2 + d * r * 2.4 * q + Y * (0.32 * np.sin(q * 2.4) * r * 1.6 - 0.35 * q ** 2 * r * 2)
        m.tube('claw', c, r * 0.5 * np.sqrt(np.clip(1 - q[:, 0] ** 1.6, 0, 1)) + 0.01, 8)
    m.finish(reach=0.5, dark=0.5, rays=14)


def build():
    hull()
    top()
    legs()
