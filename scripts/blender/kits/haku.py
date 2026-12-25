"""
Haku's head and legs (src/worlds/ghibli/haku.ts), who is a tube of scales and ribbons of mane otherwise. The head's origin is
the middle of the skull, with the snout along +z and the back of the neck at z -0.55. Leg pieces hang from their joint along -y.
"""
import math

import numpy as np

from kit import smooth_path
from pelt import Pelt, ball_rays, blend, capsule, carve, decimate, ellipsoid, pair, rows_faces, smooth, surface, unit

curve = lambda pts, per=5: np.array([p[:] for p in smooth_path(pts, per)])


def lip(z):
    """The height of the mouth line along the snout: a long line that turns up at the corner."""
    return -0.07 - 0.035 * np.sin((z - 0.5) * 2.6) + 0.10 * smooth(0.72, 0.42, z)


def skull(p):
    top = blend(0.12, ellipsoid(p, (0, 0.04, -0.12), (0.4, 0.38, 0.5)),
                capsule(p * (1, 1.12, 1), (0, 0.06, 0.2), (0, 0.0, 1.5), 0.31, 0.15),
                ellipsoid(p, (0, 0.03, 1.56), (0.175, 0.125, 0.2)))                       # the soft square end of the snout
    top = blend(0.07, top, pair(p, (0.2, 0.235, 0.58), (0.12, 0.075, 0.26)), pair(p, (0.27, -0.03, 0.36), (0.16, 0.17, 0.28)),
                capsule(p, (0, 0.27, 0.35), (0, 0.13, 1.45), 0.05, 0.035), pair(p, (0.09, 0.075, 1.62), (0.075, 0.06, 0.09)))
    jaw = blend(0.06, capsule(p, (0, -0.2, 0.2), (0, -0.155, 1.42), 0.17, 0.095), ellipsoid(p, (0, -0.15, 1.46), (0.115, 0.07, 0.13)))
    d = blend(0.035, top, jaw)
    # the mouth: a groove along the lip line
    d = d + 0.05 * np.exp(-(((p[:, 1] - lip(p[:, 2])) / 0.02) ** 2)) * smooth(0.38, 0.5, p[:, 2])
    return carve(0.05, d, pair(p, (0.29, 0.15, 0.73), (0.085, 0.08, 0.13)), pair(p, (0.1, 0.085, 1.735), (0.028, 0.024, 0.045)))


