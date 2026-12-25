"""
Helpers for sculpted, furry creatures. Like kit.py, everything here is in the game's own axes (x right, y up, +z front).

A shape is a distance function made of soft blobs (`ellipsoid`, joined by `blend`). `skin_of` finds its surface along rays
from inside it, so the mesh has even rows of points to bend and to cut a mouth or windows into. `Pelt` collects surfaces
and lays tufts of fur over them: each tuft is a small curved leaf that grows along the coat, dark at its root and light at
its tip, and is lit like the body under it, so a coat shades as one soft shape.
"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from kit import NEUTRAL, TAU, hemisphere


# ----- shapes: functions from points (n, 3) to distances (n) -----
def ellipsoid(p, at, r):
    q = (p - np.array(at, float)) / np.array(r, float)
    k0 = np.linalg.norm(q, axis=1)
    k1 = np.linalg.norm(q / np.array(r, float), axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def pair(p, at, r):
    """The same blob on both sides of x = 0."""
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    return ellipsoid(q, at, r)


def capsule(p, a, b, r0, r1=None):
    a, b = np.array(a, float), np.array(b, float)
    t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * (b - a), axis=1) - (r0 + ((r1 if r1 is not None else r0) - r0) * t)


def blend(k, first, *rest):
    """Union with soft joints about `k` wide."""
    d = first
    for e in rest:
        h = np.clip(0.5 + 0.5 * (d - e) / k, 0, 1)
        d = d * (1 - h) + e * h - k * h * (1 - h)
    return d


def carve(k, d, *cuts):
    """Take blobs away, with soft edges."""
    for e in cuts:
        h = np.clip(0.5 - 0.5 * (d + e) / k, 0, 1)
        d = d * (1 - h) - e * h + k * h * (1 - h)
    return d


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def surface(sdf, origins, dirs, far):
    """The outermost point of the shape along each ray."""
    ts = np.linspace(0, far, 72)
    inside = np.stack([sdf(origins + dirs * t) < 0 for t in ts])
    last = len(ts) - 1 - np.argmax(inside[::-1], axis=0)
    lo, hi = ts[last], ts[np.minimum(last + 1, len(ts) - 1)]
    for _ in range(14):
        mid = (lo + hi) / 2
        in_ = sdf(origins + dirs * mid[:, None]) < 0
        lo, hi = np.where(in_, mid, lo), np.where(in_, hi, mid)
    return origins + dirs * lo[:, None]


def ball_rays(nu, nv, at=(0, 0, 0), axis='y', stretch=0.0):
    """Rays in rows from pole to pole. `stretch` pulls the two halves apart along the axis, for long bodies."""
    v = np.linspace(0, 1, nv + 1)
    if stretch:
        # even steps over the two round ends and the straight middle
        cap = math.pi / 2
        s = v * (2 * cap + stretch * 2)
        polar = np.where(s < cap, s, np.where(s > cap + 2 * stretch, s - 2 * stretch, cap))
        along = np.where(s < cap, stretch, np.where(s > cap + 2 * stretch, -stretch, stretch - (s - cap)))
    else:
        polar, along = v * math.pi, np.zeros(nv + 1)
    a = np.arange(nu) / nu * TAU
    A, P = np.meshgrid(a, polar)
    S = np.meshgrid(a, along)[1]
    x, up, z = np.sin(P) * np.sin(A), np.cos(P), np.sin(P) * np.cos(A)
    d = np.stack([x, up, z] if axis == 'y' else [x, -z, up], -1).reshape(-1, 3)
    o = np.zeros_like(d)
    o[:, 1 if axis == 'y' else 2] = S.reshape(-1)
    return o + np.array(at, float), d


def rows_faces(nu, nv):
    j, i = np.meshgrid(np.arange(nv), np.arange(nu), indexing='ij')
    a, b = j * nu + i, j * nu + (i + 1) % nu
    return np.stack([a, a + nu, b + nu, b], -1).reshape(-1, 4)


def decimate(v, f, faces):
    """Fewer triangles where the surface is flat. Returns points and triangles."""
    me = bpy.data.meshes.new('d')
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new('d', me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    weld = ob.modifiers.new('w', 'WELD')
    weld.merge_threshold = 1e-5
    dec = ob.modifiers.new('d', 'DECIMATE')
    dec.ratio = min(1, faces / (len(f) * 2))
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    ev.calc_loop_triangles()
    vv = np.array([p.co[:] for p in ev.vertices])
    ff = np.array([t.vertices[:] for t in ev.loop_triangles])
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return vv, ff


def normals_of(v, f):
    n = np.zeros_like(v)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    fn = np.cross(b - a, c - a)
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    return unit(n)


class Pelt:
    """Surfaces and fur for one model, as plain arrays, joined into one object by `finish`."""

    def __init__(self, name, seed=1):
        self.name = name
        self.rng = np.random.default_rng(seed)
        self.v, self.n, self.g, self.f, self.slot, self.slots = [], [], [], [], [], []
        self.count = 0
        self.solid = []  # (points, triangles) that darken what is near them

    def _slot(self, name):
        if name not in self.slots:
            self.slots.append(name)
        return self.slots.index(name)

    def put(self, v, f, slots, n=None, grey=None, solid=True):
        """Add triangles. `slots` is one name or one for each triangle; `grey` is a shade for each point (1 = plain)."""
        v, f = np.asarray(v, float), np.asarray(f, int)
        if f.shape[1] == 4:
            f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
            if not isinstance(slots, str):
                slots = np.concatenate([slots, slots])
        self.v.append(v)
        self.n.append(normals_of(v, f) if n is None else n)
        self.g.append(np.ones(len(v)) if grey is None else np.asarray(grey, float))
        self.f.append(f + self.count)
        self.slot.append(np.full(len(f), self._slot(slots)) if isinstance(slots, str) else np.array([self._slot(s) for s in slots]))
        self.count += len(v)
        if solid:
            self.solid.append((v, f))

    # ----- simple solid pieces -----
    def ball(self, slot, at, r, nu=14, nv=9, turn=None, grey=1.0, solid=True):
        _, d = ball_rays(nu, nv)
        v, n = d * np.array(r), unit(d / np.array(r))
        if turn is not None:
            v, n = v @ np.array(turn.to_matrix()).T, n @ np.array(turn.to_matrix()).T
        self.put(v + np.array(at, float), rows_faces(nu, nv), slot, n, np.full(len(v), grey), solid)

    def tube(self, slot, pts, r, seg=6, solid=False):
        """A tube through the points; `r` is one radius or one for each point."""
        p = np.asarray(pts, float)
        r = np.broadcast_to(np.asarray(r, float), (len(p),))
        t = unit(np.gradient(p, axis=0))
        side = unit(np.cross(t[0], [0, 1, 0] if abs(t[0][1]) < 0.9 else [0, 0, 1]))
        v, n = [], []
        for i in range(len(p)):
            side = unit(side - t[i] * (side @ t[i]))
            up = np.cross(t[i], side)
            for k in range(seg):
                d = side * math.cos(k / seg * TAU) + up * math.sin(k / seg * TAU)
                v.append(p[i] + d * r[i])
                n.append(d)
        self.put(v, rows_faces(seg, len(p) - 1)[:, ::-1], slot, np.array(n), solid=solid)

    # ----- fur -----
    def fur(self, v, f, per_area, flow, look, keep=None, crown=0.32, jitter=0.35):
        """
        Lay tufts over a surface. For arrays of points and normals, `flow(p)` gives the way the coat runs, `look(p, rng)`
        gives (slot names, length, width, lift), and `keep(p)` says where fur grows.
        """
        rng = self.rng
        n = normals_of(v, f)
        a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        total = int(area.sum() * per_area)
        # evenly spread along the running total of area, so there are no bare patches
        pick = np.searchsorted(np.cumsum(area), (np.arange(total) + rng.random(total)) / total * area.sum())
        pick = np.minimum(pick, len(f) - 1)
        u, w = rng.random(total), rng.random(total)
        flip = u + w > 1
        u[flip], w[flip] = 1 - u[flip], 1 - w[flip]
        bary = np.stack([1 - u - w, u, w], 1)[:, :, None]
        p = (v[f[pick]] * bary).sum(1)
        nn = unit((n[f[pick]] * bary).sum(1))
        if keep is not None:
            k = keep(p)
            p, nn = p[k], nn[k]
        m = len(p)
        t = flow(p)
        t = unit(t - nn * (t * nn).sum(1, keepdims=True))
        s = np.cross(nn, t)
        turn = rng.normal(0, jitter, m)[:, None]
        t, s = t * np.cos(turn) + s * np.sin(turn), s * np.cos(turn) - t * np.sin(turn)
        slots, length, width, lift = look(p, rng)
        length = (np.broadcast_to(length, (m,)) * rng.uniform(0.75, 1.25, m))[:, None]
        width = (np.broadcast_to(width, (m,)) * rng.uniform(0.8, 1.2, m))[:, None] / 2
        lift = (np.broadcast_to(lift, (m,)) * rng.uniform(0.75, 1.25, m))[:, None]
        curl = rng.normal(0, 0.12, m)[:, None] * length
        root, tone = p - nn * width * 0.25, rng.uniform(0.92, 1.06, m)
        mid = p + t * length * 0.5 + nn * length * lift * 0.55 + s * curl * 0.4
        tip = p + t * length + nn * length * lift + s * curl
        pts = np.stack([root - s * width * 0.8, root + s * width * 0.8, mid - s * width, mid + s * width, tip], 1)
        # rounded across: each side leans outwards a little
        side = np.array([-1, 1, -1, 1, 0])[None, :, None] * crown
        nrm = unit(nn[:, None, :] + s[:, None, :] * side + t[:, None, :] * np.array([-0.1, -0.1, 0, 0, 0.15])[None, :, None])
        grey = np.array([0.7, 0.7, 0.96, 0.96, 1.14])[None, :] * tone[:, None]
        tri = np.array([[0, 2, 3], [0, 3, 1], [2, 4, 3]])
        # wind them so they face out
        test = np.cross(pts[0, 2] - pts[0, 0], pts[0, 3] - pts[0, 0]) @ nn[0] if m else 1
        if test < 0:
            tri = tri[:, ::-1]
        faces = (np.arange(m)[:, None, None] * 5 + tri[None]).reshape(-1, 3)
        self.put(pts.reshape(-1, 3), faces, np.repeat(np.asarray(slots), 3), nrm.reshape(-1, 3), grey.reshape(-1), solid=False)

    # ----- finishing -----
    def finish(self, reach=0.5, dark=0.45, rays=24, floor=False):
        """Bake soft shadow from the solid parts, and make the object, with a material for each slot."""
        v, n, g = np.concatenate(self.v), np.concatenate(self.n), np.concatenate(self.g)
        f, slot = np.concatenate(self.f), np.concatenate(self.slot)
        sv, sf, at = [], [], 0
        for a, b in self.solid:
            sv.append(a)
            sf.append(b + at)
            at += len(a)
        tree = BVHTree.FromPolygons(np.concatenate(sv).tolist(), np.concatenate(sf).tolist())
        dirs = hemisphere(rays)
        # points that share a place and a direction (the five of a tuft are close) are worked out once
        key = np.round(np.concatenate([v / (reach * 0.12), n * 3], 1)).astype(int)
        uniq, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
        lit = np.ones(len(uniq))
        for i, k in enumerate(first):
            nv = Vector(n[k])
            side = nv.orthogonal().normalized()
            other = nv.cross(side)
            start = Vector(v[k]) + nv * reach * 0.05
            got = 0.0
            for d in dirs:
                w = side * d.x + other * d.y + nv * d.z
                hit, hn, _, dist = tree.ray_cast(start, w, reach)
                # (from under the skin a ray meets the back of it: that is not shadow)
                if hit is not None and hn.dot(w) < 0:
                    got += 1 - dist / reach
            lit[i] = 1 - got / rays
        g = np.clip(g * (dark + (1 - dark) * lit[back.reshape(-1)]) * NEUTRAL, 0, 1)
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(v.tolist(), [], f.tolist())
        for s in self.slots:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        me.polygons.foreach_set('material_index', slot.astype(np.int32))
        me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
        me.normals_split_custom_set_from_vertices(n.tolist())
        col = me.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT')
        col.data.foreach_set('color', np.stack([g, g, g, np.ones(len(g))], 1).astype(np.float32).ravel())
        me.color_attributes.active_color = col
        me.color_attributes.render_color_index = 0
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob
