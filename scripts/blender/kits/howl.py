"""
What fills the room inside Howl's castle (src/worlds/dream/howl/room.ts): the stones of the hearth, the shelves of potions, the
breakfast table, the stairs, everything that hangs from the beams, and the doors. `howl_room` is one piece in the room's own
place: x as in the game, y from the floor, z from the game's z -1775 (so the front doors are at +12.8 and the inner ones at
-17). The painted walls, floor, ceiling and beams are still built in room.ts. `howl_door` is one leaf, hinged at x 0.
"""
import math

import numpy as np
from mathutils import Euler

from pelt import ball_rays, rows_faces, smooth, unit
from works import Frame, Works, X, Y, Z, turn

W, TOP = 5.5, 7.5
POTION = ('glass_green', 'glass_blue', 'glass_amber', 'glass_red', 'glass_violet', 'cream', 'clay')
sm = lambda *p: np.array(p, float)


def lump(m, slot, at, half, square=0.55, nu=14, nv=9, rng=None, grey=1.0, turned=None):
    """A stone or a cushion: a ball pushed out towards its box."""
    _, d = ball_rays(nu, nv)
    p = np.sign(d) * np.abs(d) ** square
    if rng is not None:
        k = rng.uniform(0, 9, 3)
        p = p * (1 + 0.05 * np.sin(d @ np.array([3.1, 2.3, 4.0]) + k[0]) + 0.04 * np.sin(d @ np.array([-2.0, 5.0, 1.0]) + k[1]))[:, None]
    p = p * np.array(half)
    if turned is not None:
        p = p @ np.array(turned.to_matrix()).T
    m.put(p + np.array(at, float), rows_faces(nu, nv), slot, grey=np.full(len(p), grey))


def cloth(m, slot, fn, nu, nv, back=True):
    """A hanging cloth: fn(u, v) for u in -1..1, v in 0..1; seen from both sides."""
    g = np.array([fn(i / nu * 2 - 1, j / nv) for j in range(nv + 1) for i in range(nu + 1)])
    f = np.array([(j * (nu + 1) + i, (j + 1) * (nu + 1) + i, (j + 1) * (nu + 1) + i + 1, j * (nu + 1) + i + 1) for j in range(nv) for i in range(nu)])
    m.put(g, f, slot)
    if back:
        m.put(g, f[:, ::-1], slot, grey=np.full(len(g), 0.8), solid=False)


def blade(m, slot, root, way, out, L, w, bend=0.3, grey=1.0):
    """A flat leaf from both sides, five points."""
    way, out = unit(np.array(way, float)), np.array(out, float)
    s = unit(np.cross(way, out))
    mid, tip = root + way * L * 0.5 + out * L * bend * 0.3, root + way * L + out * L * bend
    v = [root, mid + s * w / 2, mid - s * w / 2, tip]
    n = np.tile(unit(out + 1e-6), (4, 1))
    g = np.array([0.7, 1, 0.95, 1.1]) * grey
    m.put(v, [(0, 1, 2), (1, 3, 2)], slot, n, g, solid=False)
    m.put(v, [(0, 2, 1), (1, 2, 3)], slot, -n, g * 0.9, solid=False)


# ----- things to put on shelves; each stands on `at` -----
def bottle(m, at, kind, r, h, slot):
    x, y, z = at
    p = sm(x, y, z)
    if kind == 0:      # round flask
        turn(m, slot, [(h, r * 0.3), (h * 0.96, r * 0.38), (h * 0.7, r * 0.27), (h * 0.62, r * 0.36), (h * 0.5, r * 0.8), (h * 0.3, r), (h * 0.12, r * 0.85), (0, r * 0.6)], 14, at=p)
    elif kind == 1:    # tall wine shape
        turn(m, slot, [(h, r * 0.34), (h * 0.95, r * 0.4), (h * 0.92, r * 0.3), (h * 0.7, r * 0.32), (h * 0.58, r * 0.75), (h * 0.5, r * 0.8), (h * 0.04, r * 0.8), (0, r * 0.7)], 13, at=p)
    elif kind == 2:    # jar under a cloth cap tied with string
        turn(m, slot, [(h * 0.86, r * 0.8), (h * 0.8, r * 0.72), (h * 0.72, r * 0.98), (h * 0.08, r), (0, r * 0.85)], 14, at=p)
        turn(m, 'check', [(h * 1.0, 0.0), (h * 0.98, r * 0.55), (h * 0.92, r * 0.84), (h * 0.83, r * 0.8), (h * 0.76, r * 1.02)], 18, at=p, wave=lambda a, yy: 1 + 0.09 * np.sin(a * 9) * (yy < h * 0.8))
        turn(m, 'rope', [(h * 0.85, r * 0.8), (h * 0.83, r * 0.87), (h * 0.8, r * 0.8)], 12, at=p)
    elif kind == 3:    # square bottle
        m.box(slot, Frame(p + (0, h * 0.36, -r * 0.72), X, Y), r * 1.44, h * 0.72, r * 1.44)
        turn(m, slot, [(h, r * 0.35), (h * 0.95, r * 0.4), (h * 0.9, r * 0.3), (h * 0.72, r * 0.34)], 10, at=p)
    elif kind == 4:    # jug with a handle
        turn(m, slot, [(h, r * 0.62), (h * 0.95, r * 0.68), (h * 0.8, r * 0.5), (h * 0.5, r * 0.98), (h * 0.25, r), (0, r * 0.65)], 14, at=p)
        t = np.linspace(-0.4, math.pi + 0.3, 9)
        m.tube(slot, np.stack([x + 0 * t, y + h * 0.66 + np.cos(t) * h * 0.25, z + r * 0.55 + np.sin(t) * r * 0.75], 1), r * 0.13, 6)
    else:              # retort with a bent neck
        turn(m, slot, [(h * 0.75, 0.0), (h * 0.7, r * 0.45), (h * 0.45, r), (h * 0.2, r * 0.9), (0, r * 0.3)], 14, at=p)
        t = np.linspace(0, 1, 8)
        m.tube(slot, np.stack([x + 0.1 * t, y + h * 0.65 + h * 0.4 * np.sin(t * 2.4), z + r * 2.3 * t], 1), r * (0.34 - 0.22 * t), 8)
    if kind in (0, 1, 3):
        turn(m, 'cork', [(h * 1.1, 0.0), (h * 1.09, r * 0.24), (h * 0.98, r * 0.24)], 8, at=p)
        # a paper label, curved round the front (towards the room)
        rr = r * (0.82 if kind == 1 else 1.0) * (1.02 if kind != 3 else 0.76)
        yy = h * (0.3 if kind != 1 else 0.28)
        if kind == 3:
            return
        s = 1 if x < 0 else -1
        q = np.linspace(-0.75, 0.75, 6)
        k = np.array([0.985, 1.0, 0.985]) if kind == 0 else np.ones(3)
        v = [p + sm(s * math.cos(a) * rr * kk * 1.015, yy + dy * h, math.sin(a) * rr * kk * 1.015) for kk, dy in zip(k, (-0.1, 0, 0.1)) for a in q]
        f = [(j * 6 + i, j * 6 + i + 1, j * 6 + 7 + i, j * 6 + 6 + i) for j in range(2) for i in range(5)]
        n = np.array([sm(s * math.cos(a), 0, math.sin(a)) for _ in range(3) for a in q])
        a, b, c = v[0], v[1], v[7]
        m.put(v, f if np.cross(b - a, c - a) @ n[0] > 0 else [ff[::-1] for ff in f], 'paper', n, solid=False)


