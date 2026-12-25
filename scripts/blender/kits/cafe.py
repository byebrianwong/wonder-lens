"""Fittings of an old cafe: a coffee machine, a display counter, tall windows, beams. Sized in metres unless it says so."""
import math

from mathutils import Euler, Vector

from kit import TAU, both


def coffee_machine(m):
    """A two-handled lever machine: a boiler lying on its side between two end plates, over a drip tray. Faces +z."""
    for s in (-1, 1):  # feet
        for z in (-0.13, 0.17):
            m.lathe('dark', [(0, 0), (0.022, 0), (0.024, 0.02), (0.014, 0.04), (0, 0.04)], 10, at=(s * 0.33, 0, z))
    m.box('body', (0.78, 0.075, 0.42), (0, 0.075, 0.03), 0.018, 3)
    m.box('metal', (0.7, 0.012, 0.2), (0, 0.118, 0.12), 0.004, 1)
    for k in range(15):  # the tray's bars
        m.box('dark', (0.008, 0.008, 0.17), (-0.315 + k * 0.045, 0.127, 0.12), 0.002, 1)
    m.box('body', (0.7, 0.24, 0.13), (0, 0.23, -0.1), 0.02, 3)
    # the boiler, with rolled bands
    side = Euler((0, 0, math.pi / 2))
    m.lathe('metal', [(0, -0.36), (0.12, -0.36), (0.135, -0.345), (0.135, -0.2), (0.142, -0.195), (0.142, -0.175), (0.135, -0.17), (0.135, 0.17), (0.142, 0.175),
                      (0.142, 0.195), (0.135, 0.2), (0.135, 0.345), (0.12, 0.36), (0, 0.36)], 36, at=(0, 0.45, -0.06), rot=side)
    for s in (-1, 1):
        m.lathe('trim', [(0, 0), (0.1, 0), (0.155, 0.006), (0.162, 0.016), (0.15, 0.026), (0.07, 0.034), (0.03, 0.05), (0, 0.054)], 32, at=(s * 0.36, 0.45, -0.06), rot=Euler((0, 0, -s * math.pi / 2)))
    # a rail on top to warm cups on
    m.box('metal', (0.62, 0.014, 0.24), (0, 0.6, -0.06), 0.005, 1)
    m.tube('trim', [(-0.3, 0.655, 0.05), (0.3, 0.655, 0.05), (0.3, 0.655, -0.17), (-0.3, 0.655, -0.17)], 0.007, seg=6, per=1, closed=True)
    for x in (-0.3, -0.1, 0.1, 0.3):
        for z in (0.05, -0.17):
            m.tube('trim', [(x, 0.6, z), (x, 0.655, z)], 0.006, seg=6, per=1)
    for x in (-0.21, -0.12, -0.03, 0.06, 0.15, 0.23):  # cups, upside down
        for z in (-0.11, -0.01):
            m.lathe('china', [(0.036, 0.608), (0.034, 0.63), (0.024, 0.654), (0.015, 0.658), (0, 0.656)], 14, at=(x, 0, z))
    for s in (-1, 1):  # the two groups: neck, head, handled filter, lever
        x = s * 0.17
        m.tube('metal', [(x, 0.4, 0.04), (x, 0.4, 0.11), (x, 0.37, 0.15)], 0.036, seg=14, per=3)
        m.lathe('metal', [(0, 0.25), (0.036, 0.25), (0.044, 0.262), (0.044, 0.3), (0.034, 0.31), (0.034, 0.44), (0.04, 0.446), (0.04, 0.462), (0.02, 0.475), (0, 0.477)], 20, at=(x, 0, 0.15))
        m.lathe('metal', [(0, 0.222), (0.03, 0.222), (0.036, 0.232), (0.036, 0.25), (0, 0.25)], 18, at=(x, 0, 0.15))
        m.tube('wood', [(x, 0.238, 0.18), (x, 0.234, 0.24), (x, 0.224, 0.31)], 0.012, seg=8, per=2, r1=0.017)
        for k in (-1, 1):
            m.tube('metal', [(x, 0.225, 0.15), (x + k * 0.014, 0.212, 0.15), (x + k * 0.016, 0.196, 0.15)], 0.005, seg=6, per=2)
        m.tube('trim', [(x, 0.46, 0.15), (x, 0.56, 0.17), (x, 0.68, 0.23)], 0.008, seg=8, per=2)
        m.lathe('wood', [(0, 0), (0.012, 0.002), (0.018, 0.04), (0.016, 0.085), (0, 0.095)], 12, at=(x, 0.67, 0.225), rot=Euler((0.46, 0, 0)))
        # steam pipe and its tap at each end
        m.tube('metal', [(s * 0.34, 0.4, 0.06), (s * 0.35, 0.38, 0.13), (s * 0.35, 0.26, 0.16), (s * 0.36, 0.17, 0.18)], 0.007, seg=8, per=4)
        m.lathe('wood', [(0, 0), (0.024, 0), (0.028, 0.012), (0.02, 0.024), (0, 0.026)], 14, at=(s * 0.33, 0.44, 0.09), rot=Euler((math.pi / 2, 0, 0)))
        m.tube('metal', [(s * 0.33, 0.44, 0.04), (s * 0.33, 0.44, 0.1)], 0.009, seg=8, per=1)
    # the pressure dial
    face = Euler((math.pi / 2, 0, 0))
    m.lathe('trim', [(0, 0), (0.05, 0), (0.054, 0.01), (0.046, 0.02), (0.043, 0.016), (0, 0.016)], 24, at=(0, 0.45, 0.07), rot=face)
    m.lathe('china', [(0.043, 0), (0, 0.001)], 24, at=(0, 0.45, 0.0875), rot=face)
    m.box('dark', (0.004, 0.032, 0.002), (0.009, 0.459, 0.09), 0, 1, rot=Euler((0, 0, -0.6)))


