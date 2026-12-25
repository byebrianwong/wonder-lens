"""
Totoro and his two friends, in the pieces their skeleton moves (src/worlds/ghibli/totoro.ts). The body follows the same
outline as BODY there, because the game lays the opening mouth and the eyes on it. Its slots are `fur`, `belly` and `mark`
(the arrowheads on the big one's chest), so one body serves the grey, the blue and the white Totoro. The pieces ending in
`_small` have fewer, larger tufts, for the two who are only a third or two thirds the size.
"""
import math

import numpy as np

from kit import smooth_path
from pelt import Pelt, ball_rays, blend, capsule, ellipsoid, pair, rows_faces, smooth, surface, unit

BODY = [(4.95, 0), (4.87, 0.5), (4.66, 1.0), (4.22, 1.38), (3.6, 1.6), (2.85, 1.82), (2.0, 1.97), (1.2, 1.9), (0.55, 1.5), (0.14, 0.85), (0, 0)]


def outline():
    """The outline as [radius, height] at even steps along its length, like profileShape in src/engine/Rig.ts."""
    p = np.array([v[:2] for v in smooth_path([(r, y, 0) for y, r in BODY], 60)])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    t = np.linspace(0, s[-1], 257)
    return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)


OUT = outline()


def at(around, pol):
    """The point of the body at an angle round it and a part (0 to 1) of the way from the top of the head to the ground."""
    around, pol = np.broadcast_arrays(np.asarray(around, float), np.asarray(pol, float))
    k = pol * 256
    r, y = np.maximum(0, np.interp(k, np.arange(257), OUT[:, 0])), np.interp(k, np.arange(257), OUT[:, 1])
    z = np.cos(around)
    depth = np.where(z > 0, 0.84 + 0.14 * np.exp(-((pol - 0.66) / 0.16) ** 2), 0.86)
    return np.stack([np.sin(around) * r, y, z * r * depth], -1)


def pol_at(y):
    return np.interp(-y, -OUT[:, 1], np.linspace(0, 1, 257))


def wobble(p, k):
    x, y, z = p[:, 0] * k, p[:, 1] * k, p[:, 2] * k
    return (np.sin(x * 1.3 + 1.7 * np.sin(y * 0.9)) + np.sin(y * 1.7 + 1.3 * np.sin(z * 1.1)) + np.sin(z * 1.5 + 1.5 * np.sin(x * 0.8))) / 3


DOWN = lambda p: np.tile([0.0, -1, 0], (len(p), 1))


