"""
Helpers for the model scripts. Each one works in the game's own axes: x to the right, y up, z towards the viewer, in
the game's units, with the origin on the floor. A model faces +z.

A model is built from parts. Every part belongs to a slot ("wood", "seat"), and the game picks a colour or a material
per slot when it places the model, so one chair can be red in the street and green in the hall. The only shading stored
in a model is grey: how much sky each vertex sees, with worn edges a little lighter (see `shade`).
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

TAU = math.pi * 2
# vertex colours are stored between 0 and 1; this much stands for "unchanged", which leaves room for lighter edges
NEUTRAL = 0.8


def lerp(a, b, t):
    return a + (b - a) * t


def smooth_path(pts, per=6, closed=False):
    """Catmull-Rom through the points, `per` steps to a span."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    if n < 3 or per <= 1:
        return pts
    out = []
    spans = n if closed else n - 1
    for i in range(spans):
        get = (lambda k: pts[k % n]) if closed else (lambda k: pts[min(max(k, 0), n - 1)])
        a, b, c, d = get(i - 1), get(i), get(i + 1), get(i + 2)
        for s in range(per):
            t = s / per
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(pts[-1])
    return out


class Model:
    """One model at one level of detail. `q` scales the number of segments: 1 up close, less far away."""

    def __init__(self, name, q=1.0):
        self.name, self.q = name, q
        self.parts = []  # (bmesh, slot)
        self.at = Matrix.Identity(4)

    # ----- placing -----
    def moved(self, x=0, y=0, z=0, ry=0, rx=0, rz=0, s=1):
        """Set where the next parts go. Call with nothing to go back to the origin."""
        self.at = Matrix.Translation((x, y, z)) @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Scale(s, 4)
        return self

    def seg(self, n, least=4):
        return max(least, int(round(n * self.q)))

    def _add(self, bm, slot, m=None):
        if m is not None:
            bm.transform(m)
        bm.transform(self.at)
        if self.at.determinant() * (m.determinant() if m is not None else 1) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        self.parts.append((bm, slot))

    # ----- shapes -----
    def box(self, slot, size, at=(0, 0, 0), bevel=0.01, segs=2, rot=None, cuts=(1, 1, 1), taper=None):
        """A box with rounded edges. `cuts` splits its sides so baked shadow has vertices to sit on."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for axis, n in enumerate(cuts):
            n = max(1, int(round(n * self.q)))
            for k in range(1, n):
                co, no = Vector(), Vector()
                co[axis], no[axis] = k / n - 0.5, 1
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
        if taper:  # (x, z) scale at the top
            for v in bm.verts:
                k = v.co.y + 0.5
                v.co.x *= lerp(1, taper[0], k)
                v.co.z *= lerp(1, taper[1], k)
        for v in bm.verts:
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        bm.normal_update()
        s = segs if self.q >= 0.8 else 1
        if bevel and self.q > 0.3:
            edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.6]
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=s, profile=0.5, affect='EDGES', clamp_overlap=True)
        self._add(bm, slot, Matrix.Translation(at) @ (rot.to_matrix().to_4x4() if rot else Matrix.Identity(4)))

    def lathe(self, slot, profile, seg=24, at=(0, 0, 0), scale=(1, 1, 1), rot=None, soft=0, flute=None):
        """Turn a profile of (radius, height) points about the y axis. `soft` smooths it; `flute` is (count, depth)."""
        if soft:
            profile = [(max(0, p.x), p.y) for p in smooth_path([(r, y, 0) for r, y in profile], max(1, int(round(soft * self.q))))]
        n = self.seg(seg, 5)
        bm = bmesh.new()
        rings = []
        for r, y in profile:
            if r < 1e-5:
                rings.append([bm.verts.new((0, y, 0))])
                continue
            ring = []
            for i in range(n):
                a = i / n * TAU
                k = r * (1 - (flute[1] * (0.5 + 0.5 * math.cos(a * flute[0])) if flute else 0))
                ring.append(bm.verts.new((math.sin(a) * k, y, math.cos(a) * k)))
            rings.append(ring)
        for lo, hi in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                quad = [lo[i % len(lo)], lo[j % len(lo)], hi[j % len(hi)], hi[i % len(hi)]]
                uniq = list(dict.fromkeys(quad))
                if len(uniq) > 2:
                    bm.faces.new(uniq)
        # a profile that goes down again on the outside comes out inside out: turn it by its volume
        self._outward(bm)
        self._add(bm, slot, Matrix.Translation(at) @ (rot.to_matrix().to_4x4() if rot else Matrix.Identity(4)) @ Matrix.Diagonal((*scale, 1)))

    def _outward(self, bm):
        bm.normal_update()
        if sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
            bm.normal_update()

    def tube(self, slot, pts, r, seg=8, per=6, closed=False, r1=None, flat=1.0, caps=True):
        """A bent rod through the points; `r1` tapers it to its end, `flat` squashes it into a strap."""
        path = smooth_path(pts, max(1, int(round(per * self.q))), closed)
        n = self.seg(seg, 3)
        bm = bmesh.new()
        count = len(path)
        tangents = []
        for i in range(count):
            a = path[(i - 1) % count] if closed or i > 0 else path[i]
            b = path[(i + 1) % count] if closed or i < count - 1 else path[i]
            tangents.append((b - a).normalized())
        up = Vector((0, 1, 0)) if abs(tangents[0].y) < 0.9 else Vector((0, 0, 1))
        side = tangents[0].cross(up).normalized()
        rings = []
        for i, p in enumerate(path):
            t = tangents[i]
            side = (side - t * side.dot(t)).normalized()
            other = t.cross(side)
            rad = r if r1 is None else lerp(r, r1, i / (count - 1))
            rings.append([bm.verts.new(p + (side * math.cos(k / n * TAU) + other * math.sin(k / n * TAU) * flat) * rad) for k in range(n)])
        pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
        for lo, hi in pairs:
            for k in range(n):
                j = (k + 1) % n
                bm.faces.new((lo[k], lo[j], hi[j], hi[k]))
        if caps and not closed:
            bm.faces.new(list(reversed(rings[0])))
            bm.faces.new(rings[-1])
        self._add(bm, slot)

    def prism(self, slot, outline, depth, at=(0, 0, 0), bevel=0.01, rot=None, segs=2):
        """An outline in x and y, pushed out along z by `depth` (centred), with rounded edges."""
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new((x, y, -depth / 2)) for x, y in outline])
        ext = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, verts=[v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, depth))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel and self.q > 0.3:
            edges = [e for e in bm.edges if e.calc_face_angle(0) > 0.6]
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=segs if self.q >= 0.8 else 1, profile=0.5, affect='EDGES', clamp_overlap=True)
        self._add(bm, slot, Matrix.Translation(at) @ (rot.to_matrix().to_4x4() if rot else Matrix.Identity(4)))

    def grid(self, slot, fn, nu, nv, closed_u=False, double=False, exact=False, flip=False):
        """A surface: fn(u, v) gives a point, u and v from 0 to 1. It faces the side u x v points to, or the
        other with `flip`; `double` gives it a back as well."""
        if not exact:
            nu, nv = self.seg(nu, 1), self.seg(nv, 1)
        bm = bmesh.new()
        rows = [[bm.verts.new(fn(i / nu, j / nv)) for i in range(nu if closed_u else nu + 1)] for j in range(nv + 1)]
        w = len(rows[0])
        for lo, hi in zip(rows, rows[1:]):
            for i in range(nu):
                bm.faces.new((lo[i], lo[(i + 1) % w], hi[(i + 1) % w], hi[i]))
        if flip:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        if double:
            both = bmesh.ops.duplicate(bm, geom=bm.faces[:] + bm.edges[:] + bm.verts[:])
            bmesh.ops.reverse_faces(bm, faces=[g for g in both['geom'] if isinstance(g, bmesh.types.BMFace)])
        self._add(bm, slot)

    def cushion(self, slot, size, at=(0, 0, 0), crown=0.12, square=5, n=8, rot=None):
        """A stuffed cushion: a rounded box whose faces swell in the middle. `crown` is how much, as a part of its height."""
        k = self.seg(n, 3)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=2)
        for axis in range(3):
            cuts = k if axis != 1 else max(2, k // 3)
            for i in range(1, cuts):
                co, no = Vector(), Vector()
                co[axis], no[axis] = i / cuts * 2 - 1, 1
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
        for v in bm.verts:
            p = v.co
            r = (abs(p.x) ** square + abs(p.y) ** square + abs(p.z) ** square) ** (1 / square)
            big = max(abs(p.x), abs(p.y), abs(p.z))
            q = p * (big / r)
            swell = 1 + crown * 2 * (1 - q.x * q.x) * (1 - q.z * q.z)
            v.co = Vector((q.x * size[0] / 2, q.y * swell * size[1] / 2, q.z * size[2] / 2))
        self._add(bm, slot, Matrix.Translation(at) @ (rot.to_matrix().to_4x4() if rot else Matrix.Identity(4)))

    def ribbed(self, slot, pts, radius, ribs=12, depth=0.16, per=5):
        """A ribbed stalk through the points; `radius(t)` runs from its foot (0) to its tip (1)."""
        dense = smooth_path(pts, 12)
        rows = max(4, int(round(per * (len(pts) - 1) * self.q)))
        # even steps up the stalk, then closer ones over the round tip
        stops = [k / rows * 0.88 for k in range(rows + 1)] + ([0.92, 0.955, 0.98, 0.993, 1] if self.q > 0.8 else [0.94, 0.98, 1])
        path = [dense[int(t * (len(dense) - 1))].lerp(dense[min(int(t * (len(dense) - 1)) + 1, len(dense) - 1)], t * (len(dense) - 1) % 1) for t in stops]
        n = ribs * (4 if self.q > 0.8 else 2)
        bm = bmesh.new()
        rings = []
        side = None
        for i, p in enumerate(path):
            t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            side = t.orthogonal().normalized() if side is None else (side - t * side.dot(t)).normalized()
            other = t.cross(side)
            r = radius(stops[i])
            rings.append([bm.verts.new(p + (side * math.cos(k / n * TAU) + other * math.sin(k / n * TAU)) * r * (1 - depth * (0.5 - 0.5 * math.cos(k / n * TAU * ribs)))) for k in range(n)])
        for lo, hi in zip(rings, rings[1:]):
            for k in range(n):
                j = (k + 1) % n
                bm.faces.new((lo[k], lo[j], hi[j], hi[k]))
        bm.faces.new(rings[-1])
        self._add(bm, slot)

    def mesh(self, slot, bm):
        """Any bmesh made by hand."""
        self._add(bm, slot)

    # ----- finishing -----
    def finish(self, floor=True, reach=0.4, dark=0.42, edge=0.1, sharp=38, rays=48, weld=False):
        """
        Join the parts into one object with a material per slot, set its normals, and bake `shade` into its colours.
        `reach` is how far away something can still darken a surface; `dark` is the darkest shade.
        """
        joined = bmesh.new()
        slots = []
        mesh = bpy.data.meshes.new(self.name)
        for bm, slot in self.parts:
            if slot not in slots:
                slots.append(slot)
            for f in bm.faces:
                f.material_index = slots.index(slot)
                f.smooth = True
            tmp = bpy.data.meshes.new('part')
            bm.to_mesh(tmp)
            joined.from_mesh(tmp)
            bpy.data.meshes.remove(tmp)
            bm.free()
        if weld:
            bmesh.ops.remove_doubles(joined, verts=joined.verts, dist=1e-4)
        bmesh.ops.triangulate(joined, faces=[f for f in joined.faces if len(f.verts) > 4])
        joined.to_mesh(mesh)
        joined.free()
        for s in slots:
            mesh.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        ob = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        mesh.set_sharp_from_angle(angle=math.radians(sharp))
        # flat faces keep flat shading right up to their rounded edges
        wn = ob.modifiers.new('normals', 'WEIGHTED_NORMAL')
        wn.keep_sharp = True
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier=wn.name)
        shade(ob, floor=floor, reach=reach, dark=dark, edge=edge, rays=rays)
        self.object = ob
        return ob


def both(name, make, far=0.42, **finish):
    """The model close up, and a simpler one (`name@1`) for copies that are further away."""
    for i, q in enumerate((1.0, far)):
        m = Model(name if i == 0 else f'{name}@1', q)
        make(m)
        m.finish(**finish)


def hemisphere(n, seed=5):
    """Directions about +z, more of them near the pole (cosine weighted), the same every run."""
    out = []
    for i in range(n):
        u, v = (i + 0.5) / n, (i * 0.61803398875 + seed * 0.1) % 1
        r = math.sqrt(u)
        out.append(Vector((r * math.cos(v * TAU), r * math.sin(v * TAU), math.sqrt(1 - u))))
    return out


def shade(ob, floor=True, reach=0.4, dark=0.42, edge=0.1, rays=48):
    """Soft shadow and worn edges, as a grey vertex colour."""
    mesh = ob.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    dirs = hemisphere(rays)
    size = max(max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts) for i in range(3))
    eps = size * 0.0008
    value = [1.0] * len(bm.verts)
    buried = set()
    for v in bm.verts:
        n = v.normal
        side = n.orthogonal().normalized()
        other = n.cross(side)
        start = v.co + n * eps
        got, inside = 0.0, 0
        for d in dirs:
            w = side * d.x + other * d.y + n * d.z
            hit, hn, _, dist = tree.ray_cast(start, w, reach)
            if hit is not None and hn.dot(w) > 0:
                inside += 1
            k = 0.0 if hit is None else (1 - dist / reach)
            if floor and w.y < -1e-3:
                to = -start.y / w.y if start.y > 0 else 0
                if to < reach:
                    k = max(k, (1 - to / reach) * 0.8)
            got += k
        value[v.index] = 1 - got / len(dirs)
        if inside > len(dirs) * 0.4:
            buried.add(v.index)
    # a vertex sunk inside another part is never seen: give it its neighbours' shade so it does not bleed out
    for _ in range(4):
        for v in bm.verts:
            if v.index in buried:
                near = [value[e.other_vert(v).index] for e in v.link_edges if e.other_vert(v).index not in buried]
                if near:
                    value[v.index] = sum(near) / len(near)
                    buried.discard(v.index)
    out = mesh.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT')
    for v in bm.verts:
        g = dark + (1 - dark) * max(0.0, min(1.0, value[v.index])) ** 0.9
        # worn edges: lighter where the surface folds away from the viewer
        bend = 0.0
        for e in v.link_edges:
            if len(e.link_faces) == 2:
                bend += max(0.0, e.calc_face_angle_signed(0)) * min(1.0, e.calc_length() / (size * 0.02 + 1e-6))
        g *= 1 + edge * min(1.0, bend / 1.2)
        g = min(1.0, g * NEUTRAL)
        out.data[v.index].color = (g, g, g, 1)
    mesh.color_attributes.active_color = out
    mesh.color_attributes.render_color_index = 0
    bm.free()


def rock(name, seed, size, faces, lumps=1.0, flat=0.35, crease=0.5, slot='rock', floor=True, dark=0.45, ledges=0.0, snow=False):
    """
    A boulder: a dense ball pushed about by layered noise, cut by a few random planes so it has faces and edges, then
    reduced to `faces` triangles, which keeps the outline and drops the rest. With `snow`, whatever faces up is swollen a
    little and put in a `snow` slot.
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1)
    off = Vector((rng.uniform(-50, 50), rng.uniform(-50, 50), rng.uniform(-50, 50)))
    cuts = []
    for _ in range(11):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 0.8), rng.gauss(0, 1))).normalized()
        cuts.append((d, rng.uniform(0.62, 0.95)))
    for v in bm.verts:
        d = v.co.normalized()
        r = 1 + lumps * (0.34 * noise.noise(d * 1.1 + off) + 0.14 * noise.noise(d * 2.7 + off) + 0.05 * noise.noise(d * 7 + off))
        p = d * r
        for n, h in cuts:
            over = p.dot(n) - h
            if over > 0:
                p -= n * over * crease * 1.6 if crease < 0.62 else n * over
        if ledges:
            step = 0.22
            k = p.y / step
            f = k - math.floor(k)
            p.y = lerp(p.y, (math.floor(k) + min(1, max(0, (f - 0.35) / 0.3))) * step, ledges)
            p += Vector((d.x, 0, d.z)) * ledges * 0.05 * noise.noise(Vector((0, math.floor(k) * 3.1, 0)) + d * 1.5 + off)
        p += d * 0.02 * noise.noise(p * 13 + off)
        v.co = Vector((p.x * size[0], p.y * size[1], p.z * size[2]))
    low = min(v.co.y for v in bm.verts)
    cut = low + (max(v.co.y for v in bm.verts) - low) * flat
    for v in bm.verts:
        v.co.y = max(-0.06 * size[1], v.co.y - cut)
    if snow:
        # it lies thick on the tops and in the hollows, and thins out where the rock turns steep
        bm.normal_update()
        top = max(v.co.y for v in bm.verts)
        lift = [(v, v.normal.y + 0.25 * noise.noise(v.co * 5 + off)) for v in bm.verts]
        for v, up in lift:
            v.co.y += 0.09 * size[1] * min(1, max(0, (up - 0.5) / 0.3)) * min(1, v.co.y / top * 2)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    dec = ob.modifiers.new('d', 'DECIMATE')
    dec.ratio = faces / len(mesh.polygons)
    bpy.ops.object.modifier_apply(modifier='d')
    mesh.materials.append(bpy.data.materials.get(slot) or bpy.data.materials.new(slot))
    if snow:
        mesh.materials.append(bpy.data.materials.get('snow') or bpy.data.materials.new('snow'))
    for p in mesh.polygons:
        p.use_smooth = True
        if snow and p.normal.y > 0.6 and p.center.y > size[1] * 0.12:
            p.material_index = 1
    mesh.set_sharp_from_angle(angle=math.radians(34))
    shade(ob, floor=floor, reach=max(size) * 0.9, dark=dark, edge=0.16, rays=64)
    return ob
