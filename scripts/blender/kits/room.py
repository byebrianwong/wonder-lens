"""Things for a lived-in bedroom: a bookcase, a television set on a stand, a quilt, a glazed window leaf, a curtain pole."""
import math
import random

from mathutils import Euler, Vector

from kit import TAU, both, lerp

BOOKS = ('book1', 'book2', 'book3', 'book4')


def bookcase(m):
    """An open bookcase 1.2 wide and 1.95 high, full of books with a few ornaments. Faces +z, its back at z = -0.16."""
    rng = random.Random(41)
    w, h, d = 1.2, 1.95, 0.32
    m.box('wood', (w, 0.1, d), (0, 0.05, 0), 0.008, 2, cuts=(5, 1, 2))
    m.box('back', (w - 0.04, h - 0.12, 0.012), (0, h / 2, -d / 2 + 0.01), 0, 1, cuts=(5, 7, 1))
    for s in (-1, 1):
        m.box('wood', (0.035, h - 0.1, d), (s * (w / 2 - 0.018), h / 2, 0), 0.006, 2, cuts=(1, 7, 2))
        m.box('trim', (0.05, h - 0.2, 0.02), (s * (w / 2 - 0.03), h / 2, d / 2), 0.007, 2, cuts=(1, 5, 1))
    m.box('wood', (w + 0.04, 0.05, d + 0.03), (0, h - 0.06, 0.01), 0.012, 3, cuts=(5, 1, 2))
    m.box('trim', (w + 0.09, 0.03, d + 0.06), (0, h - 0.015, 0.01), 0.012, 3, cuts=(5, 1, 2))
    shelves = [0.1, 0.47, 0.82, 1.15, 1.48]
    for i, y in enumerate(shelves):
        if i:
            m.box('wood', (w - 0.06, 0.022, d - 0.03), (0, y - 0.011, 0), 0.004, 1, cuts=(6, 1, 2))
        room = (shelves + [h - 0.09])[i + 1] - y - 0.03
        x, end = -w / 2 + 0.045, w / 2 - 0.045
        gap = rng.uniform(-0.25, 0.3)  # a break in the row for an ornament or a pile
        done = False
        while x < end - 0.02:
            if not done and x > gap:
                done = True
                if i % 2:
                    for k in range(4):  # a few books lying flat
                        m.box(BOOKS[(i + k) % 4], (rng.uniform(0.17, 0.2), 0.03, 0.15), (x + 0.11, y + 0.016 + k * 0.031, 0.01), 0.004, 1, rot=Euler((0, rng.uniform(-0.15, 0.15), 0)))
                else:  # a jar
                    m.lathe('jar', [(0, 0), (0.04, 0), (0.065, 0.05), (0.06, 0.11), (0.03, 0.15), (0.035, 0.17), (0.025, 0.17), (0.02, 0.15)], 18, at=(x + 0.1, y, 0.02))
                x += 0.23
                continue
            t = rng.uniform(0.018, 0.045)
            if x + t > end:
                break
            tall = min(room, rng.uniform(0.19, 0.29))
            deep = rng.uniform(0.15, 0.2)
            lean = 0
            m.box(rng.choice(BOOKS), (t, tall, deep), (x + t / 2, y + tall / 2, 0.11 - deep / 2 + rng.uniform(-0.012, 0.012)), 0.004, 1, rot=Euler((0, 0, lean)))
            if t > 0.03 and m.q > 0.8:  # gilt bands on the thick ones
                for k in (0.16, 0.8):
                    m.box('gilt', (t * 0.98, 0.006, 0.004), (x + t / 2, y + tall * k, 0.112), 0, 1)
            x += t + 0.0015