def cafe_window(m):
    """A shop window 15.6 wide and 5.1 high in the game's own units, seen from inside (+z): frame, three lights, a row of
    small panes along the top, and a deep sill. The origin is in the middle of its foot."""
    w, h = 7.8, 5.1
    for s in (-1, 1):
        m.box('wood', (0.26, h, 0.3), (s * (w - 0.13), h / 2, 0), 0.035, 2, cuts=(1, 5, 1))
    m.box('wood', (w * 2, 0.26, 0.3), (0, h - 0.13, 0), 0.035, 2, cuts=(12, 1, 1))
    m.box('wood', (w * 2, 0.24, 0.3), (0, 0.12, 0), 0.035, 2, cuts=(12, 1, 1))
    m.box('trim', (w * 2, 0.1, 0.62), (0, 0.02, 0.3), 0.035, 3, cuts=(12, 1, 1))
    m.box('trim', (w * 2 - 0.2, 0.12, 0.2), (0, -0.09, 0.2), 0.05, 3, cuts=(12, 1, 1))
    m.box('wood', (w * 2 - 0.5, 0.18, 0.24), (0, 3.7, 0), 0.03, 2, cuts=(12, 1, 1))
    for x in (-2.55, 2.55):
        m.box('wood', (0.2, h - 0.4, 0.24), (x, h / 2, 0), 0.03, 2, cuts=(1, 5, 1))
        m.lathe('trim', [(0, 0), (0.1, 0), (0.11, 0.04), (0.06, 0.08), (0, 0.1)], 14, at=(x, 3.7, 0.12), rot=Euler((math.pi / 2, 0, 0)))
    for k in range(1, 12):  # glazing bars between the small panes
        if k % 4:
            m.box('wood', (0.07, 1.1, 0.12), (-7.65 + k * 15.3 / 12, 4.33, 0), 0.02, 1)
    # beading round each of the big panes
    for x in (-5.12, 0, 5.12):
        for s in (-1, 1):
            m.box('trim', (0.05, 3.36, 0.07), (x + s * 2.4, 1.93, 0.1), 0.018, 1)
        for y in (0.27, 3.58):
            m.box('trim', (4.85, 0.05, 0.07), (x, y, 0.1), 0.018, 1)


def beam(m):
    """A ceiling beam 21 long (along x) with a moulded underside and a rosette in each third. Hangs from y = 0."""
    out = [(-0.3, 0), (-0.3, -0.1), (-0.25, -0.13), (-0.25, -0.34), (-0.19, -0.4), (-0.12, -0.42), (-0.12, -0.46), (0.12, -0.46), (0.12, -0.42), (0.19, -0.4), (0.25, -0.34), (0.25, -0.13), (0.3, -0.1), (0.3, 0)]
    m.moved(ry=math.pi / 2)
    m.prism('wood', out, 21, bevel=0.012)
    m.moved()
    for z in (-0.255, 0.255):
        m.tube('metal', [(-10.45, -0.235, z), (10.45, -0.235, z)], 0.022, seg=6, per=1)
    for x in (-7, 0, 7):
        m.lathe('metal', [(0, 0.03), (0.1, 0.03), (0.13, 0), (0.1, -0.03), (0.05, -0.045), (0, -0.05)], 20, at=(x, -0.47, 0))
        for k in range(8):
            a = k / 8 * TAU
            m.lathe('metal', [(0, -0.02), (0.03, 0), (0, 0.03)], 8, at=(x + math.cos(a) * 0.105, -0.48, math.sin(a) * 0.105), scale=(1, 0.8, 1))
    for s in (-1, 1):  # brackets where it meets the walls
        m.prism('wood', [(0, 0), (0.75, 0), (0.7, -0.14), (0.42, -0.26), (0.24, -0.5), (0.2, -0.78), (0, -0.84)][::s], 0.3, at=(s * 10.3, -0.44, 0), bevel=0.02, rot=Euler((0, math.pi if s > 0 else 0, 0)))


