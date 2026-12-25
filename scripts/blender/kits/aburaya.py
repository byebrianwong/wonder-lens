"""
The bathhouse (src/worlds/ghibli/bathhouse.ts): green tiled roofs with their ribs, ridges and gables, and the red timber that
stands off the painted walls: posts, brackets, rafters, balconies. Same frame as the game's: the front faces +z, y 0 is the
ground. TIERS must match the list in bathhouse.ts. `aburaya_porch` is the grand entrance and `aburaya_lamp` a stone lantern
(src/worlds/dream/bathhouse/aburaya.ts), in the ride's own size.
"""
import math

import numpy as np

from pelt import rows_faces, smooth, unit
from works import Frame, Works, X, Y, Z, staves, turn

TIERS = ((44, 9, 30), (38, 8, 26), (32, 8, 22), (24, 7, 18), (16, 7, 12))
BAY, OVER, RISE = 3.2, 2.4, 2.2
P = lambda *p: np.array(p, float)


def slope(m, o, r, half, run, height, top, lift, pitch=0.62, rows=6, shade=1.0, cap=True):
    """
    One side of a tiled roof. `o` is the middle of its eave, `r` runs along the eave and the roof climbs away from it over `run`.
    `height(t)` is how high it is at t (0 at the eave, 1 at the top), `top(x)` where a column of tiles stops (at a hip), and
    `lift(x, t)` turns the corners up.
    """
    o, r = P(*o), P(*r)
    back = np.cross(Y, r)                     # into the building
    n = max(2, round(2 * half / pitch))
    w = 2 * half / n
    def at(x, t):
        return o + r * x + back * run * t + Y * (height(t) + lift(x, t))
    for k in range(n):
        x = -half + (k + 0.5) * w
        a, b = x - w / 2, x + w / 2
        ta, tb = max(0.0, top(a)), max(0.0, top(b))
        tone = shade * (0.9 + 0.2 * (((k * 13) % 7) / 7))
        # the pans: rows that lap over each other
        q = max(1, round(rows * max(ta, tb)))
        v, g = [], []
        for j in range(q):
            t0, t1 = j / q, (j + 1) / q
            up = Y * 0.055
            v += [at(a, ta * t0) + up, at(b, tb * t0) + up, at(b, tb * t1), at(a, ta * t1), at(a, ta * t0), at(b, tb * t0)]
            g += [tone * 1.1, tone * 1.1, tone * 0.8, tone * 0.8, 0.5, 0.5]
        f = []
        for j in range(q):
            c = j * 6
            f += [(c, c + 1, c + 2), (c, c + 2, c + 3), (c + 4, c + 5, c + 1), (c + 4, c + 1, c)]
        m.put(v, f, 'tile', grey=np.array(g), solid=False)
        # the rib between two columns, a half round running up the slope, closed at the eave by a round end tile
        te = max(0.0, top(a))
        if te < 0.04 or k == 0:
            continue
        s = 5
        line = np.array([at(a, te * j / (s - 1)) for j in range(s)])
        way = unit(np.gradient(line, axis=0))
        out = unit(np.cross(way, r) * -1)
        out = np.where((out @ Y)[:, None] < 0, -out, out)
        e = np.linspace(0, math.pi, 5)
        rr = 0.135
        ring = np.concatenate([line[j] + np.outer(np.cos(e), r) * rr + np.outer(np.sin(e), out[j]) * rr * 1.15 for j in range(s)])
        nn = np.concatenate([np.outer(np.cos(e), r) + np.outer(np.sin(e), out[j]) for j in range(s)])
        f = [(j * 5 + i, j * 5 + i + 1, j * 5 + 6 + i, j * 5 + 5 + i) for j in range(s - 1) for i in range(4)]
        p0, p1, p2 = ring[f[1][0]], ring[f[1][1]], ring[f[1][2]]
        if np.cross(p1 - p0, p2 - p0) @ nn[f[1][0]] < 0:
            f = [k_[::-1] for k_ in f]
        m.put(ring, f, 'tile', nn, np.full(len(ring), tone * 1.12), solid=False)
        if cap:
            c = line[0] - back * 0.03 + Y * 0.03
            q8 = np.arange(8) / 8 * math.tau
            d = np.outer(np.cos(q8), r) + np.outer(np.sin(q8), Y)
            m.put(np.concatenate([c + d * 0.17, [c - back * 0.04]]), [(i, (i + 1) % 8, 8) for i in range(8)], 'ridge', np.tile(-back, (9, 1)), np.concatenate([np.full(8, 0.9), [1.3]]), solid=False)
    return at


