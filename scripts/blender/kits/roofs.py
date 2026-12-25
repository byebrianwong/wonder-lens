"""Pieces for the roofs of Paris, in the game's own units (a storey is 3.3)."""
import math
import random

from mathutils import Euler, Vector

from kit import TAU, Model, both, lerp


def pot(m, x, y, z, h, r, kind):
    """A chimney pot: a plain clay one, a tall one with a crown, or a tin cowl."""
    if m.q < 0.3:
        m.tube('metal' if kind == 2 else 'pot', [(x, y, z), (x, y + h, z)], r, seg=5, per=1)
        return
    if kind == 2:
        m.lathe('metal', [(r * 0.8, 0), (r * 0.8, h), (r * 0.95, h + 0.02), (0, h + 0.03)], 10, at=(x, y, z))
        for a in (0.4, 2.5, 4.6):
            m.tube('metal', [(x + math.cos(a) * r * 0.7, y + h, z + math.sin(a) * r * 0.7), (x + math.cos(a) * r * 0.7, y + h + 0.16, z + math.sin(a) * r * 0.7)], 0.015, seg=4, per=1)
        m.lathe('metal', [(r * 1.5, h + 0.14), (r * 0.9, h + 0.24), (0, h + 0.32)], 10, at=(x, y, z))
        return
    top = [(r * 0.92, h * 0.86), (r * 1.18, h * 0.9), (r * 1.18, h), (r * 0.8, h), (r * 0.78, h * 0.8), (0, h * 0.78)]
    m.lathe('pot', [(r * 1.25, 0), (r * 1.25, h * 0.08), (r * 1.05, h * 0.12)] + ([(r * 0.9, h * 0.5), (r * 1.02, h * 0.54), (r * 0.9, h * 0.58)] if kind else []) + top, 12, at=(x, y, z))


def chimney_wall(m):
    """A long rendered stack, 4.2 along x and 0.8 deep, that stands on a party wall. Its pots reach 4.8."""
    rng = random.Random(4)
    if m.q < 0.3:
        m.box('wall', (4.2, 3.3, 0.8), (0, 1.65, 0), 0, 1)
        m.box('brick', (4.26, 0.46, 0.86), (0, 3.53, 0), 0, 1)
        m.box('cap', (4.5, 0.24, 1.08), (0, 3.88, 0), 0, 1)
        for k in range(8):
            pot(m, -1.82 + k * 0.52, 3.98, rng.uniform(-0.05, 0.05), rng.uniform(0.55, 0.82), 0.16, rng.choice([0, 0, 1, 1, 2]))
        return
    m.box('wall', (4.2, 3.3, 0.8), (0, 1.65, 0), 0.03, 1, cuts=(8, 4, 1))
    # the flues show as shallow ribs, and the top courses are bare brick
    for k in range(6):
        m.box('wall', (0.1, 3.1, 0.87), (-1.75 + k * 0.7, 1.55, 0), 0.02, 1, cuts=(1, 3, 1))
    for k in range(3):
        m.box('brick', (4.26, 0.13, 0.86), (0, 3.37 + k * 0.15, 0), 0.02, 1, cuts=(6, 1, 1))
    m.box('cap', (4.5, 0.14, 1.08), (0, 3.84, 0), 0.035, 2, cuts=(6, 1, 1))
    m.box('cap', (4.3, 0.1, 0.86), (0, 3.95, 0), 0.03, 1, cuts=(6, 1, 1))
    for k in range(8):
        x = -1.82 + k * 0.52
        pot(m, x, 3.98, rng.uniform(-0.05, 0.05), rng.uniform(0.55, 0.82), 0.16, rng.choice([0, 0, 1, 1, 2]))
    for y in (1.1, 2.6):  # iron straps
        for s in (-1, 1):
            m.box('metal', (4.24, 0.05, 0.02), (0, y, s * 0.445), 0, 1)


def chimney_small(m):
    """A square brick stack with three pots, 3.2 high in all."""
    m.box('brick', (1.7, 2.1, 0.8), (0, 1.05, 0), 0.02, 1, cuts=(3, 4, 1))
    for y in (1.95, 2.1):
        m.box('brick', (1.8 + (y - 1.95), 0.12, 0.9 + (y - 1.95)), (0, y, 0), 0.02, 1)
    m.box('cap', (2.05, 0.13, 1.12), (0, 2.24, 0), 0.03, 2)
    for k, (h, kind) in enumerate(((0.62, 0), (0.82, 1), (0.55, 2))):
        pot(m, -0.55 + k * 0.55, 2.29, 0, h, 0.17, kind)
    m.box('metal', (1.9, 0.08, 1.0), (0, 0.06, 0), 0.02, 1)  # lead at its foot


