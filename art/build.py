"""Regenerate all GLBs with Blender in background mode.

.tools/Blender.app/Contents/MacOS/Blender -b -t 4 --factory-startup --python-exit-code 1 -P art/build.py
Append "-- knoedel --proof /tmp/knoedel.png" to export and render one model.
Append "-- --teile" to regenerate the separate breakable versions.
"""
import argparse
import json
import struct
import sys
from pathlib import Path
from math import ceil, sqrt

import bpy
from mathutils import Vector as V

ART = Path(__file__).resolve().parent
MODELS = ART.parent / "game/models"
sys.path.insert(0, str(ART))
sys.dont_write_bytecode = True
from forms import Part
from fracture import BREAKABLE, fracture
from alps import alpen
from spring import quelle
from market import markt, muhlhaus, hausblau, hausrosa
from pond import weide, birke, schilf, seerose
from picnic import knoedel
from orchard import kirsche, tanne
from village import haus, backstube, scheune, glockenturm, aussicht
from towers import muehle, gelee, besen, brause, ausbau
from characters import laeufer, sieb, segler, sahne, tante, spieler
from harvest import ernte, bowlingei
from woodland import hase, goldhase, reh, waschbaer
from river import baer, fisch
from raiders import maulwurf, holzfaeller, schleim, tropf, ballon, riese, gepaeck
from specials import bienenstock, eis, chili, box, ventilator, banane
from picnic import laufhund
from fair import schatz
from clearing import biber, damm, pilze, kuerbis, zaun, pulverfass, vogelhaus, laterne

BUILDERS = (knoedel, laeufer, sieb, segler, sahne, tante, spieler, ernte, bowlingei,
            muehle, gelee, besen, brause, ausbau, haus, backstube, scheune,
            glockenturm, aussicht, kirsche, tanne, alpen,
            weide, birke, schilf, seerose, markt, muhlhaus, hausblau, hausrosa, quelle,
            hase, goldhase, reh, waschbaer, baer, fisch,
            biber, damm, pilze, kuerbis, zaun, pulverfass, vogelhaus, laterne,
            schatz,
            laufhund,
            bienenstock, eis, chili, box, ventilator, banane,
            maulwurf, holzfaeller, schleim, tropf, ballon, riese, gepaeck)


def palette():
    material = bpy.data.materials.new("Festfarben")
    nodes = material.node_tree.nodes
    shader = nodes['Principled BSDF']
    shader.inputs['Roughness'].default_value = .64
    color = nodes.new('ShaderNodeVertexColor')
    color.layer_name = 'Color'
    material.node_tree.links.new(color.outputs['Color'], shader.inputs['Base Color'])
    return material


def export(builder):
    Part.parts.clear()
    builder()
    if Part.fracture:
        fracture(builder.__name__)
    paint = palette()
    for part in Part.parts:
        part.mesh(paint)
    bpy.context.view_layer.update()
    dest = MODELS / (builder.__name__ + ("_teile.glb" if Part.fracture else ".glb"))
    bpy.ops.export_scene.gltf(filepath=str(dest), export_format="GLB",
                              export_animations=False, export_texcoords=False, export_cameras=False)
    data = dest.read_bytes()
    size = struct.unpack_from('<I', data, 12)[0]
    gltf = json.loads(data[20:20+size])
    assert set(node["name"] for node in gltf["nodes"]) == {p.name for p in Part.parts}
    prims = [prim for mesh in gltf['meshes'] for prim in mesh['primitives']]
    assert len(prims) == len(Part.parts)
    assert all('COLOR_0' in prim['attributes'] for prim in prims)
    tris = sum(gltf['accessors'][prim['indices']]['count']//3 for prim in prims)
    coords = [(v + p.origin) for p in Part.parts for v in p.points]
    span = [max(col)-min(col) for col in zip(*coords)]
    print(f"Model {dest.name}  {len(data)/1024:.1f} KiB  {len(prims)} surfaces  {tris} tris  "
          f"W {span[0]:.2f}m  D {span[1]:.2f}m  H {span[2]:.2f}m  bottom {min(v.z for v in coords):.3f}m")
    return span


def proof(path, models, view):
    """Render a contact sheet from the actual exported GLBs."""
    scene = bpy.context.scene
    panorama = len(models)==1 and models[0][0]=='alpen'
    if not panorama:
        models = [m for m in models if m[0]!='alpen']
    rows = max(1, int(sqrt(len(models))))
    cols = ceil(len(models)/rows)
    for i, (name, span) in enumerate(models):
        bpy.ops.object.select_all(action='DESELECT')
        bpy.ops.import_scene.gltf(filepath=str(MODELS / (name + ".glb")))
        if panorama:
            break
        for o in bpy.context.selected_objects:
            if o.parent:
                continue
            scale = min(2.96/span[2], 3.39/span[0], 3.39/span[1])
            o.scale *= scale
            o.rotation_mode = 'XYZ'
            o.rotation_euler.z += view
            o.location *= scale
            if name == "fisch":  # Its origin is the centre of buoyancy.
                o.location.z += 1.25
            o.location.rotate(o.rotation_euler)
            o.location += V(((i%cols-(cols-1)/2)*4.5, ((rows-1)/2-i//cols)*8, 0))
    bpy.ops.mesh.primitive_plane_add(size=200)
    floor = bpy.data.materials.new('Studio')
    floor.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.16,.258,.193,1)
    bpy.context.object.data.materials.append(floor)
    bpy.ops.object.light_add(type='SUN')
    key = bpy.context.object
    key.rotation_euler = V((.63,.55,-1)).to_track_quat('-Z','Y').to_euler()
    key.data.energy, key.data.angle = 3.4, .22
    key.data.color = (1,.87,.695)
    bpy.ops.object.light_add(type='SUN')
    fill = bpy.context.object
    fill.rotation_euler = V((-.6,-.87,-.47)).to_track_quat('-Z','Y').to_euler()
    fill.data.energy, fill.data.angle = 2, .5
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.61,.72,1,1)
    bpy.ops.object.camera_add(location=(0,-32,19.86))
    camera = bpy.context.object
    scene.camera = camera
    camera.rotation_euler = (V((0,0,1.385))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = max(cols*4.5, rows*4.0+.5)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 5
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 900 if len(models)==1 else 492 * cols
    scene.render.resolution_y = int(scene.render.resolution_x * (rows * 4.0 + .5)/(cols*4.5))
    if panorama:
        from math import radians
        camera.data.type = 'PERSP'
        camera.data.angle = radians(96)
        camera.data.clip_end = 300
        camera.location = (0,-6,2)
        camera.rotation_euler = (radians(105),0,view)
        scene.render.resolution_x = 1600
        scene.render.resolution_y = 760
    scene.render.filepath = str(path.resolve())
    bpy.ops.render.render(write_still=True)


parser = argparse.ArgumentParser()
parser.add_argument("models", nargs="*")
parser.add_argument("--proof", type=Path)
parser.add_argument("--teile", action="store_true")
parser.add_argument("--view", type=float, default=.23)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if args.teile:
    Part.fracture = True
    BUILDERS = tuple(b for b in BUILDERS if b.__name__ in BREAKABLE)
if not set(args.models).issubset({f.__name__ for f in BUILDERS}):
    parser.error("Unknown model")
MODELS.mkdir(exist_ok=True, parents=True)
models = []
for build in BUILDERS:
    if not args.models or build.__name__ in args.models:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        models.append((build.__name__+("_teile" if args.teile else ""), export(build)))
if args.proof:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    proof(args.proof, models, args.view)