def tv_set(m):
    """An old television in a wooden case on a two-door stand. The picture goes at (-0.05, 0.93, 0.315), 0.57 x 0.45."""
    for x in (-0.24, 0.24):  # the stand
        for z in (-0.17, 0.17):
            m.tube('wood', [(x, 0.14, z), (x * 1.12, 0, z * 1.15)], 0.02, seg=10, per=1, r1=0.012)
    m.box('wood', (0.62, 0.42, 0.46), (0, 0.34, 0), 0.014, 3, cuts=(3, 2, 2))
    for s in (-1, 1):
        m.box('panel', (0.27, 0.34, 0.016), (s * 0.143, 0.34, 0.232), 0.008, 2)
        m.lathe('metal', [(0, 0), (0.008, 0), (0.014, 0.014), (0, 0.022)], 12, at=(s * 0.03, 0.36, 0.24), rot=Euler((math.pi / 2, 0, 0)))
    m.box('wood', (0.7, 0.024, 0.52), (0, 0.562, 0), 0.009, 2, cuts=(3, 1, 2))
    # the case: an open frame round the screen, and a narrower back
    y, w, h = 0.915, 0.82, 0.66
    for k in (-1, 1):
        m.box('panel', (w, 0.07, 0.4), (0, y + k * (h / 2 - 0.035), 0.12), 0.022, 3, cuts=(4, 1, 2))
    m.box('panel', (0.06, h, 0.4), (-w / 2 + 0.03, y, 0.12), 0.022, 3, cuts=(1, 3, 2))
    m.box('panel', (0.16, h, 0.4), (w / 2 - 0.08, y, 0.12), 0.022, 3, cuts=(1, 3, 2))
    m.box('dark', (w - 0.08, h - 0.06, 0.3), (0, y, 0.06), 0.02, 2)
    m.box('wood', (0.6, 0.5, 0.2), (0, y, -0.17), 0.05, 3, taper=(0.9, 1))
    # a moulded surround
    sx, sy, rw, rh = -0.05, 0.93, 0.29, 0.232
    ring = []
    for k in range(32):
        a = k / 32 * TAU
        c, s = math.cos(a), math.sin(a)
        r = 1 / (abs(c) ** 7 + abs(s) ** 7) ** (1 / 7)
        ring.append((sx + c * r * rw, sy + s * r * rh, 0.318))
    m.tube('metal', ring, 0.012, seg=8, per=1, closed=True)
    for k, r in ((0.17, 0.034), (0.06, 0.034), (-0.03, 0.018), (-0.08, 0.018)):  # its knobs
        m.lathe('metal', [(0, 0), (r * 1.15, 0), (r * 1.15, 0.005), (r, 0.008), (r * 0.9, 0.028), (r * 0.6, 0.033), (0, 0.032)], 20, at=(w / 2 - 0.075, y + k, 0.32), rot=Euler((math.pi / 2, 0, 0)))
    for k in range(6):  # speaker slats
        m.box('dark', (0.09, 0.006, 0.006), (w / 2 - 0.075, y - 0.14 - k * 0.018, 0.321), 0.002, 1)
    m.lathe('dark', [(0, 0), (0.06, 0), (0.055, 0.02), (0.02, 0.032), (0, 0.034)], 18, at=(0, y + h / 2, 0.05))
    for s in (-1, 1):
        m.tube('metal', [(s * 0.02, y + h / 2 + 0.02, 0.05), (s * 0.24, y + h / 2 + 0.52, 0.03)], 0.004, seg=6, per=1)
        m.lathe('metal', [(0, -0.009), (0.009, 0), (0, 0.009)], 8, at=(s * 0.24, y + h / 2 + 0.52, 0.03))