def dormer(m):
    """A dormer with a rounded zinc hood. It faces +z, 1.6 wide and 2.3 high; its back runs 1.9 into the roof."""
    w, h, spring = 1.36, 2.3, 1.55
    if m.q < 0.3:
        m.box('zinc', (w, spring, 1.8), (0, spring / 2, -0.95), 0, 1)
        m.box('frame', (w + 0.02, spring + 0.1, 0.1), (0, spring / 2, 0), 0, 1)
        m.box('glass', (w - 0.4, spring + 0.1, 0.03), (0, (spring + 0.16) / 2, 0.06), 0, 1)
        m.box('frame', (0.07, spring + 0.1, 0.03), (0, (spring + 0.16) / 2, 0.08), 0, 1)
        m.prism('zinc', [(math.cos(k / 6 * math.pi) * 0.8, spring + math.sin(k / 6 * math.pi) * 0.68) for k in range(7)], 2.1, (0, 0, -0.9), 0)
        return
    # cheeks and front frame
    for s in (-1, 1):
        m.box('zinc', (0.08, spring, 1.8), (s * (w / 2 - 0.04), spring / 2, -0.9), 0.01, 1, cuts=(1, 2, 3))
        m.box('frame', (0.2, spring, 0.18), (s * (w / 2 - 0.08), spring / 2, 0.02), 0.025, 2, cuts=(1, 3, 1))
        m.box('frame', (0.28, 0.12, 0.26), (s * (w / 2 - 0.08), spring - 0.06, 0.05), 0.03, 2)
    m.box('frame', (w + 0.24, 0.12, 0.36), (0, 0.02, 0.08), 0.03, 2, cuts=(4, 1, 1))
    # the arch: a ring of frame, the zinc hood behind it
    n = 14
    arc = [(math.cos(k / n * math.pi), math.sin(k / n * math.pi)) for k in range(n + 1)]
    ro, ri, ky = w / 2 + 0.02, w / 2 - 0.2, 0.86
    outline = [(c * ro, spring + s * ro * ky) for c, s in arc] + [(c * ri, spring + s * ri * ky) for c, s in reversed(arc)]
    m.prism('frame', outline, 0.18, (0, 0, 0.02), 0.02)
    hood = lambda r, z: (lambda u, v: Vector((math.cos(u * math.pi) * r, spring + math.sin(u * math.pi) * r * ky, lerp(z, -1.95, v))))
    m.grid('zinc', hood(w / 2 + 0.12, 0.2), 14, 5, flip=False)
    m.grid('zinc', lambda u, v: Vector((math.cos(u * math.pi) * lerp(w / 2 + 0.12, w / 2 - 0.02, v), spring + math.sin(u * math.pi) * lerp(w / 2 + 0.12, w / 2 - 0.02, v) * ky, 0.2)), 14, 1, flip=True)
    for z in (0.14, -0.55, -1.25):  # seams over the hood
        m.tube('zinc', [(c * (w / 2 + 0.13), spring + s * (w / 2 + 0.13) * ky, z) for c, s in arc], 0.03, seg=5, per=1)
    # the window
    m.box('glass', (w - 0.3, spring + 0.42, 0.03), (0, (spring + 0.42) / 2, -0.04), 0, 1)
    m.box('frame', (0.07, spring + 0.44, 0.08), (0, (spring + 0.44) / 2, 0.0), 0.012, 1)
    for y in (0.62, 1.12, spring + 0.02):
        m.box('frame', (w - 0.3, 0.055, 0.07), (0, y, 0.0), 0.01, 1)
    # a little iron rail across it
    for y in (0.22, 0.66):
        m.tube('iron', [(-w / 2 + 0.1, y, 0.22), (w / 2 - 0.1, y, 0.22)], 0.018, seg=5, per=1)
    for k in range(7):
        x = -w / 2 + 0.16 + k * (w - 0.32) / 6
        m.tube('iron', [(x, 0.08, 0.22), (x, 0.66, 0.22)], 0.011, seg=4, per=1)


