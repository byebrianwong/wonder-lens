"""
The robot gardener of Laputa in the pieces its joints move (src/worlds/dream/laputa/robot.ts): an old clay shell of
overlapping plates, segmented arms and legs, and the moss, lichen and creeper that have settled on it. Limb pieces hang
from their joint along -y. The body stands on its hips (y 0) and follows the same outline as BELL in robot.ts, because the
foxsquirrels climb on that.
"""
import math

import numpy as np

from kit import smooth_path
from pelt import ball_rays, rows_faces, smooth, unit
from works import Works, X, Y, Z

BELL = [(2.6, 0), (2.55, 0.28), (2.42, 0.52), (2.2, 0.72), (1.85, 0.9), (1.4, 1.02), (0.95, 1.05), (0.5, 0.96), (0.18, 0.75), (0.0, 0.45), (-0.1, 0)]
HEAD = [(0.46, 0), (0.42, 0.22), (0.3, 0.36), (0.1, 0.42), (-0.08, 0.42), (-0.2, 0.34), (-0.26, 0)]
SEAMS = [2.3, 1.93, 1.42, 0.88, 0.4]


def path(profile, n):
    """[height, radius] at even steps along an outline, from its top"""
    p = np.array([v[:2] for v in smooth_path([(r, y, 0) for y, r in profile], 40)])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n + 1)
    return np.interp(t, s, p[:, 1]), np.maximum(0, np.interp(t, s, p[:, 0]))


def turn(m, slot, prof, n=14, depth=1.0, at=(0, 0, 0), wave=None, grey=None):
    """Turned about y from (height, radius) points given from the top down."""
    y, r = np.array(prof, float).T
    a = np.arange(n) / n * math.tau
    R = np.outer(r, np.ones(n))
    if wave:
        R = R * wave(np.tile(a, (len(y), 1)), np.repeat(y[:, None], n, 1))
    v = np.stack([R * np.sin(a), np.repeat(y[:, None], n, 1), R * np.cos(a) * depth], -1).reshape(-1, 3) + np.array(at, float)
    m.put(v, rows_faces(n, len(y) - 1), slot, grey=None if grey is None else np.repeat(grey, n))


def segments(m, y0, y1, r0, r1, count, n=14):
    """A limb of short overlapping cuffs, each a little wider at its lower lip."""
    for k in range(count):
        a, b = y0 + (y1 - y0) * k / count, y0 + (y1 - y0) * (k + 1) / count
        r = r0 + (r1 - r0) * k / count
        L = a - b
        turn(m, 'clay' if k % 3 else 'clay2', [(a + 0.01, r * 0.8), (a - L * 0.08, r * 0.93), (a - L * 0.6, r * 1.02), (b + L * 0.16, r * 1.12), (b + L * 0.04, r * 1.12), (b - L * 0.02, r * 0.86)], n, grey=np.array([0.55, 0.92, 1, 1.12, 1.0, 0.5]))


def knuckle(m, r, at=(0, 0, 0), wide=1.0):
    """A round joint with a pin through it."""
    m.ball('clay2', at, (r, r, r), 12, 8)
    at = np.array(at, float)
    m.rod('metal', at - X * r * 1.12 * wide, at + X * r * 1.12 * wide, r * 0.42, seg=9)


def lichen(m, p, n, r, rng):
    n = unit(np.asarray(n, float))
    s = unit(np.cross(n, Y if abs(n[1]) < 0.9 else X))
    t = np.cross(n, s)
    q = np.arange(8) / 8 * math.tau
    rad = r * rng.uniform(0.7, 1.15, 8)
    ring = p + (np.cos(q) * rad)[:, None] * s + (np.sin(q) * rad)[:, None] * t
    m.put(np.concatenate([ring + n * 0.004, [p + n * 0.016]]), [(i, (i + 1) % 8, 8) for i in range(8)], 'lichen' if rng.random() < 0.7 else 'lichen2', np.tile(n, (9, 1)), rng.uniform(0.85, 1.05) * np.array([0.85] * 8 + [1.05]), solid=False)