def quilt(m):
    """A stuffed quilt for a bed 1.9 wide (x) and 1.5 long (z): stitched in squares, hanging 0.36 down three sides. The
    origin is on top of the mattress, the pillow end at -z."""
    half, back, front, drop = 0.96, -0.72, 0.8, 0.36

    def fn(u, v):
        x = lerp(-half - drop, half + drop, u)
        z = lerp(back, front + drop, v)
        ox, oz = max(0, abs(x) - half), max(0, z - front)
        out = min(1, (ox + oz) / 0.1)
        # stitched squares, puffed up between the seams
        puff = (abs(math.sin(x / 0.24 * math.pi)) * abs(math.sin((z - back) / 0.24 * math.pi))) ** 0.45 * 0.034
        wave = (math.sin(z * 9 + 1) * ox + math.sin(x * 8) * oz) * 0.16
        k = 0.05 * (1 - math.exp(-(ox + oz) * 14))
        px = math.copysign(min(abs(x), half) + (k + wave + puff * out if ox > 0 else 0), x)
        pz = min(z, front) + (k + wave + puff * out if oz > 0 else 0)
        y = 0.03 + puff * (1 - out) - max(ox, oz) + (0.02 if v < 0.02 else 0)
        return Vector((px, y, pz))
    m.grid('cloth', fn, 99, 72, flip=True)
    # the sheet turned down over its top edge
    m.box('sheet', (half * 2 + 0.1, 0.03, 0.2), (0, 0.07, back + 0.09), 0.014, 3, cuts=(10, 1, 2))
    for s in (-1, 1):
        m.box('sheet', (0.025, 0.24, 0.2), (s * (half + 0.055), -0.04, back + 0.09), 0.011, 2, cuts=(1, 3, 2))


def window_leaf(m):
    """One glazed leaf of a tall window in the game's own units, 3.4 wide and 8.4 high, hinged at x = 0 and reaching to -x."""
    w, h = 3.4, 8.4
    for x in (-0.13, -w + 0.13):
        m.box('paint', (0.26, h, 0.18), (x, h / 2, 0), 0.03, 2, cuts=(1, 8, 1))
    for y, t in ((0.55, 1.1), (h - 0.13, 0.26)):
        m.box('paint', (w - 0.4, t, 0.16), (-w / 2, y, 0), 0.03, 2, cuts=(3, 1, 1))
    m.box('paint', (w - 0.9, 0.62, 0.22), (-w / 2, 0.55, 0), 0.05, 3)
    for k in range(1, 4):
        m.box('paint', (w - 0.4, 0.11, 0.13), (-w / 2, 1.1 + k * (h - 1.36) / 4, 0), 0.03, 2, cuts=(3, 1, 1))
    m.box('paint', (0.11, h - 1.3, 0.13), (-w / 2, 1.1 + (h - 1.36) / 2, 0), 0.03, 2, cuts=(1, 6, 1))
    # the long bolt and its handle
    for z in (-1, 1):
        m.tube('metal', [(-w + 0.13, 0.5, z * 0.12), (-w + 0.13, h - 0.5, z * 0.12)], 0.03, seg=8, per=1)
        m.tube('metal', [(-w + 0.13, 3.6, z * 0.12), (-w + 0.13, 3.6, z * 0.3), (-w + 0.32, 3.52, z * 0.33), (-w + 0.62, 3.5, z * 0.33)], 0.045, seg=8, per=3)


def curtain_pole(m):
    """A turned pole 9 long in the game's own units, with rings and knobs. The origin is its middle."""
    m.tube('metal', [(-4.5, 0, 0), (4.5, 0, 0)], 0.09, seg=14, per=1)
    for s in (-1, 1):
        m.lathe('metal', [(0.09, 0), (0.16, 0.03), (0.1, 0.1), (0.2, 0.22), (0.24, 0.34), (0.18, 0.48), (0.06, 0.55), (0, 0.56)], 18, at=(s * 4.5, 0, 0), rot=Euler((0, 0, -s * math.pi / 2)))
        m.tube('metal', [(s * 4.1, 0, -0.55), (s * 4.1, 0.02, -0.3), (s * 4.1, -0.02, 0)], 0.07, seg=8, per=2)
        for k in range(9):
            x = s * (1.2 + k * 0.33)
            m.tube('metal', [(x, math.cos(a) * 0.17 - 0.06, math.sin(a) * 0.17) for a in [j / 12 * TAU for j in range(12)]], 0.022, seg=5, per=1, closed=True)


def build():
    both('bookcase', bookcase, reach=0.12, dark=0.35)
    both('tv_set', tv_set, reach=0.2)
    both('quilt', quilt, floor=False, reach=0.12, dark=0.5)
    both('window_leaf', window_leaf, floor=False, reach=0.4)
    both('curtain_pole', curtain_pole, floor=False, reach=0.3)
