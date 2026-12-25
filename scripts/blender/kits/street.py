"""Street and station pieces, sized in metres."""
import math
import random

from mathutils import Euler, Vector

from kit import TAU, both, lerp


def lamp_post(m):
    """A cast-iron street lamp, 4.6 high: fluted post on a stepped foot, a ladder bar and a four-sided lantern."""
    m.lathe('iron', [(0.3, 0), (0.3, 0.05), (0.27, 0.07), (0.25, 0.2), (0.2, 0.25), (0.19, 0.3), (0.21, 0.34), (0.17, 0.42), (0.13, 0.75), (0.15, 0.79), (0.15, 0.83), (0.11, 0.88)], 16)
    m.lathe('iron', [(0.1, 0.86), (0.092, 1.05), (0.075, 2.6), (0.062, 3.45)], 24, flute=(8, 0.16))
    m.lathe('iron', [(0.06, 3.42), (0.1, 3.46), (0.1, 3.5), (0.06, 3.54), (0.05, 3.62), (0.085, 3.68), (0.05, 3.74), (0.045, 3.86), (0.12, 3.93), (0.13, 3.96)], 14)
    m.tube('iron', [(-0.34, 3.58, 0), (0.34, 3.58, 0)], 0.016, seg=8, per=1)
    for s in (-1, 1):
        m.lathe('iron', [(0, -0.03), (0.028, -0.015), (0.03, 0), (0.028, 0.015), (0, 0.03)], 8, at=(s * 0.35, 3.58, 0))
        m.tube('iron', [(s * 0.055, 3.72, 0), (s * 0.15, 3.72, 0), (s * 0.18, 3.65, 0), (s * 0.12, 3.62, 0)], 0.011, seg=6, per=3)
    # the lantern: a frame of four leaning bars round the glass, a domed lid with a finial
    lo, hi, y0, y1 = 0.13, 0.235, 3.97, 4.5
    ring = lambda r, y: [(r, y, r), (r, y, -r), (-r, y, -r), (-r, y, r)]
    m.box('iron', (lo * 2.3, 0.035, lo * 2.3), (0, y0, 0), 0.01, 1)
    for (a, b) in zip(ring(lo, y0), ring(hi, y1)):
        m.tube('iron', [a, b], 0.014, seg=5, per=1)
    m.grid('glass', lambda u, v: Vector((math.sin(round(u * 4) * TAU / 4 + TAU / 8), 0, math.cos(round(u * 4) * TAU / 4 + TAU / 8))) * (lerp(lo, hi, v) * 1.36) + Vector((0, lerp(y0 + 0.02, y1, v), 0)), 4, 1, closed_u=True, exact=True)
    m.box('iron', (hi * 2.3, 0.04, hi * 2.3), (0, y1 + 0.01, 0), 0.012, 2)
    for k in range(4):
        a = k / 4 * TAU
        m.moved(ry=a)
        m.prism('iron', [(-0.2, 0), (0.2, 0), (0.16, 0.05), (0.06, 0.06), (0, 0.1), (-0.06, 0.06), (-0.16, 0.05)], 0.02, (0, y1 + 0.02, hi + 0.01), 0.004, segs=1)
    m.moved()
    dome = [(0.27, 0), (0.25, 0.05), (0.2, 0.12), (0.12, 0.18), (0.1, 0.2), (0.1, 0.25), (0.12, 0.27), (0.06, 0.32), (0.03, 0.34), (0.03, 0.37), (0.045, 0.4), (0.02, 0.44), (0, 0.5)]
    m.lathe('iron', [(r, y1 + 0.02 + y) for r, y in dome], 16)


def bollard(m):
    m.lathe('iron', [(0.09, 0), (0.092, 0.05), (0.078, 0.07), (0.074, 0.12), (0.064, 0.15), (0.058, 0.68), (0.068, 0.7), (0.07, 0.73), (0.056, 0.75), (0.05, 0.78), (0.07, 0.81), (0.082, 0.86), (0.07, 0.915), (0.035, 0.945), (0, 0.952)], 14)


