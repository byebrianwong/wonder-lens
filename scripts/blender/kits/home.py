"""Furniture for bedrooms and sitting rooms, sized in metres."""
import math
import random

from mathutils import Euler, Vector

from kit import TAU, both, lerp


def panel(m, x, y, z, w, h, frame=0.045, slot='panel'):
    """A raised panel in a moulded frame, facing +z."""
    for dx, dy, sx, sy in ((-w / 2 + frame / 2, 0, frame, h), (w / 2 - frame / 2, 0, frame, h), (0, h / 2 - frame / 2, w - frame, frame), (0, -h / 2 + frame / 2, w - frame, frame)):
        m.box('trim', (sx, sy, 0.03), (x + dx, y + dy, z), 0.011)
    m.box(slot, (w - frame * 2.6, h - frame * 2.6, 0.034), (x, y, z), 0.024, 1, cuts=(2, 2, 1))


def moulding(m, slot, w, d, y, steps):
    """Stacked strips round three sides: each step is (height, how far it stands out)."""
    for h, out in steps:
        m.box(slot, (w + out * 2, h, d + out), (0, y + h / 2, out / 2), min(h * 0.4, 0.02), 2)
        y += h * 0.96
    return y


def knob(m, x, y, z, r=0.016):
    m.lathe('metal', [(r * 1.5, 0), (r * 1.4, r * 0.4), (r * 0.6, r * 0.7), (r * 0.6, r * 1.4), (r, r * 2), (r * 0.85, r * 2.8), (0, r * 3.1)], 10, at=(x, y, z), rot=Euler((math.pi / 2, 0, 0)))


def drop_handle(m, x, y, z, w=0.09):
    for s in (-1, 1):
        m.lathe('metal', [(0.014, 0), (0.013, 0.006), (0.006, 0.01), (0, 0.014)], 8, at=(x + s * w / 2, y, z), rot=Euler((math.pi / 2, 0, 0)))
    m.tube('metal', [(x - w / 2, y, z + 0.01), (x - w * 0.42, y - 0.03, z + 0.022), (x, y - 0.042, z + 0.026), (x + w * 0.42, y - 0.03, z + 0.022), (x + w / 2, y, z + 0.01)], 0.0055, seg=6, per=2)


def bun_feet(m, w, d, r=0.045):
    for x in (-1, 1):
        for z in (-1, 1):
            m.lathe('wood', [(r * 0.6, 0), (r, r * 0.6), (r, r * 1.2), (r * 0.7, r * 1.7), (r * 0.8, r * 2)], 12, at=(x * (w / 2 - r), 0, z * (d / 2 - r)))


def wardrobe(m):
    """A two-door wardrobe with panelled doors, a stepped cornice and a low arched top."""
    w, d = 1.6, 0.6
    bun_feet(m, w, d, 0.05)
    moulding(m, 'wood', w, d, 0.09, [(0.1, 0.03), (0.03, 0.015)])
    m.box('wood', (w, 1.76, d), (0, 1.09, 0), 0.012, 1, cuts=(4, 5, 2))
    top = moulding(m, 'wood', w, d, 1.95, [(0.03, 0.015), (0.05, 0.035), (0.04, 0.06), (0.025, 0.075)])
    arch = [(-0.78, 0), (0.78, 0)] + [(0.78 * math.cos(a), 0.02 + 0.15 * math.sin(a)) for a in [k / 12 * math.pi for k in range(13)]]
    m.prism('wood', arch, 0.05, (0, top - 0.005, d / 2 - 0.02), 0.014)
    m.lathe('trim', [(0.055, 0), (0.05, 0.012), (0.03, 0.02), (0.02, 0.034), (0, 0.04)], 12, at=(0, top + 0.08, d / 2), rot=Euler((math.pi / 2, 0, 0)), scale=(1.3, 1, 1))
    z = d / 2 + 0.006
    for s in (-1, 1):
        x = s * 0.37
        m.box('wood', (0.7, 1.66, 0.03), (x, 1.09, z), 0.008, 1)
        panel(m, x, 1.38, z + 0.016, 0.56, 0.92)
        panel(m, x, 0.57, z + 0.016, 0.56, 0.5)
        knob(m, s * 0.055, 1.05, z + 0.012)
        for y in (0.45, 1.72):
            m.lathe('metal', [(0.008, 0), (0.008, 0.07), (0.005, 0.08), (0, 0.082)], 8, at=(s * 0.725, y, z + 0.012))
        # a turned quarter column down each corner
        m.lathe('trim', [(0.028, 0.26), (0.032, 0.3), (0.022, 0.33), (0.026, 0.38), (0.026, 1.76), (0.022, 1.8), (0.032, 1.84), (0.028, 1.9)], 10, at=(s * (w / 2 - 0.012), 0, d / 2 - 0.012))
    m.tube('trim', [(0, 0.27, z + 0.018), (0, 1.91, z + 0.018)], 0.012, seg=8, per=1)


def dresser(m):
    """A chest of drawers with an oval mirror standing on it."""
    w, d = 1.35, 0.52
    bun_feet(m, w, d)
    moulding(m, 'wood', w, d, 0.08, [(0.07, 0.02), (0.02, 0.01)])
    m.box('wood', (w, 0.64, d), (0, 0.48, 0), 0.01, 1, cuts=(4, 3, 2))
    moulding(m, 'top', w, d, 0.79, [(0.018, 0.015), (0.03, 0.035)])
    z = d / 2 + 0.008
    for y, h, cols in ((0.265, 0.19, 1), (0.475, 0.19, 1), (0.685, 0.17, 2)):
        for c in range(cols):
            wide = (w - 0.12 - 0.03 * (cols - 1)) / cols
            x = (c - (cols - 1) / 2) * (wide + 0.03)
            m.box('panel', (wide, h, 0.036), (x, y, z), 0.012, 2, cuts=(3, 1, 1))
            for s in ((-1, 1) if cols == 1 else (0,)):
                drop_handle(m, x + s * wide * 0.3, y + 0.012, z + 0.018)
    # the mirror
    cy = 1.36
    oval = [(math.sin(a) * 0.4, cy + math.cos(a) * 0.47, -0.12) for a in [k / 28 * TAU for k in range(28)]]
    m.tube('metal', oval, 0.034, seg=8, per=1, closed=True)
    m.tube('metal', [(p[0] * 0.93, cy + (p[1] - cy) * 0.935, -0.1) for p in oval], 0.012, seg=6, per=1, closed=True)
    m.lathe('glass', [(0.39, 0), (0.2, 0.001), (0, 0.001)], 28, at=(0, cy, -0.115), rot=Euler((math.pi / 2, 0, 0)), scale=(1, 1, 1.17))
    m.lathe('wood', [(0.38, 0), (0, 0.0)], 20, at=(0, cy, -0.13), rot=Euler((-math.pi / 2, 0, 0)), scale=(1, 1, 1.17))
    for s in (-1, 1):
        m.lathe('wood', [(0.03, 0.835), (0.034, 0.86), (0.02, 0.89), (0.018, 1.1), (0.026, 1.13), (0.018, 1.16), (0.016, 1.42), (0.026, 1.45), (0.02, 1.49), (0, 1.5)], 10, at=(s * 0.47, 0, -0.13))
        m.tube('metal', [(s * 0.47, 1.36, -0.13), (s * 0.42, 1.36, -0.12)], 0.01, seg=6, per=1)
    m.box('wood', (1.05, 0.05, 0.09), (0, 0.86, -0.13), 0.014)