def skylight(m):
    """A roof window lying in a slope: the slope's surface is y = 0, its uphill side is -z."""
    for s in (-1, 1):
        m.box('zinc', (0.1, 0.16, 1.5), (s * 0.5, 0.06, 0), 0.02, 1, cuts=(1, 1, 3))
        m.box('zinc', (1.1, 0.16, 0.1), (0, 0.06, s * 0.72), 0.02, 1, cuts=(3, 1, 1))
    m.box('glass', (0.92, 0.04, 1.36), (0, 0.09, 0), 0, 1)
    m.box('zinc', (0.05, 0.06, 1.36), (0, 0.12, 0), 0.01, 1)


def vents(m):
    """Pipes, a cowl and a flat hatch, as they gather on a flat roof."""
    for x, z, h, r in ((-0.9, 0.2, 1.1, 0.09), (-0.55, -0.15, 0.75, 0.07), (0.9, 0.1, 1.35, 0.11)):
        m.lathe('metal', [(r * 2.2, 0), (r * 1.1, 0.09), (r, 0.12), (r, h)], 10, at=(x, 0, z))
        m.lathe('metal', [(r * 1.05, h - 0.02), (r * 2.1, h + 0.04), (r * 1.2, h + 0.18), (0, h + 0.24)], 10, at=(x, 0, z))
    m.box('metal', (1.0, 0.3, 0.8), (0.1, 0.15, 0.1), 0.04, 2)
    m.box('metal', (1.1, 0.06, 0.9), (0.1, 0.33, 0.1), 0.02, 1)


def aerial(m):
    """A television aerial on a mast, 3.8 high."""
    m.tube('metal', [(0, 0, 0), (0, 3.8, 0)], 0.035, seg=5, per=1, r1=0.022)
    m.tube('metal', [(0, 3.45, -0.9), (0, 3.45, 1.0)], 0.02, seg=4, per=1)
    for k in range(8):
        w = lerp(0.62, 0.34, k / 7)
        m.tube('metal', [(-w, 3.45, -0.85 + k * 0.25), (w, 3.45, -0.85 + k * 0.25)], 0.012, seg=3, per=1)
    m.tube('metal', [(-0.7, 2.7, 0), (0.7, 2.7, 0)], 0.018, seg=4, per=1)
    for x in (-0.6, -0.2, 0.2, 0.6):
        m.tube('metal', [(x, 2.45, 0), (x, 2.95, 0)], 0.012, seg=3, per=1)


def terrace(m):
    """A roof terrace, 4.6 by 3.4: boards, an iron rail, a table with two chairs, and plants in pots."""
    rng = random.Random(9)
    for k in range(9):
        m.box('wood', (4.6, 0.07, 0.34), (0, 0.06, -1.5 + k * 0.375), 0.012, 1, cuts=(4, 1, 1))
    posts = [(-2.25, -1.6), (-2.25, 0), (-2.25, 1.65), (-0.75, 1.65), (0.75, 1.65), (2.25, 1.65), (2.25, 0), (2.25, -1.6)]
    for x, z in posts:
        m.tube('iron', [(x, 0.08, z), (x, 1.05, z)], 0.028, seg=5, per=1)
        m.lathe('iron', [(0, 0), (0.05, 0.04), (0, 0.09)], 6, at=(x, 1.04, z))
    for y in (0.3, 1.02):
        m.tube('iron', [(-2.25, y, -1.6), (-2.25, y, 1.65)], 0.02, seg=4, per=1)
        m.tube('iron', [(2.25, y, -1.6), (2.25, y, 1.65)], 0.02, seg=4, per=1)
        m.tube('iron', [(-2.25, y, 1.65), (2.25, y, 1.65)], 0.02, seg=4, per=1)
    for k in range(1, 22):
        x = -2.25 + k * 4.5 / 22
        m.tube('iron', [(x, 0.3, 1.65), (x, 1.02, 1.65)], 0.009, seg=3, per=1)
    m.lathe('paint', [(0, 0.8), (0.5, 0.8), (0.5, 0.76), (0.05, 0.74), (0.04, 0.12), (0.26, 0.08), (0, 0.08)], 18, at=(0.2, 0, 0.1))
    for x, turn in ((-0.65, 1.4), (1.05, -1.5)):
        m.moved(x, 0.08, 0.1, ry=turn)
        m.box('paint', (0.46, 0.04, 0.44), (0, 0.46, 0), 0.015, 1)
        for a in (-0.2, 0.2):
            m.tube('iron', [(a, 0, 0.2), (a, 0.46, 0.18)], 0.016, seg=4, per=1)
            m.tube('iron', [(a, 0, -0.24), (a, 0.46, -0.2), (a, 0.95, -0.26)], 0.016, seg=4, per=2)
        for y in (0.66, 0.84):
            m.box('paint', (0.44, 0.09, 0.03), (0, y, -0.235), 0.01, 1)
        m.moved()
    for x, z, s in ((-1.8, 1.2, 1.1), (-1.85, 0.4, 0.8), (1.8, 1.2, 1.2), (1.85, -0.9, 0.9), (-1.2, 1.3, 0.75)):
        m.lathe('pot', [(0, 0), (0.17 * s, 0), (0.24 * s, 0.36 * s), (0.27 * s, 0.37 * s), (0.27 * s, 0.43 * s), (0.2 * s, 0.42 * s), (0, 0.4 * s)], 12, at=(x, 0.09, z))
        for k in range(9):
            a, r, y = rng.uniform(0, TAU), rng.uniform(0, 0.22) * s, rng.uniform(0.5, 1.0) * s
            q = rng.uniform(0.1, 0.17) * s
            m.lathe('leaf' if k % 3 else 'bloom', [(0, -q), (q * 0.8, -q * 0.5), (q, 0), (q * 0.7, q * 0.6), (0, q)], 6, at=(x + math.cos(a) * r, 0.09 + y, z + math.sin(a) * r))