def head():
    m = Pelt('haku_head', 91)
    nu, nv = 110, 130
    o, d = ball_rays(nu, nv, (0, -0.02, 0.5), 'z', stretch=1.0)
    o[:, 2] = 0.5 + (o[:, 2] - 0.5) * 0.8
    v = surface(skull, o, d, 1.0)
    f = rows_faces(nu, nv)
    a, b, c = v[f[nu * 60, 0]], v[f[nu * 60, 1]], v[f[nu * 60, 2]]
    if np.cross(b - a, c - a) @ (a - np.array([0, -0.02, a[2]])) < 0:
        f = f[:, ::-1]
    v, f = decimate(v, f, 9000)
    mouth = np.exp(-(((v[:, 1] - lip(v[:, 2])) / 0.022) ** 2)) * smooth(0.4, 0.5, v[:, 2])
    mid = v[f].mean(1)
    nose = (mid[:, 2] > 1.62) & (mid[:, 1] > 0.0)
    m.put(v, f, np.where(nose, 'nose', 'fur').astype(object), grey=1 - 0.6 * mouth)
    eye = lambda p: np.linalg.norm((np.abs(p[:, 0:1]) * (1, 0, 0) + p * (0, 1, 1)) - (0.29, 0.15, 0.73), axis=1)

    # fine fur, short on the snout and longer over the cheeks and the back of the skull
    def look(p, rng):
        z = p[:, 2]
        k = smooth(1.1, 0.0, z)
        n = len(p)
        slot = np.where((np.abs(p[:, 0]) < 0.1) & (p[:, 1] > 0.15) & (z < 0.6) & (rng.random(n) < 0.7), 'mane', np.where(rng.random(n) < 0.25, 'fur2', 'fur')).astype(object)
        return slot, 0.06 + 0.13 * k, 0.03 + 0.03 * k, 0.1 + 0.12 * k
    keep = lambda p: (eye(p) > 0.13) & (p[:, 2] < 1.52) & (np.abs(p[:, 1] - lip(p[:, 2])) > np.where(p[:, 2] > 0.42, 0.035, 0))
    m.fur(v, f, 330, lambda p: np.stack([p[:, 0] * 0.35, -0.05 + 0 * p[:, 0], -np.ones(len(p))], 1), look, keep, jitter=0.28)
    # a ruff of long tufts behind the jaw
    for sx in (-1, 1):
        for k in range(16):
            q = -0.9 + 2.0 * k / 15
            root = np.array([sx * 0.36 * math.cos(q * 0.8), -0.04 - 0.26 * math.sin(q), 0.12 - 0.13 * (k % 3)])
            out = unit(np.array([sx * math.cos(q), -math.sin(q) * 0.8, 0]))
            L = 0.34 + 0.12 * (k % 2)
            t = np.linspace(0, 1, 6)[:, None]
            pts = root + (np.array([0, -0.03, -1]) * L) * t + out * L * (0.5 * t - 0.28 * t ** 2)
            m.tube('fur2' if k % 3 else 'mane', pts, 0.045 * np.array([0.7, 1, 0.95, 0.75, 0.45, 0.04]), 6)
    for sx in (-1, 1):
        V = lambda x, y, z: np.array([sx * x, y, z])
        # the eye: a green iris round a slit, half under a heavy lid
        c = V(0.262, 0.152, 0.735)
        way = unit(V(0.86, 0.12, 0.5))
        s = unit(np.cross(way, (0, 1, 0)))
        t = np.cross(s, way)
        m.ball('white', c, (0.098, 0.1, 0.13), 16, 10, solid=False)
        q = np.arange(18) / 18 * math.tau
        disc = lambda slot, rx, ry, z, bulge: m.put(np.concatenate([c + way * z + np.cos(q)[:, None] * s * rx + np.sin(q)[:, None] * t * ry, [c + way * (z + bulge)]]),
                                                   [(i, (i + 1) % 18, 18) for i in range(18)] if np.cross(s, t) @ way > 0 else [((i + 1) % 18, i, 18) for i in range(18)], slot, np.tile(way, (19, 1)), solid=False)
        disc('iris', 0.078, 0.085, 0.078, 0.03)
        disc('dark', 0.024, 0.066, 0.1, 0.014)
        m.ball('shine', c + way * 0.115 + t * 0.034 + s * 0.016, (0.015, 0.015, 0.012), 6, 5, solid=False)
        for lift, r, bow in ((0.08, 0.03, 0.045), (-0.084, 0.017, -0.026)):
            k = np.linspace(-1, 1, 9)
            m.tube('fur' if lift > 0 else 'dark', c + way * 0.07 + (k * 0.125)[:, None] * s + (lift + bow * (1 - k ** 2) - bow)[:, None] * t - (k ** 2 * 0.03)[:, None] * way, r * np.sqrt(1.03 - k ** 2) + 0.003, 7)
        # an eyebrow of three long tufts
        for k in range(4):
            tt = np.linspace(0, 1, 6)[:, None]
            m.tube('mane', V(0.2 + 0.03 * k, 0.29 - 0.012 * k, 0.72 - 0.09 * k) + tt * V(0.12, 0.1, -0.36) + tt ** 2 * V(0.05, -0.06, -0.08), 0.03 * np.array([0.7, 1, 0.9, 0.7, 0.4, 0.04]), 6)
        # horns: forked, ringed near the root and worn smooth at the tips
        beam = curve([V(0.17, 0.3, 0.16), V(0.3, 0.68, -0.06), V(0.46, 1.02, -0.34), V(0.58, 1.22, -0.74), V(0.64, 1.26, -1.06)], 9)
        u = np.linspace(0, 1, len(beam))
        ring = 1 + 0.13 * np.sin(u * 70) * smooth(0.55, 0.1, u)
        m.tube('horn', beam, np.where(u < 1, (0.1 * (1 - u) ** 0.75 + 0.012) * ring, 0.001), 11, solid=True)
        for at, tip, r in ((9, (0.03, 0.42, 0.06), 0.052), (17, (0.13, 0.33, -0.02), 0.04), (25, (-0.03, 0.24, -0.1), 0.026)):
            root = beam[at]
            e = root + V(*tip)
            tine = curve([root, root * 0.55 + e * 0.45 + V(0.03, 0.0, 0.05), e], 5)
            k = np.linspace(0, 1, len(tine))
            m.tube('horn', tine, r * (1 - k) ** 0.7 + np.where(k < 1, 0.008, 0.001), 8)
        m.ball('horn', V(0.17, 0.3, 0.17), (0.125, 0.07, 0.125), 12, 7)
        # the ear: a long folded leaf, furred at the edge
        root, way = V(0.35, 0.2, -0.05), unit(V(0.75, 0.38, -0.95))
        side = unit(np.cross(way, V(0.3, 1, 0.3)))
        up = np.cross(side, way)
        nx, ny = 8, 11
        g = []
        for j in range(ny + 1):
            k = j / ny
            w = 0.15 * math.sin(min(1, k * 1.25 + 0.16) * math.pi * 0.5) * (1 - k ** 2.6) + 0.004
            for i in range(nx + 1):
                x = i / nx * 2 - 1
                g.append(root + way * 0.62 * k + side * x * w + up * (0.11 * abs(x) ** 1.6 * (1 - k) + 0.09 * math.sin(k * 2.6)))
        g = np.array(g)
        ff = np.array([(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)])
        n0 = np.cross(g[ff[40, 1]] - g[ff[40, 0]], g[ff[40, 2]] - g[ff[40, 0]])
        if n0 @ up < 0:
            ff = ff[:, ::-1]
        X = np.abs(np.tile(np.linspace(-1, 1, nx + 1), ny + 1))
        m.put(g, ff, 'inner', grey=0.72 + 0.35 * X, solid=False)
        m.put(g - up * 0.018, ff[:, ::-1], 'mane', solid=False)
        for k in range(15):
            j = 1 + k % (ny - 2)
            e = g[j * (nx + 1) + (0 if k % 2 else nx)]
            tt = np.linspace(0, 1, 5)[:, None]
            m.tube('mane', e + tt * (way * 0.2 + side * (-0.06 if k % 2 else 0.06)) - up * 0.01, 0.022 * np.array([0.7, 1, 0.8, 0.5, 0.04]), 5)
        # nostril, and teeth that show along the lip
        m.ball('dark', V(0.1, 0.085, 1.70), (0.03, 0.024, 0.04), 9, 6, solid=False)
        for z, L in ((1.5, 0.085), (1.32, 0.045), (1.2, 0.035), (1.08, 0.032)):
            x = surface(skull, np.array([[0, float(lip(np.array([z]))[0]) + 0.03, z]]), np.array([[float(sx), 0, 0]]), 0.6)[0]
            tt = np.linspace(0, 1, 5)[:, None]
            m.tube('tooth', x + V(-0.012, 0.0, 0) + tt * V(0.006, -L, 0.005), 0.018 * np.array([1, 0.95, 0.75, 0.45, 0.05]) * (1 if L > 0.05 else 0.8), 6)
    # his beard
    for k in range(9):
        x = -0.07 + 0.14 * k / 8
        t = np.linspace(0, 1, 7)[:, None]
        m.tube('mane', np.array([x, -0.2, 1.42 - 0.05 * (k % 2)]) + t * np.array([x * 0.8, -0.2, -0.22 - 0.05 * (k % 3)]) + t ** 2 * np.array([0, 0.06, -0.12]), 0.028 * np.array([0.6, 1, 0.95, 0.8, 0.55, 0.3, 0.03]), 6)
    m.finish(reach=0.25, dark=0.45)


