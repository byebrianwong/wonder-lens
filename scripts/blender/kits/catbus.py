"""
The Catbus, in the pieces its skeleton moves (src/worlds/ghibli/catbus.ts puts them together). Each piece has its origin
at the joint it turns about: the head's is its middle, a leg's the hip, the tail's its root. The body is in its own space,
paws on the ground.
"""
import math

import numpy as np
from mathutils import Euler

from pelt import Pelt, ball_rays, blend, capsule, carve, decimate, ellipsoid, normals_of, pair, rows_faces, smooth, surface, unit

STRIPE_SEED = 3


def wobble(p, k, seed=0.0):
    """Cheap smooth noise, about -1 to 1."""
    x, y, z = p[:, 0] * k + seed, p[:, 1] * k + seed * 1.7, p[:, 2] * k - seed
    return (np.sin(x * 1.3 + 1.7 * np.sin(y * 0.9)) + np.sin(y * 1.7 + 1.3 * np.sin(z * 1.1)) + np.sin(z * 1.5 + 1.5 * np.sin(x * 0.8))) / 3


def under(slots):
    """The skin under the coat is one brown: its long triangles would show as streaks where they cross the stripes."""
    slots[(slots == 'fur') | (slots == 'stripe')] = 'under'
    return slots


# ----- the head -----
# The mouth's line and half-height, by the angle round the face. catbus.ts has the same line, to know what is jaw.
MOUTH_TO = 1.22


def mouth_line(th):
    return -0.5 + 0.42 * (th / MOUTH_TO) ** 2


def mouth_half(th):
    return 0.2 * np.sqrt(np.clip(1 - (th / MOUTH_TO) ** 2, 0, 1)) ** 0.8


EYE = np.array([0.66, 0.36, 1.06])
NOSE = np.array([0.0, 0.0, 1.42])


def skull(p):
    d = blend(0.35,
              ellipsoid(p, (0, 0.1, -0.05), (1.45, 1.2, 1.2)),
              pair(p, (0.8, -0.4, 0.3), (0.82, 0.68, 0.82)),
              ellipsoid(p, (0, -0.72, 0.5), (0.95, 0.5, 0.78)),
              ellipsoid(p, (0, 0.02, 0.85), (0.5, 0.5, 0.55)))
    d = blend(0.16, d, pair(p, (0.3, -0.17, 1.12), (0.4, 0.24, 0.3)), pair(p, (0.66, 0.84, 0.84), (0.46, 0.15, 0.26)))
    return carve(0.12, d, pair(p, EYE + (0.03, 0.01, 0.22), (0.5, 0.45, 0.4)))


