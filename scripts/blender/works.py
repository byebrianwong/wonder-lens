"""
Hard, built things out of the same plain arrays as `pelt.py`: riveted plates, beams, pipes, gears, portholes and roof tiles,
each placed on a `Frame` (a spot on a wall with its own right, up and out).
"""
import math

import numpy as np

from pelt import Pelt, rows_faces, unit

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


def turn(m, slot, prof, n=14, depth=1.0, at=(0, 0, 0), wave=None, grey=None):
    """Turned about y from (height, radius) points given from the top down."""
    y, r = np.array(prof, float).T
    a = np.arange(n) / n * math.tau
    R = np.outer(r, np.ones(n))
    if wave:
        R = R * wave(np.tile(a, (len(y), 1)), np.repeat(y[:, None], n, 1))
    v = np.stack([R * np.sin(a), np.repeat(y[:, None], n, 1), R * np.cos(a) * depth], -1).reshape(-1, 3) + np.array(at, float)
    m.put(v, rows_faces(n, len(y) - 1), slot, grey=None if grey is None else np.repeat(grey, n))


def staves(m, at, r0, r1, h, n, slot='wood', hoops=(0.15, 0.8)):
    """A tub or a barrel of staves with iron hoops."""
    at = np.array(at, float)
    bulge = lambda t: r0 + (r1 - r0) * t + 0.08 * math.sin(t * math.pi) * r0
    for k in range(n):
        a = (k + 0.5) / n * math.tau
        o = np.array([math.sin(a), 0, math.cos(a)])
        s = np.cross(Y, o)
        w = math.pi / n * 0.93
        g = 0.88 + 0.2 * ((k * 7) % 5) / 5
        rows = []
        for t in (0, 0.25, 0.5, 0.75, 1):
            r = bulge(t)
            rows += [at + (0, t * h, 0) + o * r * math.cos(w) - s * r * math.sin(w), at + (0, t * h, 0) + o * r * 1.02, at + (0, t * h, 0) + o * r * math.cos(w) + s * r * math.sin(w)]
        f = [(j * 3 + i, j * 3 + i + 1, j * 3 + i + 4, j * 3 + i + 3) for j in range(4) for i in range(2)]
        m.put(rows, f, slot, np.array([unit(o - s * 0.35), o, unit(o + s * 0.35)] * 5), np.full(15, g))
    a = np.arange(n) / n * math.tau
    lip = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    v = np.concatenate([at + lip * r1 + (0, h, 0), at + lip * r1 * 0.86 + (0, h, 0), at + lip * r0 * 0.8 + (0, h * 0.35, 0), at + lip * 0.001 + (0, h * 0.35, 0)])
    m.put(v, rows_faces(n, 3)[:, ::-1], 'dark', grey=np.repeat([1.1, 0.9, 0.5, 0.4], n))
    for t in hoops:
        r = bulge(t) * 1.035
        q = np.linspace(0, math.tau, n * 2 + 1)
        ring = np.stack([np.sin(q) * r, 0 * q, np.cos(q) * r], 1) + at + (0, t * h, 0)
        nn = np.stack([np.sin(q), 0 * q, np.cos(q)], 1)
        k = len(q)
        m.put(np.concatenate([ring - (0, 0.035, 0), ring + (0, 0.035, 0)]), [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)], 'iron', np.tile(nn, (2, 1)))