def ridge(m, pts, r=0.24, end=True):
    """A ridge of stacked tiles along points, with a turned-up demon tile at its lower end (the first point)."""
    pts = np.array(pts, float)
    m.tube('ridge', pts + Y * 0.1, r, 7, solid=True)
    m.tube('tile', pts + Y * (r + 0.13), r * 0.55, 6)
    if end:
        w = unit((pts[0] - pts[1]) * (1, 0.2, 1))
        c = pts[0] + w * 0.12 + Y * 0.22
        f = Frame(c, unit(np.cross(Y, w)), Y)
        m.box('ridge', f, 0.62, 0.72, 0.16)
        m.ball('gold', f(0, 0.05, 0.17), (0.17, 0.17, 0.17), 8, 6, solid=False)
        for s in (-1, 1):
            m.tube('ridge', [f(s * 0.2, 0.3, 0.06), f(s * 0.36, 0.55, 0.06), f(s * 0.3, 0.82, 0.06)], [0.1, 0.075, 0.02], 5)


def corner(x, half):
    return (abs(x) / half) ** 7


def skirt(R, T, w, d, y, next_):
    """The roof between a tier and the next, and the woodwork under its eaves."""
    nw, _, nd = next_
    ow, od, iw, id_ = w / 2 + OVER, d / 2 + OVER, nw / 2, nd / 2
    y0, rise = y - 0.6, RISE + 0.6
    height = lambda t: rise * (0.62 * t + 0.38 * t * t)
    for nn, half, inner, dist, run in ((Z, ow, iw, od, od - id_), (-Z, ow, iw, od, od - id_), (X, od, id_, ow, ow - iw), (-X, od, id_, ow, ow - iw)):
        r = np.cross(Y, nn)
        lift = lambda x, t, h=half: 1.0 * corner(x, h) * (1 - t)
        at = slope(R, nn * dist + Y * y0, r, half, run, height, lambda x, h=half, i=inner: min(1.0, (h - abs(x)) / (h - i)), lift)
        # fascia along the eave, in short lengths that follow the turned-up corners, with a gold line on it
        xs = np.concatenate([np.linspace(-half, -half * 0.55, 7), np.linspace(-half * 0.55, half * 0.55, 3)[1:-1], np.linspace(half * 0.55, half, 7)])
        for a, b in zip(xs, xs[1:]):
            pa, pb = at(a, 0) - Y * 0.24 - nn * 0.1, at(b, 0) - Y * 0.24 - nn * 0.1
            T.bar('red', pa, pb, 0.4, 0.12, nn)
            T.bar('gold', pa + nn * 0.1 - Y * 0.17, pb + nn * 0.1 - Y * 0.17, 0.07, 0.04, nn)
        # the boards under the eaves, then two layers of rafters with painted ends
        wall = dist - OVER
        for a, b in zip(xs, xs[1:]):
            ia, ib = np.clip([a, b], -(half - OVER), half - OVER)
            T.put([at(a, 0) - Y * 0.4, at(b, 0) - Y * 0.4, r * ib + nn * wall + Y * (y0 - 0.15), r * ia + nn * wall + Y * (y0 - 0.15)], [(3, 2, 1, 0)] if np.cross(at(b, 0) - at(a, 0), -nn) @ Y > 0 else [(0, 1, 2, 3)], 'under', np.tile(-Y, (4, 1)), solid=False)
        k = round(2 * half / 0.72)
        for i in range(k + 1):
            x = -half + 0.12 + (2 * half - 0.24) * i / k
            a = at(x, 0) - Y * 0.5 - nn * 0.12
            b = r * float(np.clip(x, -(half - OVER), half - OVER)) + nn * wall + Y * (y0 - 0.28)
            n_ = unit(np.cross(np.cross(b - a, -Y), b - a))
            T.bar('dark', a, b, 0.17, 0.17, -n_ if n_[1] > 0 else n_, 1.15)
            T.box('gold', Frame(a, r, Y), 0.15, 0.15, 0.02)
        # bracket sets where the posts meet the eaves: two arms and three bearing blocks
        n = max(1, round(2 * (half - OVER) / BAY))
        for i in range(n + 1):
            x = -(half - OVER) + 2 * (half - OVER) * i / n
            f = Frame(r * x + nn * wall + Y * (y0 - 0.75), r, Y)
            T.box('red', f, 0.42, 0.28, 0.5)
            T.box('red', f.at(0, 0.27, 0.1), 1.5, 0.2, 0.26)
            T.box('red', f.at(0, 0.27, 0), 0.24, 0.2, 1.25)
            for e in (-0.62, 0.62):
                T.box('gold', f.at(e, 0.45, 0.08), 0.28, 0.15, 0.3, 0.9)
            T.box('gold', f.at(0, 0.45, 0.95), 0.28, 0.15, 0.3, 0.9)
    for sx in (-1, 1):
        for sz in (-1, 1):
            ridge(R, [(sx * (ow + (iw - ow) * t), y0 + height(t) + (1 - t) * 1.0, sz * (od + (id_ - od) * t)) for t in (0, 0.12, 0.28, 0.5, 0.75, 1.0)])
    # a course of ridge tiles where the roof meets the wall above
    for s in (-1, 1):
        R.tube('ridge', [(-iw, y + RISE + 0.08, s * (id_ + 0.1)), (iw, y + RISE + 0.08, s * (id_ + 0.1))], 0.2, 6)
        R.tube('ridge', [(s * (iw + 0.1), y + RISE + 0.08, -id_), (s * (iw + 0.1), y + RISE + 0.08, id_)], 0.2, 6)


