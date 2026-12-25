"""
Two guests of the bathhouse (src/worlds/ghibli/spirits.ts). No-Face: a cloak that falls in soft folds from a hood, the mask
that floats in front of it, and an arm with a real hand. The Radish Spirit: a mountain of folded white flesh with a drooping
snout, his lacquer bowl of a hat with a crown of leaves, his loincloth, arms and feet. Both stand on y 0 and face +z. Their
outlines (NOFACE and RADISH) are written in spirits.ts too, which lays the mouth and the joints on them.
"""
import math

import numpy as np

from kit import smooth_path
from pelt import Pelt, ball_rays, blend, capsule, ellipsoid, rows_faces, smooth, surface, unit

NOFACE = [(4.6, 0), (4.5, 0.42), (4.2, 0.68), (3.7, 0.76), (3.0, 0.78), (2.2, 0.86), (1.4, 1.0), (0.6, 1.16), (0.12, 1.28), (0.0, 0)]
RADISH = [(4.35, 0), (4.25, 0.55), (3.95, 0.86), (3.35, 1.02), (2.5, 1.22), (1.5, 1.34), (0.7, 1.18), (0.18, 0.7), (0.0, 0)]


def turned(profile, nu, nv, push, depth):
    """A closed body from (height, radius) points; `push(a, y, r)` gives the radius after folds, for arrays."""
    p = np.array([v[:2] for v in smooth_path([(r, y, 0) for y, r in profile], 40)])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    t = np.linspace(0, s[-1], nv + 1)
    r, y = np.maximum(0, np.interp(t, s, p[:, 0])), np.interp(t, s, p[:, 1])
    a = np.arange(nu) / nu * math.tau
    A, Yy = np.meshgrid(a, y)
    R = np.repeat(r[:, None], nu, 1)
    k, dy = push(A, Yy, R)
    return np.stack([np.sin(A) * k, Yy + dy, np.cos(A) * k * depth], -1).reshape(-1, 3), rows_faces(nu, nv)


def front_of(a):
    """1 straight ahead, 0 at the sides and behind"""
    return smooth(1.15, 0.7, np.abs((a + math.pi) % math.tau - math.pi))