def body(name, many, size):
    m = Pelt(name, 71)
    nu, nv = (60, 44) if size == 1 else (36, 26)
    a = np.arange(nu) / nu * math.tau
    A, P = np.meshgrid(a, np.linspace(0, 1, nv + 1))
    v = at(A, P).reshape(-1, 3)
    f = rows_faces(nu, nv)
    f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])

    def belly(p):
        """1 at the edge of the pale belly, less inside: a rounded shield"""
        around = np.arctan2(p[:, 0], p[:, 2])
        wide = 0.95 * (1.08 - 0.26 * np.clip((p[:, 1] - 0.5) / 2.6, 0, 1))
        return (around / wide) ** 2 + ((p[:, 1] - 1.8) / 1.32) ** 2 + 0.07 * wobble(p, 7)

    coat = lambda p: np.where(belly(p) < 1, 'belly', 'fur').astype(object)
    m.put(v * (0.99, 1, 0.99), f, coat(v[f].mean(1)), grey=np.full(len(v), 0.86))

    def face(p):
        """1 where the mouth opens and round the eyes, where the coat is short and flat"""
        around = np.abs(np.arctan2(p[:, 0], p[:, 2]))
        return smooth(1.05, 0.8, around) * smooth(2.5, 2.75, p[:, 1]) * smooth(4.55, 4.3, p[:, 1])

    def flow(p):
        # from the nose outwards on the face, and down over the rest
        away = unit(p - (0, 3.86, 1.5)) * 1.4
        k = (smooth(3.0, 3.7, p[:, 1]) * smooth(-0.6, 0.6, p[:, 2]))[:, None]
        return DOWN(p) * (1 - k) + away * k + np.stack([p[:, 0] * 0.12, 0 * p[:, 0], 0 * p[:, 0]], 1)

    def look(p, rng):
        k = face(p)
        fluff = smooth(0.8, 1.05, belly(p)) * smooth(1.25, 1.05, belly(p)) * (1 - k)
        return coat(p), (0.3 - 0.17 * k + 0.06 * fluff) * size, (0.125 - 0.05 * k) * size, 0.24 - 0.17 * k + 0.08 * fluff

    def keep(p):
        eye = np.linalg.norm(np.stack([np.abs(p[:, 0]) - 0.6, p[:, 1] - 4.1], 1), axis=1) < 0.35
        nose = np.linalg.norm(p[:, :2] - (0, 3.84), axis=1) < 0.2
        return ~((eye | nose) & (p[:, 2] > 0)) & (p[:, 1] > 0.03)
    m.fur(v, f, many, flow, look, keep)
    # twice as many on the face, where they are half the size
    m.fur(v, f, many * 1.6, flow, look, lambda p: keep(p) & (face(p) > 0.3))

    # the arrowheads: raised patches with a notch, lying on the coat
    for y0, rows in ((2.9, (-0.34, 0, 0.34)), (2.5, (-0.52, -0.175, 0.175, 0.52))):
        for c in rows:
            u = np.linspace(-1, 1, 13)
            top = 0.105 - 0.2 * np.abs(u) ** 1.25
            low = top - 0.13 * (1 - 0.45 * np.abs(u) ** 2)
            pts = []
            for t in np.linspace(0, 1, 4):
                y = y0 + top * (1 - t) + low * t
                q = at(c + u * 0.108, pol_at(y))
                pts.append(q + unit(q * (1, 0, 1)) * (0.052 + 0.014 * math.sin(t * math.pi)))
            m.put(np.concatenate(pts), [(j * 13 + i, j * 13 + 13 + i, j * 13 + 14 + i, j * 13 + i + 1) for j in range(3) for i in range(12)], 'mark', solid=False)

    # a stub of a tail
    shape = lambda p: ellipsoid(p, (0, 0.85, -1.62), (0.5, 0.42, 0.55))
    o, d = ball_rays(18, 12, (0, 0.85, -1.62))
    tv = surface(shape, o, d, 0.8)
    tf = rows_faces(18, 12)
    m.put(tv, tf, 'fur', grey=np.full(len(tv), 0.86))
    tf = np.concatenate([tf[:, [0, 1, 2]], tf[:, [0, 2, 3]]])
    m.fur(tv, tf, many, lambda p: np.tile([0.0, -0.1, -1], (len(p), 1)), lambda p, r: (np.full(len(p), 'fur', dtype=object), 0.3 * size, 0.13 * size, 0.3), lambda p: p[:, 2] < -1.5)
    # the nose
    shape = lambda p: blend(0.05, pair(p, (0.085, 3.885, 1.4), (0.12, 0.075, 0.1)), ellipsoid(p, (0, 3.83, 1.4), (0.09, 0.07, 0.1)))
    o, d = ball_rays(20, 12, (0, 3.87, 1.4))
    front = at(0, pol_at(3.87))[2]
    m.put(surface(shape, o, d, 0.4) + (0, 0, front - 1.36), rows_faces(20, 12), 'nose', solid=False)
    m.finish(reach=0.7, dark=0.5)