def head():
    m = Pelt('catbus_head', 11)
    nu, nv = 260, 190
    o, d = ball_rays(nu, nv)
    v = surface(skull, o, d, 2.6)
    # the mouth: a trench pressed into the face, for the teeth to stand in
    th = np.arctan2(v[:, 0], v[:, 2])
    inside = smooth(1.12, 0.92, np.abs(v[:, 1] - mouth_line(th)) / np.maximum(mouth_half(th), 0.02)) * smooth(MOUTH_TO, MOUTH_TO - 0.06, np.abs(th))
    v = v * (1 - 0.2 * inside[:, None])
    lo, f = decimate(v, rows_faces(nu, nv), 9000)

    def where(p):
        th = np.arctan2(p[:, 0], p[:, 2])
        q = np.abs(p[:, 1] - mouth_line(th)) / np.maximum(mouth_half(th), 0.02)
        mouth = (q < 1.04) & (np.abs(th) < MOUTH_TO - 0.02) & (p[:, 2] > 0.1)
        e = (np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1) - EYE) / np.array([0.52, 0.47, 9])
        eye = (np.linalg.norm(e, axis=1) < 1) & (p[:, 2] > 0.3)
        return mouth, eye

    def coat(p):
        """fur, stripe or cream at each point"""
        th, w = np.arctan2(p[:, 0], p[:, 2]), wobble(p, 3.0, 2.0)
        out = np.full(len(p), 'fur', dtype=object)
        ax = np.abs(p[:, 0])
        # cream muzzle, chin and cheeks, up between the eyes
        cream = (p[:, 2] > 0.1) & (p[:, 1] < -0.02 + 0.1 * w + 0.12 * np.clip(1 - ax / 0.5, 0, 1) - 0.12 * smooth(0.9, 1.4, ax))
        cream |= (p[:, 1] < -0.78 + 0.08 * w)
        out[cream] = 'cream'
        # stripes over the brow and on back over the head, fanned from the nose
        fan = np.arctan2(p[:, 0], np.maximum(p[:, 1] + 0.35, 0.01))
        top = (p[:, 1] > 0.72) & (np.abs(fan) < 0.62 + 0.25 * smooth(0.8, -0.6, p[:, 2]))
        bars = np.abs(((fan / 0.21 + 0.5 + 0.12 * w) % 1) - 0.5) < 0.24 * smooth(1.18, 0.75, p[:, 2]) * smooth(-1.25, -0.7, p[:, 2]) + 0.02
        out[top & bars & (p[:, 2] < 1.12)] = 'stripe'
        # three bars across each cheek
        side = (np.abs(th) > 1.0) & (np.abs(th) < 2.2) & (p[:, 1] < 0.55) & (p[:, 1] > -0.85)
        lines = np.abs((((p[:, 1] - 0.22 * (np.abs(th) - 1.0)) / 0.38 + 0.08 * w) % 1) - 0.5) < 0.2 * smooth(1.0, 1.35, np.abs(th)) * smooth(2.25, 1.9, np.abs(th))
        out[side & lines] = 'stripe'
        return out

    mid = lo[f].mean(1)
    mouth, eye = where(mid)
    slots = under(coat(mid))
    slots[eye] = 'dark'
    slots[mouth] = 'mouth'
    grey = np.full(len(lo), 0.84)
    bare = np.logical_or(*where(lo)) | (np.linalg.norm(lo - NOSE, axis=1) < 0.5)
    m.put(lo - normals_of(lo, f) * np.where(bare, 0, 0.018)[:, None], f, slots, grey=grey)

    def keep(p):
        mouth, eye = where(p)
        th = np.arctan2(p[:, 0], p[:, 2])
        lip = (np.abs(p[:, 1] - mouth_line(th) - 0.03) < mouth_half(th) + 0.07) & (np.abs(th) < MOUTH_TO + 0.03) & (p[:, 2] > 0.1)
        nose = np.linalg.norm((p - NOSE) / (0.2, 0.17, 0.4), axis=1) < 1
        return ~(mouth | eye | lip | nose)

    def flow(p):
        # away from the nose, over the head and back
        return unit(p - (0, -0.05, 1.7)) + np.array([0, -0.15, -0.5])

    def look(p, rng):
        face = smooth(-0.1, 1.1, p[:, 2])
        cheek = smooth(0.9, 1.35, np.abs(p[:, 0])) * smooth(0.4, -0.3, p[:, 1])
        th = np.arctan2(p[:, 0], p[:, 2])
        # short over the lip, so it does not hang into the mouth
        over = smooth(0.3, 0.1, p[:, 1] - mouth_line(th) - mouth_half(th)) * smooth(0, 0.02, p[:, 1] - mouth_line(th)) * smooth(0.2, 0.6, p[:, 2])
        return coat(p), (0.27 - 0.13 * face + 0.14 * cheek) * (1 - 0.55 * over), 0.115 - 0.05 * face + 0.02 * cheek, 0.2 + 0.18 * cheek
    m.fur(lo, f, 210, flow, look, keep)

    # lips: a dark line round the mouth, turned up at the corners
    ring = []
    for th in list(np.linspace(-MOUTH_TO, MOUTH_TO, 46)):
        ring.append((th, mouth_line(th) + mouth_half(th)))
    for th in list(np.linspace(MOUTH_TO, -MOUTH_TO, 46)):
        ring.append((th, mouth_line(th) - mouth_half(th)))
    ring = np.array(ring)

    def on_face(th, y, out=0.0):
        """points on the uncut face at an angle and height"""
        dd = np.stack([np.sin(th), np.zeros_like(th), np.cos(th)], 1)
        oo = np.stack([np.zeros_like(th), y, np.zeros_like(th)], 1)
        return surface(skull, oo, dd, 2.6) + dd * out
    lip = on_face(ring[:, 0], ring[:, 1], -0.01)
    m.tube('dark', lip, 0.028, 6)
    for s in (-1, 1):
        th = np.linspace(MOUTH_TO - 0.02, MOUTH_TO + 0.2, 6) * s
        m.tube('dark', on_face(th, mouth_line(th) + 0.16 * (np.abs(th) - MOUTH_TO + 0.02), 0.0), np.linspace(0.03, 0.008, 6), 6)

    # teeth: two rows that meet along the mouth's line, smaller towards the corners
    def row(up, count):
        t_ = Pelt('catbus_teeth' if up else 'catbus_teeth_low')
        edges = np.sin(np.linspace(-1, 1, count + 1) * 1.18) / math.sin(1.18) * (MOUTH_TO - 0.1)
        for a, b in zip(edges, edges[1:]):
            c = (a + b) / 2
            h = mouth_half(c) * 1.02
            if h < 0.04:
                continue
            us, ts = np.linspace(-1, 1, 5), np.linspace(0, 1, 5)
            pts = []
            for t in ts:
                # a tooth narrows and rounds off to its biting edge
                wide = 0.93 * (1 - 0.18 * t ** 3)
                ang = c + (b - a) / 2 * us * wide
                y = mouth_line(ang) * 0.6 + mouth_line(c) * 0.4 + (h * (1 - t) + 0.008) * (1 if up else -1) + (0.05 * h * us ** 4 * t) * (1 if up else -1)
                q = on_face(ang, y, 0)
                r = np.hypot(q[:, 0], q[:, 2])
                bulge = (-0.075 - 0.045 * us ** 4 - 0.05 * t ** 4)
                pts.append(q * np.stack([(r + bulge) / r, np.ones(5), (r + bulge) / r], 1))
            pts = np.array(pts).reshape(-1, 3)
            j, i = np.meshgrid(np.arange(4), np.arange(4), indexing='ij')
            k = (j * 5 + i).reshape(-1)
            q = np.stack([k, k + 1, k + 6, k + 5], 1)
            if up:
                q = q[:, ::-1]
            shade = np.repeat(np.array([0.72, 0.95, 1.08, 1.1, 1.0]), 5) * np.tile([0.82, 1, 1.03, 1, 0.82], 5)
            t_.put(pts, q, 'tooth', grey=shade)
        t_.finish(reach=0.05, dark=0.8)
    row(True, 20)
    row(False, 18)

    # the nose: a rounded triangle with nostrils, and the line down to the mouth
    nose = lambda p: blend(0.08, pair(p, NOSE + (0.075, 0.03, 0.0), (0.095, 0.075, 0.09)), ellipsoid(p, NOSE + (0, -0.05, 0.0), (0.07, 0.07, 0.085)))
    o, d = ball_rays(22, 14, NOSE)
    nv_ = surface(nose, o, d, 0.5)
    m.put(nv_, rows_faces(22, 14), 'nose')
    for s in (-1, 1):
        m.ball('dark', NOSE + (s * 0.075, -0.015, 0.075), (0.028, 0.018, 0.02), 8, 5, solid=False)
    y = np.linspace(NOSE[1] - 0.1, mouth_line(0) + mouth_half(0), 6)
    m.tube('dark', on_face(np.zeros(6), y, 0.0), 0.017, 5)

    # (the whiskers are a piece of their own, because the jaw bends whatever hangs below the mouth's line)
    long = Pelt('catbus_whiskers')
    # dark lashes round the eye sockets, and whisker spots with long bent whiskers
    for s in (-1, 1):
        a = np.linspace(0, 2 * math.pi, 29)
        th = s * EYE[0] + np.cos(a) * 0.5
        ry = EYE[1] + np.sin(a) * 0.45
        dd = np.tile([0.0, 0, 1], (29, 1))
        rim = surface(skull, np.stack([th, ry, np.zeros(29)], 1), dd, 2.6)
        rim[:, 2] = np.maximum(rim[:, 2], 0.5)
        m.tube('dark', rim, 0.05, 6)
        for i in range(4):
            t0 = s * (0.3 + 0.13 * (i % 2))
            p0 = on_face(np.array([t0]), np.array([-0.07 - 0.05 * i]), 0.01)[0]
            m.ball('dark', p0, (0.02, 0.02, 0.02), 6, 4, solid=False)
            t = np.linspace(0, 1, 12)
            out, rise = 1.75 - 0.15 * i, 0.4 - 0.17 * i
            w = p0 + np.stack([s * out * t, rise * np.sin(t * 2.2) - 0.32 * t ** 2, 0.42 * np.sin(t * 2.4) - 0.25 * t], 1)
            long.tube('whisker', w, 0.02 * (1 - t) ** 0.7 + 0.004, 5, solid=True)
    long.finish(reach=0.05)
    return m.finish(reach=0.55, dark=0.4)