def body():
    m = Works('robot_body', 51)
    rng = m.rng
    nu, nv = 90, 92
    y, r = path(BELL, nv)
    a = np.arange(nu) / nu * math.tau
    A, Yy = np.meshgrid(a, y)
    R = np.repeat(r[:, None], nu, 1)
    out, grey = np.zeros_like(R), np.ones_like(R)
    edges = [2.62, *SEAMS, -0.12]
    for k, (hi, lo) in enumerate(zip(edges, edges[1:])):
        inn = (Yy <= hi) & (Yy > lo)
        t = np.clip((hi - Yy) / (hi - lo), 0, 1)
        # each band of plates starts flush under the one above and stands out at its lower lip
        out += inn * (0.012 + 0.035 * t ** 1.5 - 0.05 * smooth(0.1, 0.0, t))
        grey *= 1 - inn * 0.35 * smooth(0.13, 0.0, t)
        if 0 < k < 5:
            n = (0, 5, 6, 7, 5)[k]
            q = (A / math.tau * n + 0.5 * (k % 2) + 0.25) % 1
            d = np.minimum(q, 1 - q) * math.tau / n * np.maximum(R, 0.2)
            out -= inn * 0.03 * np.exp(-((d / 0.035) ** 2))
            grey *= 1 - inn * 0.42 * np.exp(-((d / 0.04) ** 2))
    # dents of a long life
    for _ in range(9):
        q, h, w = rng.uniform(0, math.tau), rng.uniform(0.4, 2.1), rng.uniform(0.1, 0.24)
        d2 = ((np.angle(np.exp(1j * (A - q))) * R) ** 2 + (Yy - h) ** 2) / w ** 2
        out -= 0.028 * np.exp(-d2)
        grey *= 1 - 0.12 * np.exp(-d2)
    k = np.maximum(0, R + out * (R > 0.05))
    v = np.stack([np.sin(A) * k, Yy, np.cos(A) * k * 0.92], -1)
    grey *= 0.86 + 0.16 * smooth(0.1, 1.9, Yy) + 0.05 * np.sin(A * 3 + Yy * 4) * np.sin(Yy * 7 + A)
    f = rows_faces(nu, nv)
    mid = Yy.reshape(-1)[f].mean(1)
    slot = np.where((mid < SEAMS[1]) & (mid > SEAMS[2]) | (mid < SEAMS[3]) & (mid > SEAMS[4]), 'clay2', 'clay').astype(object)
    m.put(v.reshape(-1, 3), f, slot, grey=grey.reshape(-1))

    def skin(q, h):
        """a point on the shell and the way out of it"""
        j = int(np.argmin(np.abs(y - h)))
        i = int(round((q % math.tau) / math.tau * nu)) % nu
        p = v[j, i]
        up = v[max(0, j - 2), i] - v[min(nv, j + 2), i]
        side = v[j, (i + 1) % nu] - v[j, i - 1]
        return p, unit(np.cross(side, up) * (1 if np.cross(side, up) @ (p * (1, 0, 1)) > 0 else -1))
    for h, count in ((SEAMS[0] + 0.07, 12), (SEAMS[1] + 0.07, 18), (SEAMS[2] + 0.08, 22), (SEAMS[3] + 0.08, 22), (SEAMS[4] + 0.08, 20)):
        for k in range(count):
            p, n = skin(k / count * math.tau + h, h)
            m.rivet(p, n, 0.032, 'metal')
    # a round hatch on the chest, with a rim, bolts, and a dial-like boss
    hub, n = skin(0, 1.18)
    n = unit(n * (0, 1, 1))
    s, t = X, np.cross(n, X)
    q = np.arange(28) / 28 * math.tau
    ring = lambda rad, z: hub + n * z + rad * (np.cos(q)[:, None] * s + np.sin(q)[:, None] * t * 1.0)
    prof = [(0.36, -0.04, 0.6), (0.36, 0.05, 1.1), (0.31, 0.065, 1.1), (0.29, 0.03, 0.55), (0.12, 0.05, 0.95), (0.11, 0.085, 1.1), (0.02, 0.095, 1.1)]
    vv = np.concatenate([ring(rad, z) for rad, z, _ in prof])
    ff = rows_faces(28, len(prof) - 1)
    a0, b0, c0 = vv[ff[28, 0]], vv[ff[28, 1]], vv[ff[28, 2]]
    m.put(vv, ff if np.cross(b0 - a0, c0 - a0) @ n > 0 else ff[:, ::-1], np.array(['clay' if j in (3,) else 'band' for j in range(len(prof) - 1) for _ in range(28)], dtype=object), grey=np.repeat([g for *_, g in prof], 28))
    for k in range(8):
        w = k / 8 * math.tau + 0.2
        m.rivet(hub + n * 0.055 + 0.335 * (math.cos(w) * s + math.sin(w) * t), n, 0.024, 'metal')
    # shoulder sockets, and the collar the head turns in
    for sx in (-1, 1):
        p, n = skin(sx * math.pi / 2, 1.95)
        m.ring('band', p + n * 0.02, n, 0.24, 0.05, 22, 7)
        m.ball('clay', p - n * 0.02, (0.2, 0.2, 0.2), 16, 10)
        for k in range(6):
            w = k / 6 * math.tau
            sv = unit(np.cross(n, Y))
            m.rivet(p + n * 0.065 + 0.24 * (math.cos(w) * sv + math.sin(w) * np.cross(n, sv)), n, 0.022, 'metal')
    turn(m, 'band', [(2.68, 0.3), (2.7, 0.38), (2.66, 0.46), (2.58, 0.49), (2.5, 0.47), (2.46, 0.4)], 26, at=(0, 0, 0.03), grey=np.array([0.5, 1, 1.12, 1, 0.8, 0.5]))
    # lichen in drifts
    for q0, h0, spread, count in ((0.7, 1.9, 0.25, 11), (-0.9, 1.3, 0.3, 12), (2.0, 0.8, 0.35, 10), (-2.4, 1.7, 0.4, 12), (3.0, 0.7, 0.4, 8), (0.3, 0.55, 0.2, 6)):
        for _ in range(count):
            p, n = skin(q0 + rng.normal(0, spread), np.clip(h0 + rng.normal(0, spread), 0.1, 2.3))
            lichen(m, p, n, rng.uniform(0.02, 0.07), rng)
    # a creeper that has climbed round it from the hip to the shoulder
    t = np.linspace(0, 1, 40)
    pts = []
    for k in t:
        p, n = skin(-1.9 + 3.6 * k + 0.18 * math.sin(k * 14), 0.3 + 1.75 * k + 0.1 * math.sin(k * 9))
        pts.append(p + n * 0.022)
    m.tube('stem', pts, 0.02 * (1 - 0.6 * t) + 0.004, 5)
    for k in range(3, 40):
        for sg in (-1, 1):
            if rng.random() < 0.3:
                continue
            p, n = np.array(pts[k]), skin(-1.9 + 3.6 * t[k] + 0.18 * math.sin(t[k] * 14), 0.3 + 1.75 * t[k] + 0.1 * math.sin(t[k] * 9))[1]
            along = unit(np.array(pts[min(39, k + 1)]) - np.array(pts[k - 1]))
            leaf(m, p + n * 0.01, unit(np.cross(n, along) * sg + along * rng.uniform(-0.2, 0.7)), n, rng.uniform(0.09, 0.15))
    m.finish(reach=0.35, dark=0.45)