def nightstand(m):
    w = 0.52
    for x in (-1, 1):
        for z in (-1, 1):
            m.lathe('wood', [(0.012, 0), (0.017, 0.02), (0.014, 0.05), (0.022, 0.26), (0.03, 0.28), (0.03, 0.3), (0.022, 0.32), (0.026, 0.36)], 10, at=(x * (w / 2 - 0.03), 0, z * (w / 2 - 0.03)))
    m.box('wood', (w, 0.2, w), (0, 0.44, 0), 0.01, 1, cuts=(3, 1, 2))
    m.box('panel', (w - 0.1, 0.13, 0.03), (0, 0.44, w / 2 + 0.004), 0.01)
    knob(m, 0, 0.44, w / 2 + 0.018, 0.013)
    m.box('wood', (w - 0.03, 0.02, w - 0.03), (0, 0.16, 0), 0.007)
    m.box('top', (w + 0.05, 0.028, w + 0.05), (0, 0.555, 0), 0.012, 3)


def bed_iron(m):
    """An iron bedstead with a mattress and pillows: the head is at -z. Left without a cover, which each room adds."""
    w, l = 1.9, 2.5
    for z, h, dip in ((-l / 2, 1.12, 0.14), (l / 2, 0.72, 0.09)):
        for s in (-1, 1):
            m.lathe('iron', [(0.022, 0), (0.03, 0.012), (0.024, 0.04), (0.024, h)], 10, at=(s * w / 2, 0, z))
            m.lathe('metal', [(0.03, h), (0.032, h + 0.012), (0.014, h + 0.024), (0.03, h + 0.05), (0.036, h + 0.07), (0.03, h + 0.092), (0, h + 0.106)], 12, at=(s * w / 2, 0, z))
        m.tube('iron', [(-w / 2, h - 0.06, z), (-w * 0.3, h - 0.02 + dip * 0.4, z), (0, h + dip, z), (w * 0.3, h - 0.02 + dip * 0.4, z), (w / 2, h - 0.06, z)], 0.018, seg=8, per=4)
        m.tube('iron', [(-w / 2, 0.36, z), (w / 2, 0.36, z)], 0.014, seg=8, per=1)
        n = 9
        for k in range(1, n):
            x = (k / n - 0.5) * w
            y1 = h - 0.05 + dip * math.cos(x / w * math.pi) ** 2
            m.tube('iron', [(x, 0.36, z), (x, y1, z)], 0.0095, seg=6, per=1)
            m.lathe('metal', [(0.0, -0.022), (0.018, -0.012), (0.022, 0), (0.018, 0.012), (0, 0.022)], 8, at=(x, lerp(0.36, y1, 0.55), z))
    for s in (-1, 1):
        m.box('iron', (0.03, 0.08, l), (s * (w / 2 - 0.02), 0.32, 0), 0.008, 1)
    m.cushion('sheet', (w - 0.08, 0.26, l - 0.06), (0, 0.44, 0), crown=0.05, square=9, n=14)
    for s in (-1, 1):
        m.cushion('pillow', (0.76, 0.19, 0.48), (s * 0.45, 0.66, -l / 2 + 0.32), crown=0.55, square=4, n=9, rot=Euler((-0.32, s * 0.06, 0)))
    m.cushion('sheet', (1.72, 0.17, 0.2), (0, 0.62, -l / 2 + 0.14), crown=0.1, square=2.6, n=8)


