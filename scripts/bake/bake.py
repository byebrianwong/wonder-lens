"""
Works out a room's light in Blender and saves it as the pictures src/engine/Baked.ts loads.

    pip install bpy pillow
    node scripts/bake/dump.mjs amelie cafe -285 /tmp/cafe.json     (with `npm run dev` running)
    python scripts/bake/bake.py cafe /tmp/cafe.json

Add --samples 8 for a quick look. See README.md here.
"""
import argparse
import base64
import json
import os
import tempfile

import bpy
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'bakes'))
# These match src/engine/Baked.ts.
SIZE, LIGHT_MAX, ROOM_MAX = 1024, 6.0, 4.0

# What lights each room. The sun is the one in the world's lighting keys. The game draws lamps and the view outside
# no brighter than the screen can show, so for lighting they are multiplied up to what they stand for.
ROOMS = {
    'cafe': {
        'sun': ((0.75, 0.55, -0.2), (1.0, 0.686, 0.352), 3.3),  # towards the sun, colour (linear), strength
        # (seen or reflected, for lighting)
        'lamps': (2.4, 15.0),
        'outside': (2.0, 3.6),
        'eye': (0.0, 4.2, -297.0),  # above the floor, which is added from the dump
    },
    'bedroom': {
        'sun': ((0.05, 0.16, -1.0), (1.0, 0.323, 0.117), 2.55),
        'mute': 0.45,  # how far to grey the colours light bounces off, or red walls turn everything red
        'fill': (0.22, 0.15, 0.1),  # a little light everywhere, so the far corners can still be read
        'lamps': (2.0, 42.0),
        'outside': (1.0, 1.0),
        'sky': ((1.0, 0.5, 0.24), 6.0),  # what is seen through the window: colour, strength
        # a lamp that can be switched off gets a picture of its own: place, colour, strength (as a three.js point light)
        'lamp': ((-9.4, 23.2, -482.6), (1.0, 0.392, 0.279), 36.0),
        'eye': (0.0, 4.5, -486.0),
    },
}


def read(part, key, width):
    return np.frombuffer(base64.b64decode(part[key]), np.float32).reshape(-1, width).copy()