def storey(T, w, h, d, y, tier, rng):
    """Posts, beams and window frames over the painted walls, and the balcony round the upper floor."""
    fh = h / 2
    for nn, half, dist in ((Z, w / 2, d / 2), (-Z, w / 2, d / 2), (X, d / 2, w / 2), (-X, d / 2, w / 2)):
        r = np.cross(Y, nn)
        f = Frame(nn * dist + Y * y, r, Y)
        n = max(1, round(2 * half / BAY))
        b = 2 * half / n
        for i in range(n + 1):
            T.box('red', f.at(-half + i * b, h / 2 - 0.3, -0.02), 0.34, h - 0.5, 0.22)
        for yy, hh, dd in ((0.22, 0.44, 0.17), (fh - 0.36, 0.3, 0.15), (fh + 0.2, 0.3, 0.15), (h - 0.95, 0.3, 0.16)):
            T.box('red', f.at(0, yy, -0.02), 2 * half + 0.3, hh, dd, 0.92)
        for i in range(n):
            x = -half + (i + 0.5) * b
            for k in range(2):
                if tier == 0 and k == 0 and nn[2] > 0.5 and abs(x) < 5:
                    continue
                y0, y1 = k * fh + 0.55, k * fh + fh - 0.55
                # sill and head, and the middle stile of a pair of sliding screens
                T.box('dark', f.at(x, y0, 0), b - 0.4, 0.13, 0.16)
                T.box('dark', f.at(x, y1, 0), b - 0.4, 0.11, 0.12)
                T.box('dark', f.at(x, (y0 + y1) / 2, 0), 0.1, y1 - y0, 0.1)
                if (i * 7 + k * 3 + tier) % 5 == 0:       # a bamboo blind, let down halfway
                    T.box('straw', f.at(x, y1 - 0.62, 0.14), b - 0.7, 1.15, 0.05)
                    T.rod('straw', f(x - b / 2 + 0.3, y1 - 1.24, 0.17), f(x + b / 2 - 0.3, y1 - 1.24, 0.17), 0.08, seg=7)
        # the balcony: a floor on joists, a lattice of balusters, a rail with gold caps on the corners
        o = 0.95
        fl = Frame(nn * dist + Y * (y + fh), r, Y)
        T.box('dark', fl.at(0, -0.1, 0), 2 * half + 2 * o, 0.14, o)
        T.box('red', fl.at(0, -0.1, o - 0.05), 2 * half + 2 * o, 0.24, 0.09)
        for i in range(2 * n + 1):
            x = -half + i * b / 2
            T.box('dark', fl.at(x, -0.25, 0), 0.14, 0.16, o - 0.05)
        L = 2 * half + 2 * o - 0.1
        for yy, hh in ((0.95, 0.12), (0.68, 0.07), (0.16, 0.08)):
            T.box('red', fl.at(0, yy, o - 0.13), L + (0.5 if yy > 0.9 else 0), hh, 0.1)
        m_ = round(L / 0.4)
        for i in range(m_ + 1):
            x = -L / 2 + L * i / m_
            if i % 4 == 0:
                T.box('red', fl.at(x, 0.5, o - 0.15), 0.16, 1.05, 0.15)
                T.put([fl(x + a, 1.02 + c, o - 0.07 + e) for a, c, e in ((-0.11, 0.06, 0), (0, 0.06, 0.11), (0.11, 0.06, 0), (0, 0.06, -0.11), (0, 0.34, 0), (0, 0, 0))], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], 'gold', solid=False)
            else:
                T.box('dark', fl.at(x, 0.42, o - 0.11), 0.055, 0.5, 0.055)


def dormer(R, T, y, z, half, tall, deep):
    """A triangular gable standing on a front roof, with its own little tiled slopes."""
    for s in (-1, 1):
        slope(R, (s * (half + 0.4), y, z - deep / 2 + 0.3), P(0, 0, -s), deep / 2 + 0.3, half + 0.4, lambda t: tall * (0.75 * t + 0.25 * t * t), lambda x: 1.0, lambda x, t: 0.35 * max(0.0, (-x * s) / (deep / 2)) ** 5 * (1 - t), 0.55, 5)
    ridge(R, [(0, y + tall + 0.05, z + 0.55), (0, y + tall, z - deep)], 0.2)
    gable(T, P(0, y - 0.1, z + 0.12), X, half, tall)


