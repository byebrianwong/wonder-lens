"""
Builds the game's model files.

    python scripts/blender/build.py [kit ...]          needs `pip install bpy`
    blender -b -P scripts/blender/build.py -- [kit ...]  or with Blender itself

Each kit (a file in kits/) becomes src/models/<kit>.kit, a gzipped .glb (`gunzip -c x.kit > x.glb` to
open one). Add --blend to save kits as .blend files too, to look at them in Blender. See README.md.
"""
import argparse
import gzip
import importlib
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'models'))


def build(kit, blend):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    importlib.import_module(f'kits.{kit}').build()
    os.makedirs(OUT, exist_ok=True)
    raw = os.path.join(OUT, f'{kit}.raw.glb')
    bpy.ops.export_scene.gltf(
        filepath=raw, export_format='GLB', export_yup=False, export_apply=False, export_animations=False, export_skins=False,
        export_morph=False, export_texcoords=False, export_normals=True, export_materials='EXPORT', export_vertex_color='ACTIVE', export_extras=False)
    for ob in sorted(bpy.data.objects, key=lambda o: o.name):
        print(f'  {ob.name:24} {sum(len(p.vertices) - 2 for p in ob.data.polygons):6} triangles  {len(ob.data.materials)} slots')
    if blend:
        # laid out in a row and stood up in Blender's own axes, for looking at
        x = 0
        for ob in bpy.data.objects:
            ob.location.x = x
            ob.rotation_euler.x = math.pi / 2
            x += ob.dimensions.x + 0.5
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, f'{kit}.blend'))
    # smaller numbers, meshopt packing, then gzip: about an eighth of the size. The gzip is ours, not the web server's,
    # because servers do not all compress .glb files.
    glb = os.path.join(OUT, f'{kit}.glb')
    out = os.path.join(OUT, f'{kit}.kit')
    subprocess.run(['npx', '--yes', '@gltf-transform/cli@4.5.1', 'meshopt', raw, glb, '--level', 'high', '--quantize-normal', '8', '--quantize-position', '12'], check=True, stdout=subprocess.DEVNULL)
    with open(glb, 'rb') as f:
        data = f.read()
    with open(out, 'wb') as f:
        f.write(gzip.compress(data, 9, mtime=0))
    print(f'{kit}: {os.path.getsize(raw) // 1024} KB, packed {os.path.getsize(out) // 1024} KB')
    os.remove(raw)
    os.remove(glb)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument('kits', nargs='*')
    p.add_argument('--blend', action='store_true')
    a = p.parse_args(args)
    every = sorted(f[:-3] for f in os.listdir(os.path.join(HERE, 'kits')) if f.endswith('.py') and not f.startswith('_'))
    for k in a.kits or every:
        build(k, a.blend)