def eye():
    """A headlamp of an eye, facing +z from its middle: amber rim, bright yellow, slit pupil."""
    m = Pelt('catbus_eye', 5)
    n, rows = 32, 9
    r = np.array([0, 0.2, 0.42, 0.62, 0.76, 0.86, 0.94, 1.0, 1.03])
    z = np.sqrt(np.clip(1 - (r / 1.04) ** 2, 0, 1)) * 0.24
    z[-1] = -0.12
    a = np.arange(n) / n * math.tau
    v = np.stack([np.outer(r, np.cos(a)) * 0.45, np.outer(r, np.sin(a)) * 0.405, np.repeat(z[:, None], n, 1)], -1).reshape(-1, 3)
    f = rows_faces(n, rows - 1)
    ring = np.repeat(np.arange(rows - 1), n)
    m.put(v, f, np.where(ring < 5, 'glow', 'amber').astype(object))
    m.ball('pupil', (0, 0, 0.17), (0.095, 0.31, 0.095), 16, 12, solid=False)
    m.ball('shine', (-0.15, 0.16, 0.2), (0.06, 0.048, 0.03), 10, 6, solid=False)
    return m.finish(reach=0.01)


def ear():
    """The +x ear, from its root: a cupped leaf with a thick furry back and pale hair inside."""
    m = Pelt('catbus_ear', 21)
    nu, nv, H = 28, 14, 1.12
    a = np.arange(nu) / nu * math.tau
    rows = []
    for j in range(nv + 1):
        t = j / nv
        w = 0.56 * (1 - t ** 1.55) + 0.015
        deep = 0.4 * (1 - t) ** 0.9 + 0.02
        x = np.sin(a) * w + 0.1 * t
        c = np.cos(a)
        # the back is round; the front is pressed in, which leaves a rim down both edges
        z = np.where(c < 0, c * deep, c * deep * 0.35 - 0.75 * deep * smooth(0.95, 0.35, np.abs(np.sin(a))) * smooth(-0.05, 0.12, t))
        rows.append(np.stack([x, np.full(nu, -0.14 + (H + 0.14) * t), z - 0.05 * t + 0.1 * t * t], 1))
    v = np.concatenate(rows)
    f = rows_faces(nu, nv)[:, ::-1]
    f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])

    def inner(p):
        t = np.clip((p[:, 1] + 0.14) / (H + 0.14), 0, 1)
        w = 0.56 * (1 - t ** 1.55) + 0.015
        n = np.abs((p[:, 0] - 0.1 * t) / w)
        return (n < 0.8) & (p[:, 2] > -0.6 * (0.4 * (1 - t) ** 0.9 + 0.02) - 0.05 * t + 0.1 * t * t) & (t < 0.93)
    mid = v[f].mean(1)
    m.put(v, f, np.where(inner(mid), 'inner', 'fur').astype(object), grey=np.full(len(v), 0.88))
    up = lambda p: np.array([0.05, 1, -0.05]) + 0 * p
    m.fur(v, f, 230, up, lambda p, r: (np.where(p[:, 1] > 0.82 + 0.06 * wobble(p, 9), 'stripe', 'fur').astype(object), 0.2, 0.085, 0.16), lambda p: ~inner(p))
    # long pale hair from the root of the ear, fanned across the opening
    m.fur(v, f, 110, lambda p: np.stack([-(p[:, 0] - 0.05) * 1.6, np.ones(len(p)), np.full(len(p), 0.25)], 1),
          lambda p, r: (np.full(len(p), 'cream', dtype=object), 0.34, 0.06, 0.34), lambda p: inner(p) & (p[:, 1] < 0.42))
    return m.finish(reach=0.3, dark=0.68)