def legs():
    m = Pelt('haku_leg', 92)
    shape = lambda p: blend(0.05, capsule(p, (0, 0.05, 0), (0, -0.4, 0), 0.13, 0.075), ellipsoid(p, (0, -0.08, -0.02), (0.13, 0.18, 0.16)))
    o, d = ball_rays(18, 16, (0, -0.17, 0), stretch=0.2)
    v = surface(shape, o, d, 0.6)
    f = rows_faces(18, 16)
    m.put(v, f, 'fur')
    f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
    m.fur(v, f, 420, lambda p: np.tile([0, -1.0, -0.35], (len(p), 1)), lambda p, r: (np.where(r.random(len(p)) < 0.3, 'fur2', 'fur').astype(object), 0.11, 0.045, 0.2))
    m.finish(reach=0.15, dark=0.55, rays=16)
    # below the knee: a lean shank with a feather of mane behind, and a bird's foot with four hooked claws
    m = Pelt('haku_shin', 93)
    y = np.array([0.03, 0.0, -0.05, -0.12, -0.2, -0.28, -0.34, -0.38])
    m.tube('fur', np.stack([0 * y, y, 0.02 * np.sin(y * 9)], 1), [0.03, 0.075, 0.08, 0.066, 0.052, 0.046, 0.05, 0.03], 10, solid=True)
    for k in range(5):
        a = np.linspace(0, math.tau, 11)
        m.tube('horn', np.stack([np.cos(a) * 0.049, -0.18 - 0.038 * k + 0 * a, np.sin(a) * 0.049], 1), 0.009, 5)
    for k in range(9):
        t = np.linspace(0, 1, 7)[:, None]
        x = (k % 3 - 1) * 0.03
        m.tube('mane', np.array([x, 0.02 - 0.012 * k, -0.05]) + t * np.array([x * 1.6, -0.22 - 0.02 * (k % 4), -0.2]) + t ** 2 * np.array([0, 0.1, -0.1]), 0.032 * np.array([0.7, 1, 0.95, 0.8, 0.55, 0.3, 0.03]), 6)
    m.ball('horn', (0, -0.37, 0.01), (0.055, 0.04, 0.06), 10, 7)
    for a, L in ((-0.55, 0.13), (0.0, 0.16), (0.55, 0.13), (math.pi, 0.1)):
        w = np.array([math.sin(a), 0, math.cos(a)])
        t = np.linspace(0, 1, 6)[:, None]
        toe = np.array([0, -0.37, 0.01]) + t * w * L + np.sin(t * math.pi) * np.array([0, 0.022, 0]) - t ** 2 * np.array([0, 0.03, 0])
        m.tube('horn', toe, 0.024 * np.array([1, 0.9, 1.05, 0.88, 1.0, 0.7]), 7)
        cl = toe[-1] + t * w * 0.09 - t ** 1.7 * np.array([0, 0.085, 0])
        m.tube('claw', cl, 0.019 * np.array([1, 0.92, 0.78, 0.58, 0.34, 0.03]), 6)
    m.finish(reach=0.12, dark=0.55, rays=16)


def build():
    head()
    legs()