# ----- No-Face -----
def noface():
    m = Pelt('noface_cloak', 31)

    def push(a, y, r):
        # folds gather under the hood and open towards the floor; the front stays flat where his mouth opens
        fall = smooth(3.6, 0.3, y)
        flat = 1 - front_of(a) * smooth(1.3, 1.9, y)
        f = (0.5 * np.sin(a * 9 + 1.1 * np.sin(a * 2 + y * 0.5)) + 0.35 * np.sin(a * 14 + 2.0 + 0.7 * y) + 0.3 * np.sin(a * 5 + 0.8))
        f = np.sign(f) * np.abs(f) ** 0.8
        # a hem that lies out over the floor in tongues
        hem = smooth(0.7, 0.1, y)
        k = r * (1 + (0.012 + 0.075 * fall) * f * flat + hem * 0.07 * np.sin(a * 5 + 0.6))
        # the hood: a soft rim round the mask, and slack cloth under it
        ahead = np.abs((a + math.pi) % math.tau - math.pi)
        rim = np.exp(-(((np.hypot(ahead / 0.92, (y - 3.62) / 0.86) - 1) / 0.13) ** 2))
        k = k * (1 + 0.075 * rim * (y > 2.6))
        for y0, h in ((2.62, 0.035), (2.36, 0.022)):
            sag = y0 - 0.16 * np.cos(ahead * 1.3)
            k = k * (1 + h * 0.5 * np.exp(-(((y - sag) / 0.09) ** 2)) * smooth(2.4, 1.2, ahead) * smooth(0.95, 1.3, ahead))
        return k, 0 * y
    nu, nv = 84, 52
    v, f = turned(NOFACE, nu, nv, push, 0.8)
    # folds are darker in their hollows
    a, y = np.arctan2(v[:, 0], v[:, 2] / 0.8), v[:, 1]
    r = np.hypot(v[:, 0], v[:, 2] / 0.8).reshape(nv + 1, nu)
    mean = sum(np.roll(r, k, 1) for k in range(-4, 5)) / 9
    grey = 1 + np.clip((r - mean) / np.maximum(mean, 0.2) * 9, -0.45, 0.35)
    m.put(v, f, 'cloak', grey=grey.reshape(-1) * (1.02 + 0.12 * smooth(2.5, 4.4, y)))
    m.finish(reach=0.35, dark=0.5)

    # the mask, about its own middle
    m = Pelt('noface_mask', 32)
    W, H = 0.53, 0.7

    def face(x, y):
        r2 = np.clip((x / W) ** 2 + (y / H) ** 2, 0, 1)
        z = 0.2 * np.sqrt(1 - r2 * 0.985) - 0.06
        z = z + 0.03 * np.exp(-((x / 0.09) ** 2 + ((y + 0.02) / 0.26) ** 2))           # the ridge of a nose
        for s in (-1, 1):
            z = z - 0.05 * np.exp(-(((x - s * 0.225) / 0.12) ** 2 + ((y - 0.1) / 0.08) ** 2))   # the eyes are sunk
            z = z + 0.018 * np.exp(-(((x - s * 0.225) / 0.15) ** 2 + ((y - 0.24) / 0.05) ** 2))  # under a brow
        return z + 0.018 * np.exp(-((x / 0.13) ** 2 + ((y + 0.4) / 0.05) ** 2))        # and lips
    nr, na = 14, 48
    q = np.linspace(0, 1, nr + 1) ** 0.8
    A, Q = np.meshgrid(np.arange(na) / na * math.tau, q)
    x, y = np.sin(A) * Q * W, np.cos(A) * Q * H
    v = np.stack([x, y, face(x, y)], -1).reshape(-1, 3)
    m.put(v, rows_faces(na, nr)[:, ::-1], 'mask')
    rim = np.stack([np.sin(A[0]) * W, np.cos(A[0]) * H, np.full(na, face(np.array([0]), np.array([H]))[0])], 1)
    m.put(np.concatenate([rim, rim * (0.97, 0.97, 1) - (0, 0, 0.07), rim * (0.8, 0.8, 1) - (0, 0, 0.05)]), rows_faces(na, 2)[:, ::-1], 'mask', grey=np.repeat([0.9, 0.6, 0.4], na))

    def patch(slot, x0, y0, y1, wide, n=10, k=6, lift=0.006):
        """a painted mark: `wide(t)` is its half width from y0 (0) to y1 (1)"""
        T, U = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, k))
        yy = y0 + (y1 - y0) * T
        xx = x0 + U * np.vectorize(wide)(T)
        p = np.stack([xx, yy, face(xx, yy) + lift], -1).reshape(-1, 3)
        f = np.array([(j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i) for j in range(k - 1) for i in range(n - 1)])
        a, b, c = p[f[0, 0]], p[f[0, 1]], p[f[0, 2]]
        if np.cross(b - a, c - a)[2] < 0:
            f = f[:, ::-1]
        m.put(p, f, slot, solid=False)
    for s in (-1, 1):
        X0 = s * 0.225
        patch('mark', X0, 0.43, 0.2, lambda t: 0.058 * (1 - t) ** 0.8 + 0.004)
        patch('mark', X0, -0.06, -0.4, lambda t: 0.006 + 0.05 * t ** 0.9 * (1 if t < 0.93 else 0.8))
        patch('eye', X0, 0.155, 0.03, lambda t: 0.088 * math.sqrt(max(0, 1 - (1 - min(1, t * 1.15)) ** 2)) * (1 if t < 0.88 else 0.86), 14, 7, 0.008)
        # cheeks: two faint lines beside the mouth
    patch('line', 0, -0.43, -0.455, lambda t: 0.075 * math.sqrt(max(0.05, 1 - (2 * t - 1) ** 2)), 5, 12)
    m.finish(reach=0.2, dark=0.6)

    # an arm that hangs from the shoulder along -y: the elbow is at -0.75, the wrist at -1.4
    m = Pelt('noface_arm', 33)
    y = np.array([0.06, -0.1, -0.25, -0.4, -0.55, -0.68, -0.75, -0.82, -0.95, -1.1, -1.25, -1.38, -1.44])
    m.tube('arm', np.stack([0 * y, y, 0 * y], 1), [0.05, 0.12, 0.112, 0.1, 0.093, 0.098, 0.103, 0.098, 0.09, 0.082, 0.074, 0.068, 0.06], 12, solid=True)
    for yy, r in ((-0.62, 0.108), (-0.88, 0.104), (-1.3, 0.082)):  # rucked sleeve
        a = np.linspace(0, math.tau, 13)
        m.tube('arm', np.stack([np.cos(a) * r * 0.9, yy + 0.02 * np.sin(a * 2), np.sin(a) * r * 0.9], 1), 0.018, 5)
    shape = lambda p: ellipsoid(p, (0, -1.5, 0.015), (0.075, 0.1, 0.045))
    o, d = ball_rays(14, 10, (0, -1.5, 0.015))
    m.put(surface(shape, o, d, 0.2), rows_faces(14, 10), 'hand')
    for x, yy, L, sp in ((-0.055, -1.555, 0.15, -0.22), (-0.018, -1.575, 0.175, -0.06), (0.02, -1.575, 0.17, 0.08), (0.055, -1.55, 0.135, 0.24)):
        t = np.linspace(0, 1, 7)[:, None]
        pts = np.array([x, yy, 0.02]) + t * L * np.array([sp, -1, 0.1]) + t ** 2 * L * np.array([0, 0.15, 0.5])
        m.tube('hand', pts, 0.022 * np.array([0.9, 1, 0.9, 0.98, 0.85, 0.7, 0.05]), 7)
    t = np.linspace(0, 1, 6)[:, None]
    m.tube('hand', np.array([-0.06, -1.47, 0.03]) + t * np.array([-0.07, -0.09, 0.05]) + t ** 2 * np.array([0.03, -0.03, 0.02]), 0.024 * np.array([1, 1, 0.95, 1, 0.8, 0.05]), 7)
    m.finish(reach=0.12, dark=0.55)