def counter_case(m):
    """A panelled counter with a glass case on top and trays of pastries inside. 1.9 wide, faces +z."""
    m.box('wood', (1.9, 0.08, 0.76), (0, 0.04, -0.02), 0.012, 2, cuts=(5, 1, 2))
    m.box('wood', (1.84, 0.72, 0.7), (0, 0.44, 0), 0.012, 2, cuts=(7, 4, 3))
    for x in (-0.6, 0, 0.6):  # sunk panels with raised middles
        for size, y in (((0.52, 0.03, 0.03), 0.74), ((0.52, 0.03, 0.03), 0.16)):
            m.box('trim', size, (x, y, 0.36), 0.01, 2)
        for s in (-1, 1):
            m.box('trim', (0.03, 0.6, 0.03), (x + s * 0.25, 0.45, 0.36), 0.01, 2)
        m.box('wood', (0.4, 0.46, 0.03), (x, 0.45, 0.355), 0.014, 2)
    m.box('top', (1.96, 0.045, 0.8), (0, 0.825, 0), 0.014, 3, cuts=(5, 1, 2))
    y0, y1, zf, zb = 0.85, 1.3, 0.34, -0.34
    for x in (-0.92, 0.92):  # brass frame
        for z in (zf, zb):
            m.box('metal', (0.022, y1 - y0, 0.022), (x, (y0 + y1) / 2, z), 0.005, 1)
        m.box('metal', (0.022, 0.022, 0.7), (x, y1, 0), 0.005, 1)
    for z in (zf, zb):
        m.box('metal', (1.862, 0.022, 0.022), (0, y1, z), 0.005, 1)
        m.box('metal', (1.862, 0.022, 0.022), (0, y0 + 0.01, z), 0.005, 1)
    m.box('glass', (1.82, 0.43, 0.006), (0, 1.075, zf), 0, 1)
    m.box('glass', (1.82, 0.006, 0.66), (0, y1, 0), 0, 1)
    for x in (-0.92, 0.92):
        m.box('glass', (0.006, 0.43, 0.66), (x, 1.075, 0), 0, 1)
    m.box('metal', (1.8, 0.01, 0.32), (0, 1.08, -0.14), 0.003, 1)
    for y, z, n in ((0.87, 0.1, 5), (1.095, -0.14, 5)):
        for k in range(n):
            x = -0.68 + k * 0.34
            m.lathe('china', [(0, 0), (0.09, 0), (0.135, 0.016), (0.138, 0.02), (0.09, 0.008), (0, 0.008)], 22, at=(x, y, z))
            if (k + (y > 1)) % 2:  # crescent rolls
                for j in range(3):
                    a = j / 3 * TAU + k
                    at = Vector((x + math.cos(a) * 0.05, y + 0.032, z + math.sin(a) * 0.05))
                    d = Vector((-math.sin(a), 0, math.cos(a)))
                    o = Vector((math.cos(a), 0, math.sin(a)))
                    m.tube('crust', [at - d * 0.05 - o * 0.018, at - d * 0.03, at + Vector((0, 0.006, 0)), at + d * 0.03, at + d * 0.05 - o * 0.018], 0.021, seg=8, per=2)
            else:  # a tart with fruit on it
                m.lathe('crust', [(0, 0.01), (0.075, 0.01), (0.092, 0.036), (0.084, 0.038), (0.078, 0.03), (0, 0.03)], 22, at=(x, y, z), flute=(22, 0.06))
                for j in range(9):
                    a = j / 8 * TAU
                    r = 0.055 if j < 8 else 0
                    m.lathe('fruit', [(0, 0), (0.016, 0.006), (0.018, 0.016), (0, 0.03)], 8, at=(x + math.cos(a) * r, y + 0.028, z + math.sin(a) * r))


def build():
    both('coffee_machine', coffee_machine, reach=0.12, dark=0.4)
    both('cafe_window', cafe_window, floor=False, reach=0.5, dark=0.5)
    both('beam', beam, floor=False, reach=0.4, dark=0.5)
    both('counter_case', counter_case, reach=0.25)