def book(m, f, w, h, d, slot):
    """A book lying flat on a frame whose n is up: covers, pages and a rounded spine."""
    for z in (0, d - 0.02):
        m.box(slot, f.at(0, 0, z), w, h, 0.02)
    m.box('paper', f.at(0.012, 0, 0.02), w - 0.06, h - 0.05, d - 0.04, 0.9)
    m.rod(slot, f(-w / 2, -h / 2, d / 2), f(-w / 2, h / 2, d / 2), d / 2, seg=8)
    for k in (-0.3, 0.3):
        m.rod('gold', f(-w / 2, h * k - 0.012, d / 2), f(-w / 2, h * k + 0.012, d / 2), d / 2 + 0.006, seg=8, caps=False)


def standing_books(m, x, y, z, count, rng):
    """A row of books on a shelf with their spines to the room, the last one leaning."""
    for k in range(count):
        t, h, d = rng.uniform(0.06, 0.13), rng.uniform(0.55, 0.8), rng.uniform(0.4, 0.5)
        lean = -0.2 if k == count - 1 else 0
        slot = ('book1', 'book2', 'book3', 'book4')[rng.integers(4)]
        f = Frame((x, y + h / 2, z - t / 2), -Z, Y).at(0, 0, 0, lean)
        m.box(slot, f.at(0, 0, -d), t, h, d)
        for q in (-0.32, 0.3):
            m.box('gold', f.at(0, h * q, 0.0), t * 1.02, 0.022, 0.006)
        z -= t + 0.012 + (0.1 if lean else 0)
    return z


def flowers(m, at, rng, r=0.2, n=11):
    p = np.array(at, float)
    turn(m, 'clay', [(0.32, r * 0.9), (0.31, r * 1.06), (0.25, r * 1.06), (0.24, r * 0.92), (0.0, r * 0.68)], 16, at=p)
    turn(m, 'soil', [(0.3, 0.0), (0.295, r * 0.92)], 12, at=p)
    for k in range(n):
        a, d = rng.uniform(0, math.tau), rng.uniform(0.02, r * 0.9)
        root = p + sm(math.cos(a) * d * 0.6, 0.29, math.sin(a) * d * 0.6)
        tip = p + sm(math.cos(a) * d * 1.6, rng.uniform(0.5, 0.74), math.sin(a) * d * 1.6)
        m.tube('leaf', [root, (root + tip) / 2 + (0, 0.03, 0), tip], 0.009, 4)
        s = ('bloom1', 'bloom2', 'bloom3')[k % 3]
        for q in range(6):
            w = q / 6 * math.tau
            m.ball(s, tip + sm(math.cos(w), 0.25, math.sin(w)) * 0.045, (0.036, 0.016, 0.036), 6, 4, solid=False)
        m.ball('gold', tip + (0, 0.018, 0), (0.022, 0.018, 0.022), 6, 4, solid=False)
        for q in range(2):
            w = rng.uniform(0, math.tau)
            blade(m, 'leaf', root + (tip - root) * 0.2, (math.cos(w), 0.7, math.sin(w)), (math.cos(w), -0.4, math.sin(w)), 0.22, 0.08)


# ----- the pieces of the room -----
def hearth(m, rng):
    HZ = 1.5
    face = Frame((-3.9, 0, HZ), -Z, Y)
    # courses of field stones on the two piers and the lintel: x runs from -3 to 3 along the wall
    def course(x0, x1, y0, y1, f, inset=0.0):
        y = y0
        while y < y1 - 0.12:
            h = min(rng.uniform(0.34, 0.55), y1 - y)
            if y1 - y - h < 0.2:
                h = y1 - y
            x = x0
            while x < x1 - 0.1:
                w = min(rng.uniform(0.42, 0.85), x1 - x)
                if x1 - x - w < 0.28:
                    w = x1 - x
                c = f(x + w / 2, y + h / 2, 0.02 - inset)
                half = np.abs(f.r) * (w / 2 * 0.95) + np.abs(f.u) * (h / 2 * 0.94) + np.abs(f.n) * rng.uniform(0.1, 0.16)
                lump(m, ('stone1', 'stone2', 'stone3')[rng.integers(3)], c, half, 0.5, 12, 8, rng, rng.uniform(0.86, 1.08))
                x += w
            y += h
    course(-3.0, -1.8, 0.45, 3.4, face)
    course(1.8, 3.0, 0.45, 3.4, face)
    # voussoirs over the opening, leaning in to a keystone
    for k in range(11):
        t = (k - 5) / 5
        c = face(t * 2.75, 3.7 + 0.03 * (1 - t * t), 0.05)
        lump(m, 'stone2' if k % 2 else 'stone1', c, (0.17 + 0.05 * (k == 5), 0.35 + 0.07 * (k == 5), 0.28), 0.3, 12, 8, rng, rng.uniform(0.9, 1.08), Euler((t * 0.5, 0, 0)))
    # the ends of the piers, seen from up and down the room, and the reveals inside
    for z, n in ((HZ + 3.0, 1), (HZ - 3.0, -1)):
        course(-1.55, 0.0, 0.0, 4.0, Frame((-3.95 if n > 0 else -5.5, 0, z), X * n, Y))
    course(-3.0, 3.0, 0.0, 0.45, Frame((-3.7, 0, HZ), -Z, Y))
    for k in range(9):  # flagstones on the hearth
        lump(m, 'stone3' if k % 2 else 'stone2', (-3.95, 0.45, HZ - 2.68 + k * 0.67), (0.3, 0.05, 0.32), 0.35, 12, 6, rng)
    # the chimney breast, in bricks
    f = Frame((-4.2, 4.25, HZ), -Z, Y)
    rows = 12
    h = (TOP - 4.25) / rows
    for j in range(rows):
        x = -2.4 - (0.33 if j % 2 else 0)
        while x < 2.4:
            a, b = max(-2.4, x), min(2.4, x + 0.64)
            if b - a > 0.08:
                m.box(('brick1', 'brick2', 'brick3')[rng.integers(3)], f.at((a + b) / 2, (j + 0.5) * h, rng.uniform(-0.02, 0.0), rng.normal(0, 0.006)), b - a - 0.03, h - 0.035, 0.07 + rng.uniform(0, 0.025), rng.uniform(0.85, 1.08))
            x += 0.66
    # the mantel: a thick worn board on carved brackets
    m.box('wood', Frame((-3.5, 4.13, HZ), -Z, Y).at(0, 0, -2.0), 6.6, 0.2, 2.0)
    m.rod('wood', (-3.5, 4.13, HZ - 3.3), (-3.5, 4.13, HZ + 3.3), 0.1, seg=10)
    m.box('dark', Frame((-3.62, 3.98, HZ), -Z, Y).at(0, 0, -1.8), 6.3, 0.1, 1.8)
    for z in (-2.7, -1.0, 1.0, 2.7):
        for k, (y, d, hh) in enumerate(((3.86, 0.24, 0.14), (3.72, 0.16, 0.14), (3.58, 0.09, 0.14))):
            m.box('wood', Frame((-3.88, y, HZ + z), -Z, Y), 0.24, hh, d)
    # along it: jars, a clock, candles, a skull-shaped mug's place taken by a brass bird
    for z, kind, r, hh, s in ((2.7, 2, 0.2, 0.55, 'glass_green'), (2.1, 4, 0.2, 0.6, 'cream'), (-1.6, 0, 0.21, 0.62, 'glass_blue'), (-2.15, 2, 0.18, 0.48, 'glass_red'), (-2.8, 1, 0.17, 0.8, 'glass_amber')):
        bottle(m, (-4.0, 4.23, HZ + z), kind, r, hh, s)
    c = sm(-4.15, 4.23, HZ - 0.5)
    m.box('wood', Frame(c + (0, 0.45, 0), -Z, Y).at(0, 0, -0.3), 0.72, 0.9, 0.36)
    m.box('dark', Frame(c + (0, 0.05, 0), -Z, Y).at(0, 0, -0.3), 0.86, 0.1, 0.44)
    for s in (-1, 1):
        m.bar('dark', c + (0.08, 0.88, s * 0.47), c + (0.08, 1.2, 0), 0.42, 0.09, unit(sm(0, 1, s * 0.7)))
    m.ring('gold', c + (0.08, 0.5, 0), X, 0.27, 0.035, 24, 7)
    q = np.arange(20) / 20 * math.tau
    m.put(np.concatenate([c + (0.075, 0.5, 0) + np.stack([0 * q, np.sin(q) * 0.26, np.cos(q) * 0.26], 1), [c + (0.085, 0.5, 0)]]), [((i + 1) % 20, i, 20) for i in range(20)], 'cream', np.tile(X, (21, 1)))
    for a, L in ((0.9, 0.19), (-0.6, 0.13)):
        m.bar('dark', c + (0.09, 0.5, 0), c + (0.09, 0.5 + math.cos(a) * L, math.sin(a) * L), 0.022, 0.01, X)
    for z, hh in ((0.45, 0.42), (0.75, 0.28), (1.3, 0.5)):
        p = sm(-4.0, 4.23, HZ + z)
        turn(m, 'gold', [(0.06, 0.03), (0.055, 0.05), (0.02, 0.05), (0.02, 0.14), (0.0, 0.15)], 14, at=p)
        turn(m, 'wax', [(hh, 0.0), (hh - 0.01, 0.045), (hh * 0.6, 0.055), (0.03, 0.06)], 10, at=p, wave=lambda a, yy: 1 + 0.18 * np.sin(a * 3 + 1) * (yy < hh * 0.8))
        m.tube('dark', [p + (0, hh, 0), p + (0.006, hh + 0.05, 0)], 0.007, 4)
    # irons, a poker, pans and ladles hung on the pier, a kettle, logs in a bucket
    pan = sm(-3.7, 2.35, HZ + 2.4)
    disc_x(m, 'iron', [(0.0, 0.0), (0.0, 0.4), (0.12, 0.52), (0.14, 0.52), (0.02, 0.4), (0.03, 0.0)], pan)
    m.bar('iron', pan + (0.08, 0.48, 0), pan + (0.08, 1.25, 0), 0.09, 0.04, X)
    m.ring('iron', pan + (0.1, 1.28, 0), X, 0.05, 0.016, 10, 5)
    for k, z in enumerate((-2.1, -2.45, -2.8)):
        top = sm(-3.72, 3.1, HZ + z)
        m.rod('iron', top - (0.1, 0, 0), top + (0.08, 0, 0), 0.022, seg=6)
        m.tube('copper', [top + (0.04, 0, 0), top + (0.04, -0.5, 0), top + (0.05, -0.95 - 0.1 * k, 0)], 0.022, 6)
        lump(m, 'copper', top + (0.08, -1.05 - 0.1 * k, 0), (0.05, 0.13, 0.1) if k == 1 else (0.11, 0.1, 0.12), 0.9)
    k0 = sm(-4.02, 0.5, HZ - 2.35)
    turn(m, 'copper', [(0.78, 0.0), (0.76, 0.05), (0.7, 0.05), (0.66, 0.16), (0.62, 0.25), (0.5, 0.38), (0.3, 0.46), (0.12, 0.44), (0.0, 0.34)], 22, at=k0)
    m.ball('dark', k0 + (0, 0.81, 0), (0.05, 0.05, 0.05), 8, 6)
    m.tube('copper', [k0 + (0.36, 0.3, 0.1), k0 + (0.55, 0.42, 0.15), k0 + (0.64, 0.62, 0.17), k0 + (0.74, 0.68, 0.2)], [0.1, 0.075, 0.055, 0.05], 9)
    a = np.linspace(0, math.pi, 13)
    m.tube('iron', k0 + np.stack([0 * a, 0.55 + np.sin(a) * 0.52, np.cos(a) * 0.34], 1), 0.025, 6)
    b = sm(-4.35, 0, HZ + 3.75)
    staves(m, b, 0.46, 0.5, 0.82, 14)
    for k in range(8):
        w = k * 2.4
        p = b + (math.cos(w) * 0.25, 0.25, math.sin(w) * 0.25)
        e = p + (math.cos(w) * 0.1, 1.0 + 0.12 * (k % 3), math.sin(w) * 0.12)
        m.rod('bark', p, e, 0.09, 0.085, 8)
        m.rod('cut', e, e + unit(e - p) * 0.006, 0.075, seg=8)


