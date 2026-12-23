"""Chairs, tables and the fittings of a bar: ordinary furniture, sized in metres."""
import math
import random

from mathutils import Euler, Vector

from kit import TAU, Model, lerp, smooth_path


def both(name, make, far=0.42, **finish):
    """The model close up, and a simpler one (`name@1`) for anything that stays far from the road."""
    for i, q in enumerate((1.0, far)):
        m = Model(name if i == 0 else f'{name}@1', q)
        make(m)
        m.finish(**finish)


def chair_bistro(m):
    """A bentwood cafe chair with a woven seat and back."""
    # one bent rod makes the back legs and the hoop of the back
    hoop = [(-0.215, 0, -0.27), (-0.2, 0.24, -0.215), (-0.19, 0.46, -0.19), (-0.195, 0.66, -0.225), (-0.175, 0.83, -0.265), (-0.09, 0.915, -0.29),
            (0.09, 0.915, -0.29), (0.175, 0.83, -0.265), (0.195, 0.66, -0.225), (0.19, 0.46, -0.19), (0.2, 0.24, -0.215), (0.215, 0, -0.27)]
    m.tube('frame', hoop, 0.0155, seg=6, per=2)
    for s in (-1, 1):
        m.tube('frame', [(s * 0.215, 0, 0.225), (s * 0.2, 0.24, 0.195), (s * 0.178, 0.445, 0.165)], 0.0145, seg=6, per=2)
        # a bent brace from the front leg up under the seat
        m.tube('frame', [(s * 0.2, 0.27, 0.18), (s * 0.19, 0.38, 0.11), (s * 0.165, 0.425, 0.02)], 0.009, seg=5, per=2)
    ring = [(0.185 * math.sin(a) * (1 + 0.1 * abs(math.sin(2 * a))), 0.25, 0.185 * math.cos(a) * (1 + 0.1 * abs(math.sin(2 * a))) - 0.01) for a in [k / 12 * TAU for k in range(12)]]
    m.tube('frame', ring, 0.009, seg=5, per=1, closed=True)
    # the seat: a rounded square rim round a slightly dished weave

    def seat(k, y):
        def fn(u, v):
            a = u * TAU
            c, s = math.cos(a), math.sin(a)
            r = 0.205 * k * v / max(abs(c) ** 5 + abs(s) ** 5, 1e-6) ** (1 / 5)
            return Vector((s * r * 1.02, y - 0.012 * (1 - v * v), c * r))
        return fn
    m.grid('seat', seat(0.93, 0.468), 24, 3, closed_u=True, flip=True)
    rim = [(0.2 * math.sin(a) / (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** 0.2, 0.46, 0.196 * math.cos(a) / (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** 0.2) for a in [k / 24 * TAU for k in range(24)]]
    m.tube('trim', rim, 0.019, seg=6, per=1, closed=True)

    # the woven back, stretched between the two uprights
    def back(off):
        def fn(u, v):
            x = (u * 2 - 1) * lerp(0.186, 0.172, v)
            y = lerp(0.575, 0.835, v)
            z = -0.208 - 0.055 * v - 0.028 * (1 - (u * 2 - 1) ** 2) + off
            return Vector((x, y, z))
        return fn
    m.grid('seat', back(0.008), 8, 4)
    m.grid('seat', lambda u, v: back(-0.008)(1 - u, v), 8, 4)
    for y, v in ((0.575, 0), (0.835, 1)):
        m.tube('trim', [back(0)(u, v) for u in (0, 0.25, 0.5, 0.75, 1)], 0.0125, seg=5, per=1)


def table_bistro(m):
    """A round marble top with a brass edge on a cast-iron pedestal with three feet."""
    m.lathe('top', [(0, 0.712), (0.345, 0.712), (0.355, 0.718), (0.355, 0.735), (0.345, 0.742), (0.2, 0.7435), (0, 0.744)], 32)
    m.lathe('band', [(0.354, 0.708), (0.363, 0.71), (0.366, 0.722), (0.363, 0.734), (0.354, 0.736)], 32)
    for k in range(4):
        m.moved(ry=k / 4 * TAU)
        m.box('iron', (0.02, 0.022, 0.2), (0, 0.698, 0.11), 0.005, 1, taper=(1, 1))
    m.moved()
    m.lathe('iron', [(0.075, 0.71), (0.07, 0.69), (0.035, 0.66), (0.026, 0.6), (0.024, 0.45), (0.034, 0.41), (0.044, 0.39), (0.034, 0.37), (0.026, 0.33), (0.03, 0.22), (0.05, 0.17),
                     (0.062, 0.14), (0.05, 0.1), (0.03, 0.08), (0, 0.075)], 12)
    for k in range(3):
        m.moved(ry=k / 3 * TAU)
        m.tube('iron', [(0, 0.15, 0.03), (0, 0.155, 0.1), (0, 0.105, 0.18), (0, 0.04, 0.24), (0, 0.022, 0.29)], 0.026, seg=6, per=2, r1=0.017, flat=0.75)
        m.lathe('iron', [(0, 0), (0.03, 0), (0.032, 0.012), (0.022, 0.03), (0, 0.034)], 10, at=(0, 0, 0.29))
    m.moved()


def stool_bar(m):
    """A bar stool: a buttoned round seat in a metal ring, on a post with a foot ring."""
    n = m.seg(24, 8)

    def seat(u, v):
        a = u * TAU
        r = 0.165 * math.sin(min(1, v * 1.02) * math.pi / 2) ** 0.8
        dome = 0.045 * (1 - v ** 3)
        button = 0.02 * math.exp(-(r / 0.018) ** 2)
        return Vector((math.sin(a) * r, 0.735 + dome - button, math.cos(a) * r))
    m.grid('seat', seat, 24, 6, closed_u=True, flip=True)
    m.lathe('seat', [(0.165, 0.737), (0.17, 0.725), (0.17, 0.705), (0.164, 0.7)], 24)
    m.lathe('metal', [(0.166, 0.708), (0.176, 0.704), (0.178, 0.692), (0.172, 0.682), (0.1, 0.676), (0.035, 0.66), (0.022, 0.63), (0.02, 0.4), (0.03, 0.385), (0.03, 0.36), (0.02, 0.345),
                      (0.02, 0.12), (0.034, 0.09), (0.09, 0.05), (0.15, 0.032), (0.172, 0.022), (0.176, 0.008), (0.17, 0)], 16)
    ring = [(math.sin(a) * 0.15, 0.25, math.cos(a) * 0.15) for a in [k / n * TAU for k in range(n)]]
    m.tube('metal', ring, 0.0115, seg=6, per=1, closed=True)
    for k in range(3):
        a = k / 3 * TAU
        m.tube('metal', [(0, 0.27, 0), (math.sin(a) * 0.08, 0.262, math.cos(a) * 0.08), (math.sin(a) * 0.15, 0.25, math.cos(a) * 0.15)], 0.008, seg=6, per=2)


def banquette(m):
    """One bay (1.2 wide) of an upholstered bench: channelled leather on a wooden plinth, with a brass rail on top."""
    w, bays = 1.2, 5
    # the leather's outline from the front edge, over the seat, up the back and over the top; z forward
    path = [(0.2, 0.545), (0.27, 0.53), (0.325, 0.5), (0.36, 0.5), (0.45, 0.42), (0.468, 0.3), (0.468, 0.15), (0.45, -0.02), (0.47, -0.12), (0.56, -0.155), (0.7, -0.17), (0.86, -0.19), (0.965, -0.205), (1.0, -0.24), (1.005, -0.29)]
    pts = smooth_path([(z, y, 0) for y, z in path], 2) if m.q > 0.8 else [Vector((z, y, 0)) for y, z in path[::2]]
    across = bays * (6 if m.q > 0.8 else 2)

    def fn(u, v):
        k = v * (len(pts) - 1)
        i = min(int(k), len(pts) - 2)
        p = pts[i].lerp(pts[i + 1], k - i)
        t = (pts[i + 1] - pts[i]).normalized()
        out = Vector((-t.y, t.x, 0)) * -1
        puff = abs(math.sin(u * bays * math.pi)) ** 0.55
        q = p + out * 0.03 * puff
        return Vector(((u - 0.5) * w, q.y, q.x))
    m.grid('leather', fn, across, len(pts) - 1, exact=True)
    m.box('wood', (w, 0.17, 0.72), (0, 0.085, 0.13), 0.008, 1)
    m.box('wood', (w, 0.05, 0.8), (0, 0.19, 0.13), 0.012)
    m.box('wood', (w, 1.02, 0.06), (0, 0.51, -0.31), 0.01, 1)
    m.box('wood', (w, 0.05, 0.12), (0, 1.03, -0.29), 0.014)
    m.tube('metal', [(-w / 2, 1.13, -0.29), (w / 2, 1.13, -0.29)], 0.014, seg=8, per=1)
    for x in (-w / 4, w / 4):
        m.lathe('metal', [(0.026, 1.05), (0.026, 1.06), (0.01, 1.07), (0.01, 1.11), (0.02, 1.13), (0, 1.15)], 8, at=(x, 0, -0.29))


def bar_front(m):
    """One bay (1.6 wide, 1.1 high) of a bar: raised panels between pilasters, a metal top with a rounded edge, a foot rail."""
    w = 1.6
    m.box('wood', (w, 1.02, 1.0), (0, 0.51, -0.28), 0, 1, cuts=(4, 4, 1))
    m.box('wood', (w, 0.13, 0.56), (0, 0.065, 0), 0.012)
    m.box('wood', (w, 0.03, 0.54), (0, 0.145, 0), 0.01)
    m.box('wood', (w, 0.06, 0.58), (0, 0.99, 0), 0.02, 3)
    m.box('wood', (w, 0.03, 0.55), (0, 0.945, 0), 0.01)
    for x in (-w / 2, w / 2):
        m.box('wood', (0.07, 0.78, 0.03), (x + (0.035 if x < 0 else -0.035), 0.55, 0.225), 0.008)
    for x in (-0.37, 0.37):
        # a moulded frame round a raised panel
        for dx, dy, sx, sy in ((-0.31, 0, 0.035, 0.68), (0.31, 0, 0.035, 0.68), (0, 0.3225, 0.655, 0.035), (0, -0.3225, 0.655, 0.035)):
            m.box('trim', (sx, sy, 0.03), (x + dx, 0.55 + dy, 0.224), 0.011)
        m.box('panel', (0.5, 0.52, 0.036), (x, 0.55, 0.222), 0.026, 1, cuts=(2, 2, 1))
    # the top: rolled front edge
    m.prism('top', [(-0.82, 1.02), (0.31, 1.02), (0.345, 1.03), (0.358, 1.05), (0.345, 1.074), (0.31, 1.084), (-0.8, 1.084), (-0.82, 1.074)], w, rot=Euler((0, -math.pi / 2, 0)), bevel=0)
    m.tube('metal', [(-w / 2, 0.21, 0.42), (w / 2, 0.21, 0.42)], 0.024, seg=10, per=1)
    m.tube('metal', [(0, 0.21, 0.42), (0, 0.205, 0.35), (0, 0.17, 0.27)], 0.014, seg=8, per=3)
    m.lathe('metal', [(0.036, 0.0), (0.036, 0.012), (0.014, 0.02), (0, 0.02)], 10, at=(0, 0.17, 0.262), rot=Euler((math.pi / 2, 0, 0)))


BOTTLES = {
    # (radius, height) from the foot to the lip: high shoulders, sloping shoulders, squat, tall and thin
    'claret': [(0, 0.004), (0.034, 0), (0.037, 0.01), (0.037, 0.185), (0.032, 0.205), (0.015, 0.225), (0.0135, 0.29), (0.016, 0.292), (0.016, 0.305), (0, 0.306)],
    'burgundy': [(0, 0.004), (0.038, 0), (0.041, 0.01), (0.041, 0.13), (0.034, 0.18), (0.018, 0.225), (0.0135, 0.29), (0.016, 0.292), (0.016, 0.305), (0, 0.306)],
    'squat': [(0, 0.004), (0.05, 0), (0.054, 0.012), (0.054, 0.12), (0.046, 0.15), (0.02, 0.165), (0.017, 0.21), (0.023, 0.213), (0.023, 0.235), (0, 0.237)],
    'flute': [(0, 0.004), (0.032, 0), (0.034, 0.01), (0.033, 0.11), (0.024, 0.2), (0.0135, 0.27), (0.013, 0.325), (0.016, 0.327), (0.016, 0.34), (0, 0.341)],
}


def bottle(m, kind, glass, label, cap, x, y, z, turn=0.0, seg=12):
    p = BOTTLES[kind]
    r = p[3][0]
    top = p[-2][1]
    simple = m.q < 0.5
    m.lathe(glass, [p[1], p[3], p[5], p[6]] if simple else p[1:-3], seg, at=(x, y, z))
    m.lathe(cap, [(p[-4][0] + 0.0012, p[-4][1] - 0.045), (p[-4][0] + 0.002, p[-4][1])] + ([(0, top)] if simple else p[-3:]), seg if simple else max(6, seg - 4), at=(x, y, z))
    h0, h1 = top * 0.14, p[3][1] * 0.88
    a0 = -1.15 + turn
    m.grid(label, lambda u, v: Vector((x + math.sin(a0 + u * 2.3) * (r + 0.0014), y + lerp(h0, h1, v), z + math.cos(a0 + u * 2.3) * (r + 0.0014))), 2 if simple else 4, 1, exact=True)


def backbar(seed):
    """One bay (1.6 wide, 1.7 high) of shelves behind a bar, with three rows of bottles."""
    def make(m):
        rng = random.Random(seed)
        w = 1.6
        for x in (-w / 2 + 0.02, w / 2 - 0.02):
            m.box('wood', (0.04, 1.62, 0.2), (x, 0.81, 0), 0.006, 1, cuts=(1, 6, 1))
        m.box('back', (w, 1.62, 0.02), (0, 0.81, -0.1), 0, 1, cuts=(8, 9, 1))
        for k in range(4):
            m.box('wood', (w, 0.03, 0.23), (0, 0.02 + k * 0.53, 0.01), 0.006, 1, cuts=(8, 1, 1))
            m.box('trim', (w, 0.012, 0.012), (0, 0.075 + k * 0.53, 0.115), 0, 1) if k < 3 else None
        m.box('wood', (w, 0.06, 0.28), (0, 1.66, 0.02), 0.016)
        for row in range(3):
            y = 0.035 + row * 0.53
            x = -w / 2 + 0.1
            while x < w / 2 - 0.08:
                kind = rng.choice(['claret', 'claret', 'burgundy', 'squat', 'flute'])
                s = 1.12 if kind != 'squat' else 1.2
                r = BOTTLES[kind][3][0] * s
                m.moved(x + r, y, rng.uniform(-0.02, 0.035), s=s)
                bottle(m, kind, rng.choice(['glass1', 'glass1', 'glass2', 'glass3', 'glass4']), rng.choice(['label1', 'label1', 'label2']), rng.choice(['cap1', 'cap2']), 0, 0, 0, rng.uniform(-0.5, 0.5), 8 if m.q > 0.5 else 12)
                x += r * 2 + rng.uniform(0.012, 0.05)
        m.moved()
    return make


def cup(m):
    """A coffee cup on its saucer, with a spoon."""
    m.lathe('china', [(0, 0.004), (0.035, 0.003), (0.045, 0.006), (0.075, 0.017), (0.078, 0.02), (0.074, 0.021), (0.045, 0.011), (0, 0.009)], 24)
    m.lathe('china', [(0.02, 0.01), (0.024, 0.012), (0.026, 0.017), (0.036, 0.032), (0.0415, 0.055), (0.043, 0.068), (0.0415, 0.0695), (0.039, 0.067), (0.036, 0.05)], 22)
    m.lathe('coffee', [(0.0385, 0.058), (0.02, 0.0582), (0, 0.0582)], 16)
    m.tube('china', [(0.04, 0.06, 0), (0.058, 0.061, 0), (0.063, 0.046, 0), (0.054, 0.032, 0), (0.036, 0.03, 0)], 0.0042, seg=6, per=3)
    m.tube('metal', [(-0.03, 0.024, 0.055), (0, 0.021, 0.06), (0.05, 0.024, 0.052)], 0.0028, seg=5, per=2, flat=0.6)
    m.lathe('metal', [(0, -0.003), (0.007, -0.002), (0.01, 0.001), (0, 0.0005)], 8, at=(-0.036, 0.024, 0.053), scale=(1.4, 1, 1))


def wine(m):
    """A carafe-shaped bottle and two glasses, set down together."""
    bottle(m, 'burgundy', 'glass', 'label', 'cap', 0, 0, 0, seg=20)
    for x, z in ((0.13, 0.07), (-0.09, 0.13)):
        m.lathe('clear', [(0, 0.003), (0.031, 0.002), (0.033, 0.004), (0.012, 0.009), (0.004, 0.018), (0.0038, 0.07), (0.012, 0.082), (0.031, 0.105), (0.036, 0.13), (0.032, 0.165), (0.031, 0.165), (0.034, 0.13)], 18, at=(x, 0, z))
        m.lathe('wine', [(0, 0.082), (0.012, 0.0835), (0.03, 0.106), (0.034, 0.122), (0, 0.1225)], 16, at=(x, 0, z))


def palm_pot(m):
    """A parlour palm: arching fronds of narrow leaflets in a clay pot."""
    m.lathe('pot', [(0, 0), (0.15, 0), (0.158, 0.01), (0.205, 0.29), (0.226, 0.3), (0.23, 0.315), (0.23, 0.36), (0.222, 0.372), (0.205, 0.368), (0.2, 0.33)], 26)
    m.lathe('earth', [(0.203, 0.335), (0.1, 0.35), (0, 0.352)], 16)
    rng = random.Random(3)
    fronds = 13
    for f in range(fronds):
        a = f / fronds * TAU * 2.4 + rng.uniform(-0.15, 0.15)
        rise = lerp(1.15, 0.55, (f % 5) / 4) * rng.uniform(0.92, 1.08)
        out = lerp(0.35, 0.72, (f % 5) / 4) * rng.uniform(0.9, 1.1)
        d = Vector((math.sin(a), 0, math.cos(a)))

        def spine(t):
            return Vector((0, 0.33, 0)) + d * (0.03 + out * t ** 1.5) + Vector((0, rise * (1.45 * t - 0.62 * t * t * t), 0))
        m.tube('stem', [spine(t) for t in (0, 0.25, 0.5, 0.75, 1)], 0.0095, seg=4, per=2, r1=0.003)
        n = 11 if m.q > 0.8 else 6
        for i in range(n):
            t = lerp(0.3, 1.0, i / (n - 1))
            p = spine(t)
            tan = (spine(min(1.0, t + 0.02)) - spine(t - 0.02)).normalized()
            side = tan.cross(Vector((0, 1, 0))).normalized()
            up = side.cross(tan).normalized()
            long = 0.3 * math.sin(math.pi * lerp(0.28, 0.93, i / (n - 1))) + 0.05
            for s in (-1, 1):
                go = (side * s + tan * 0.75 + up * 0.12).normalized()
                wide = (tan - go * tan.dot(go)).normalized() * (0.021 if m.q > 0.8 else 0.036)

                def leaf(u, v, p=p, go=go, wide=wide, long=long):
                    w = math.sin(math.pi * min(1, 0.12 + v * 0.88)) ** 0.7
                    return p + go * long * v + wide * (u - 0.5) * 2 * w - Vector((0, 1, 0)) * 0.42 * long * v * v
                m.grid('leaf', leaf, 1, 3 if m.q > 0.8 else 2, double=True, exact=True)


def coat_stand(m):
    m.lathe('wood', [(0.03, 0.1), (0.036, 0.14), (0.026, 0.2), (0.022, 0.6), (0.032, 0.63), (0.032, 0.66), (0.021, 0.7), (0.019, 1.45), (0.03, 1.49), (0.03, 1.52), (0.018, 1.56), (0.017, 1.78), (0.03, 1.8),
                     (0.036, 1.83), (0.026, 1.865), (0, 1.875)], 14)
    ring = [(math.sin(a) * 0.15, 0.55, math.cos(a) * 0.15) for a in [k / 16 * TAU for k in range(16)]]
    m.tube('wood', ring, 0.0095, seg=6, per=1, closed=True)
    for k in range(4):
        m.moved(ry=k / 4 * TAU + 0.4)
        m.tube('wood', [(0, 0.2, 0.01), (0, 0.17, 0.12), (0, 0.06, 0.22), (0, 0.014, 0.3)], 0.017, seg=8, per=4)
        m.tube('wood', [(0, 0.55, 0.0), (0, 0.55, 0.15)], 0.008, seg=6, per=1)
        m.tube('wood', [(0, 1.5, 0.015), (0, 1.56, 0.1), (0, 1.68, 0.15), (0, 1.76, 0.2), (0, 1.755, 0.25)], 0.012, seg=8, per=4)
        m.lathe('wood', [(0, -0.018), (0.014, -0.012), (0.018, 0), (0.014, 0.012), (0, 0.018)], 8, at=(0, 1.755, 0.255))
        m.tube('wood', [(0, 1.4, 0.015), (0, 1.36, 0.08), (0, 1.38, 0.14), (0, 1.43, 0.16)], 0.01, seg=6, per=3)
    m.moved()


def globe_lamp(m):
    """A hanging globe light; the origin is at the ceiling and the globe's middle hangs 1 below it."""
    m.lathe('metal', [(0, 0), (0.09, 0), (0.092, -0.012), (0.07, -0.022), (0.03, -0.045), (0.014, -0.06), (0.009, -0.08), (0.009, -0.6), (0.02, -0.615), (0.02, -0.635), (0.009, -0.65), (0.009, -0.7), (0.03, -0.72),
                      (0.085, -0.735), (0.092, -0.75), (0.092, -0.775), (0.08, -0.78)], 18)
    m.lathe('globe', [(math.sin(a) * 0.255, -0.998 + math.cos(a) * 0.255) for a in [0.3 + (math.pi - 0.3) * k / 12 for k in range(13)]], 24)
    m.lathe('metal', [(0.018, -1.248), (0.022, -1.256), (0.014, -1.27), (0, -1.278)], 8)


def build():
    both('chair_bistro', chair_bistro)
    both('table_bistro', table_bistro, reach=0.3)
    both('stool_bar', stool_bar, reach=0.25, dark=0.6)
    both('banquette', banquette, reach=0.35)
    both('bar_front', bar_front, reach=0.3)
    for i, seed in enumerate((11, 12)):
        both(f'backbar_{"ab"[i]}', backbar(seed), far=0.42, floor=False, reach=0.22, dark=0.3, edge=0.05, rays=32)
    both('cup', cup, reach=0.05)
    both('wine', wine, reach=0.08)
    both('palm_pot', palm_pot, reach=0.35, dark=0.4, edge=0)
    both('coat_stand', coat_stand, reach=0.2)
    both('globe_lamp', globe_lamp, floor=False, reach=0.12)