# ----- the Radish Spirit -----
ROLLS = [(3.02, 0.5, 0.09), (2.5, 0.62, 0.13), (1.95, 0.75, 0.15), (0.98, 0.45, 0.12), (0.62, 0.3, 0.09)]


def radish_push(a, y, r):
    ahead = np.abs((a + math.pi) % math.tau - math.pi)
    k = np.ones_like(r)
    for y0, sag, deep in ROLLS:
        # each roll of flesh hangs lowest at the front, and is wavy at the sides
        c = y0 - sag * 0.35 * np.cos(ahead) + 0.05 * np.sin(a * 3 + y0 * 5)
        d = y - c
        k -= deep * 0.62 * np.exp(-((d / 0.055) ** 2)) * (0.65 + 0.35 * np.cos(a * 2 + y0))
        k += deep * 0.34 * np.exp(-(((d - 0.17) / 0.15) ** 2))
    # wrinkles and dents of a real radish
    k += 0.012 * np.sin(y * 17 + 1.5 * np.sin(a * 2)) * smooth(3.4, 2.8, y) + 0.018 * np.sin(a * 4 + y * 2.2)
    # a heavy chest and belly in front, a hollow between them down the middle
    k += 0.09 * np.exp(-((y - 1.45) / 0.5) ** 2) * np.cos(ahead / 2) ** 4
    k -= 0.05 * np.exp(-((ahead / 0.13) ** 2)) * smooth(1.75, 2.05, y) * smooth(2.75, 2.45, y)
    return r * k, 0 * y