# ----- the body -----
WINDOWS = [i * 1.45 - 2.2 for i in range(4)]
AXIS = 2.0


def trunk(p):
    return blend(0.4,
                 capsule(p, (0, 2.02, -2.55), (0, 2.02, 2.7), 1.3, 1.22),
                 pair(p, (0.55, 1.7, -2.55), (0.88, 1.0, 1.15)),
                 pair(p, (0.6, 1.62, 2.1), (0.76, 0.9, 1.0)),
                 ellipsoid(p, (0, 1.5, -0.2), (1.2, 0.88, 2.9)))


def window_at(p):
    """How far a point is from the nearest window's middle: 1 at its edge (a rounded box)."""
    ang = np.arctan2(p[:, 1] - AXIS, np.abs(p[:, 0]))
    q = np.full(len(p), 9.0)
    for z in WINDOWS:
        q = np.minimum(q, ((np.abs(p[:, 2] - z) / 0.47) ** 5 + (np.abs(ang - 0.33) / 0.42) ** 5) ** 0.2)
    return q


def body():
    m = Pelt('catbus_body', 31)
    nu, nv = 150, 250
    o, d = ball_rays(nu, nv, (0, AXIS, 0), 'z', 2.55)
    v = surface(trunk, o, d, 2.4)
    deep = smooth(1.02, 0.86, window_at(v))
    axis = np.stack([np.zeros(len(v)), np.full(len(v), AXIS), v[:, 2]], 1)
    v = v + (axis - v) * 0.2 * deep[:, None]
    lo, f = decimate(v, rows_faces(nu, nv), 7600)

    def coat(p):
        w = wobble(p, 1.6, 5.0)
        up = p[:, 1] - AXIS
        out = np.full(len(p), 'fur', dtype=object)
        # broad stripes over the back between the windows, forked and tapering down the sides
        z = p[:, 2] + 0.16 * w + 0.1 * np.sin(up * 2.2)
        place = (z - WINDOWS[0]) / 0.725
        which = np.round(place)
        main = np.mod(which, 2) != 0
        gap = np.abs(place - which) * 0.725
        wide = np.where(main, 0.215, 0.14) * smooth(np.where(main, -0.95, 0.75), np.where(main, 0.75, 1.25), up + 0.12 * w)
        out[gap < wide] = 'stripe'
        out[up < -0.72 + 0.1 * w] = 'cream'
        return out
    mid = lo[f].mean(1)
    win = window_at(mid)
    slots = under(coat(mid))
    slots[win < 0.985] = 'inner'
    slots[win < 0.87] = 'glow'
    # the light in a window is warm and dim at the bottom, bright at the top
    q = window_at(lo)
    grey = np.where(q < 0.92, 0.62 + 0.5 * smooth(AXIS - 0.1, AXIS + 1.0, lo[:, 1]), 0.84)
    # the skin lies a little under the roots, so its flat triangles do not cut through the coat
    m.put(lo - normals_of(lo, f) * 0.04 * smooth(1.05, 1.2, q)[:, None], f, slots, grey=grey)

    def flow(p):
        q = np.tile([0.0, -0.18, -1.0], (len(p), 1))
        # over the rump, where the coat would stand straight out, it falls to the ground
        q[:, 1] -= 1.6 * smooth(-3.0, -3.6, p[:, 2])
        # the coat parts round the windows
        for z in WINDOWS:
            near = smooth(0.95, 0.5, np.abs(p[:, 2] - z))[:, None] * smooth(0.95, 0.55, np.abs(p[:, 1] - AXIS - 0.4))[:, None]
            out = np.stack([np.zeros(len(p)), (p[:, 1] - AXIS - 0.4) * 1.2, (p[:, 2] - z) * 1.6], 1)
            q = q * (1 - 0.75 * near) + out * 0.9 * near
        return q

    def look(p, rng):
        edge = smooth(1.35, 1.0, window_at(p))
        return coat(p), 0.29 - 0.1 * edge, 0.12 - 0.03 * edge, 0.24 + 0.08 * edge
    m.fur(lo, f, 118, flow, look, lambda p: window_at(p) > 1.03)
    # behind each window: the round top of a furry seat, and a rolled rim round the opening
    rim = []
    for s in (-1, 1):
        for z in WINDOWS:
            m.ball('seat', (s * 1.05, AXIS + 0.02, z), (0.12, 0.27, 0.44), 18, 9, solid=False, grey=0.85)
            m.ball('seat', (s * 1.06, AXIS + 0.3, z + 0.02), (0.07, 0.12, 0.17), 12, 8, solid=False, grey=1.0)
            a = np.linspace(0, math.tau, 37)
            c, sn = np.cos(a), np.sin(a)
            k = (np.abs(c) ** 5 + np.abs(sn) ** 5) ** -0.2
            zz, ang = z + 0.47 * c * k, 0.33 + 0.42 * sn * k
            dd = np.stack([s * np.cos(ang), np.sin(ang), np.zeros(37)], 1)
            oo = np.stack([np.zeros(37), np.full(37, AXIS), zz], 1)
            m.tube('stripe', surface(trunk, oo, dd, 2.4), 0.045, 6)
    return m.finish(reach=0.6, dark=0.42)