def disc_x(m, slot, prof, at, n=22, out=1.0):
    """Turned about the x axis: (x, radius) pairs."""
    x, r = np.array(prof, float).T
    a = np.arange(n) / n * math.tau
    v = np.stack([np.repeat(x[:, None], n, 1) * out, np.outer(r, np.cos(a)), np.outer(r, np.sin(a))], -1).reshape(-1, 3) + at
    f = rows_faces(n, len(x) - 1)
    m.put(v, f if out > 0 else f[:, ::-1], slot)
    m.put(v, f[:, ::-1] if out > 0 else f, slot, solid=False)


def staves(m, at, r0, r1, h, n, slot='wood', hoops=(0.15, 0.8)):
    """A tub or a barrel of staves with iron hoops."""
    at = np.array(at, float)
    bulge = lambda t: r0 + (r1 - r0) * t + 0.08 * math.sin(t * math.pi) * r0
    for k in range(n):
        a = (k + 0.5) / n * math.tau
        o = sm(math.sin(a), 0, math.cos(a))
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


def table(m, rng):
    TZ = 7.7
    for k in range(4):
        m.box('wood2' if k % 2 else 'wood', Frame((3.79 + k * 0.475, 1.25, TZ), X, -Z), 0.46, 5.6, 0.17, rng.uniform(0.92, 1.08))
    for z in (-2.3, 2.3):
        m.box('dark', Frame((4.5, 1.17, TZ + z), X, -Z), 1.85, 0.2, 0.09)
        for x in (3.8, 5.2):
            p = sm(x, 0, TZ + z)
            turn(m, 'dark', [(1.2, 0.1), (1.05, 0.1), (1.0, 0.07), (0.92, 0.11), (0.8, 0.12), (0.5, 0.075), (0.42, 0.1), (0.36, 0.075), (0.1, 0.095), (0.0, 0.075)], 12, at=p)
    m.bar('dark', (4.5, 0.4, TZ - 2.3), (4.5, 0.4, TZ + 2.3), 0.12, 0.1, Y)
    T = 1.42
    # a checked runner that falls over the end nearest the rider
    cloth(m, 'check', lambda u, v: sm(3.5 + 2.0 * v if v > 0.12 else 3.52 - 0.02 * v, T + 0.012 + 0.004 * math.sin(u * 9) if v > 0.12 else T + 0.01 - (0.12 - v) * 5.0, TZ + u * 0.62 + 0.02 * math.sin(v * 9)), 12, 14)
    for z in (TZ - 1.4, TZ + 1.2):
        c = sm(4.4, T, z)
        turn(m, 'cream', [(0.03, 0.0), (0.03, 0.33), (0.075, 0.48), (0.09, 0.52), (0.08, 0.525), (0.02, 0.36), (0.0, 0.3)], 28, at=c)
        turn(m, 'book2', [(0.0915, 0.505), (0.0905, 0.524)], 28, at=c)
        for dx, dz in ((-0.1, -0.12), (0.12, 0.05)):
            e = c + (dx, 0.035, dz)
            turn(m, 'wax', [(0.03, 0.0), (0.03, 0.1), (0.018, 0.16), (0.0, 0.18)], 16, at=e, wave=lambda a, yy: 1 + 0.12 * np.sin(a * 3 + dx * 20) + 0.08 * np.sin(a * 5))
            m.ball('yolk', e + (0.01, 0.035, 0), (0.07, 0.045, 0.07), 12, 7)
        for k in range(3):  # bacon, thick and wavy
            t = np.linspace(-1, 1, 13)
            y = c[1] + 0.06 + 0.022 * np.sin(t * 9 + k)
            for w, s in ((0.036, 'bacon'), (-0.02, 'fat')):
                base = np.stack([c[0] - 0.12 + 0.02 * k + t * 0.24, y, np.full(13, c[2] + 0.2 + k * 0.085 + w)], 1)
                g = np.concatenate([base - (0, 0, 0.026), base + (0, 0, 0.026)])
                m.put(g, [(13 + i, 14 + i, i + 1, i) for i in range(12)], s, np.tile(Y, (26, 1)))
        # a mug, a fork and a knife
        u = sm(4.1, T, z + 0.72)
        turn(m, 'glass_blue' if z > TZ else 'clay', [(0.3, 0.13), (0.29, 0.14), (0.05, 0.13), (0.0, 0.11)], 18, at=u)
        turn(m, 'tea', [(0.25, 0.0), (0.25, 0.125)], 16, at=u)
        turn(m, 'dark', [(0.25, 0.125), (0.3, 0.132)], 16, at=u, grey=np.array([0.5, 1.5]))
        a = np.linspace(-1.3, 1.3, 8)
        m.tube('glass_blue' if z > TZ else 'clay', u + np.stack([-0.13 - np.cos(a) * 0.08, 0.15 + np.sin(a) * 0.09, 0 * a], 1), 0.02, 6)
        for s in (-1, 1):
            p = c + (0, 0.012, s * 0.66)
            m.bar('tin', p - (0.3, 0, 0), p + (0.12, 0, 0), 0.035, 0.014, Y)
            for q in ((-0.03, -0.01, 0.01, 0.03) if s < 0 else (0,)):
                m.bar('tin', p + (0.1, 0, q), p + (0.32, 0, q), 0.013 if s < 0 else 0.06, 0.012, Y)
    # the teapot
    c = sm(4.85, T, TZ)
    turn(m, 'glass_blue', [(0.56, 0.0), (0.545, 0.03), (0.5, 0.035), (0.48, 0.1), (0.44, 0.17), (0.43, 0.19), (0.36, 0.3), (0.22, 0.35), (0.08, 0.28), (0.05, 0.2), (0.0, 0.21)], 24, at=c)
    turn(m, 'gold', [(0.445, 0.182), (0.43, 0.2), (0.415, 0.2)], 22, at=c)
    m.ball('gold', c + (0, 0.58, 0), (0.045, 0.045, 0.045), 9, 6)
    m.tube('glass_blue', [c + (-0.28, 0.18, 0), c + (-0.42, 0.24, 0), c + (-0.5, 0.4, 0), c + (-0.6, 0.47, 0)], [0.085, 0.06, 0.045, 0.04], 9)
    a = np.linspace(-1.35, 1.35, 10)
    m.tube('glass_blue', c + np.stack([0.27 + np.cos(a) * 0.2, 0.25 + np.sin(a) * 0.17, 0 * a], 1), 0.028, 7)
    # bread on a board, with two slices cut; cheese, jam, a bowl of apples
    c = sm(4.75, T, TZ + 2.15)
    m.box('wood', Frame(c, X, -Z), 0.8, 1.1, 0.05)
    lump(m, 'crust', c + (0, 0.2, 0.12), (0.22, 0.17, 0.36), 0.7, 18, 11)
    for k in range(3):
        a = np.linspace(-1, 1, 8)
        m.tube('cream', c + np.stack([a * 0.15, 0.365 - 0.05 * a ** 2, 0.0 + k * 0.13 + a * 0.05], 1), 0.018 * np.sqrt(1.05 - a ** 2), 5)
    for k in range(2):
        lump(m, 'crust', c + (0.02, 0.09 + 0.05 * k, -0.33 - 0.07 * k), (0.2, 0.035, 0.16), 0.55, 14, 7)
        lump(m, 'cream', c + (0.02, 0.112 + 0.05 * k, -0.33 - 0.07 * k), (0.175, 0.025, 0.135), 0.55, 14, 7)
    bottle(m, (5.05, T, TZ - 2.35), 2, 0.17, 0.36, 'glass_red')
    c = sm(4.35, T, TZ - 2.35)
    turn(m, 'wood', [(0.2, 0.3), (0.19, 0.34), (0.08, 0.24), (0.0, 0.16)], 20, at=c)
    turn(m, 'dark', [(0.1, 0.0), (0.12, 0.22), (0.2, 0.31)], 18, at=c)
    for k, (x, y, z) in enumerate(((0, 0.24, 0), (0.17, 0.22, 0.05), (-0.13, 0.22, 0.12), (-0.05, 0.22, -0.17), (0.04, 0.38, 0.03))):
        apple(m, c + (x, y, z), 0.1, 'bloom1' if k == 2 else 'apple' if k % 2 else 'glass_red')
    for z in (TZ - 3.45, TZ + 3.5):  # stools
        c = sm(4.5, 0, z)
        turn(m, 'wood', [(0.98, 0.0), (0.98, 0.4), (0.95, 0.45), (0.88, 0.45), (0.86, 0.4)], 22, at=c)
        turn(m, 'book1', [(1.07, 0.0), (1.06, 0.25), (1.02, 0.4), (0.97, 0.41)], 20, at=c)
        for k in range(3):
            a = k / 3 * math.tau + 0.4
            o = sm(math.cos(a), 0, math.sin(a))
            m.rod('dark', c + o * 0.44, c + o * 0.26 + (0, 0.88, 0), 0.05, 0.062, 8)
            b = a + math.tau / 3
            m.rod('dark', c + o * 0.37 + (0, 0.35, 0), c + sm(math.cos(b), 0, math.sin(b)) * 0.37 + (0, 0.35, 0), 0.03, seg=6, caps=False)