def claw(m, root, way, length, r):
    root, way = np.array(root, float), unit(np.array(way, float))
    t = np.linspace(0, 1, 7)
    bend = np.array([0, -0.28, 0]) if abs(way[1]) < 0.7 else np.array([0, 0, 0.2])
    m.tube('claw', root + way * length * t[:, None] + bend * length * t[:, None] ** 2, r * np.sqrt(np.clip(1 - t ** 1.7, 0, 1)) + 0.002, 8)


def limb(name, many, size, shape, start, far, spots, flow, nu=22, nv=20, axis='y', keep=lambda p: np.ones(len(p), bool)):
    m = Pelt(name, 81)
    o, d = ball_rays(nu, nv, start[0], axis, start[1])
    v = surface(shape, o, d, far)
    f = rows_faces(nu, nv)
    m.put(v, f, 'fur', grey=np.full(len(v), 0.86))
    f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
    m.fur(v, f, many, flow, lambda p, r: (np.full(len(p), 'fur', dtype=object), 0.24 * size, 0.115 * size, 0.24), keep)
    for c in spots:
        claw(m, *c)
    m.finish(reach=0.4, dark=0.6, rays=16)


def build():
    for tag, many, size in (('', 92, 1.0), ('_small', 48, 1.38)):
        body(f'totoro_body{tag}', many, size)
        limb(f'totoro_arm{tag}', many, size, lambda p: blend(0.15, capsule(p, (0, 0, 0), (0, -1.2, 0), 0.43, 0.34), ellipsoid(p, (0, -1.3, 0.05), (0.36, 0.34, 0.33))), ((0, -0.62, 0), 0.6), 1.0,
             [((i * 0.15, -1.5, 0.2 - 0.04 * abs(i)), (i * 0.12, -1, 0.35), 0.24, 0.062) for i in (-1, 0, 1)], DOWN)
        limb(f'totoro_foot{tag}', many, size, lambda p: blend(0.12, ellipsoid(p, (0, 0.2, 0.15), (0.58, 0.3, 0.78)), pair(p, (0.27, 0.17, 0.72), (0.2, 0.18, 0.24)), ellipsoid(p, (0, 0.18, 0.8), (0.2, 0.19, 0.24))), ((0, 0.18, 0.2), 0), 1.2,
             [((i * 0.27, 0.15, 0.92 - 0.08 * abs(i)), (i * 0.15, 0.05, 1), 0.25, 0.075) for i in (-1, 0, 1)],
             lambda p: np.tile([0.0, 0.1, 1], (len(p), 1)), keep=lambda p: (p[:, 1] > 0.03) & (p[:, 2] < 0.86))

        def ear(p):
            t = np.clip((p[:, 1] + 0.2) / 1.3, 0, 1)
            r = np.interp(t, [0, 0.09, 0.3, 0.54, 0.8, 0.95, 1], [0.02, 0.2, 0.275, 0.25, 0.15, 0.06, 0.005])
            # a shallow hollow down the front
            dent = 0.09 * smooth(0.16, 0.02, np.abs(p[:, 0])) * smooth(0.1, 0.3, t) * smooth(0.95, 0.6, t) * (p[:, 2] > 0)
            return np.sqrt(p[:, 0] ** 2 + (p[:, 2] / 0.62) ** 2) - r + dent
        m = Pelt(f'totoro_ear{tag}', 91)
        nu, nv = 20, 16
        a = np.arange(nu) / nu * math.tau
        o = np.array([[0, y, 0] for y in np.linspace(1.1, -0.2, nv + 1) for _ in a])
        d = np.array([[math.sin(x), 0, math.cos(x)] for _ in range(nv + 1) for x in a])
        v = surface(ear, o, d, 0.4)
        f = rows_faces(nu, nv)
        m.put(v, f, 'fur', grey=np.full(len(v), 0.86))
        f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
        m.fur(v, f, many * 1.5, lambda p: -DOWN(p), lambda p, r: (np.full(len(p), 'fur', dtype=object), 0.18 * size, 0.08 * size, 0.18))
        m.finish(reach=0.3, dark=0.6, rays=16)