def bench_park(m):
    """A slatted park bench with curled cast-iron ends."""
    w = 1.9
    curve = [(0.27, 0.43), (0.2, 0.455), (0.12, 0.455), (0.04, 0.445), (-0.04, 0.435), (-0.12, 0.44), (-0.19, 0.48), (-0.235, 0.56), (-0.265, 0.65), (-0.29, 0.74), (-0.32, 0.83)]
    for i, (z, y) in enumerate(curve):
        a, b = curve[max(0, i - 1)], curve[min(len(curve) - 1, i + 1)]
        tilt = math.atan2(b[1] - a[1], -(b[0] - a[0]))
        m.box('wood', (w, 0.026, 0.066), (0, y + 0.018 * math.cos(tilt), z + 0.018 * math.sin(tilt)), 0.008, 1, rot=Euler((tilt, 0, 0)), cuts=(4, 1, 1))
    for x in (-0.8, 0, 0.8):
        m.tube('iron', [(x, y, z) for z, y in [(0.29, 0.41), (0.12, 0.44), (-0.05, 0.42), (-0.19, 0.465), (-0.26, 0.65), (-0.33, 0.87)]], 0.019, seg=6, per=2)
        m.tube('iron', [(x, 0.42, 0.24), (x, 0.3, 0.27), (x, 0.12, 0.23), (x, 0.02, 0.31)], 0.021, seg=6, per=3)
        m.tube('iron', [(x, 0.44, -0.16), (x, 0.3, -0.15), (x, 0.12, -0.22), (x, 0.02, -0.33)], 0.021, seg=6, per=3)
        m.tube('iron', [(x, 0.2, 0.245), (x, 0.26, 0.05), (x, 0.2, -0.17)], 0.014, seg=6, per=3)
        for z in (0.31, -0.33):
            m.box('iron', (0.06, 0.02, 0.07), (x, 0.01, z), 0.006, 1)
    for x in (-0.8, 0.8):
        scroll = [(x, 0.645, -0.25), (x, 0.665, -0.05), (x, 0.66, 0.14), (x, 0.62, 0.27), (x, 0.55, 0.27), (x, 0.54, 0.21), (x, 0.58, 0.2)]
        m.tube('iron', scroll, 0.017, seg=6, per=3)
        m.tube('iron', [(x, 0.44, 0.17), (x, 0.55, 0.16), (x, 0.655, 0.13)], 0.013, seg=6, per=2)


def crate(m):
    """A slatted wooden box, open at the top."""
    w, h, d = 0.6, 0.34, 0.42
    for y in (0.055, 0.17, 0.285):
        for s in (-1, 1):
            m.box('wood', (w, 0.095, 0.014), (0, y, s * d / 2), 0.004, 1, cuts=(3, 1, 1))
            m.box('wood', (0.014, 0.095, d), (s * w / 2, y, 0), 0.004, 1, cuts=(1, 1, 3))
    for x in (-1, 1):
        for z in (-1, 1):
            m.box('trim', (0.035, h, 0.035), (x * (w / 2 - 0.025), h / 2, z * (d / 2 - 0.025)), 0.005, 1)
    for k in range(4):
        m.box('wood', (w - 0.02, 0.012, d / 4 - 0.012), (0, 0.012, (k - 1.5) * d / 4), 0.003, 1)


def barrel(m):
    """An oak barrel with iron hoops."""
    prof = [(0.265, 0), (0.29, 0.1), (0.325, 0.28), (0.338, 0.45), (0.325, 0.62), (0.29, 0.8), (0.265, 0.9)]
    n = 18
    m.lathe('wood', [(0.25, 0.03), (0.258, 0)] + prof + [(0.25, 0.9), (0.245, 0.86)], n * 2 if m.q > 0.8 else n * 2, flute=(n, 0.02))
    m.lathe('wood', [(0.25, 0.862), (0.12, 0.862), (0, 0.862)], 18)
    for y, r in ((0.06, 0.282), (0.24, 0.322), (0.66, 0.322), (0.84, 0.282)):
        up = 1 if y < 0.45 else -1
        m.lathe('iron', [(r - 0.002, y - 0.024), (r + 0.004 - up * 0.002, y - 0.024), (r + 0.004 + up * 0.004, y + 0.024), (r - 0.002, y + 0.024)], 24)