def apple(m, p, r, slot):
    turn(m, slot, [(r * 0.72, 0.0), (r * 0.85, r * 0.28), (r * 0.78, r * 0.65), (r * 0.25, r), (-r * 0.4, r * 0.82), (-r * 0.88, r * 0.35), (-r * 0.8, 0.0)], 12, at=p)
    m.tube('dark', [np.array(p) + (0, r * 0.7, 0), np.array(p) + (r * 0.12, r * 1.25, 0)], r * 0.07, 4)


def windows(m, rng):
    for s, zc in ((-1, 8.8), (1, 7.7), (-1, -14.2)):
        y0, y1, hw = 2.6, 5.6, 1.7
        rod = sm(s * (W - 0.32), y1 + 0.42, zc)
        m.rod('gold', rod - Z * 2.15, rod + Z * 2.15, 0.035, seg=8)
        for e in (-1, 1):
            m.ball('gold', rod + Z * e * 2.18, (0.07, 0.07, 0.07), 9, 6)
            m.rod('gold', rod + Z * e * 1.98, (s * W, y1 + 0.42, zc + e * 1.98), 0.022, seg=6)
            for k in range(6):
                m.ring('gold', rod + Z * e * (1.42 + k * 0.11), Z, 0.055, 0.011, 10, 4)

            # a gathered curtain, tied back at the middle
            def fall(u, v):
                tie = math.exp(-((v - 0.6) / 0.16) ** 2)
                wide = 0.33 * (1 - 0.62 * tie) * (1 + 0.12 * v)
                mid = 1.68 + 0.24 * tie
                return sm(s * (W - 0.32) - s * (0.055 + 0.05 * v) * math.sin(u * 11 + 0.6 * math.sin(v * 4)) * (1 - 0.5 * tie), y1 + 0.37 - v * 3.7 + 0.03 * math.sin(u * 5) * v, zc + e * mid + u * wide)
            cloth(m, 'curtain', fall, 30, 16)
            a = np.linspace(0, math.tau, 13)
            m.tube('gold', np.stack([s * (W - 0.32) + np.cos(a) * 0.12, y1 + 0.37 - 0.6 * 3.7 + 0.04 * np.sin(a), zc + e * 1.92 + np.sin(a) * 0.17], 1), 0.03, 6)
        # a deep sill, with things on it
        f = Frame((s * (W - 0.4), y0 - 0.1, zc), X, -Z)
        m.box('wood', f, 0.66, 4.0, 0.1)
        for e in (-1.4, 1.4):
            m.box('dark', Frame((s * (W - 0.2), y0 - 0.3, zc + e), Z * s, Y), 0.14, 0.4, 0.3)
        flowers(m, (s * (W - 0.42), y0, zc + 0.95), rng)
        flowers(m, (s * (W - 0.42), y0, zc - 0.2), rng, 0.15, 7)
        bottle(m, (s * (W - 0.42), y0, zc - 1.0), 0, 0.15, 0.45, 'glass_violet')
        # catches and a mullion moulding
        m.rod('gold', (s * (W - 0.24), (y0 + y1) / 2 - 0.1, zc), (s * (W - 0.24), (y0 + y1) / 2 + 0.16, zc), 0.03, seg=7)


