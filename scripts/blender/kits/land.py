"""Rocks, logs and desert plants. Rocks are about 1 across; the others are in metres."""
import math
import random

from mathutils import Vector

from kit import TAU, both, rock


def saguaro(arms, height=3.6, r=0.24, seed=1):
    """A ribbed cactus with a round top; each arm is (height on the trunk, direction, reach, length)."""
    def make(m):
        def dome(rad, at=0.86):
            return lambda t: rad * (0.86 + 0.14 * min(1, t * 5)) * (1 if t < at else math.sqrt(max(0.01, 1 - ((t - at) / (1 - at)) ** 2)))
        rng = random.Random(seed)
        lean = rng.uniform(-0.06, 0.06)
        m.ribbed('green', [(0, -0.1, 0), (lean * 0.3, height * 0.4, 0), (lean, height * 0.8, 0), (lean, height, 0)], dome(r, 0.93), ribs=11, depth=0.2, per=5)
        for y, a, out, up in arms:
            d = Vector((math.sin(a), 0, math.cos(a)))
            p = Vector((lean * y / height, y, 0))
            pts = [p, p + d * (out * 0.6) - Vector((0, 0.05, 0)), p + d * out + Vector((0, 0.2, 0)), p + d * (out * 1.02) + Vector((0, up * 0.6, 0)), p + d * out + Vector((0, up, 0))]
            m.ribbed('green', [tuple(q) for q in pts], dome(r * 0.66, 0.9), ribs=8, depth=0.2, per=3)
        # a crown of small white flowers
        tips = [Vector((lean, height, 0))] + [Vector((lean * y / height, y, 0)) + Vector((math.sin(a) * out, up, math.cos(a) * out)) for y, a, out, up in arms]
        for i, t in enumerate(tips):
            for k in range(3 if i == 0 else 2):
                b = k * 2.4 + i
                rr = r * (0.42 if i == 0 else 0.28)
                m.lathe('flower', [(0.012, 0), (0.028, 0.03), (0.055, 0.05), (0.03, 0.045), (0, 0.04)], 8, at=(t.x + math.sin(b) * rr, t.y - 0.05, t.z + math.cos(b) * rr))
    return make


def barrel_cactus(m):
    m.ribbed('green', [(0, -0.05, 0), (0, 0.2, 0), (0, 0.4, 0), (0, 0.56, 0)], lambda t: 0.34 * math.sqrt(max(0.004, 1 - (2 * abs(t - 0.45) / 1.12) ** 2.4)), ribs=14, depth=0.22, per=4)
    for k in range(5):
        a = k / 5 * TAU
        m.lathe('flower', [(0.012, 0), (0.03, 0.035), (0.05, 0.06), (0.025, 0.055), (0, 0.04)], 8, at=(math.sin(a) * 0.1, 0.5, math.cos(a) * 0.1))


def log(m):
    """A cut log lying along x, with the stubs of two branches."""
    rng = random.Random(8)
    phase = [rng.uniform(0, TAU) for _ in range(4)]

    def bark(u, v):
        a = u * TAU
        x = (v - 0.5) * 2.2
        r = 0.2 + 0.012 * math.sin(a * 3 + phase[0] + x) + 0.01 * math.sin(a * 7 + phase[1] - x * 2) + 0.012 * math.sin(x * 3 + phase[2])
        r *= 1 - 0.045 * (0.5 + 0.5 * math.cos(a * 11 + 0.6 * math.sin(x * 2.2)))
        return Vector((x, 0.19 + math.cos(a) * r, math.sin(a) * r))
    m.grid('bark', bark, 44, 9, closed_u=True)
    for s in (-1, 1):
        ring = [bark(k / 22, 0.5 + s * 0.5) for k in range(22)]
        import bmesh
        for k0, k1, slot in ((1.0, 0.9, 'bark'), (0.9, 0.0, 'cut')):
            bm = bmesh.new()
            c = Vector((s * 1.1, 0.19, 0))
            outer = [bm.verts.new(c + (p - c) * k0) for p in ring]
            inner = [bm.verts.new(c + (p - c) * k1) for p in ring] if k1 else [bm.verts.new(c)] * 22
            for i in range(22):
                j = (i + 1) % 22
                f = [outer[i], outer[j], inner[j], inner[i]] if k1 else [outer[i], outer[j], inner[0]]
                bm.faces.new(f if s < 0 else f[::-1])
            m.mesh(slot, bm)
    for x, a, l in ((-0.4, 0.5, 0.2), (0.45, -0.9, 0.26)):
        d = Vector((0.25, math.cos(a), math.sin(a))).normalized()
        c = Vector((x, 0.19, 0))
        m.tube('bark', [tuple(c + d * 0.1), tuple(c + d * (0.2 + l * 0.5)), tuple(c + d * (0.2 + l))], 0.055, seg=8, per=1, r1=0.045)
        m.tube('cut', [tuple(c + d * (0.195 + l)), tuple(c + d * (0.206 + l))], 0.039, seg=8, per=1)


def rocks():
    shapes = [
        # name, seed, (x, y, z), close, far, settings
        ('boulder_a', 3, (0.62, 0.52, 0.56), 620, 130, {}),
        ('boulder_b', 14, (0.7, 0.42, 0.5), 560, 120, {}),
        ('boulder_c', 27, (0.48, 0.66, 0.46), 620, 130, {}),
        ('slab_a', 35, (0.8, 0.3, 0.62), 520, 110, {'ledges': 0.6}),
        ('crag_a', 41, (0.6, 0.95, 0.52), 900, 190, {'ledges': 0.3, 'flat': 0.25}),
    ]
    for name, seed, size, near, far, more in shapes:
        rock(name, seed, size, near, **more)
        rock(f'{name}@1', seed, size, far, **more)
        if name != 'slab_a':
            rock(f'{name}_snow', seed, size, near, snow=True, **more)
            rock(f'{name}_snow@1', seed, size, far, snow=True, **more)


def build():
    rocks()
    both('saguaro_a', saguaro([(1.5, 1.35, 0.62, 1.5), (1.9, -1.5, 0.55, 1.15)], seed=1), reach=0.4, dark=0.45)
    both('saguaro_b', saguaro([(1.25, 1.7, 0.56, 1.2)], height=2.9, r=0.21, seed=2), reach=0.4, dark=0.45)
    both('saguaro_c', saguaro([(1.6, 1.2, 0.66, 1.7), (2.1, -1.8, 0.6, 1.2), (1.3, -0.4, 0.5, 0.9)], height=4.2, r=0.27, seed=3), reach=0.4, dark=0.45)
    both('barrel_cactus', barrel_cactus, reach=0.25)
    both('log', log, reach=0.3)