def suitcase(m, x, y, z, w, h, d, turn=0.0, slot='leather', straps=True):
    """A case lying on its side: w along x, h deep along z, d thick."""
    base = m.at
    from mathutils import Matrix
    m.at = base @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, 'Y')
    m.box(slot, (w, d * 0.6, h), (0, d * 0.3, 0), 0.018, 2, cuts=(3, 1, 2))
    m.box(slot, (w, d * 0.4, h), (0, d * 0.8 + 0.002, 0), 0.018, 2, cuts=(3, 1, 2))
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box('trim', (0.07, d + 0.006, 0.07), (sx * (w / 2 - 0.032), d / 2, sz * (h / 2 - 0.032)), 0.016, 1)
        if straps:
            m.box('trim', (0.035, d + 0.012, h + 0.012), (sx * w * 0.24, d / 2, 0), 0.006, 1)
            m.box('metal', (0.045, 0.03, 0.01), (sx * w * 0.24, d * 0.6, h / 2 + 0.009), 0.003, 1)
    m.tube('trim', [(-0.065, d * 0.45, h / 2), (-0.055, d * 0.45, h / 2 + 0.035), (0.055, d * 0.45, h / 2 + 0.035), (0.065, d * 0.45, h / 2)], 0.009, seg=6, per=2)
    m.at = base


def luggage(m):
    """A stack of travelling cases with a hat box on top."""
    suitcase(m, 0, 0, 0, 0.86, 0.52, 0.27, 0.06, 'leather')
    suitcase(m, -0.03, 0.275, 0.01, 0.7, 0.44, 0.2, -0.12, 'cloth')
    suitcase(m, 0.04, 0.48, 0, 0.56, 0.38, 0.15, 0.2, 'leather2', straps=False)
    y = 0.635
    m.lathe('cloth', [(0.15, y), (0.155, y + 0.01), (0.155, y + 0.12)], 20, at=(-0.02, 0, 0.0))
    m.lathe('trim', [(0.156, y + 0.1), (0.165, y + 0.105), (0.165, y + 0.145), (0.15, y + 0.155), (0, y + 0.158)], 20, at=(-0.02, 0, 0))


def trolley(m):
    """A porter's trolley loaded with cases."""
    w, l = 0.8, 1.7
    for k in range(5):
        m.box('wood', (w / 5 - 0.012, 0.035, l), ((k - 2) * w / 5, 0.42, 0), 0.006, 1, cuts=(1, 1, 4))
    for s in (-1, 1):
        m.box('iron', (0.04, 0.06, l), (s * w * 0.42, 0.375, 0), 0.008, 1)
        for z in (-0.52, 0.52):
            r = 0.2 if z < 0 else 0.15
            n = 18
            m.tube('iron', [(s * (w / 2 + 0.03), r + math.sin(k / n * TAU) * (r - 0.018), z + math.cos(k / n * TAU) * (r - 0.018)) for k in range(n)], 0.018, seg=6, per=1, closed=True)
            for k in range(3):
                a = k / 3 * math.pi
                c, e = math.cos(a) * (r - 0.02), math.sin(a) * (r - 0.02)
                m.tube('iron', [(s * (w / 2 + 0.03), r - e, z - c), (s * (w / 2 + 0.03), r + e, z + c)], 0.009, seg=5, per=1)
            m.tube('iron', [(s * (w / 2 + 0.05), r, z), (0, r, z)], 0.016, seg=6, per=1)
            m.box('iron', (0.04, 0.4 - r, 0.05), (s * w * 0.38, r + (0.4 - r) / 2, z), 0.006, 1)
    rail = [(-w / 2 + 0.03, 0.42, -l / 2), (-w / 2 + 0.03, 1.02, -l / 2 - 0.05), (-w / 4, 1.12, -l / 2 - 0.06), (w / 4, 1.12, -l / 2 - 0.06), (w / 2 - 0.03, 1.02, -l / 2 - 0.05), (w / 2 - 0.03, 0.42, -l / 2)]
    m.tube('metal', rail, 0.018, seg=8, per=4)
    m.tube('metal', [(-w / 2 + 0.03, 0.75, -l / 2 - 0.025), (w / 2 - 0.03, 0.75, -l / 2 - 0.025)], 0.012, seg=6, per=1)
    suitcase(m, 0.02, 0.44, -0.42, 0.7, 0.6, 0.3, 0.05, 'leather')
    suitcase(m, -0.02, 0.44, 0.3, 0.72, 0.5, 0.24, math.pi / 2 + 0.08, 'leather2')
    suitcase(m, 0.0, 0.745, -0.4, 0.62, 0.44, 0.2, -0.1, 'cloth')
    suitcase(m, 0.03, 0.685, 0.28, 0.5, 0.36, 0.16, 0.25, 'leather', straps=False)