def shelves(m, rng):
    z0, z1 = -3.5, -11.4
    for y in (1.95, 3.35, 4.75):
        m.box('dark', Frame((-5.02, y - 0.1, (z0 + z1) / 2), X, -Z), 0.95, z0 - z1, 0.1)
        m.rod('dark', (-4.55, y - 0.05, z0), (-4.55, y - 0.05, z1), 0.055, seg=8)
        for z in (z0 - 0.4, (z0 + z1) / 2, z1 + 0.4):
            a = np.linspace(0, math.pi / 2, 7)
            m.tube('iron', np.stack([-5.45 + 0.75 * np.sin(a), y - 0.12 - 0.5 * (1 - np.sin(a)), 0 * a + z], 1), 0.03, 6)
        z = z0 - 0.28
        while z > z1 + 0.35:
            pick = rng.random()
            if pick < 0.14 and z > z1 + 1.5:
                z = standing_books(m, -4.68, y, z + 0.1, int(rng.integers(4, 8)), rng) - 0.2
                continue
            if pick < 0.2:
                mug = sm(-4.9, y, z)
                turn(m, 'tin', [(0.34, 0.24), (0.33, 0.25), (0.1, 0.19), (0.06, 0.08), (0.0, 0.14)], 16, at=mug)
                for k in range(3):
                    m.tube('cream', [mug + (0.02 * k, 0.1, 0), mug + (0.1 - 0.1 * k, 0.62, 0.07 * k - 0.05)], 0.022, 5)
                z -= 0.55
                continue
            r, h = rng.uniform(0.14, 0.23), rng.uniform(0.42, 0.92)
            kind = int(rng.integers(0, 6))
            if kind in (2, 5):
                h = min(h, 0.65)
            z -= r * 0.4
            bottle(m, (-4.95 + rng.uniform(-0.12, 0.12), y, z), kind, r, h, POTION[rng.integers(len(POTION))])
            z -= r * 1.6 + rng.uniform(0.05, 0.16) + (0.2 if kind == 5 else 0)
    for z in (z0 + 0.02, z1 - 0.02):
        for x in (-5.35, -4.65):
            m.box('dark', Frame((x, 2.6, z), X, Y).at(0, 0, -0.06), 0.14, 5.2, 0.12)
        for y in (0.6, 1.85, 3.25, 4.65):
            m.box('dark', Frame((-5.0, y, z), X, Y).at(0, 0, -0.045), 0.7, 0.1, 0.09)
    # sacks and a crate under the lowest shelf
    for z, r in ((-4.5, 0.55), (-5.6, 0.48), (-9.9, 0.52)):
        turn(m, 'sack', [(1.18, r * 0.35), (1.1, r * 0.5), (0.98, r * 0.2), (0.88, r * 0.55), (0.65, r * 0.95), (0.3, r * 1.05), (0.06, r * 0.9), (0, r * 0.7)], 20, at=(-4.95, 0, z), wave=lambda a, yy: 1 + 0.07 * np.sin(a * 7 + yy * 3) + 0.03 * np.sin(a * 13))
        m.ring('rope', (-4.95, 0.98, z), Y, r * 0.24, 0.025, 14, 5)
    crate = Frame((-4.4, 0, -7.7), -Z, Y)
    for y in (0.16, 0.48, 0.8):
        m.box('wood2', crate.at(0, y, -0.08), 1.5, 0.27, 0.07, 0.9 + y * 0.15)
        for e in (-1, 1):
            m.box('wood2', Frame((-4.85, y, -7.7 + e * 0.75), X * e, Y).at(0, 0, -0.06), 0.85, 0.27, 0.06)
    for e in (-0.64, 0.64):
        m.box('wood', crate.at(e, 0.48, -0.01), 0.14, 0.95, 0.05)
    for k in range(9):
        lump(m, 'potato', (-4.75 + rng.uniform(-0.25, 0.25), 0.86 + rng.uniform(0, 0.1), -7.7 + (k - 4) * 0.15), rng.uniform(0.09, 0.14, 3), 0.9, 10, 7, rng)
    # a tower of books on the floor, one open on the top
    y = 0
    for k in range(8):
        w, h, d = rng.uniform(0.62, 0.8), rng.uniform(0.85, 1.05), rng.uniform(0.11, 0.2)
        a = rng.uniform(-0.45, 0.45)
        book(m, Frame((-4.25 + rng.uniform(-0.05, 0.05), y, -12.4 + rng.uniform(-0.05, 0.05)), sm(math.cos(a), 0, math.sin(a)), sm(math.sin(a), 0, -math.cos(a))), w, h, d, ('book1', 'book2', 'book3', 'book4')[k % 4])
        y += d
    c = sm(-4.25, y, -12.4)
    m.box('book2', Frame(c, X, -Z), 1.0, 0.72, 0.02)
    for e in (-1, 1):
        cloth(m, 'paper', lambda u, v: c + (e * 0.235 * (1 + u), 0.03 + 0.07 * math.sin((1 + u) / 2 * math.pi) ** 0.7 * 0.9, 0.33 - 0.66 * v), 8, 1)