def radish():
    m = Pelt('radish_body', 41)
    nu, nv = 80, 84
    v, f = turned(RADISH, nu, nv, radish_push, 0.9)
    r = np.hypot(v[:, 0], v[:, 2] / 0.9).reshape(nv + 1, nu)
    near = sum(np.roll(r, k, 0) for k in (-3, -2, -1, 1, 2, 3)) / 6
    grey = np.clip(1 + (r - near) * 4.5, 0.42, 1.08)
    grey[:4] = grey[-4:] = 0.9
    m.put(v, f, 'flesh', grey=grey.reshape(-1))

    def skin(a, y):
        """a point on the body, and the way out of it"""
        i = int(round((a % math.tau) / math.tau * nu)) % nu
        col = v.reshape(nv + 1, nu, 3)[:, i]
        j = int(np.argmin(np.abs(col[:, 1] - y)))
        p = col[j]
        return p, unit(np.array([p[0], 0.12, p[2]]))
    # the face: a brow over each eye, a snout with two long feelers, and jowls
    zf = skin(0, 3.45)[0][2]
    face = lambda p: blend(0.12, ellipsoid(p, (0, 3.3, zf - 0.1), (0.42, 0.24, 0.3)), ellipsoid(p, (0, 3.2, zf + 0.13), (0.2, 0.16, 0.17)),
                           ellipsoid(p * (1, 1, 1), (0.33, 3.12, zf - 0.12), (0.26, 0.24, 0.26)), ellipsoid(p, (-0.33, 3.12, zf - 0.12), (0.26, 0.24, 0.26)))
    o, d = ball_rays(48, 32, (0, 3.36, zf - 0.22))
    m.put(surface(face, o, d, 1.1), rows_faces(48, 32), 'flesh')
    for s in (-1, 1):
        # a soft brow that droops at the outer end
        t = np.linspace(0, 1, 10)
        m.tube('flesh', np.stack([s * (0.13 + 0.42 * t), 3.66 + 0.06 * np.sin(t * math.pi * 0.8) - 0.1 * t ** 2, zf - 0.0 - 0.13 * t ** 2], 1), 0.062 * np.sqrt(np.clip(1.04 - (2 * t - 1) ** 2, 0, 1)) + 0.004, 9)
        m.ball('eye', (s * 0.33, 3.53, zf + 0.0), (0.095, 0.085, 0.07), 12, 9, solid=False)
        m.ball('shine', (s * 0.33 - 0.025, 3.56, zf + 0.062), (0.022, 0.022, 0.014), 6, 5, solid=False)
        t = np.linspace(-1, 1, 9)
        m.tube('flesh', np.stack([s * 0.33 + t * 0.115, 3.475 - 0.035 * (1 - t ** 2), zf + 0.05 - 0.035 * t ** 2], 1), 0.022, 6)
        m.ball('cheek', (s * 0.46, 3.27, zf + 0.055), (0.13, 0.08, 0.035), 12, 7, solid=False)
        # the feelers hang from the snout, thin roots with a curl at the end
        t = np.linspace(0, 1, 16)
        pts = np.stack([s * (0.11 + 0.3 * t + 0.06 * np.sin(t * 6)), 3.16 - 1.05 * t + 0.1 * np.sin(t * 5), zf + 0.2 + 0.34 * np.sin(t * 2.4) - 0.05 * t], 1)
        m.tube('root', pts, 0.045 * (1 - t) ** 0.7 + 0.007, 7)
    t = np.linspace(-1, 1, 11)
    m.tube('mouth', np.stack([t * 0.16, 3.085 - 0.03 * (1 - t ** 2), zf + 0.185 - 0.1 * t ** 2], 1), 0.018 * np.sqrt(1.05 - t ** 2), 6)
    # fine root hairs all over, thicker down the back
    rng = m.rng
    for _ in range(64):
        a, y = rng.uniform(0, math.tau), rng.uniform(0.35, 3.0)
        if abs((a + math.pi) % math.tau - math.pi) < 0.8 and rng.random() < 0.75 or 1.0 < y < 1.75:
            continue
        p, n = skin(a, y)
        L = rng.uniform(0.1, 0.28)
        t = np.linspace(0, 1, 5)[:, None]
        side = np.array([n[2], 0, -n[0]]) * rng.uniform(-0.6, 0.6)
        m.tube('root', p - n * 0.02 + t * L * (n * 0.5 + side) + t ** 2 * L * np.array([0, -1.0, 0]), 0.02 * (1 - t[:, 0]) + 0.004, 5)
    # two broad feet with toes
    for s in (-1, 1):
        foot = lambda p: blend(0.08, capsule(p, (s * 0.48, 0.5, 0.2), (s * 0.5, 0.2, 0.45), 0.36, 0.24), ellipsoid(p, (s * 0.52, 0.13, 0.72), (0.3, 0.14, 0.4)),
                               *[ellipsoid(p, (s * 0.52 + k * 0.14, 0.1, 1.08 - 0.07 * abs(k)), (0.085, 0.085, 0.12)) for k in (-1.5, -0.5, 0.5, 1.5)])
        o, d = ball_rays(30, 22, (s * 0.51, 0.24, 0.6))
        fv = surface(foot, o, d, 1.1)
        fv[:, 1] = np.maximum(fv[:, 1], 0.0)
        m.put(fv, rows_faces(30, 22), 'flesh')

    # the loincloth: a twisted belt round his middle, and a panel that hangs in folds before and behind
    a = np.linspace(0, math.tau, 65)
    ring = np.array([skin(q, 1.52)[0] for q in a])
    out = unit(ring * (1, 0, 1))
    for k, (dy, r) in enumerate(((0.1, 0.105), (0.0, 0.125), (-0.11, 0.105))):
        tw = 0.02 * np.sin(a * 12 + k * 2)[:, None]
        m.tube('cloth', ring + out * (0.05 + tw) + (0, dy, 0) + np.stack([0 * a, 0.015 * np.sin(a * 9 + k), 0 * a], 1), r, 9, solid=True)
    for back in (0, 1):
        nx, ny = 26, 16
        U, T = np.meshgrid(np.linspace(-1, 1, nx + 1), np.linspace(0, 1, ny + 1))
        rows = []
        for j in range(ny + 1):
            for i in range(nx + 1):
                u, t = U[j, i], T[j, i]
                q = u * (0.5 + 0.1 * t) + math.pi * back
                y = 1.5 - 0.86 * t + 0.03 * math.sin(u * 7) * t
                p, n = skin(q, max(0.9, y))
                rows.append(np.array([p[0], y, p[2]]) + n * (0.07 + 0.12 * t + 0.035 * (0.3 + t) * math.sin(u * 13 + 0.8 * math.sin(t * 3))))
        g = np.array(rows)
        ff = np.array([(j * (nx + 1) + i, (j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, j * (nx + 1) + i + 1) for j in range(ny) for i in range(nx)])
        slot = np.array(['trim' if j >= ny - 2 else 'cloth' for j in range(ny) for _ in range(nx)], dtype=object)
        m.put(g, ff, slot, grey=1 + 0.16 * np.sin(U.ravel() * 13 + 0.8 * np.sin(T.ravel() * 3)))
        m.put(g - out[0 if not back else 32] * 0.012, ff[:, ::-1], 'cloth', grey=np.full(len(g), 0.6), solid=False)
    # the knot at the back
    zb = skin(math.pi, 1.52)[0][2]
    for q in (-0.7, 0.0, 0.7):
        m.ball('cloth', (q * 0.22, 1.56, zb - 0.16), (0.16, 0.14, 0.12), 12, 8)

    # the hat: a lacquer bowl upside down, with a rolled lip, a gold band and the foot it would stand on
    prof = [(0.02, 4.62), (0.3, 4.62), (0.33, 4.74), (0.4, 4.74), (0.41, 4.6), (0.62, 4.53), (0.84, 4.36), (0.99, 4.12), (1.05, 3.94), (1.07, 3.86), (1.03, 3.84), (0.98, 3.94), (0.88, 4.15)]
    n = 44
    q = np.arange(n) / n * math.tau
    p = np.array(prof)
    g = np.stack([np.outer(p[:, 0], np.sin(q)), np.repeat(p[:, 1:2], n, 1), np.outer(p[:, 0], np.cos(q))], -1).reshape(-1, 3)
    ff = rows_faces(n, len(prof) - 1)
    slot = np.array(['gold' if j in (8,) else 'lacquer' for j in range(len(prof) - 1) for _ in range(n)], dtype=object)
    m.put(g, ff, slot)
    # leaves out of the top: ribbed, wavy at the edge, the outer ones falling over
    for k in range(9):
        ang, big = k * 2.4, 1 - 0.06 * k
        lean = 0.16 + 0.1 * k
        nx, ny = 6, 12
        U, T = np.meshgrid(np.linspace(-1, 1, nx + 1), np.linspace(0, 1, ny + 1))
        wide = 0.03 + 0.2 * np.sin(np.clip((T - 0.18) / 0.82, 0, 1) * math.pi) ** 0.8 * (1 + 0.16 * np.sin(T * 34))
        L = 1.05 * big
        x = U * wide
        fw = np.sin(T * lean * 2.2) * L * 0.62 + 0.06
        up = np.cos(T * lean * 1.5) * T * L - 0.22 * lean * T ** 3
        fold = 0.35 * np.abs(U) * wide + 0.02 * np.sin(T * 34) * np.abs(U)
        c, s = math.cos(ang), math.sin(ang)
        g = np.stack([x * c + (fw - fold * 0.7) * s, 4.62 + up + fold * 0.5, -x * s + (fw - fold * 0.7) * c], -1).reshape(-1, 3)
        ff = np.array([(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)])
        shade = 0.82 + 0.3 * T.ravel() - 0.12 * np.cos(U.ravel() * math.pi)
        for flip in (0, 1):
            m.put(g + (0, -0.004 * flip, 0), ff[:, ::-1] if flip else ff, 'leaf' if k % 3 else 'leaf2', grey=shade * (0.8 if flip else 1), solid=False)
        t = np.linspace(0, 1, 9)
        i = nx // 2
        m.tube('stem', g.reshape(ny + 1, nx + 1, 3)[:, i], 0.03 * (1 - np.linspace(0, 1, ny + 1)) + 0.006, 5)
    m.finish(reach=0.4, dark=0.42)

    # an arm, hanging from the shoulder: folds at the elbow and four soft fingers
    m = Pelt('radish_arm', 42)
    arm = lambda p: blend(0.07, capsule(p, (0, 0.05, 0), (0, -0.36, 0), 0.33, 0.29), capsule(p, (0, -0.5, 0.02), (0, -0.72, 0.05), 0.25, 0.2), ellipsoid(p, (0, -0.88, 0.09), (0.21, 0.17, 0.16)),
                          *[capsule(p, (k * 0.1, -0.95, 0.12), (k * 0.11, -1.1, 0.2), 0.065, 0.055) for k in (-1.5, -0.5, 0.5, 1.5)])
    o, d = ball_rays(34, 34, (0, -0.4, 0.04), stretch=0.42)
    m.put(surface(arm, o, d, 0.8), rows_faces(34, 34), 'flesh')
    m.finish(reach=0.25, dark=0.5)


def build():
    noface()
    radish()