def leaf(m, p, way, n, L):
    s = np.cross(n, way)
    tip = p + way * L + n * L * 0.12
    mid = p + way * L * 0.42 + n * L * 0.24
    v = [p, mid + s * L * 0.36 - n * L * 0.06, mid - s * L * 0.36 - n * L * 0.06, tip, mid]
    nn = np.array([n, unit(n + s * 0.4), unit(n - s * 0.4), n, n])
    m.put(v, [(0, 1, 4), (1, 3, 4), (3, 2, 4), (2, 0, 4)] if np.cross(v[1] - p, mid - p) @ n > 0 else [(0, 4, 1), (1, 4, 3), (3, 4, 2), (2, 4, 0)], 'leaf' if m.rng.random() < 0.6 else 'leaf2', nn, [0.75, 1, 1, 1.12, 0.9], solid=False)


def head():
    m = Works('robot_head', 52)
    nu, nv = 44, 34
    y, r = path(HEAD, nv)
    a = np.arange(nu) / nu * math.tau
    A, Yy = np.meshgrid(a, y)
    R = np.repeat(r[:, None], nu, 1)
    seam = np.exp(-(((Yy + 0.02) / 0.016) ** 2)) + np.exp(-(((Yy - 0.3) / 0.014) ** 2))
    side = np.exp(-((np.minimum(np.abs(np.sin(A)), 1) * R / 0.016) ** 2)) * (np.cos(A) < 0) * (Yy > 0)
    k = R - 0.018 * np.maximum(seam, side) * (R > 0.1) + 0.012 * (Yy < -0.03)
    v = np.stack([np.sin(A) * k, Yy, np.cos(A) * k * 1.05], -1).reshape(-1, 3)
    m.put(v, rows_faces(nu, nv), 'clay', grey=(1 - 0.4 * np.maximum(seam, side)).reshape(-1))
    for q in np.linspace(0, math.tau, 14, endpoint=False) + 0.22:
        rr = np.interp(0.04, y[::-1], r[::-1]) + 0.004
        if math.cos(q) < 0.8:
            n = np.array([math.sin(q), 0, math.cos(q)])
            m.rivet(n * rr * (1, 1, 1.05) + (0, 0.04, 0), n, 0.02, 'metal')
    # the big eye in a hooded socket, and the small one beside it
    for x, yy, z, rad in ((0.0, 0.06, 0.415, 0.15), (0.225, 0.15, 0.335, 0.062)):
        n = unit(np.array([x * 1.1, 0.02, 0.45]))
        c = np.array([x, yy, z])
        m.ring('band', c + n * 0.01, n, rad, rad * 0.2, 24, 7)
        m.rod('dark', c - n * 0.1, c + n * 0.006, rad * 0.98, seg=20)
        m.ring('metal', c + n * 0.012, n, rad * 0.7, rad * 0.07, 20, 5)
    m.finish(reach=0.18, dark=0.5)