def cupboard(m, rng):
    x, z0, z1, h = 4.2, 3.7, -0.8, 4.2
    mid = (z0 + z1) / 2
    f = Frame((x, 0, mid), Z, Y)
    m.box('wood', f.at(0, h / 2, -1.3), z0 - z1, h, 1.3)
    m.box('dark', f.at(0, 0.12, 0.0), z0 - z1 + 0.08, 0.24, 0.07)
    for y, w, d in ((h - 0.06, 0.1, 0.09), (h + 0.05, 0.22, 0.17), (h + 0.14, 0.12, 0.12)):
        m.box('dark' if d > 0.1 else 'wood2', Frame((x, y, mid), Z, Y).at(0, 0, -1.2), z0 - z1 + w, 0.1, 1.2 + d)
    for e in (-1, 1):
        d = f.at(e * 1.06, 2.1)
        m.box('wood2', d, 2.0, 3.55, 0.05)
        for px, py, pw, ph in ((-0.92, 0, 0.16, 3.55), (0.92, 0, 0.16, 3.55), (0, 1.7, 2.0, 0.17), (0, -1.7, 2.0, 0.17), (0, 0.1, 2.0, 0.17)):
            m.box('wood', d.at(px, py, 0.05), pw, ph, 0.05)
        for py, ph in ((0.9, 1.4), (-0.8, 1.6)):
            m.plate('wood2', d.at(0, py, 0.02), 1.5, ph, 0.06, 0.03, 0.95, rivets=False)
            # a painted flower on each panel, raised a little
            for k in range(6):
                w = k / 6 * math.tau
                m.ball('book1' if py > 0 else 'book2', d(math.cos(w) * 0.17, py + math.sin(w) * 0.17, 0.115), (0.012, 0.075, 0.075), 8, 5, solid=False)
            m.ball('gold', d(0, py, 0.12), (0.02, 0.07, 0.07), 8, 5, solid=False)
            for s in (-1, 1):
                blade(m, 'leaf', d(0, py - 0.22, 0.115), f.u * -0.5 + f.r * s, f.n * 0.4, 0.42, 0.13, 0.1)
        m.ball('gold', d(-e * 0.92, 0.35, 0.14), (0.05, 0.05, 0.05), 9, 6)
        for py in (-1.35, 1.35):
            m.rod('iron', d(e * 1.0, py - 0.12, 0.09), d(e * 1.0, py + 0.12, 0.09), 0.035, seg=7)
    # on top: a rack of painted plates, a tureen, a bird cage with a brass moon in it
    top = h + 0.2
    for k in range(4):
        c = sm(4.62, top + 0.47, 3.2 - k * 0.78)
        disc_x(m, 'cream', [(0.03, 0.0), (0.03, 0.28), (-0.035, 0.44), (-0.045, 0.46), (0.05, 0.27), (0.05, 0.0)], c, 26)
        for r in (0.4, 0.25):
            m.ring('book2' if k % 2 else 'book1', c - X * (0.03 if r > 0.3 else -0.018), X, r, 0.011, 24, 4)
        for q in range(5):
            w = q / 5 * math.tau
            m.ball('book2' if k % 2 else 'book1', c + (0.022, math.cos(w) * 0.09, math.sin(w) * 0.09), (0.01, 0.045, 0.045), 6, 4, solid=False)
    m.rod('dark', (4.5, top + 0.12, 3.75), (4.5, top + 0.12, 0.4), 0.03, seg=6)
    c = sm(4.75, top, -0.15)
    turn(m, 'gold', [(0.12, 0.42), (0.1, 0.45), (0.0, 0.45)], 20, at=c)
    turn(m, 'dark', [(0.11, 0.0), (0.12, 0.42)], 16, at=c)
    for k in range(14):
        w = k / 14 * math.tau
        o = sm(math.cos(w), 0, math.sin(w)) * 0.4
        t = np.linspace(0, math.pi / 2, 6)
        m.tube('gold', np.concatenate([[c + o + (0, 0.1, 0)], c + np.cos(t)[:, None] * o + np.stack([0 * t, 0.65 + np.sin(t) * 0.36, 0 * t], 1)]), 0.011, 4)
    m.ring('gold', c + (0, 0.62, 0), Y, 0.4, 0.014, 20, 5)
    m.ring('gold', c + (0, 1.08, 0), Z, 0.07, 0.014, 12, 5)