def gable(T, o, r, half, tall):
    """The upright end of a gable: dark boards, a lattice of beams, curved barge boards and a gilded pendant."""
    f = Frame(o, r, Y)
    T.put([f(-half, 0), f(half, 0), f(0, tall)], [(0, 1, 2)], 'plaster', np.tile(f.n, (3, 1)))
    for k in range(-3, 4):
        x = k * half / 4
        h = tall * (1 - abs(x) / half)
        T.box('red', f.at(x, h / 2, 0), 0.13, h, 0.08)
    for yy in (0.08, 0.36, 0.62):
        T.box('red', f.at(0, tall * yy, 0), 2 * half * (1 - yy), 0.15, 0.12)
    for s in (-1, 1):
        t = np.linspace(0, 1, 8)
        p = [f(s * (half + 0.45) * (1 - k), tall * (0.75 * k + 0.25 * k * k) + 0.02 - 0.12 * (1 - k), 0.3) for k in t]
        for a, b in zip(p, p[1:]):
            T.bar('red', a - Y * 0.14, b - Y * 0.14, 0.36, 0.12, f.n)
            T.bar('gold', a - Y * 0.02 + f.n * 0.12, b - Y * 0.02 + f.n * 0.12, 0.07, 0.03, f.n)
    pendant(T, f.at(0, tall - 0.35, 0.44), 0.55)


def pendant(T, f, s):
    """The carved gilt drop under the point of a gable (gegyo)."""
    for x, y, a, b in ((0, 0, 0.42, 0.5), (0, -0.62, 0.3, 0.42), (-0.55, -0.12, 0.4, 0.26), (0.55, -0.12, 0.4, 0.26), (-1.0, 0.0, 0.24, 0.18), (1.0, 0.0, 0.24, 0.18)):
        c = f(x * s, y * s, 0.02)
        T.ball('gold', c, np.abs(f.r) * a * s + np.abs(f.u) * b * s + np.abs(f.n) * 0.1 * s, 12, 7, solid=False)
    T.ball('red', f(0, 0, 0.06), np.full(3, 0.16 * s), 8, 6, solid=False)


def dolphin(R, c, s):
    """A shachihoko: the gilded fish that stands on its head at each end of a castle's ridge."""
    c = P(*c)
    t = np.linspace(0, 1, 12)
    body = c + np.stack([s * (0.1 + 0.5 * np.sin(t * 2.6) - 0.35 * t), 0.2 + 1.9 * t, 0 * t], 1)
    r = 0.36 * (1 - t) ** 0.7 + 0.05
    R.tube('gold', body, r, 9, solid=True)
    for k in range(1, 9):       # scales, as rings of small raised plates
        R.ring('gold', body[k], unit(body[k + 1] - body[k - 1]), r[k] * 0.98, 0.03, 9, 4)
    top = body[-1]
    for a in (-0.9, -0.3, 0.3, 0.9):
        e = top + P(s * math.sin(a) * 0.62, 0.75 * math.cos(a) + 0.1, 0)
        R.put([top - (0.06, 0, 0), top + (0.06, 0, 0), e, top + (0, 0, 0.05), top - (0, 0, 0.05)], [(3, 1, 2), (0, 3, 2), (1, 4, 2), (4, 0, 2)], 'gold')
    for e in (-1, 1):
        q = body[3]
        fin = [q + (0, 0.1, e * 0.25), q + (0, -0.2, e * 0.25), q + (s * 0.3, 0.3, e * 0.75)]
        R.put(fin, [(0, 1, 2)], 'gold')
        R.put(fin, [(0, 2, 1)], 'gold')
        R.ball('dark', body[0] + (s * 0.22, 0.15, e * 0.24), (0.07, 0.07, 0.05), 6, 5, solid=False)