def limbs():
    m = Works('robot_upper', 53)
    segments(m, -0.08, -1.36, 0.108, 0.09, 6)
    m.finish(reach=0.12, dark=0.5)
    m = Works('robot_fore', 54)
    knuckle(m, 0.112)
    segments(m, -0.08, -1.28, 0.094, 0.082, 5)
    turn(m, 'band', [(-1.2, 0.07), (-1.21, 0.108), (-1.3, 0.112), (-1.34, 0.08)], 14, grey=np.array([0.5, 1.1, 1.0, 0.5]))
    m.finish(reach=0.12, dark=0.5)
    # the hand: a plated palm, with sockets where the fingers go
    m = Works('robot_palm', 55)
    _, d = ball_rays(18, 12)
    p = np.sign(d) * np.abs(d) ** 0.75
    m.put(p * (0.125, 0.15, 0.095) + (0, -0.12, 0), rows_faces(18, 12), 'clay')
    m.ball('clay2', (0, -0.1, 0.045), (0.085, 0.1, 0.066), 12, 8)
    turn(m, 'band', [(0.03, 0.05), (0.02, 0.088), (-0.03, 0.09), (-0.05, 0.06)], 14)
    for x, z in ((0.07, 0.04), (-0.07, 0.04), (0, -0.07)):
        m.ball('band', (x, -0.25, z), (0.046, 0.046, 0.046), 9, 6)
    for x in (-0.05, 0.05):
        m.rivet(np.array([x, -0.07, 0.1]), Z, 0.014, 'metal')
    m.finish(reach=0.1, dark=0.5)
    for name, L, r0, r1, end in (('robot_finger', 0.26, 0.042, 0.032, False), ('robot_fingertip', 0.22, 0.033, 0.022, True)):
        m = Works(name, 56)
        prof = [(0.01, r0 * 0.6), (-0.01, r0), (-L * 0.42, r0 * 0.96), (-L * 0.47, r0 * 1.12), (-L * 0.56, r0 * 1.1), (-L * 0.6, r1 * 1.05)]
        prof += [(-L * 0.9, r1 * 0.95), (-L * 1.0, r1 * 0.55), (-L * 1.03, 0.002)] if end else [(-L * 0.92, r1), (-L, r1 * 0.7)]
        turn(m, 'clay2', prof, 9, grey=np.array([0.6, 1, 1, 1.12, 1, 0.7] + [1] * (len(prof) - 6)))
        if not end:
            m.ball('band', (0, -L, 0), (r1 * 1.25,) * 3, 9, 6)
        m.finish(reach=0.08, dark=0.6)
    m = Works('robot_thigh', 57)
    segments(m, 0.06, -0.72, 0.185, 0.14, 4, 16)
    m.finish(reach=0.18, dark=0.5)
    m = Works('robot_shin', 58)
    knuckle(m, 0.155)
    segments(m, -0.1, -0.66, 0.14, 0.12, 3, 16)
    turn(m, 'band', [(-0.6, 0.1), (-0.62, 0.15), (-0.69, 0.155), (-0.73, 0.11)], 16, grey=np.array([0.5, 1.1, 1, 0.5]))
    m.finish(reach=0.18, dark=0.5)
    # a broad flat foot: a rounded sole, a domed upper, and three toe plates
    m = Works('robot_foot', 59)
    _, d = ball_rays(24, 14)
    v = np.sign(d) * np.abs(d) ** np.array([0.85, 0.7, 0.85]) * (0.25, 0.1, 0.4) + (0, 0, 0.12)
    v[:, 1] = np.maximum(v[:, 1], -0.055)
    m.put(v, rows_faces(24, 14), 'clay2')
    m.ball('clay', (0, 0.05, 0.02), (0.18, 0.12, 0.22), 16, 10)
    for x in (-0.14, 0, 0.14):
        m.ball('band', (x, 0.0, 0.45 - abs(x) * 0.5), (0.072, 0.065, 0.12), 10, 7)
    m.finish(reach=0.2, dark=0.5, rays=16)