def corner(m, rng):
    # coat stand: turned pole, feet and hooks; the jacket with its harlequin diamonds; a feathered hat
    p = sm(-4.35, 0, -15.6)
    turn(m, 'dark', [(5.5, 0.0), (5.45, 0.09), (5.3, 0.06), (5.2, 0.09), (4.9, 0.055), (1.2, 0.075), (1.0, 0.12), (0.8, 0.08), (0.45, 0.13), (0.3, 0.1)], 12, at=p)
    for k in range(4):
        a = k / 4 * math.tau + 0.4
        o = sm(math.cos(a), 0, math.sin(a))
        m.tube('dark', [p + (0, 0.45, 0), p + o * 0.3 + (0, 0.35, 0), p + o * 0.55 + (0, 0.05, 0)], [0.06, 0.055, 0.05], 7)
        m.tube('dark', [p + (0, 4.95, 0), p + o * 0.28 + (0, 4.95, 0), p + o * 0.4 + (0, 5.15, 0), p + o * 0.36 + (0, 5.3, 0)], [0.04, 0.035, 0.03, 0.025], 6)
    c = p + (0.12, 0, 0.12)
    nu, nv = 36, 18
    def coat(u, v):
        a = u * math.pi * 0.93 + 0.8
        r = 0.3 + 0.28 * smooth(0, 0.2, np.array([v]))[0] + 0.22 * v ** 1.5
        r *= 1 + 0.09 * v * math.sin(a * 9) + (0.05 * math.sin(a * 4))
        return c + (math.cos(a) * r, 4.85 - 2.75 * v - 0.12 * math.cos(a * 2) * (1 - v), math.sin(a) * r * 0.78)
    g = np.array([coat(i / nu * 2 - 1, j / nv) for j in range(nv + 1) for i in range(nu + 1)])
    f = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    slot = np.array([('coat1', 'coat2', 'coat3')[(i // 3 + j // 2 + (j // 2) % 2) % 3] if j > 1 else 'gold' for j in range(nv) for i in range(nu)], dtype=object)
    a0, b0, c0 = g[f[200][0]], g[f[200][1]], g[f[200][2]]
    ff = np.array(f)
    if np.cross(b0 - a0, c0 - a0) @ ((a0 - c) * (1, 0, 1)) < 0:
        ff = ff[:, ::-1]
    m.put(g, ff, slot)
    m.put(g, ff[:, ::-1], 'coat3', grey=np.full(len(g), 0.6), solid=False)
    for s in (-1, 1):
        t = np.linspace(0, 1, 9)
        arm = c + np.stack([0.25 * np.sin(t * 2) + 0.1, 4.55 - 1.75 * t, s * (0.42 + 0.16 * np.sin(t * 2.6))], 1)
        m.tube('coat1' if s > 0 else 'coat2', arm, 0.17 - 0.03 * t + 0.012 * np.sin(t * 22), 12, solid=True)
        m.ring('gold', arm[-1], Y, 0.15, 0.035, 14, 6)
    h = p + (0, 5.35, 0)
    turn(m, 'hat', [(0.42, 0.0), (0.42, 0.26), (0.38, 0.3), (0.12, 0.27), (0.06, 0.3), (0.03, 0.52), (0.0, 0.53), (-0.01, 0.28)], 24, at=h, wave=lambda a, yy: 1 + 0.05 * np.sin(a * 2) * (yy < 0.1))
    turn(m, 'book1', [(0.17, 0.27), (0.17, 0.3), (0.09, 0.3), (0.08, 0.27)], 20, at=h)
    t = np.linspace(0, 1, 12)
    spine = h + np.stack([0.2 + 0.25 * t, 0.15 + 0.75 * t - 0.35 * t ** 2, 0.2 - 0.5 * t], 1)
    m.tube('cream', spine, 0.012, 4)
    for k in range(1, 12):
        for s in (-1, 1):
            blade(m, 'cream', spine[k], (0.3, 0.25, -0.5 + s * 0.8), (0.6, 0.5, 0), 0.16 * math.sin(k / 12 * 3 + 0.2), 0.05)
    # a broom of twigs against the wall
    a, b = sm(2.95, 0.95, -16.3), sm(3.45, 4.3, -16.6)
    m.rod('wood2', a, b, 0.045, seg=7)
    way = unit(a - b)
    for k in range(60):
        q, r = rng.uniform(0, math.tau), math.sqrt(rng.random()) * 0.3
        o = sm(math.cos(q) * r, 0, math.sin(q) * r)
        m.tube('straw' if k % 3 else 'straw2', [a + o * 0.25 - way * 0.15, a + o * 0.55 + way * 0.35, a + o + way * rng.uniform(0.8, 0.95)], [0.02, 0.018, 0.008], 4)
    for y in (0.0, 0.14):
        m.ring('rope', a + way * y, way, 0.1, 0.022, 12, 5)


def stairs(m, rng):
    n, zs, run = 10, -2.0, 1.2
    rise = (TOP - 0.6) / n
    for i in range(n):
        zt, yt = zs - i * run, (i + 1) * rise
        m.box('wood2' if i % 3 == 1 else 'wood', Frame((4.68, yt - 0.13, zt - run / 2 + 0.02), X, -Z), 1.66, run + 0.12, 0.13, rng.uniform(0.92, 1.06))
        m.rod('wood', (3.85, yt - 0.065, zt + 0.08), (5.5, yt - 0.065, zt + 0.08), 0.066, seg=8)
        m.box('dark', Frame((4.7, yt - rise / 2 - 0.05, zt - 0.05), X, Y), 1.55, rise - 0.12, 0.05)
        # a runner of carpet, held by brass rods
        m.box('book1', Frame((4.7, yt + 0.0, zt - run / 2 + 0.05), X, -Z), 0.85, run + 0.08, 0.018)
        m.rod('gold', (4.2, yt + 0.03, zt - run + 0.1), (5.2, yt + 0.03, zt - run + 0.1), 0.018, seg=6)
        # two turned balusters to a step
        if i < 9:
            for d in (0.3, 0.9):
                b = sm(3.94, yt, zt - d)
                hh = 1.45 + (d - 0.6) * rise / run
                turn(m, 'dark', [(hh, 0.035), (hh * 0.88, 0.035), (hh * 0.84, 0.055), (hh * 0.8, 0.035), (hh * 0.5, 0.062), (hh * 0.28, 0.035), (hh * 0.2, 0.055), (hh * 0.16, 0.04), (0, 0.04)], 8, at=b)
    a, b = sm(3.92, 0, zs), sm(3.92, TOP - 0.6, zs - n * run)
    side = Frame((a + b) / 2, unit(a - b), np.cross(-X, unit(a - b)))
    m.box('dark', side.at(0, 0.0, -0.06), np.linalg.norm(b - a), 0.8, 0.12)
    m.box('wood', side.at(0, 0.33, 0.05), np.linalg.norm(b - a), 0.07, 0.04)
    m.box('wood', side.at(0, -0.33, 0.05), np.linalg.norm(b - a), 0.07, 0.04)
    ra, rb = sm(3.94, rise + 1.45, zs - 0.6), sm(3.94, 9 * rise + 1.45, zs - 8 * run - 0.6)
    rb = ra + (rb - ra) * min(1, (TOP - 0.62 - ra[1]) / (rb[1] - ra[1]))
    m.rod('wood', ra + (ra - rb) / 8 * 0.5, rb, 0.075, seg=10)
    # the newel post at the foot, with a carved ball
    p = sm(3.94, 0, zs + 0.12)
    m.box('wood', Frame(p + (0, 1.15, 0), Z, Y).at(0, 0, -0.13), 0.26, 2.3, 0.26)
    m.box('wood2', Frame(p + (0, 2.34, 0), Z, Y).at(0, 0, -0.18), 0.36, 0.09, 0.36)
    m.ball('wood', p + (0, 2.55, 0), (0.17, 0.17, 0.17), 16, 10)
    # under the stairs: a barrel with a tap, a basket of onions, a cat's cushion
    staves(m, (4.75, 0, -6.4), 0.52, 0.52, 1.35, 16, hoops=(0.12, 0.3, 0.72, 0.9))
    m.rod('gold', (4.22, 0.45, -6.4), (4.0, 0.42, -6.4), 0.04, seg=8)
    m.rod('gold', (4.08, 0.44, -6.4), (4.08, 0.6, -6.4), 0.025, seg=6)
    basket(m, sm(4.68, 0, -4.7), 0.52, 0.55)
    for k in range(9):
        a = k * 2.4
        onion(m, sm(4.68, 0.56 + 0.05 * (k % 3), -4.7) + sm(math.cos(a), 0, math.sin(a)) * (0.13 * math.sqrt(k)), 0.13)


def basket(m, at, r, h):
    for j in range(7):
        t = j / 6
        q = np.linspace(0, math.tau, 41)
        rr = r * (0.8 + 0.2 * t) * (1 + 0.035 * np.sin(q * 10 + (math.pi if j % 2 else 0)))
        m.tube('straw' if j % 2 else 'straw2', at + np.stack([np.cos(q) * rr, 0 * q + 0.05 + t * h * 0.92, np.sin(q) * rr], 1), 0.05, 6, solid=True)
    turn(m, 'dark', [(h * 0.6, 0.0), (h * 0.6, r * 0.9)], 16, at=at)
    a = np.linspace(0, math.pi, 13)
    m.tube('straw2', at + np.stack([np.cos(a) * r, h + np.sin(a) * h * 0.95, 0 * a], 1), 0.03, 6)


def onion(m, p, r):
    turn(m, 'onion', [(r * 1.5, r * 0.06), (r * 1.1, r * 0.14), (r * 0.75, r * 0.45), (r * 0.3, r * 0.92), (-r * 0.15, r), (-r * 0.6, r * 0.7), (-r * 0.8, r * 0.1)], 12, at=p, wave=lambda a, yy: 1 + 0.03 * np.sin(a * 8))


def hanging(m, rng):
    for s in (-1, 1):
        z = 10.4
        k = int(rng.integers(0, 5))
        while z > -15.5:
            x, top = s * 3.2 + rng.uniform(-0.1, 0.1), TOP - 0.95
            if not (s > 0 and z < -10.2):
                p = sm(x, top, z)
                m.rod('iron', p + (0, 0.05, 0), p - (0, 0.08, 0), 0.018, seg=5)
                if k in (0, 3):         # a bunch of herbs, tied and hung upside down
                    m.tube('rope', [p, p - (0, 0.24, 0)], 0.01, 4)
                    m.ring('rope', p - (0, 0.3, 0), Y, 0.055, 0.02, 10, 5)
                    slot = ('herb1', 'herb2', 'herb3')[rng.integers(3)]
                    for q in range(30):
                        a, r = rng.uniform(0, math.tau), math.sqrt(rng.random())
                        o = sm(math.cos(a), 0, math.sin(a))
                        root = p - (0, 0.2, 0) + o * 0.035
                        end = p - (0, rng.uniform(0.65, 1.0), 0) + o * 0.24 * r
                        m.tube('straw2', [root, (root + end) / 2 + o * 0.05, end], 0.007, 3)
                        for w in range(4):
                            blade(m, slot if w % 3 else 'leaf', root + (end - root) * (0.45 + 0.17 * w), (o[0] * 0.9 + rng.normal(0, 0.5), -0.9, o[2] * 0.9 + rng.normal(0, 0.5)), o, 0.15, 0.055, 0.3, rng.uniform(0.8, 1.1))
                elif k == 1:            # a plait of garlic
                    for w in range(3):
                        t = np.linspace(0, 1, 22)
                        m.tube('straw', p + np.stack([0.04 * np.sin(t * 20 + w * 2.1), -t * 1.15, 0.04 * np.cos(t * 20 + w * 2.1)], 1), 0.024, 5)
                    for q in range(13):
                        a = q * 2.3
                        c = p + sm(math.cos(a) * 0.12, -0.22 - q * 0.075, math.sin(a) * 0.12)
                        turn(m, 'cream', [(0.14, 0.01), (0.1, 0.02), (0.06, 0.05), (0.0, 0.1), (-0.06, 0.08), (-0.085, 0.01)], 12, at=c, wave=lambda a_, yy: 1 + 0.08 * np.cos(a_ * 6))
                elif k == 2:            # onions on a string
                    m.tube('straw2', [p, p - (0, 1.0, 0)], 0.025, 5)
                    for q in range(7):
                        a = q * 2.5
                        onion(m, p + sm(math.cos(a) * 0.13, -0.32 - q * 0.115, math.sin(a) * 0.13), 0.125)
                else:                   # a copper pot, and a ladle beside it
                    c = p - (0, 0.72, 0)
                    a = np.linspace(-0.5, math.pi + 0.5, 11)
                    m.tube('iron', c + np.stack([np.cos(a) * 0.3, 0.28 + np.sin(a) * 0.34, 0 * a], 1), 0.018, 5)
                    turn(m, 'copper', [(0.28, 0.33), (0.3, 0.35), (0.27, 0.345), (0.25, 0.32), (0.05, 0.3), (-0.02, 0.22), (-0.03, 0.0)], 22, at=c)
                    turn(m, 'tin', [(-0.0, 0.0), (0.02, 0.27), (0.28, 0.325)], 18, at=c)
                    q = p + (0, 0, -0.55)
                    m.tube('tin', [q, q - (0, 0.55, 0), q - (0.02, 0.85, 0)], 0.018, 5)
                    lump(m, 'tin', q - (0.0, 0.92, 0), (0.1, 0.07, 0.1), 0.9, 10, 7)
            k = (k + int(rng.integers(1, 5))) % 5
            z -= rng.uniform(1.3, 1.9)
    # the lamp: an iron lantern; its glass is `glow`
    c = sm(0, TOP - 1.3, -6.0)
    for k in range(5):
        m.ring('iron', c + (0, 0.5 + 0.075 * k, 0), X if k % 2 else Z, 0.042, 0.012, 9, 4)
    turn(m, 'iron', [(0.48, 0.03), (0.42, 0.06), (0.4, 0.16), (0.3, 0.2), (0.22, 0.42), (0.19, 0.42), (0.2, 0.3)], 8, at=c)
    turn(m, 'iron', [(-0.2, 0.22), (-0.24, 0.3), (-0.29, 0.28), (-0.31, 0.1), (-0.38, 0.05), (-0.42, 0.0)], 8, at=c)
    turn(m, 'glow', [(0.2, 0.26), (-0.2, 0.19)], 8, at=c)
    for k in range(8):
        a = k / 8 * math.tau
        o = sm(math.sin(a), 0, math.cos(a))
        m.tube('iron', [c + o * 0.275 + (0, 0.21, 0), c + o * 0.205 - (0, 0.2, 0)], 0.018, 4)
    # iron straps where the long beams cross
    for z in np.arange(12.0, -17.0, -3.75):
        for x in (-3.2, 3.2):
            m.box('iron', Frame((x, TOP - 0.95, z), X, Z), 0.54, 0.16, 0.02)
            for e in (-1, 1):
                m.box('iron', Frame((x + e * 0.25, TOP - 0.76, z), -Z * e, Y), 0.16, 0.4, 0.02)
                m.rivet(sm(x + e * 0.27, TOP - 0.76, z), X * e, 0.035, 'iron')


def wall_bits(m, rng):
    # the dial's plaque: a carved round frame with a stud at each quarter
    f = Frame((4.15, 4.3, -17.0), X, Y)
    m.box('wood', f.at(0, 0.12, 0.02), 2.1, 2.55, 0.08)
    m.ring('wood2', f(0, 0, 0.12), Z, 0.98, 0.09, 36, 8)
    m.ring('gold', f(0, 0, 0.17), Z, 0.89, 0.025, 36, 5)
    for k, s in enumerate(('leaf', 'book1', 'book2', 'dark')):
        a = k * math.pi / 2
        m.ball(s, f(math.sin(a) * 1.0, math.cos(a) * 1.0, 0.2), (0.075, 0.075, 0.06), 10, 7)
    m.put([f(-0.17, 1.28, 0.2), f(0.17, 1.28, 0.2), f(0, 0.86, 0.2), f(0, 1.17, 0.27)], [(0, 2, 3), (2, 1, 3), (1, 0, 3)], 'gold')
    # hooks with cups by the front door, and a framed sampler
    c = sm(-W + 0.02, 4.6, 11.4)
    disc_x(m, 'wood', [(0.12, 0.0), (0.12, 0.42), (0.16, 0.45), (0.14, 0.52), (0.0, 0.55)], c, 28)
    disc_x(m, 'cream', [(0.135, 0.0), (0.13, 0.41)], c, 24)
    for a, L in ((2.2, 0.3), (-0.4, 0.2)):
        m.bar('dark', c + (0.14, 0, 0), c + (0.14, math.cos(a) * L, math.sin(a) * L), 0.03, 0.012, X)
    for k in range(12):
        a = k / 12 * math.tau
        m.bar('dark', c + (0.137, math.cos(a) * 0.33, math.sin(a) * 0.33), c + (0.137, math.cos(a) * 0.38, math.sin(a) * 0.38), 0.025, 0.008, X)
    # pictures up the stairs
    for z, y, w, h, s in ((-4.0, 4.6, 1.0, 0.8, 'book2'), (-6.0, 5.9, 0.8, 1.0, 'leaf')):
        f = Frame((W, y, z), Z, Y)
        m.box(s, f, w, h, 0.05)
        for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            m.bar('gold', f(a[0] * w / 2, a[1] * h / 2, 0), f(b[0] * w / 2, b[1] * h / 2, 0), 0.13, 0.11, f.n)
        m.ball('yolk', f(w * 0.18, h * 0.15, 0.055), (0.01, 0.13, 0.13), 10, 6, solid=False)
        lump(m, 'herb1', f(0, -h * 0.28, 0.05), (0.02, h * 0.16, w * 0.42), 0.6)


def door():
    m = Works('howl_door', 72)
    w, h = 2.8, 6.4
    rng = m.rng
    m.box('dark', Frame((w / 2, h / 2, -0.04), X, Y), w - 0.02, h - 0.02, 0.08)
    for s in (-1, 1):
        x = 0.02
        for k in range(6):
            bw = (w - 0.04) / 6
            m.box(('wood', 'wood2')[k % 2], Frame((x + bw / 2, h / 2, 0), X * s, Y).at(0, 0, 0.0), bw - 0.03, h - 0.03 * (k % 3), 0.11, rng.uniform(0.86, 1.06))
            x += bw
        f = Frame((0, 0, s * 0.11), X * s, Y)
        for y in (0.8, h / 2, h - 0.8):
            # a strap that narrows to a spear, with studs
            m.box('iron', Frame((1.05, y, s * 0.11), X * s, Y), 2.0, 0.19, 0.03)
            m.put([(2.05, y - 0.095, s * 0.14), (2.05, y + 0.095, s * 0.14), (2.5, y, s * 0.13), (2.15, y + 0.2, s * 0.13), (2.15, y - 0.2, s * 0.13)], [(0, 2, 1), (1, 2, 3), (0, 4, 2)] if s < 0 else [(0, 1, 2), (1, 3, 2), (0, 2, 4)], 'iron', np.tile(Z * s, (5, 1)))
            for x in (0.25, 0.75, 1.25, 1.75):
                m.rivet(sm(x, y, s * 0.14), Z * s, 0.05, 'iron')
        for y in (0.2, h - 0.2):
            m.box('dark', Frame((w / 2, y, s * 0.11), X * s, Y), w - 0.06, 0.3, 0.05)
        # a ring on a round plate
        c = sm(w - 0.45, h * 0.47, s * 0.13)
        m.rod('gold', c, c + Z * s * 0.03, 0.2, seg=18)
        m.ball('gold', c + (0, 0.1, s * 0.06), (0.07, 0.07, 0.07), 10, 7)
        m.ring('gold', c + (0, -0.12, s * 0.09), Z, 0.22, 0.035, 22, 7)
    for y in (0.8, h / 2, h - 0.8):
        m.rod('iron', (0, y - 0.25, 0), (0, y + 0.25, 0), 0.13, seg=10)
    m.finish(reach=0.3, dark=0.5)


def build():
    m = Works('howl_room', 71)
    rng = m.rng
    for part in (hearth, table, windows, shelves, cupboard, corner, stairs, hanging, wall_bits):
        part(m, rng)
        print('   ', part.__name__, sum(len(f) for f in m.f), 'triangles so far')
    m.finish(reach=0.5, dark=0.42, rays=16)
    door()