def crown(R, T, y, w, d, rise):
    """The hip-and-gable roof on top."""
    hw, hd = w / 2, d / 2
    gx = 7.6
    height = lambda t: rise * (0.55 * t + 0.45 * t * t)
    for nn in (Z, -Z):
        r = np.cross(Y, nn)
        slope(R, nn * hd + Y * y, r, hw, hd, height, lambda x: 1.0 if abs(x) <= gx else (hw - abs(x)) / hd, lambda x, t: 1.1 * corner(x, hw) * max(0, 1 - 3 * t), rows=11)
    for nn in (X, -X):
        r = np.cross(Y, nn)
        slope(R, nn * hw + Y * y, r, hd, hd, height, lambda x: min((hw - gx) / hd, (hd - abs(x)) / hd), lambda x, t: 1.1 * corner(x, hd) * max(0, 1 - 3 * t), rows=11)
        t0 = (hw - gx) / hd
        zz = hd * (1 - t0)
        # the gable, set in a little; its curve is the roof's own
        f = Frame(nn * (gx - 0.25) + Y * (y + height(t0) - 0.1), r, Y)
        g = np.linspace(-1, 1, 15)
        top = [f(k * zz, height(t0 + (1 - abs(k)) * (1 - t0)) - height(t0) - 0.02) for k in g]
        base = [f(k * zz, 0) for k in g]
        T.put(base + top, [(i, i + 1, 16 + i, 15 + i) for i in range(14)], 'plaster', np.tile(nn, (30, 1)))
        for k in range(1, 14):
            hh = (top[k] - base[k])[1]
            T.box('red', Frame((top[k] + base[k]) / 2, r, Y), 0.15, hh, 0.1)
        for yy in (0.15, 1.1, 2.1):
            half = zz * max(0.0, 1 - yy / (rise - height(t0))) ** 0.7
            T.box('red', f.at(0, yy, 0), 2 * half, 0.2, 0.14)
        for a, b in zip(top, top[1:]):
            T.bar('red', a + nn * 0.35 - Y * 0.12, b + nn * 0.35 - Y * 0.12, 0.45, 0.14, nn)
            T.bar('gold', a + nn * 0.49 + Y * 0.04, b + nn * 0.49 + Y * 0.04, 0.09, 0.04, nn)
        pendant(T, f.at(0, rise - height(t0) - 0.55, 0.5), 0.75)
        for s in (-1, 1):
            ridge(R, [nn * (gx + 0.2) + r * s * zz * k + Y * (y + height(1 - k * (1 - t0)) + 0.05) for k in (1, 0.75, 0.5, 0.25, 0.02)], 0.2)
            ridge(R, [nn * (hw - (hw - gx) * k) + r * s * (hd - (hw - gx) * k) + Y * (y + height(k * t0) + 1.1 * max(0, 1 - 3 * k * t0)) for k in (0, 0.15, 0.35, 0.65, 1)], 0.24)
    # the main ridge: a wall of tiles with round ends along it, and the fish
    top = y + rise
    R.box('ridge', Frame((0, top + 0.3, 0), X, Y).at(0, 0, -0.25), 2 * gx + 0.8, 0.75, 0.5)
    R.tube('tile', [(-gx - 0.5, top + 0.75, 0), (gx + 0.5, top + 0.75, 0)], 0.27, 8, solid=True)
    for s in (-1, 1):
        R.box('tile', Frame((0, top + 0.12, s * 0.25), X * s, Y), 2 * gx + 0.8, 0.09, 0.06)
        R.box('tile', Frame((0, top + 0.42, s * 0.25), X * s, Y), 2 * gx + 0.8, 0.09, 0.06)
        for k in range(17):
            R.rod('gold', (-gx + k * gx / 8, top + 0.27, s * 0.25), (-gx + k * gx / 8, top + 0.27, s * 0.31), 0.09, seg=8)
        dolphin(R, (s * (gx - 0.1), top + 0.7, 0), -s)
    # under the eaves
    n = 40
    for nn, half, dist in ((Z, hw, hd), (-Z, hw, hd), (X, hd, hw), (-X, hd, hw)):
        r = np.cross(Y, nn)
        for i in range(n + 1):
            x = (-1 + 2 * i / n) * (half - 0.1)
            up = 1.1 * corner(x, half)
            a = r * x + nn * (dist - 0.15) + Y * (y - 0.22 + up)
            b = r * float(np.clip(x, -(half - 3), half - 3)) + nn * (dist - 3) + Y * (y - 0.2)
            T.bar('dark', a, b, 0.16, 0.17, -Y, 1.15)
            T.box('gold', Frame(a - Y * 0.09, r, Y), 0.15, 0.15, 0.02)
        xs = np.linspace(-half, half, 17)
        for a, b in zip(xs, xs[1:]):
            T.bar('red', r * a + nn * (dist - 0.12) + Y * (y - 0.1 + 1.1 * corner(a, half)), r * b + nn * (dist - 0.12) + Y * (y - 0.1 + 1.1 * corner(b, half)), 0.3, 0.12, nn)
        T.put([r * -half + nn * dist + Y * (y - 0.12), r * half + nn * dist + Y * (y - 0.12), r * (half - 3) + nn * (dist - 3) + Y * (y - 0.12), r * -(half - 3) + nn * (dist - 3) + Y * (y - 0.12)], [(3, 2, 1, 0)], 'under', np.tile(-Y, (4, 1)), solid=False)


def house():
    R, T = Works('aburaya_roofs', 81), Works('aburaya_timber', 82)
    rng = T.rng
    y = 1.2
    for i, (w, h, d) in enumerate(TIERS):
        storey(T, w, h, d, y, i, rng)
        y += h
        if i < 4:
            skirt(R, T, w, d, y, TIERS[i + 1])
    # gables on the front and back of the third and fourth roofs
    dormer(R, T, 1.2 + 9 + 8 + 8 + 0.2, 22 / 2 + 1.3, 4.0, 2.7, 3.6)
    crown(R, T, y - 0.7, 22, 18, 6.5)
    # the stone footing: a cap course and rough blocks
    for nn, half, dist in ((Z, 24, 17), (-Z, 24, 17), (X, 17, 24), (-X, 17, 24)):
        r = np.cross(Y, nn)
        f = Frame(nn * dist, r, Y)
        T.box('stone', f.at(0, 1.05, -0.1), 2 * half + 0.5, 0.34, 0.36, 1.1)
        x = -half
        while x < half - 0.2:
            b = min(rng.uniform(1.0, 2.1), half - x)
            T.box('stone', f.at(x + b / 2, 0.42, -0.05), b - 0.07, 0.84, rng.uniform(0.1, 0.2), rng.uniform(0.75, 1.05))
            x += b
    # a drainpipe and coping at each corner, buckets for fires on the first balcony (as bathhouses had)
    for sx in (-1, 1):
        for k in range(3):
            staves(T, (sx * (13 + k * 1.1), 5.7, 15.45), 0.24, 0.29, 0.5, 9, slot='straw')
    for m in (R, T):
        m.finish(reach=1.2, dark=0.5, rays=12)