def leg():
    """A leg hanging from the hip: the knee is 0.62 down and the paw stands at 1.22 down, facing +z."""
    m = Pelt('catbus_leg', 41)
    shape = lambda p: blend(0.12, capsule(p, (0, 0.05, -0.02), (0, -0.62, 0.03), 0.31, 0.175), capsule(p, (0, -0.62, 0.03), (0, -1.05, 0), 0.165, 0.135),
                            ellipsoid(p, (0, -1.1, 0.07), (0.2, 0.13, 0.25)), pair(p, (0.085, -1.12, 0.26), (0.085, 0.1, 0.1)), ellipsoid(p, (0, -1.11, 0.29), (0.08, 0.1, 0.1)))
    nu, nv = 24, 34
    y = np.linspace(0.3, -1.12, nv - 3)
    a = np.arange(nu) / nu * math.tau
    # rings down the leg, then the paw closes under itself
    o = np.array([[0, yy, 0.0 if yy > -0.98 else 0.08] for yy in y for _ in range(nu)])
    d = np.array([[math.sin(x), 0, math.cos(x)] for _ in y for x in a])
    v = surface(shape, o, d, 0.8)
    low = v[-nu:]
    v = np.concatenate([v, low * (0.8, 0, 0.8) + (0, -1.21, 0.018), np.tile([0, -1.22, 0.08], (nu, 1))])
    f = rows_faces(nu, len(v) // nu - 1)
    lo, f = decimate(v, f, 700)

    def coat(p):
        w = wobble(p, 6, 1.0)
        out = np.full(len(p), 'fur', dtype=object)
        out[(np.abs((((p[:, 1] + 0.03 * w) / 0.27) % 1) - 0.5) < 0.17) & (p[:, 1] < -0.12) & (p[:, 1] > -0.92)] = 'stripe'
        out[p[:, 1] < -0.98 + 0.03 * w] = 'cream'
        return out
    m.put(lo, f, coat(lo[f].mean(1)), grey=np.full(len(lo), 0.88))
    paw = lambda p: smooth(-0.9, -1.02, p[:, 1])
    m.fur(lo, f, 170, lambda p: np.stack([0 * p[:, 0], -1 + 0.7 * paw(p), -0.15 + 1.0 * paw(p)], 1),
          lambda p, r: (coat(p), 0.17 - 0.08 * paw(p), 0.085 - 0.03 * paw(p), 0.16 - 0.06 * paw(p)), lambda p: p[:, 1] > -1.17)
    # the lines between the toes, and claw tips
    for s in (-1, 1):
        t = np.linspace(0, 1, 5)
        m.tube('dark', np.stack([np.full(5, s * 0.045), -1.05 - 0.11 * t, 0.345 + 0.045 * np.sin(t * 2.4)], 1), 0.012, 4)
    return m.finish(reach=0.25, dark=0.55, rays=16)


def tail():
    """The tail, straight up from its root (six joints, half a unit apart): thin at the root, full towards the end."""
    m = Pelt('catbus_tail', 51)
    nu, nv, L = 20, 46, 3.3
    t = np.linspace(0, 1, nv + 1)
    r = (0.2 + 0.2 * smooth(0.05, 0.75, t)) * np.sqrt(np.clip(1 - smooth(0.78, 1.0, t) ** 2, 0, 1)) + 0.002
    a = np.arange(nu) / nu * math.tau
    v = np.stack([np.outer(r, np.sin(a)), np.repeat((t * L - 0.15)[:, None], nu, 1), np.outer(r, np.cos(a))], -1).reshape(-1, 3)
    f = rows_faces(nu, nv)[:, ::-1]
    f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])

    def coat(p):
        w = wobble(p, 5, 4.0)
        out = np.full(len(p), 'fur', dtype=object)
        out[np.abs((((p[:, 1] + 0.05 * w) / 0.62) % 1) - 0.5) < 0.2] = 'stripe'
        out[p[:, 1] > L - 0.62 + 0.06 * w] = 'stripe'
        return out
    m.put(v, f, coat(v[f].mean(1)), grey=np.full(len(v), 0.85))
    m.fur(v, f, 150, lambda p: np.tile([0.0, 1, 0], (len(p), 1)), lambda p, r: (coat(p), 0.3, 0.12, 0.3))
    return m.finish(reach=0.4, dark=0.6, rays=12)