def car(m):
    """A small parked hatchback, 3.9 long (z) and 1.6 wide. No particular make."""
    side = [(-1.92, 0.34), (-1.95, 0.62), (-1.84, 0.84), (-0.98, 0.94), (-0.42, 1.38), (0.95, 1.42), (1.62, 0.98), (1.9, 0.9), (1.93, 0.4), (1.8, 0.28), (-1.8, 0.28)]
    m.prism('paint', side, 1.52, (0, 0, 0), 0.07, rot=Euler((0, -math.pi / 2, 0)), segs=3)
    glass = [(-0.9, 0.93), (-0.4, 1.32), (0.9, 1.35), (1.42, 0.98)]
    m.prism('glass', glass, 1.55, (0, 0, 0), 0.02, rot=Euler((0, -math.pi / 2, 0)), segs=1)
    m.grid('glass', lambda u, v: Vector((lerp(-0.62, 0.62, u), lerp(0.99, 1.36, v), lerp(0.98, 0.47, v) * -1 - 0.012)), 4, 2, flip=True)
    m.grid('glass', lambda u, v: Vector((lerp(-0.62, 0.62, u), lerp(1.03, 1.38, v), lerp(1.57, 1.04, v) + 0.02)), 4, 2)
    for z in (-1.2, 1.2):
        for s in (-1, 1):
            m.lathe('dark', [(0, 0), (0.24, 0), (0.3, 0.03), (0.3, 0.16), (0, 0.18)], 14, at=(s * 0.62, 0.3, z), rot=Euler((0, 0, -s * math.pi / 2)))
            m.lathe('metal', [(0, 0.2), (0.17, 0.19), (0.19, 0.17)], 10, at=(s * 0.62, 0.3, z), rot=Euler((0, 0, -s * math.pi / 2)))
    for z in (-1.94, 1.93):
        m.box('dark', (1.56, 0.16, 0.12), (0, 0.42, z), 0.04, 2)
    for s in (-1, 1):
        m.box('metal', (0.3, 0.15, 0.06), (s * 0.55, 0.68, -1.92), 0.03, 2)


def levels(name, make, **finish):
    """Full, simpler, and plain blocks for the far side of the city."""
    for i, q in enumerate((1.0, 0.42, 0.2)):
        m = Model(name if i == 0 else f'{name}@{i}', q)
        make(m)
        m.finish(**finish)


def build():
    levels('chimney_wall', chimney_wall, floor=False, reach=0.5, dark=0.5)
    both('chimney_small', chimney_small, floor=False, reach=0.4, dark=0.5, far=0.2)
    levels('dormer', dormer, floor=False, reach=0.4, dark=0.45)
    both('skylight', skylight, floor=False, reach=0.2)
    both('roof_vents', vents, reach=0.3)
    both('aerial', aerial, floor=False, reach=0.05)
    both('terrace', terrace, reach=0.4)
    both('car', car, reach=0.6, dark=0.3)