def porch():
    """The entrance: x across, y from the top of the steps, z 0 at the front of the porch; the roof reaches back 4.6."""
    m = Works('aburaya_porch', 83)
    span, rise = 11.8, 1.9
    prof = lambda t: rise * math.cos(abs(t) * math.pi / 2) ** 1.6 + 0.35 * float(smooth(0.75, 1, np.array([abs(t)]))[0])
    base, z0, z1 = 6.7, 1.2, -3.4
    pt = lambda t, z, up=0.0: P(t * span / 2, base + prof(t) + up, z)
    # ribs that run down both sides of the crown, and the lapped pans between them
    n = 11
    ts = np.linspace(-1, 1, 41)
    for k in range(n):
        z = z0 - 0.2 - (z0 - z1 - 0.2) * k / (n - 1)
        m.tube('tile', [pt(t, z, 0.07) for t in ts], 0.13, 6)
        for s in (-1, 1):
            m.rod('ridge', pt(s, z, 0.07), pt(s, z, 0.07) + P(s * 0.06, 0, 0), 0.17, seg=9)
    for a, b in zip(ts, ts[1:]):
        lo, hi = (a, b) if abs(a) > abs(b) else (b, a)
        v = [pt(lo, z0, 0.07), pt(lo, z1, 0.07), pt(hi, z1), pt(hi, z0)]
        f = [(0, 1, 2, 3)]
        if np.cross(v[1] - v[0], v[2] - v[0])[1] < 0:
            f = [(3, 2, 1, 0)]
        m.put(v, f, 'tile', grey=np.array([1.08, 1.08, 0.85, 0.85]))
        m.put([p - Y * 0.2 for p in v], [q[::-1] for q in f], 'under')
    # ridge along the top, with a demon tile facing the bridge
    m.tube('ridge', [pt(0, z0 + 0.1, 0.2), pt(0, z1, 0.2)], 0.3, 8, solid=True)
    f = Frame(pt(0, z0 + 0.12, 0.35), X, Y)
    m.box('ridge', f, 1.25, 1.1, 0.24)
    for s in (-1, 1):
        m.tube('ridge', [f(s * 0.42, 0.45, 0.1), f(s * 0.75, 0.8, 0.12), f(s * 0.62, 1.25, 0.12)], [0.15, 0.12, 0.02], 7)
        m.ball('gold', f(s * 0.24, 0.12, 0.25), (0.12, 0.13, 0.08), 9, 6)
        m.tube('ridge', [f(s * 0.6, -0.4, 0.1), f(s * 0.95, -0.5, 0.1), f(s * 1.05, -0.2, 0.1), f(s * 0.85, -0.15, 0.1)], [0.16, 0.13, 0.1, 0.06], 7)
    m.ball('ridge', f(0, -0.05, 0.27), (0.13, 0.11, 0.12), 9, 6)
    m.tube('gold', [f(-0.35, -0.25, 0.25), f(0, -0.34, 0.29), f(0.35, -0.25, 0.25)], 0.05, 6)
    # the barge board: thick, lacquered, edged with gold, with gilt fittings
    for a, b in zip(ts, ts[1:]):
        m.put([pt(a, z0, -0.62), pt(b, z0, -0.62), pt(b, z0, -0.04), pt(a, z0, -0.04)], [(0, 1, 2, 3)], 'red', np.tile(Z, (4, 1)))
        m.put([pt(a, z0 - 0.25, -0.62), pt(b, z0 - 0.25, -0.62), pt(b, z0, -0.62), pt(a, z0, -0.62)], [(0, 1, 2, 3)], 'red', np.tile(-Y, (4, 1)), np.full(4, 0.7))
    m.tube('gold', [pt(t, z0 + 0.02, -0.02) for t in ts], 0.085, 6)
    m.tube('gold', [pt(t, z0 + 0.02, -0.6) for t in ts], 0.06, 6)
    for t in (-0.93, -0.5, 0.5, 0.93):
        c = pt(t, z0 + 0.03, -0.32)
        m.ball('gold', c, (0.3, 0.2, 0.05), 14, 6)
        for q in range(6):
            w = q / 6 * math.tau
            m.ball('gold', c + P(math.cos(w) * 0.3, math.sin(w) * 0.2, 0), (0.09, 0.09, 0.05), 7, 5, solid=False)
    pendant(m, Frame(pt(0, z0 + 0.1, -0.75), X, Y), 1.0)
    # the panel behind it: a gilt sun between clouds and two cranes
    back = z0 - 0.75
    k = [t for t in ts if abs(t) < 0.78]
    m.put([P(t * span / 2, base - 0.35, back) for t in k] + [pt(t, back, -0.2) for t in k], [(i, i + 1, len(k) + i + 1, len(k) + i) for i in range(len(k) - 1)], 'under', np.tile(Z, (2 * len(k), 1)), np.full(2 * len(k), 1.6))
    for s in (-1, 1):
        for j, (x, y, r) in enumerate(((3.6, 0.15, 0.26), (3.1, 0.3, 0.34), (2.6, 0.18, 0.26), (2.1, 0.05, 0.2))):
            m.ring('gold', (s * x, base + y - 0.1, back + 0.05), Z, r, 0.055, 14, 5)
        c = P(s * 1.45, base + 0.55, back + 0.06)
        m.ball('plaster', c, (0.34, 0.15, 0.07), 10, 6)
        m.tube('plaster', [c + P(-s * 0.25, 0.05, 0), c + P(-s * 0.5, 0.25, 0.02), c + P(-s * 0.72, 0.2, 0.02)], [0.07, 0.045, 0.03], 6)
        m.ball('red', c + P(-s * 0.72, 0.25, 0.03), (0.05, 0.05, 0.04), 6, 5, solid=False)
        for q in range(7):
            w = 0.5 + q * 0.27
            e = c + P(s * math.cos(w) * 0.85, math.sin(w) * 0.75, 0.02)
            m.tube('plaster' if q > 1 else 'dark', [c + P(s * 0.05, 0.05, 0), (c + e) / 2 + P(0, 0.06, 0.02), e], [0.06, 0.055, 0.02], 5)
    # tie beams with carved noses, frog-leg struts, bracket sets on the pillars
    for z in (0.15, -2.2):
        m.box('red', Frame((0, base - 0.75, z), X, Y).at(0, 0, -0.17), 10.4, 0.5, 0.34)
        m.box('gold', Frame((0, base - 1.02, z), X, Y).at(0, 0, -0.18), 9.0, 0.06, 0.36)
        for s in (-1, 1):
            a = np.linspace(0, 4.4, 14)
            m.tube('red', np.stack([s * (5.15 + 0.25 * np.sin(a) * (1 - a / 6)), base - 0.75 + 0.25 * (1 - np.cos(a)) * (1 - a / 7), 0 * a + z], 1), 0.15 * (1 - a / 6), 8, solid=True)
    for x in (-2.6, 0, 2.6):
        a = np.linspace(-1, 1, 9)
        m.tube('gold', np.stack([x + a * 0.75, base - 0.48 + 0.42 * (1 - a ** 2), 0 * a + 0.2], 1), 0.1, 6)
        m.box('red', Frame((x, base + 0.04, 0.0), X, Y), 0.45, 0.2, 0.4)
    for s in (-1, 1):
        x = s * 4.5
        p = P(x, 0, 0.15)
        turn(m, 'stone', [(0.3, 0.0), (0.28, 0.5), (0.2, 0.66), (0.0, 0.72)], 18, at=p)
        turn(m, 'red', [(5.72, 0.32), (5.6, 0.33), (3.0, 0.36), (0.4, 0.375), (0.25, 0.36)], 18, at=p)
        for y in (0.34, 1.0, 5.1):
            turn(m, 'gold', [(y + 0.2, 0.36), (y + 0.18, 0.4), (y + 0.02, 0.41), (y, 0.36)], 18, at=p)
        for q in range(8):      # studs round the lowest band
            w = q / 8 * math.tau
            m.ball('gold', p + P(math.cos(w) * 0.4, 0.8, math.sin(w) * 0.4), (0.06, 0.06, 0.06), 6, 5, solid=False)
        for j, (yy, ww) in enumerate(((5.85, 0.7), (6.12, 1.5), (6.4, 0.6))):
            m.box('red' if j else 'gold', Frame(p + P(0, yy, -0.32 if j < 2 else -0.2), X, Y), ww, 0.22, 0.64 if j < 2 else 0.4)
            m.box('red', Frame(p + P(0, yy, -ww / 2), X, Y), 0.3, 0.2, ww)
        # a carved wooden screen between the pillar and the wall
        f = Frame((s * 4.2, 3.0, -1.1), Z * s, Y)
        for g in np.linspace(-0.85, 0.85, 7):
            m.box('dark', f.at(g, 0, -0.03), 0.07, 4.6, 0.36)
    # the noren's rod ends and the thick straw rope above it, with paper streamers
    a = np.linspace(-1, 1, 40)
    for q in range(3):
        m.tube('straw', np.stack([a * 4.1, base - 1.05 - 0.28 * (1 - a ** 2) + 0.09 * np.sin(a * 34 + q * 2.1) * (1 - 0.5 * np.abs(a)), 0.42 + 0.09 * np.cos(a * 34 + q * 2.1)], 1), 0.13 * (1.15 - 0.6 * np.abs(a)), 7)
    for x in (-2.9, -1.0, 1.0, 2.9):
        y = base - 1.2 - 0.28 * (1 - (x / 4.1) ** 2)
        for q in range(4):
            c = P(x + 0.13 * (q % 2), y - 0.18 - q * 0.2, 0.5 + 0.02 * q)
            fold = [c + P(-0.13, 0.13, 0), c + P(-0.13, -0.13, 0), c + P(0.13, -0.17, 0.01), c + P(0.13, 0.1, 0.01)]
            m.put(fold, [(0, 1, 2, 3)], 'plaster', solid=False)
            m.put(fold, [(3, 2, 1, 0)], 'plaster', solid=False)
        turn(m, 'straw', [(0.0, 0.09), (-0.1, 0.07), (-0.5, 0.15), (-0.52, 0.0)], 8, at=(x - 0.95, y + 0.05, 0.42))
    m.finish(reach=0.7, dark=0.45, rays=16)