def solid(name, part, material, mute=0.0):
    """One mesh from a list of triangles, with its colours and light-picture coordinates."""
    pos, col = read(part, 'pos', 3), read(part, 'col', 3)
    col += (col @ np.float32([0.2126, 0.7152, 0.0722])[:, None] - col) * mute
    n = len(pos)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    me.vertices.foreach_set('co', pos.ravel())
    me.loops.add(n)
    me.loops.foreach_set('vertex_index', np.arange(n, dtype=np.int32))
    me.polygons.add(n // 3)
    me.polygons.foreach_set('loop_start', np.arange(0, n, 3, dtype=np.int32))
    c = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    c.data.foreach_set('color', np.hstack([col, np.ones((n, 1), np.float32)]).ravel())
    if part['uv']:
        me.uv_layers.new(name='light').data.foreach_set('uv', read(part, 'uv', 2).ravel())
    me.update(calc_edges=True)
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def shader(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    col = t.nodes.new('ShaderNodeVertexColor')
    col.layer_name = 'Col'
    out = t.nodes.new('ShaderNodeOutputMaterial')
    t.links.new(build(t, col.outputs['Color']), out.inputs['Surface'])
    return m


def paint(t, col):
    b = t.nodes.new('ShaderNodeBsdfDiffuse')
    t.links.new(col, b.inputs['Color'])
    return b.outputs[0]


def pixels(image):
    a = np.empty(image.size[0] * image.size[1] * 4, np.float32)
    image.pixels.foreach_get(a)
    return a.reshape(image.size[1], image.size[0], 4)[..., :3]


def save(a, top, path, quality):
    """Linear light, bottom row first, to a WebP. A little noise keeps slow gradients from banding."""
    v = np.clip(a[::-1] / top, 0, 1)
    s = np.where(v <= 0.0031308, v * 12.92, 1.055 * np.power(np.maximum(v, 1e-8), 1 / 2.4) - 0.055)
    s = s * 255 + np.random.default_rng(1).uniform(-0.5, 0.5, s.shape[:2])[..., None]
    Image.fromarray(np.clip(np.round(s), 0, 255).astype(np.uint8)).save(path, quality=quality, method=6)
    print(f'{os.path.relpath(path)}: {os.path.getsize(path) // 1024} KB, brightest {a.max():.2f} of {top}')


def denoise(scene, light):
    """Takes the grain out of the light picture with Blender's denoiser, leaving its empty pixels out."""
    lit = light.sum(-1, keepdims=True) > 0
    # spread the light into the empty pixels first, or the denoiser would soften the patches' edges towards black
    full, known = light * lit, lit.astype(np.float32)
    for _ in range(12):
        near = sum(np.roll(full, d, ax) for ax in (0, 1) for d in (-1, 1))
        count = sum(np.roll(known, d, ax) for ax in (0, 1) for d in (-1, 1))
        full = np.where(known > 0, full, near / np.maximum(count, 1))
        known = np.maximum(known, (count > 0).astype(np.float32))
    image = bpy.data.images.new('grainy', SIZE, SIZE, float_buffer=True, is_data=True)
    image.pixels.foreach_set(np.dstack([full, np.ones((SIZE, SIZE), np.float32)]).astype(np.float32).ravel())
    comp = bpy.data.scenes.new('denoise')
    comp.render.resolution_x = comp.render.resolution_y = SIZE
    comp.render.image_settings.file_format = 'OPEN_EXR'
    comp.view_settings.view_transform = 'Raw'
    comp.render.compositor_device = 'CPU'
    comp.camera = bpy.data.objects.new('none', bpy.data.cameras.new('none'))
    comp.collection.objects.link(comp.camera)
    t = comp.compositing_node_group = bpy.data.node_groups.new('denoise', 'CompositorNodeTree')
    t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    src, dn, out = t.nodes.new('CompositorNodeImage'), t.nodes.new('CompositorNodeDenoise'), t.nodes.new('NodeGroupOutput')
    src.image = image
    t.links.new(src.outputs['Image'], dn.inputs['Image'])
    t.links.new(dn.outputs['Image'], out.inputs[0])
    with tempfile.TemporaryDirectory() as d:
        comp.render.filepath = os.path.join(d, 'light.exr')
        bpy.ops.render.render(write_still=True, scene=comp.name)
        smooth = pixels(bpy.data.images.load(comp.render.filepath))
    return np.where(known > 0, smooth, 0)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('room', choices=ROOMS)
    p.add_argument('dump')
    p.add_argument('--samples', type=int, default=40)
    a = p.parse_args()
    room = ROOMS[a.room]
    os.makedirs(OUT, exist_ok=True)
    with open(a.dump) as f:
        things, lights, patches = json.load(f)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = a.samples
    scene.cycles.max_bounces = scene.cycles.diffuse_bounces = 6
    scene.cycles.sample_clamp_indirect = 6
    scene.view_settings.view_transform = 'Standard'
    scene.world = bpy.data.worlds.new('sky')
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes['Background'].inputs
    sky_colour, sky_strength = room.get('sky', ((0, 0, 0), 0))
    sky[0].default_value, sky[1].default_value = (*sky_colour, 1), 0

    glow = {}

    def shine(t, col):
        # as bright as the game draws it when looked at, brighter for what it lights
        e, path, mix = t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeLightPath'), t.nodes.new('ShaderNodeMix')
        t.links.new(col, e.inputs['Color'])
        t.links.new(path.outputs['Is Camera Ray'], mix.inputs[0])
        t.links.new(mix.outputs[0], e.inputs['Strength'])
        glow[len(glow)] = (mix.inputs[3], mix.inputs[2])
        return e.outputs[0]

    solid('things', things, shader('paint', paint), room.get('mute', 0))
    walls = solid('walls', patches, shader('walls', paint), room.get('mute', 0))
    # lamps are the small lights, painted views the big ones: tell them apart by the size of their triangles
    tri = read(lights, 'pos', 3).reshape(-1, 3, 3)
    big = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) > 20
    for name, pick, k in (('lamps', ~big, room['lamps']), ('outside', big, room['outside'])):
        part = {key: base64.b64encode(read(lights, key, 9)[pick].tobytes()).decode() for key in ('pos', 'col')}
        if not pick.any():
            continue
        solid(name, {**part, 'uv': ''}, shader(name, shine))
        for socket, value in zip(list(glow.values())[-1], k):
            socket.default_value = value
        if name == 'outside':
            bpy.data.objects[name].visible_shadow = False  # the painted view does not stand in the sun's way

    from mathutils import Vector
    to, colour, strength = room['sun']
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.color, sun.data.energy, sun.data.angle = colour, strength, 0.02
    sun.rotation_euler = Vector(to).to_track_quat('Z', 'Y').to_euler()
    scene.collection.objects.link(sun)

    # ---------- the light on every wall ----------
    m = walls.data.materials[0]
    node = m.node_tree.nodes.new('ShaderNodeTexImage')
    m.node_tree.nodes.active = node
    walls.select_set(True)
    bpy.context.view_layer.objects.active = walls

    def bake(passes):
        node.image = bpy.data.images.new('light', SIZE, SIZE, float_buffer=True, is_data=True)
        bpy.ops.object.bake(type='DIFFUSE', pass_filter=passes, margin=2, margin_type='EXTEND', use_clear=True)
        return pixels(node.image)

    emitters = [bpy.data.objects[n] for n in ('lamps', 'outside') if n in bpy.data.objects]
    lamp = None
    if 'lamp' in room:
        at, tint, power = room['lamp']
        lamp = bpy.data.objects.new('lamp', bpy.data.lights.new('lamp', 'POINT'))
        lamp.data.color, lamp.data.energy, lamp.data.shadow_soft_size = tint, power * 4 * np.pi, 0.5
        lamp.location, lamp.hide_render = at, True
        scene.collection.objects.link(lamp)
    # the sun's bounced light only (its direct light is live in the game), then everything the lamps and the sky give
    for o in emitters:
        o.hide_render = True
    light = bake({'INDIRECT'})
    for o in emitters:
        o.hide_render = False
    sun.hide_render = True
    sky[1].default_value = sky_strength
    light = light + bake({'DIRECT', 'INDIRECT'})
    if lamp:
        for o in emitters:
            o.hide_render = True
        sky[1].default_value = 0
        lamp.hide_render = False
        alone = denoise(scene, bake({'DIRECT', 'INDIRECT'}))
        save(alone * np.pi, LIGHT_MAX, os.path.join(OUT, f'{a.room}.lamp.webp'), 88)
        for o in emitters:
            o.hide_render = False
        sky[1].default_value = sky_strength
    sun.hide_render = False

    light = denoise(scene, light)
    light += np.float32(room.get('fill', (0, 0, 0))) / np.pi
    # three.js adds a light picture to the light arriving, which is pi times what a white surface sends back
    save(light * np.pi, LIGHT_MAX, os.path.join(OUT, f'{a.room}.light.webp'), 88)

    # ---------- the view all round ----------
    floor = read(patches, 'pos', 3)[:, 1].min()
    cam = bpy.data.objects.new('eye', bpy.data.cameras.new('eye'))
    cam.data.type = 'PANO'
    cam.data.panorama_type = 'EQUIRECTANGULAR'
    x, y, z = room['eye']
    cam.location = (x, y + floor, z)
    cam.rotation_euler = (0, -np.pi / 2, 0)  # three.js puts +x in the middle
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = 1024, 512
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.cycles.use_denoising = True
    with tempfile.TemporaryDirectory() as d:
        scene.render.filepath = os.path.join(d, 'room.exr')
        bpy.ops.render.render(write_still=True)
        view = pixels(bpy.data.images.load(scene.render.filepath))
    save(view, ROOM_MAX, os.path.join(OUT, f'{a.room}.room.webp'), 88)


if __name__ == '__main__':
    main()