def tub_tree(m):
    """A clipped round bay tree in a square slatted tub."""
    w = 0.44
    for s in (-1, 1):
        for k in range(4):
            u = (k - 1.5) * w / 4
            m.box('wood', (w / 4 - 0.008, 0.4, 0.024), (u, 0.25, s * w / 2), 0.005, 1)
            m.box('wood', (0.024, 0.4, w / 4 - 0.008), (s * w / 2, 0.25, u), 0.005, 1)
        for y in (0.1, 0.4):
            m.box('trim', (w + 0.05, 0.035, 0.02), (0, y, s * (w / 2 + 0.018)), 0.005, 1)
            m.box('trim', (0.02, 0.035, w + 0.05), (s * (w / 2 + 0.018), y, 0), 0.005, 1)
        for t in (-1, 1):
            m.box('trim', (0.055, 0.5, 0.055), (s * w / 2, 0.25, t * w / 2), 0.008, 1)
            m.lathe('trim', [(0.02, 0.495), (0.032, 0.515), (0.03, 0.54), (0, 0.56)], 8, at=(s * w / 2, 0, t * w / 2))
    m.box('earth', (w - 0.02, 0.02, w - 0.02), (0, 0.42, 0), 0, 1)
    m.tube('stem', [(0, 0.42, 0), (0.012, 0.7, 0.005), (0, 1.0, 0)], 0.022, seg=7, per=2)
    leafball(m, (0, 1.32, 0), 0.4, 300 if m.q > 0.8 else 110)


def leafball(m, at, r, n):
    """A clipped ball of leaves: small pointed leaves standing off a dark core."""
    import bmesh
    c = Vector(at)
    core = bmesh.new()
    bmesh.ops.create_icosphere(core, subdivisions=2 if m.q > 0.8 else 1, radius=r * 0.86)
    bmesh.ops.translate(core, verts=core.verts, vec=c)
    m.mesh('leaf', core)
    rng = random.Random(4)
    leaves = bmesh.new()
    for i in range(n):
        y = 1 - 2 * (i + 0.5) / n
        a = i * 2.39996
        s = math.sqrt(1 - y * y)
        out = Vector((s * math.cos(a), y, s * math.sin(a)))
        side = out.orthogonal().normalized()
        spin = rng.uniform(0, TAU)
        lie = side * math.cos(spin) + out.cross(side) * math.sin(spin)
        go = (lie + out * rng.uniform(0.35, 0.9)).normalized()
        wide = go.cross(out).normalized()
        k = r * (0.34 if m.q > 0.8 else 0.55) * rng.uniform(0.8, 1.2)
        p = c + out * r * 0.86
        ring = [p, p + go * k * 0.5 + wide * k * 0.24, p + go * k, p + go * k * 0.5 - wide * k * 0.24]
        f = leaves.faces.new([leaves.verts.new(v) for v in ring])
        f.normal_update()
        if f.normal.dot(out) < 0:
            f.normal_flip()
    m.mesh('leaf', leaves)


def bucket_flowers(m):
    """A zinc bucket packed with cut flowers."""
    m.lathe('metal', [(0, 0.004), (0.1, 0), (0.104, 0.01), (0.112, 0.08), (0.116, 0.085), (0.114, 0.095), (0.128, 0.24), (0.135, 0.248), (0.133, 0.258), (0.12, 0.25), (0.115, 0.2)], 20)
    rng = random.Random(6)
    n = 26 if m.q > 0.8 else 14
    for i in range(n):
        a, k = i * 2.4, math.sqrt((i + 0.5) / n)
        tip = Vector((math.sin(a) * k * 0.19, 0.5 - k * 0.11 + rng.uniform(-0.03, 0.03), math.cos(a) * k * 0.19))
        m.tube('stem', [(tip.x * 0.4, 0.22, tip.z * 0.4), tuple(tip)], 0.004, seg=3, per=1, caps=False)
        out = (tip - Vector((0, 0.2, 0))).normalized()
        rot = out.to_track_quat('Y', 'Z').to_euler()
        m.lathe('bloom', [(0.008, -0.012), (0.03, 0.002), (0.036, 0.014), (0.026, 0.028), (0.012, 0.03), (0, 0.022)], 7, at=tuple(tip), rot=rot, flute=None)


def build():
    both('lamp_post', lamp_post, reach=0.4, dark=0.5)
    both('bollard', bollard, reach=0.25)
    both('bench_park', bench_park, reach=0.3)
    both('crate', crate, reach=0.2)
    both('barrel', barrel, reach=0.3)
    both('luggage', luggage, reach=0.2)
    both('trolley', trolley, reach=0.3)
    both('tub_tree', tub_tree, reach=0.25, dark=0.35, edge=0.04)
    both('bucket_flowers', bucket_flowers, reach=0.1, dark=0.4)