def lamp():
    """A stone lantern for the forecourt, 5.6 tall, with moss on its cap; its fire box is open at y 3.5."""
    m = Works('aburaya_lamp', 84)
    turn(m, 'stone', [(0.62, 0.55), (0.55, 0.75), (0.42, 0.95), (0.3, 1.0), (0.28, 1.05), (0.0, 1.08)], 6)
    turn(m, 'stone', [(2.65, 0.36), (2.5, 0.31), (1.75, 0.3), (1.7, 0.39), (1.55, 0.39), (1.5, 0.3), (0.85, 0.33), (0.72, 0.42), (0.6, 0.45)], 14)
    turn(m, 'stone', [(3.05, 0.6), (3.05, 0.92), (2.95, 0.94), (2.8, 0.8), (2.62, 0.4)], 6)
    for k in range(6):
        a = k / 6 * math.tau
        o = P(math.sin(a), 0, math.cos(a))
        m.rod('stone', o * 0.66 + Y * 3.02, o * 0.66 + Y * 4.05, 0.1, seg=6)
        b = (k + 0.5) / 6 * math.tau
        q = P(math.sin(b), 0, math.cos(b))
        f = Frame(q * 0.57, np.cross(Y, q), Y)
        m.box('stone', f.at(0, 3.13, -0.05), 0.62, 0.16, 0.1)
        m.box('stone', f.at(0, 3.96, -0.05), 0.62, 0.16, 0.1)
        # lotus petals round the foot
        m.ball('stone', q * 0.82 + Y * 0.46, np.abs(q) * 0.16 + np.abs(np.cross(Y, q)) * 0.3 + Y * 0.16, 9, 6)
    turn(m, 'stone', [(5.0, 0.16), (4.86, 0.24), (4.62, 0.5), (4.4, 0.95), (4.27, 1.38), (4.12, 1.36), (4.05, 0.7), (4.03, 0.3)], 18, wave=lambda a, y: 1 + (0.13 * np.cos(a * 6)) * (y < 4.5) * (y > 4.08))
    for k in range(6):
        a = k / 6 * math.tau
        o = P(math.sin(a), 0, math.cos(a))
        m.tube('stone', [o * 0.4 + Y * 4.72, o * 0.95 + Y * 4.46, o * 1.45 + Y * 4.32, o * 1.62 + Y * 4.42, o * 1.6 + Y * 4.55, o * 1.5 + Y * 4.55], [0.07, 0.085, 0.1, 0.09, 0.07, 0.03], 6)
    turn(m, 'stone', [(5.72, 0.0), (5.55, 0.1), (5.35, 0.24), (5.18, 0.25), (5.06, 0.14), (4.98, 0.27), (4.9, 0.2)], 14)
    for k in range(26):
        a, r = m.rng.uniform(0, math.tau), m.rng.uniform(0.35, 1.25)
        y = 4.95 - 0.62 * r + 0.18 * max(0, r - 0.6) ** 2
        m.ball('moss', (math.sin(a) * r, y, math.cos(a) * r), (m.rng.uniform(0.09, 0.22), 0.045, m.rng.uniform(0.09, 0.22)), 7, 4, solid=False)
    m.finish(reach=0.5, dark=0.45)


def tubs():
    """Barrels stacked by the corner of the bathhouse, a pile of wooden bath buckets, and a ladle. x from 0 to -5.5."""
    m = Works('aburaya_tubs', 85)
    for x, z, r in ((0, 0, 0.8), (-1.6, 0.35, 0.7), (-3.0, -0.2, 0.62)):
        staves(m, (x, 0, z), r, r, r * 2.3, 16, hoops=(0.1, 0.24, 0.76, 0.9))
    for k in range(7):
        i, j = (k, 0) if k < 4 else (k - 3.5, 1)
        staves(m, (-4.3 - i * 0.62, j * 0.45, -0.3), 0.24, 0.29, 0.42, 10, hoops=(0.2, 0.75))
    m.rod('wood', (-4.6, 0.95, -0.2), (-5.6, 1.15, 0.05), 0.03, seg=6)
    m.finish(reach=0.4, dark=0.45)


def build():
    house()
    porch()
    lamp()
    tubs()