def seat_with_arms(width, seats):
    """An armchair or a sofa with rolled arms and loose cushions."""
    def make(m):
        w, d = width, 0.86
        inner = w - 0.42
        for x in (-1, 1):
            for z in (-1, 1):
                m.lathe('wood', [(0.016, 0), (0.022, 0.03), (0.034, 0.08), (0.036, 0.11)], 10, at=(x * (w / 2 - 0.08), 0, z * (d / 2 - 0.08)))
        m.box('cloth', (w - 0.06, 0.2, d - 0.06), (0, 0.2, 0), 0.03, 2, cuts=(3 * seats, 1, 2))
        # the back leans a little and rolls over at the top
        m.cushion('cloth', (w - 0.12, 0.62, 0.22), (0, 0.6, -d / 2 + 0.12), crown=0.05, square=6, n=5 * seats, rot=Euler((-0.12, 0, 0)))
        for s in (-1, 1):
            x = s * (w / 2 - 0.11)
            m.box('cloth', (0.18, 0.34, d - 0.08), (x, 0.36, 0.0), 0.03, 2, cuts=(1, 2, 3))
            m.tube('cloth', [(x, 0.56, -d / 2 + 0.06), (x, 0.565, 0), (x, 0.55, d / 2 - 0.03)], 0.105, seg=14, per=2)
            m.lathe('seat', [(0.106, 0), (0.108, 0.006), (0.09, 0.012), (0.03, 0.013), (0.022, 0.022), (0, 0.026)], 16, at=(x, 0.55, d / 2 - 0.033), rot=Euler((math.pi / 2, 0, 0)))
        for i in range(seats):
            x = (i - (seats - 1) / 2) * inner / seats
            m.cushion('seat', (inner / seats - 0.012, 0.16, d - 0.22), (x, 0.385, 0.07), crown=0.22, square=7, n=8)
            m.cushion('seat', (inner / seats - 0.02, 0.46, 0.17), (x, 0.66, -d / 2 + 0.27), crown=0.02, square=5, n=7, rot=Euler((-0.2, 0, 0)))
        m.tube('trim', [(-w / 2 + 0.03, 0.115, d / 2 - 0.028), (w / 2 - 0.03, 0.115, d / 2 - 0.028)], 0.007, seg=6, per=1)
    return make


def radiator(m):
    """A cast-iron radiator with ten columns."""
    n = 10
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.078
        for z in (-0.045, 0.045):
            m.lathe('iron', [(0.012, 0.09), (0.03, 0.11), (0.034, 0.16), (0.026, 0.2), (0.026, 0.58), (0.034, 0.62), (0.03, 0.67), (0.012, 0.69)], 8, at=(x, 0, z), scale=(1.02, 1, 1.25))
        for y in (0.15, 0.63):
            m.box('iron', (0.06, 0.06, 0.12), (x, y, 0), 0.02, 1)
    for x in (-0.351, 0.351):
        for z in (-0.045, 0.045):
            m.lathe('iron', [(0.026, 0), (0.022, 0.02), (0.018, 0.09), (0.02, 0.12)], 8, at=(x, 0, z))
    for y in (0.15, 0.63):
        m.tube('iron', [(-0.41, y, 0), (0.41, y, 0)], 0.022, seg=8, per=1)
    m.tube('metal', [(0.41, 0.15, 0), (0.48, 0.15, 0), (0.49, 0.12, 0), (0.49, 0, 0)], 0.012, seg=8, per=3)
    m.lathe('metal', [(0.02, 0.15), (0.022, 0.2), (0.03, 0.22), (0.03, 0.235), (0, 0.24)], 10, at=(0.455, 0, 0))


def vase(m):
    """A round-bellied vase with a loose bunch of flowers."""
    m.lathe('vase', [(0, 0.004), (0.045, 0), (0.05, 0.01), (0.075, 0.07), (0.082, 0.12), (0.066, 0.18), (0.035, 0.22), (0.032, 0.25), (0.048, 0.275), (0.044, 0.275), (0.028, 0.25)], 20)
    rng = random.Random(9)
    n = 11
    for i in range(n):
        a = i * 2.4
        lean = 0.02 + 0.15 * math.sqrt(i / n)
        tip = Vector((math.sin(a) * lean, 0.5 - lean * 0.75 + rng.uniform(-0.02, 0.02), math.cos(a) * lean))
        m.tube('stem', [(0, 0.23, 0), (tip.x * 0.4, 0.36, tip.z * 0.4), tuple(tip)], 0.0035, seg=4, per=2)
        slot = ('bloom1', 'bloom2', 'bloom3')[i % 3]
        out = (tip - Vector((0, 0.25, 0))).normalized()
        side = out.orthogonal().normalized()
        up = out.cross(side)
        petals = 7 if m.q > 0.8 else 5
        for k in range(petals):
            b = k / petals * TAU + i
            go = side * math.cos(b) + up * math.sin(b)
            wide = side * -math.sin(b) + up * math.cos(b)

            def petal(u, v, go=go, wide=wide, tip=tip, out=out):
                r = 0.008 + 0.036 * v
                return tip + go * r + wide * (u - 0.5) * 0.036 * math.sin(math.pi * (0.2 + 0.72 * v)) + out * (0.014 * math.sin(v * 2.4))
            m.grid(slot, petal, 2, 2, double=True, exact=True)
        m.lathe('heart', [(0.013, -0.002), (0.012, 0.006), (0, 0.011)], 7, at=tuple(tip), rot=out.to_track_quat('Y', 'Z').to_euler())
        if i % 2:
            mid = Vector((tip.x * 0.45, 0.34, tip.z * 0.45))
            go = Vector((math.sin(a + 1), 0.5, math.cos(a + 1))).normalized()
            wide = go.cross(Vector((0, 1, 0))).normalized()
            m.grid('stem', lambda u, v, mid=mid, go=go, wide=wide: mid + go * 0.11 * v + wide * (u - 0.5) * 0.045 * math.sin(math.pi * min(1, v * 0.95 + 0.05)) - Vector((0, 0.05 * v * v, 0)), 2, 3, double=True, exact=True)