def green():
    """Cushions of moss with their own small flowers, lying flat with +y out of the shell; and the nest."""
    for name, seed, r, flowers in (('robot_moss', 61, 0.34, 3), ('robot_moss_small', 62, 0.2, 1)):
        m = Works(name, seed)
        rng = m.rng
        nu, nv = 22, 7
        q = np.arange(nu) / nu * math.tau
        rad = 1 + 0.16 * np.sin(q * 3 + seed) + 0.1 * np.sin(q * 5 + 1)
        v = []
        for j in range(nv + 1):
            t = j / nv
            v += [(math.sin(a) * r * k * t, r * 0.26 * math.sqrt(max(0, 1 - t ** 2.4)) * (1 + 0.15 * math.sin(a * 4 + t * 5)) - 0.015, math.cos(a) * r * k * t) for a, k in zip(q, rad)]
        v = np.array(v)
        f = rows_faces(nu, nv)
        m.put(v, f, 'moss', grey=np.full(len(v), 0.8))
        f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
        m.fur(v, f, 560 if r > 0.3 else 700, lambda p: unit(p * (1, 0, 1) + 1e-6), lambda p, g: (np.where(g.random(len(p)) < 0.6, 'moss', 'moss2').astype(object), 0.075, 0.034, 0.9), jitter=0.8)
        for _ in range(flowers):
            a, d = rng.uniform(0, math.tau), rng.uniform(0.2, 0.7) * r
            c = np.array([math.sin(a) * d, r * 0.24, math.cos(a) * d])
            top = c + (0, 0.13, 0) + rng.normal(0, 0.02, 3)
            m.tube('stem', [c, (c + top) / 2 + (0.01, 0, 0), top], 0.006, 4)
            for k in range(5):
                w = k / 5 * math.tau
                m.ball('petal', top + np.array([math.cos(w), 0.15, math.sin(w)]) * 0.03, (0.022, 0.009, 0.022), 6, 4, solid=False)
            m.ball('heart', top + (0, 0.008, 0), (0.013, 0.011, 0.013), 6, 4, solid=False)
        m.finish(reach=0.12, dark=0.45, rays=16)
    # twigs wound round each other, and a hollow with a lining of grass
    m = Works('robot_nest', 63)
    rng = m.rng
    turn(m, 'twig', [(0.07, 0.2), (0.05, 0.27), (-0.03, 0.27), (-0.1, 0.18)], 18, grey=np.array([0.5, 0.6, 0.5, 0.4]))
    turn(m, 'straw', [(0.07, 0.21), (0.0, 0.15), (-0.04, 0.05), (-0.045, 0.002)][::-1], 16, grey=np.array([0.5, 0.6, 0.8, 0.9]))
    for k in range(46):
        a0, L = rng.uniform(0, math.tau), rng.uniform(0.7, 1.7)
        q = a0 + np.linspace(0, L, 6)
        rr = rng.uniform(0.2, 0.29) + 0.035 * np.linspace(-1, 1, 6) ** 2
        yy = rng.uniform(-0.07, 0.09) + np.linspace(-1, 1, 6) * rng.uniform(-0.05, 0.05)
        m.tube(('twig', 'twig2', 'straw')[k % 3], np.stack([np.sin(q) * rr, yy, np.cos(q) * rr], 1), 0.011, 4)
    m.finish(reach=0.12, dark=0.45, rays=16)


def build():
    body()
    head()
    limbs()
    green()