def mouse():
    """One of the tail-light mice, facing -z, sitting up with its paws together."""
    m = Pelt('catbus_mouse', 61)
    shape = lambda p: blend(0.08, ellipsoid(p, (0, 0, 0.06), (0.23, 0.22, 0.26)), ellipsoid(p, (0, 0.1, -0.16), (0.17, 0.15, 0.17)), ellipsoid(p, (0, 0.06, -0.31), (0.07, 0.06, 0.09)))
    o, d = ball_rays(36, 24, (0, 0.03, -0.04))
    v = surface(shape, o, d, 0.7)
    lo, f = decimate(v, rows_faces(36, 24), 700)
    coat = lambda p: np.where(p[:, 1] < -0.08, 'cream', 'mouse').astype(object)
    m.put(lo, f, coat(lo[f].mean(1)), grey=np.full(len(lo), 0.88))
    m.fur(lo, f, 420, lambda p: np.tile([0.0, -0.1, 1], (len(p), 1)), lambda p, r: (coat(p), 0.095, 0.05, 0.2), lambda p: p[:, 2] > -0.32)
    for s in (-1, 1):
        t = Euler((0.15, s * -0.35, s * -0.3))
        m.ball('mouse', (s * 0.15, 0.27, -0.1), (0.115, 0.12, 0.03), 14, 8, t)
        m.ball('pink', (s * 0.152, 0.268, -0.118), (0.085, 0.09, 0.024), 12, 7, t, solid=False)
        m.ball('pink', (s * 0.07, -0.08, -0.25), (0.035, 0.03, 0.05), 8, 5, solid=False)
        m.ball('lamp', (s * 0.085, 0.13, -0.285), (0.045, 0.05, 0.04), 10, 7, solid=False)
        for k in (0, 1):
            x = np.linspace(0, 1, 5)
            m.tube('whisker', np.stack([s * (0.03 + 0.2 * x), 0.05 + 0.05 * k + 0.03 * x, -0.36 + 0.06 * x], 1), 0.004, 3)
    m.ball('pink', (0, 0.075, -0.395), (0.026, 0.022, 0.022), 8, 5, solid=False)
    t = np.linspace(0, 1, 12)
    m.tube('pink', np.stack([0.18 * np.sin(t * 4), -0.1 - 0.35 * t, 0.28 + 0.1 * np.sin(t * 3)], 1), 0.026 * (1 - 0.8 * t), 6)
    return m.finish(reach=0.15, dark=0.55, rays=16)