def table_lamp(m):
    """A turned lamp with a pleated shade."""
    m.lathe('base', [(0, 0), (0.075, 0), (0.08, 0.012), (0.07, 0.024), (0.03, 0.034), (0.022, 0.05), (0.045, 0.1), (0.052, 0.14), (0.036, 0.19), (0.016, 0.215), (0.022, 0.23), (0.014, 0.245), (0.01, 0.3)], 18)
    folds = 22
    n = folds * 2

    def shade(r0, r1, y0, y1, out):
        def fn(u, v):
            k = round(u * n)
            r = lerp(r0, r1, v) * (1.02 if k % 2 else 0.97)
            a = k / n * TAU
            return Vector((math.sin(a) * r, lerp(y0, y1, v), math.cos(a) * r)) if out else Vector((math.sin(-a) * r * 0.98, lerp(y0, y1, v), math.cos(-a) * r * 0.98))
        return fn
    m.grid('shade', shade(0.175, 0.095, 0.27, 0.47, True), n, 1, closed_u=True, exact=True)
    m.grid('lining', shade(0.175, 0.095, 0.27, 0.47, False), n, 1, closed_u=True, exact=True)
    for r, y in ((0.176, 0.27), (0.096, 0.47)):
        m.tube('trim', [(math.sin(a) * r, y, math.cos(a) * r) for a in [k / 22 * TAU for k in range(22)]], 0.005, seg=5, per=1, closed=True)


def strip(slot, outline):
    """A metre of moulding along x: its outline is drawn in z (out from the wall) and y."""
    def make(m):
        m.prism(slot, outline, 1.0, rot=Euler((0, -math.pi / 2, 0)), bevel=0)
    return make


def build():
    both('wardrobe', wardrobe, reach=0.3)
    both('dresser', dresser, reach=0.25)
    both('nightstand', nightstand, reach=0.25)
    both('bed_iron', bed_iron, reach=0.35)
    both('armchair', seat_with_arms(0.95, 1), reach=0.3)
    both('sofa', seat_with_arms(2.1, 3), reach=0.3)
    both('radiator', radiator, reach=0.15)
    both('vase', vase, reach=0.1, edge=0.03)
    both('table_lamp', table_lamp, reach=0.1)
    both('skirting', strip('wood', [(0, 0), (0.03, 0), (0.03, 0.115), (0.024, 0.125), (0.026, 0.135), (0.016, 0.15), (0.012, 0.165), (0, 0.17)]), reach=0.1)
    cove = [(0.02 + 0.09 * (1 - math.cos(a)), -0.13 + 0.09 * math.sin(a)) for a in [k / 6 * math.pi / 2 for k in range(7)]]
    both('cornice', strip('plaster', [(0, 0), (0, -0.17), (0.012, -0.17), (0.02, -0.155), (0.012, -0.14)] + cove + [(0.125, -0.036), (0.125, -0.02), (0.14, -0.015), (0.14, 0)]), floor=False, reach=0.1)