def sign():
    """The destination board, from its middle: a wooden light box with a tin roof. The faces themselves are drawn in the game."""
    from kit import Model
    m = Model('catbus_sign')
    m.box('wood', (1.44, 0.5, 0.44), bevel=0.03, segs=3, cuts=(6, 3, 2))
    for s in (-1, 1):
        for y in (-0.235, 0.235):
            m.box('trim', (1.5, 0.075, 0.075), (0, y, s * 0.235), bevel=0.022, segs=3, cuts=(6, 1, 1))
        for x in (-0.71, 0.71):
            m.box('trim', (0.075, 0.5, 0.075), (x, 0, s * 0.235), bevel=0.022, segs=3)
        for x in (-0.71, 0.71):
            for y in (-0.235, 0.235):
                m.lathe('metal', [(0.0, 0.018), (0.016, 0.014), (0.022, 0)], 10, (x, y, s * 0.272), rot=Euler((s * math.pi / 2, 0, 0)))
        m.lathe('metal', [(0.07, -0.02), (0.07, 0.02), (0.04, 0.035), (0.04, 0.2), (0.055, 0.22)], 14, (s * 0.45, -0.46, 0))
    m.prism('tin', [(-0.36, 0), (0.36, 0), (0.33, 0.05), (0.16, 0.115), (0, 0.135), (-0.16, 0.115), (-0.33, 0.05)], 1.62, (0, 0.27, 0), 0.012, Euler((0, math.pi / 2, 0)))
    m.lathe('metal', [(0.0, 0.1), (0.03, 0.085), (0.04, 0.05), (0.03, 0.02), (0.05, 0)], 12, (0, 0.4, 0))
    m.finish(floor=False, reach=0.25)


def build():
    head()
    eye()
    ear()
    body()
    leg()
    tail()
    mouse()
    sign()
