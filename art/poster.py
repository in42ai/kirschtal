"""Render konzept/kirschtal.png, the key art, from the models the game really uses.

.tools/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P art/poster.py -- [width] [samples] [out.png]
"""
import json
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector as V

ART = Path(__file__).resolve().parent
sys.path.insert(0, str(ART))
sys.dont_write_bytecode = True
from clay import mix, noise
from forms import SURFACES, rgb

MODELS = ART.parent/"game/models"
# Poses recorded from the running game by art/cast.gd.
CAST = json.loads((ART.parent/"konzept/posen.json").read_text())
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
WIDTH = int(args[0]) if args else 2560
SAMPLES = int(args[1]) if len(args) > 1 else 220
OUT = Path(args[2]).resolve() if len(args) > 2 else ART.parent/"konzept/kirschtal.png"

# roughness, metal, sheen, light through | detail channel, tiles per metre, contrast, relief | coat, glow
# The game's version of this table is in game/paint/paint.gdshaderinc.
LOOK = {
    "cloth": (.9, 0, .5, 0, 2, 5.5, .16, .35, 0, 0), "skin": (.5, 0, .1, .1, 1, 2.2, .05, .05, .1, 0),
    "fur": (.85, 0, .7, 0, 3, 3.2, .34, .5, 0, 0), "gloss": (.14, 0, 0, .06, 1, 1, 0, 0, .8, 0),
    "steel": (.32, .8, 0, 0, 1, 1.7, .12, .06, 0, 0), "gold": (.26, .75, 0, 0, 1, 1.7, .1, .06, 0, 0),
    "leather": (.5, 0, .1, 0, 1, 3, .22, .25, .1, 0), "wood": (.68, 0, 0, 0, 0, 1.15, .42, .45, 0, 0),
    "plaster": (.95, 0, 0, 0, 1, .62, .15, .5, 0, 0), "stone": (.88, 0, 0, 0, 1, .9, .32, .7, 0, 0),
    "tile": (.7, 0, 0, 0, 1, 1.6, .24, .4, 0, 0), "leaf": (.55, 0, .1, .45, 1, 2.6, .18, .1, 0, 0),
    "enamel": (.15, 0, 0, 0, 1, 1, .03, 0, .7, 0), "straw": (.8, 0, .2, .1, 3, 2.6, .42, .4, 0, 0),
    "glass": (.06, 0, 0, .1, 1, 1, 0, 0, 1, .35), "glow": (.3, 0, 0, 0, 1, 1, 0, 0, 0, 3.),
}
HAZE = 190.
scene = bpy.context.scene
rng = np.random.default_rng(12)


# --- material ---------------------------------------------------------------

def strip(tree, column, uv):
    """A look-up by surface, four columns at a time."""
    image = bpy.data.images.new(f"look{column}", len(SURFACES), 1, float_buffer=True, alpha=True)
    image.colorspace_settings.name = 'Non-Color'
    image.alpha_mode = 'CHANNEL_PACKED'
    rows = [(LOOK[s]+(0, 0))[column:column+4] for s in SURFACES]
    image.pixels = [v for row in rows for v in row]
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image, node.interpolation = image, 'Closest'
    tree.links.new(uv, node.inputs['Vector'])
    split = tree.nodes.new('ShaderNodeSeparateColor')
    tree.links.new(node.outputs['Color'], split.inputs['Color'])
    return [*(split.outputs[c] for c in ('Red', 'Green', 'Blue')), node.outputs['Alpha']]


def paint(name, tint=None):
    material = bpy.data.materials.new(name)
    tree = material.node_tree
    link, new = tree.links.new, tree.nodes.new
    shader = tree.nodes['Principled BSDF']

    def math(op, a, b):
        node = new('ShaderNodeMath')
        node.operation = op
        for socket, value in zip(node.inputs, (a, b)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                link(value, socket)
        return node.outputs[0]
    where = new('ShaderNodeUVMap')
    where.uv_map = "Stoff"
    rough, metal, sheen, thin = strip(tree, 0, where.outputs[0])
    _, _, contrast, relief = strip(tree, 4, where.outputs[0])
    coat, glow, _, _ = strip(tree, 8, where.outputs[0])
    height = new('ShaderNodeVertexColor')
    height.layer_name = "Height"
    # The channel choice per surface is baked into the UVs: each channel has its own image.
    grain = new('ShaderNodeUVMap')
    grain.uv_map = "Detail"
    texture = new('ShaderNodeTexImage')
    texture.image = detail
    link(grain.outputs[0], texture.inputs['Vector'])
    level = texture.outputs['Color']
    color = new('ShaderNodeVertexColor')
    color.layer_name = "Color"
    lit = math('ADD', math('MULTIPLY', math('MULTIPLY', math('SUBTRACT', level, .5), 2.), contrast), 1.)
    scale = new('ShaderNodeVectorMath')
    scale.operation = 'SCALE'
    link(color.outputs['Color'], scale.inputs[0])
    link(lit, scale.inputs['Scale'])
    base = scale.outputs[0]
    if tint:
        dye = new('ShaderNodeVectorMath')
        dye.operation = 'MULTIPLY'
        link(base, dye.inputs[0])
        dye.inputs[1].default_value = rgb(tint)
        base = dye.outputs[0]
    link(base, shader.inputs['Base Color'])
    link(rough, shader.inputs['Roughness'])
    link(metal, shader.inputs['Metallic'])
    link(sheen, shader.inputs['Sheen Weight'])
    link(coat, shader.inputs['Coat Weight'])
    link(base, shader.inputs['Emission Color'])
    link(glow, shader.inputs['Emission Strength'])
    bump = new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .012
    link(relief, bump.inputs['Strength'])
    link(level, bump.inputs['Height'])
    link(bump.outputs[0], shader.inputs['Normal'])
    through = new('ShaderNodeBsdfTranslucent')
    link(base, through.inputs['Color'])
    blend = new('ShaderNodeMixShader')
    link(thin, blend.inputs[0])
    link(shader.outputs[0], blend.inputs[1])
    link(through.outputs[0], blend.inputs[2])
    # Air between the viewer and the mountains.
    view = new('ShaderNodeCameraData')
    air = math('SUBTRACT', 1., math('POWER', 2.718, math('MULTIPLY', math('MAXIMUM', math('SUBTRACT', view.outputs['View Z Depth'], 38.), 0.), -1/HAZE)))
    glow_ = new('ShaderNodeEmission')
    glow_.inputs['Color'].default_value = (*rgb("c6d8f0"), 1)
    distant = new('ShaderNodeMixShader')
    link(math('MULTIPLY', air, .8), distant.inputs[0])
    link(blend.outputs[0], distant.inputs[1])
    link(glow_.outputs[0], distant.inputs[2])
    link(distant.outputs[0], tree.nodes['Material Output'].inputs['Surface'])
    return material


def atlas():
    """The four channels of the game's detail map side by side, so one UV can choose."""
    source = bpy.data.images.load(str(ART.parent/"game/paint/detail.png"))
    source.colorspace_settings.name = 'Non-Color'
    source.alpha_mode = 'CHANNEL_PACKED'
    n = source.size[0]
    pixels = np.empty(n*n*4, np.float32)
    source.pixels.foreach_get(pixels)
    pixels = pixels.reshape(n, n, 4)
    # Each channel repeats 4x4 inside its quarter, enough for one face of any model.
    wide = np.concatenate([np.tile(pixels[:, :, c], (4, 4)) for c in range(4)], 1)
    image = bpy.data.images.new("detail4", wide.shape[1], wide.shape[0])
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(np.repeat(wide[:, :, None], 4, 2).astype(np.float32).ravel())
    return image


def unfold(mesh):
    """UVs along the grain, chosen per face. Same projection as the game's shader."""
    loops, polygons = len(mesh.loops), len(mesh.polygons)
    get = lambda owner, name, n, kind=float: (lambda a: (owner.foreach_get(name, a), a)[1])(np.empty(n, kind))
    vertex = get(mesh.loops, 'vertex_index', loops, int)
    points = get(mesh.vertices, 'co', len(mesh.vertices)*3).reshape(-1, 3)[vertex]
    count = get(mesh.polygons, 'loop_total', polygons, int)
    start = get(mesh.polygons, 'loop_start', polygons, int)
    facing = np.repeat(get(mesh.polygons, 'normal', polygons*3).reshape(-1, 3), count, 0)
    look = get(mesh.uv_layers[0].data, 'uv', loops*2).reshape(-1, 2)
    flat = get(mesh.uv_layers[1].data, 'uv', loops*2).reshape(-1, 2)
    slot = np.clip((look[:, 0]*len(SURFACES)).astype(int), 0, len(SURFACES)-1)
    # Undo octahedral(): glTF flips V, and Godot has Y up.
    o = np.stack([flat[:, 0], 1-flat[:, 1]], 1)*2-1
    g = np.concatenate([o, 1-np.abs(o).sum(1, keepdims=True)], 1)
    low = g[:, 2] < 0
    g[low, :2] = (1-np.abs(g[low][:, [1, 0]]))*np.where(g[low, :2] >= 0, 1, -1)
    g = g[:, [0, 2, 1]]*(1, -1, 1)
    g = np.repeat(g[start], count, 0)
    g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
    helper = np.where(np.abs(g[:, 2:]) < .8, (0, 0, 1), (1, 0, 0))
    a = np.cross(g, helper)
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(g, a)
    dot = lambda p, q: (p*q).sum(1)
    side = np.argmax(np.abs([dot(facing, a), dot(facing, b), dot(facing, g)]), 0)
    u = np.where(side == 2, dot(points, a), dot(points, g))
    v = np.choose(side, [dot(points, b), dot(points, a), dot(points, b)])
    table = np.array([LOOK[s][4:6] for s in SURFACES])[slot]
    uv = np.stack([u, v], 1)*table[:, 1:]
    corner = np.repeat(np.floor(np.minimum.reduceat(uv, start, 0)), count, 0)
    uv = np.clip(uv-corner, 0, 4)/4
    uv[:, 0] = (uv[:, 0]+table[:, 0])/4
    mesh.uv_layers.new(name="Detail").data.foreach_set('uv', uv.ravel())


# --- models -----------------------------------------------------------------

library = {}


def model(name):
    """Mesh data, transform and parent of every node, straight from the exported GLB."""
    if name not in library:
        bpy.ops.object.select_all(action='DESELECT')
        bpy.ops.import_scene.gltf(filepath=str(MODELS/f"{name}.glb"))
        parts = {}
        bpy.context.view_layer.update()
        for o in list(bpy.context.selected_objects):
            # Parts without a surface are collision shapes.
            if o.type == 'MESH' and o.data.uv_layers:
                for layer, title in zip(o.data.uv_layers, ("Stoff", "Maserung")):
                    layer.name = title
                unfold(o.data)
                o.data.materials.clear()
                o.data.materials.append(clay)
                parts[o.name.split('.')[0]] = (o.data, o.matrix_world.copy())
        for o in list(bpy.context.selected_objects):
            bpy.data.objects.remove(o)
        library[name] = parts
    return library[name]


def put(name, at, turn=0., size=1., pose=None, skip=(), only=None, tints=None, flat=1.):
    """Place a model. pose: node -> euler angles about its own pivot. flat: how high it stays."""
    x, y = at[:2]
    z = at[2] if len(at) > 2 else float(ground(np.array([[x, y]]))[0])
    root = Matrix.Translation((x, y, z)) @ Euler((0, 0, radians(turn))).to_matrix().to_4x4() @ Matrix.Scale(size, 4) @ Matrix.Scale(flat, 4, (0, 0, 1))
    for part, (mesh, matrix) in model(name).items():
        if part in skip or (only and part not in only):
            continue
        o = bpy.data.objects.new(part, mesh)
        local = matrix.copy()
        if pose and part in pose:
            local = matrix @ Euler(pose[part]).to_matrix().to_4x4()
        o.matrix_world = root @ local
        scene.collection.objects.link(o)
        if tints and part in tints:
            o.material_slots[0].link = 'OBJECT'
            o.material_slots[0].material = dyed(tints[part])


def act(title, at, turn=0., size=1., skip=()):
    """Place a recorded pose. at: x, y and optionally z."""
    x, y = at[:2]
    z = at[2] if len(at) > 2 else float(ground(np.array([[x, y]]))[0])
    root = Matrix.Translation((x, y, z)) @ Euler((0, 0, radians(turn))).to_matrix().to_4x4() @ Matrix.Scale(size, 4)
    # Godot has Y up and looks along +Z where Blender has Z up and looks along -Y.
    swap = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    for name, part, n, *tint in CAST[title]:
        if part in skip:
            continue
        o = bpy.data.objects.new(part, model(name)[part][0])
        pose = Matrix([(n[i], n[3+i], n[6+i], n[9+i]) for i in range(3)]+[(0, 0, 0, 1)])
        o.matrix_world = root @ swap @ pose @ swap.inverted()
        scene.collection.objects.link(o)
        if tint:
            o.material_slots[0].link = 'OBJECT'
            o.material_slots[0].material = dyed(tint[0])


def dyed(color):
    if color not in dyes:
        dyes[color] = paint(color, color)
    return dyes[color]


dyes = {}
detail = atlas()
clay = paint("festfarben")


# --- land -------------------------------------------------------------------

def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def distance(p, points):
    """To a smooth line through points, plus how far along it."""
    from clay import curve
    line = curve(np.array(points, float), 10)
    best, along = np.full(len(p), 1e9), np.zeros(len(p))
    for i, (a, b) in enumerate(zip(line, line[1:])):
        ab = b-a
        t = np.clip((p-a)@ab/(ab@ab), 0, 1)
        d = np.linalg.norm(p-a-t[:, None]*ab, axis=1)
        near = d < best
        best[near], along[near] = d[near], (i+t[near])/(len(line)-1)
    return best, along


CART = [(2.4, .8), (6, 4), (7, 9), (4.8, 15), (4.6, 21), (3.4, 28), (5.5, 42)]
LANE = [(-4.4, .4), (-8.6, .9), (-12.4, 4), (-15.4, 9), (-18.5, 16)]
TERRACE = [(5, 2.6), (10.5, 1), (15, 3.2), (18.2, 8), (16.6, 13.5), (19.5, 19), (27, 23)]
TRENCH = [(-17, -4.2), (-11.5, -5.2), (-6, -6.1), (0, -6.2), (5.5, -5.6), (10, -3.9), (14.5, -3.2)]


def ground(p):
    """Height of the valley at (N,2) points."""
    p = np.asarray(p, float)
    x, y = p.T
    q = np.column_stack([x, y, np.zeros(len(p))])
    h = .35*noise(q, .22, 3)+.12*noise(q, .7, 4)
    h *= smooth(2.5, 9, np.hypot(x, y*1.2))
    # Hamlet on a low shelf, orchard on terraces, high ridge with a gorge at the back.
    h += 1.3*smooth(-7, -12, x)*smooth(0, 6, y)
    for edge, lift in ((9.5, 1.15), (15.5, 1.25), (22, 1.4)):
        d = x-edge-1.1*np.sin(y*.33)-.05*(y-8)**2*.12
        h += lift*smooth(-.25, .25, d)*smooth(-1.5, 2.5, y)
    ridge = smooth(19, 28, y+1.6*np.sin(x*.21))
    h += ridge*(5.2+1.2*np.sin(x*.13+1)+.02*(y-26))
    h += 2*smooth(34, 72, y)+4*smooth(26, 60, np.abs(x))*smooth(-6, 26, y)
    road, _ = distance(p, CART)
    gorge = smooth(6.4, 2.6, road)*smooth(16, 21, y)
    h = h*(1-gorge)+(.25+.022*np.maximum(y-20, 0)**1.35)*gorge
    for line, wide, sink in ((CART, 1.3, .1), (LANE, 1.5, .07), (TERRACE, 1.25, .12)):
        d, _ = distance(p, line)
        h -= sink*smooth(wide+.5, wide-.5, d)
    d, t = distance(p, TRENCH)
    wide = 1.25+.22*np.sin(t*21)
    h -= 1.35*smooth(wide+.17, wide-.22, d)*smooth(0, .06, t)*smooth(1, .93, t)
    # The dug earth lies as a rampart on the far side.
    far = p[:, 1] > trench(x)
    h += .5*np.exp(-((d-wide-1.15)/.62)**2)*far*smooth(.03, .15, t)*smooth(.99, .85, t)*(1+.18*noise(q, 2.6, 9))
    # The foreground rises towards the viewer.
    h += .5*smooth(-8.4, -13, y)
    return h


def cover(p, z):
    """What lies on the ground: road, cobbles, dug earth, rock from 0 to 1."""
    cart = np.minimum(distance(p, CART)[0], distance(p, TERRACE)[0])
    lane = distance(p, LANE)[0]
    q = np.column_stack([p, np.zeros(len(p))])
    rough = .28*noise(q, 1.9, 6)+.12*noise(q, 6, 7)
    e = .12
    slope = np.hypot(*(ground(p+np.array(s)*e)-ground(p-np.array(s)*e) for s in ((1, 0), (0, 1))))/(2*e)
    d, t = distance(p, TRENCH)
    earth = smooth(2.75, 2.2, d+rough)*smooth(0, .05, t)*smooth(1, .95, t)
    return smooth(1.55, 1.05, cart+rough), smooth(1.7, 1.35, lane+rough*.6), earth, smooth(.9, 1.5, slope+rough*.4)*(1-earth)


def cobbles(p, size=.62):
    """Distance to the nearest joint and a random number per stone."""
    q = p/size+.18*np.column_stack([noise(np.column_stack([p, p[:, 0]*0]), .9, 51), noise(np.column_stack([p, p[:, 0]*0]), .9, 52)])
    cell = np.floor(q)
    near, second, mark = np.full(len(p), 9.), np.full(len(p), 9.), np.zeros(len(p))
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            c = cell+(i, j)
            dice = [np.modf(np.abs(np.sin(c@k)*43758.5453))[0] for k in ((127.1, 311.7), (269.5, 183.3), (419.2, 371.9))]
            d = np.hypot(*(c+.5+.62*(np.stack(dice[:2], 1)-.5)-q).T)
            closer = d < near
            second = np.where(closer, near, np.minimum(second, d))
            mark, near = np.where(closer, dice[2], mark), np.minimum(near, d)
    return second-near, mark


def surface(p):
    """Height, colour and material of the ground at (N,2) points."""
    z = ground(p)
    q = np.column_stack([p, z])
    road, lane, earth, rock = cover(p, z)
    lush = .5+.5*np.clip(noise(q, .35, 11), -1, 1)
    c = mix("5f8f2e", "a9bf4a", lush*.8+.12*noise(q, 3.1, 12))
    c = mix(c, "c9c65e", .35*smooth(.3, 1, noise(q, .17, 13)))
    c = mix(c, mix("6f6480", "d2bfa6", .5+.5*noise(q*(1, 1, 2.6), 1.6, 14)), rock)
    c = mix(c, mix("b98a52", "e2ba7c", .5+.4*noise(q, 2.3, 15)), road)
    joint, mark = cobbles(p)
    stone_ = smooth(.03, .2, joint)
    paving = mix("77684f", mix(mix("a08f86", "dcc8a8", mark), "b7a7b4", .5*(mark*7 % 1)), stone_)
    c = mix(c, paving, lane)
    # Every hand's breadth another layer, dark humus right below the sod.
    layer = -z*4.2+.8*noise(q*(1, 1, .3), .5, 17)+.22*noise(q, 3.4, 16)+20
    band = np.modf(np.abs(np.sin(np.floor(layer)*12.99))*43758.5453)[0]
    seam = np.abs(np.modf(layer)[0]-.5)
    crumb = noise(q, 9, 18)
    soil = mix("7a3822", "dc9a60", band)
    soil = mix(soil, "f0c795", .55*smooth(.62, .9, noise(q*(1, 1, 3), 2.2, 23)))
    soil = soil*(1-.5*smooth(.40, .48, seam))[:, None]
    soil = mix(soil, "47281b", .9*smooth(-.40, -.2, z+.1*noise(q, 2.6, 15))*smooth(.2, .02, z))
    # What was thrown out lies on the heap, lighter and loose.
    soil = mix(soil, mix("8a5534", "b87d4e", .5+.5*noise(q, 4, 24)), smooth(.06, .2, z))
    soil = mix(soil, "e6bd92", .55*smooth(.5, .9, crumb))
    c = mix(c, soil*(1+.22*noise(q, 5, 21)+.16*noise(q, 24, 25))[:, None], earth)
    ledge = .05*(band-.5)-.045*smooth(.38, .48, seam)
    z = z+earth*(.07*noise(q, 5.5, 19)+.035*crumb+.05*noise(q, 1.7, 22)+.02*noise(q, 22, 26)+ledge*smooth(0, -.3, z))
    z = z+rock*.16*noise(q*(1, 1, .4), 2.4, 20)+lane*(.075*smooth(0, .34, joint)-.05+.03*mark)
    slot = np.where(earth > .5, SURFACES.index("plaster"), np.where(np.maximum(rock, lane) > .5, SURFACES.index("stone"), SURFACES.index("plaster")))
    return z, c, slot


def net(name, p, sink=0.):
    """A sheet of quads over a grid of (rows, columns, 2) points."""
    m, n = p.shape[:2]
    p = p.reshape(-1, 2)
    z, c, slot = surface(p)
    index = np.arange(n*m).reshape(m, n)
    quads = np.stack([index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]], -1).reshape(-1, 4)
    raw(name, np.column_stack([p, z-sink]), quads, c, slot, True)


def trench(x):
    return np.interp(x, *np.array(TRENCH, float).T)


def land():
    fine = WIDTH > 1300
    # Fine cells near the viewer, coarse ones far away.
    n, m = (900, 760) if fine else (520, 440)
    u = np.linspace(-1, 1, n)
    v = np.linspace(0, 1, m)
    y = -19+30*v+74*v**3.2
    x = u[None, :]*(23+30*v[:, None]+30*v[:, None]**2)
    p = np.stack([x, np.repeat(y[:, None], n, 1)], 2)
    off = np.abs(p[:, :, 1]-trench(x)).ravel()
    inside = smooth(3.1, 2.8, off)*smooth(17, 16.6, np.abs(x)).ravel()
    net("Tal", p, .35*inside)
    # The cut is what the picture is about: a strip of its own, finest on the walls.
    k, m = (2600, 520) if fine else (1100, 220)
    s = np.linspace(-1, 1, m)
    s = 3.15*(s+.27*np.sin(2*pi*s)/pi)
    x = np.repeat(np.linspace(-17, 17, k)[None, :], m, 0)
    net("Graben", np.stack([x, trench(x)+s[:, None]], 2))


def raw(name, points, faces, colors, surface, smoothed=False):
    """A mesh from arrays, with the attributes the paint expects. faces: (N,k)."""
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set('co', np.asarray(points, float).ravel())
    k = faces.shape[1]
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index', faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start', np.arange(len(faces))*k)
    mesh.polygons.foreach_set('use_smooth', np.full(len(faces), smoothed))
    mesh.update(calc_edges=True)
    layer = mesh.color_attributes.new(name='Color', type='FLOAT_COLOR', domain='POINT')
    layer.data.foreach_set('color', np.column_stack([np.clip(colors, 0, 1), np.ones(len(points))]).ravel())
    slots = np.broadcast_to(surface, len(points))[faces.ravel()]
    mesh.uv_layers.new(name="Stoff").data.foreach_set('uv', np.column_stack([(slots+.5)/len(SURFACES), np.full(len(slots), .5)]).ravel())
    mesh.uv_layers.new(name="Maserung").data.foreach_set('uv', np.full(len(slots)*2, .5))
    unfold(mesh)
    mesh.materials.append(clay)
    o = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(o)
    return o


def scatter(count, box, keep):
    """Random spots inside box where keep(p, z, cover) allows it."""
    p = np.column_stack([rng.uniform(box[0], box[1], count), rng.uniform(box[2], box[3], count)])
    z = ground(p)
    ok = keep(p, z, cover(p, z))
    return p[ok], z[ok]


def roots():
    """Pale roots and stones in the cut, fresh clods on the heap."""
    points, faces, total = [], [], 0
    for _ in range(75):
        x = rng.uniform(-14, 12)
        y = trench(x)+1.36+rng.uniform(-.05, .12)
        n, fall, r = 16, rng.uniform(.2, .62), rng.uniform(.008, .024)
        t = np.linspace(0, 1, n)
        px = x+rng.uniform(-.35, .35)*t+rng.uniform(.03, .1)*np.sin(rng.uniform(5, 11)*t+rng.uniform(0, 6))*t**.5
        py = y-fall*t
        pz = ground(np.column_stack([px, py]))+.06
        for i in range(n):
            a = np.arange(5)*2*pi/5
            k = r*(1-t[i])+.003
            points.append(np.column_stack([px[i]+np.cos(a)*k, np.full(5, py[i])-np.sin(a)*k*.7, pz[i]+np.sin(a)*k*.7]))
            if i:
                b = total+np.arange(5)
                e = total+(np.arange(5)+1) % 5
                faces.append(np.column_stack([b-5, b, e, e-5]))
            total += 5
    points = np.concatenate(points)
    raw("Wurzeln", points, np.concatenate(faces), np.tile(mix("d9b48a", "a87a52", .4), (len(points), 1)), SURFACES.index("wood"), True)
    for i in range(70):
        x = rng.uniform(-14, 12)
        middle = trench(x)
        side = rng.choice((-1.15, .2, 1.1, 1.22, 1.3))+rng.uniform(-.12, .12)
        put("stein", (x, middle+side), rng.uniform(0, 360), rng.uniform(.1, .24), only=("Stein",) if "Stein" in model("stein") else None)
    for i in range(46):
        x = rng.uniform(-13, 10)
        y = trench(x)+rng.uniform(1.6, 2.7)
        h = float(ground(np.array([[x, y]]))[0])
        put("scholle", (x, y, h+.03), rng.uniform(0, 360), rng.uniform(.09, .2))


def clouds():
    """Painted cumulus: round heads on a flat base."""
    material = bpy.data.materials.new("Wolke")
    shader = material.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (.86, .85, .86, 1)
    shader.inputs['Roughness'].default_value = 1
    shader.inputs['Emission Color'].default_value = (*rgb("c9d4f7"), 1)
    shader.inputs['Emission Strength'].default_value = .46
    for x, y, z, size in ((-128, 215, 46, 24), (-52, 225, 58, 26), (62, 215, 55, 27), (134, 200, 42, 24)):
        balls = [(rng.uniform(-1, 1), rng.uniform(-.25, .25)) for _ in range(15)]
        bpy.ops.object.select_all(action='DESELECT')
        for u, v in balls:
            tall = (1-abs(u))**.7
            r = size*(.14+.3*tall*rng.uniform(.75, 1.1))
            bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=72, ring_count=40, location=(x+u*size*1.05, y+v*size, z+r*.55+size*.28*tall*rng.random()))
            bpy.context.object.select_set(True)
        for o in bpy.data.objects:
            if o.select_get():
                bpy.context.view_layer.objects.active = o
        bpy.ops.object.join()
        o = bpy.context.object
        o.data.materials.clear()
        o.data.materials.append(material)
        shape = np.empty(len(o.data.vertices)*3)
        o.data.vertices.foreach_get('co', shape)
        shape = shape.reshape(-1, 3)
        base = z-o.location.z
        shape[:, 2] = np.where(shape[:, 2] < base, base+(shape[:, 2]-base)*.18, shape[:, 2])
        o.data.vertices.foreach_set('co', shape.ravel())
        # Merge the heads, then soften the seams.
        merge = o.modifiers.new("Form", 'REMESH')
        merge.mode, merge.voxel_size, merge.use_smooth_shade = 'VOXEL', size*.016, True
        soft = o.modifiers.new("Weich", 'SMOOTH')
        soft.factor, soft.iterations = .9, 60


def meadow():
    """Every blade is real. Dense in front, thinner and longer in the distance."""
    points, faces, colors, total = [], [], [], 0
    scale = 1 if WIDTH > 1300 else .3
    for box, count, tall, wide in (((-13, 13, -14, -6.5), 300000, .3, .015), ((-24, 24, -6.5, 7), 380000, .23, .018), ((-36, 36, 7, 34), 260000, .27, .034)):
        p, z = scatter(int(count*scale), box, lambda p, z, c: (np.maximum(np.maximum(c[0], c[1]), np.maximum(c[2], c[3]))+rng.random(len(p))*.5 < .55))
        n = len(p)
        q = np.column_stack([p, z])
        lush = np.clip(.62+.5*noise(q, .9, 31)+.2*rng.random(n), .25, 1.3)
        h = tall*lush*rng.uniform(.6, 1.15, n)
        a = rng.uniform(0, 2*pi, n)
        out = np.column_stack([np.cos(a), np.sin(a), np.zeros(n)])
        side = np.column_stack([-np.sin(a), np.cos(a), np.zeros(n)])*(wide*rng.uniform(.7, 1.3, n)/scale**.5)[:, None]
        lean = rng.uniform(.1, .65, n)[:, None]*h[:, None]
        up = np.column_stack([np.zeros((n, 2)), h])
        base = q-(0, 0, .02)
        rows = [base-side, base+side, base+up*.55+out*lean*.3-side*.75, base+up*.55+out*lean*.3+side*.75, base+up+out*lean]
        root = mix(mix("3e6a22", "5c8a2c", lush-.3), "2f5a2a", .3*rng.random(n))
        tip = mix(mix("8db83a", "c6d060", rng.random(n)), "e2d27a", .3*rng.random(n)**3)
        points.append(np.stack(rows, 1).reshape(-1, 3))
        colors.append(np.stack([root, root, mix(root, "000000", 0)*.5+tip*.5, root*.5+tip*.5, tip], 1).reshape(-1, 3))
        k = np.arange(n)[:, None]*5+total
        faces += [k+(0, 1, 3), k+(0, 3, 2), k+(2, 3, 4)]
        total += n*5
    raw("Gras", np.concatenate(points), np.concatenate(faces), np.concatenate(colors), SURFACES.index("leaf"))


def flowers():
    """Daisies, poppies, cornflowers and lupins, thick near the viewer."""
    points, faces, colors, total = [], [], [], 0

    def push(q, f, c):
        nonlocal total
        points.append(np.asarray(q)); colors.append(np.broadcast_to(c, (len(q), 3))); faces.append(np.asarray(f)+total)
        total += len(q)

    def daisy(at, h, r, petals, tone, heart, cup):
        top = at+np.array([rng.normal(0, .06), rng.normal(0, .06), h])
        side = np.array([.008, 0, 0])
        push([at-side, at+side, top+side, top-side], [(0, 1, 2), (0, 2, 3)], rgb("5d8a2f"))
        tilt = np.array(Euler((rng.uniform(.15, .8), rng.uniform(-.3, .3), 0)).to_matrix())
        for i in range(petals):
            a = 2*pi*i/petals+rng.uniform(-.1, .1)
            d, s = np.array([cos(a), sin(a), 0]), np.array([-sin(a), cos(a), 0])*r*pi/petals*1.15
            lift = np.array([0, 0, r*cup])
            q = np.array([d*r*.16, d*r*.62-s+lift*.6, d*r*.62+s+lift*.6, d*r-s*.5+lift, d*r+s*.5+lift])@tilt.T+top
            push(q, [(0, 1, 2), (1, 3, 2), (2, 3, 4)], np.array([mix(tone, "8a3a5a", .2), *[rgb(tone)]*2, *[mix(tone, "ffffff", .2)]*2]))
        ring = np.array([[cos(a)*r*.27, sin(a)*r*.27, .01] for a in np.arange(8)*pi/4]+[[0, 0, r*.2]])@tilt.T+top
        push(ring, [(i, (i+1) % 8, 8) for i in range(8)], np.array([rgb(heart)]*8+[mix(heart, "ffffff", .25)]))

    def lupin(at, h, tone):
        side = np.array([.012, 0, 0])
        push([at-side, at+side, at+side+(0, 0, h), at-side+(0, 0, h)], [(0, 1, 2), (0, 2, 3)], rgb("5d8a2f"))
        for i in range(46):
            t = i/46
            a = i*2.4
            r = .085*(1-t)**.7+.012
            c = at+np.array([cos(a)*r, sin(a)*r, h*(.38+.66*t)])
            s = .036*(1-.6*t)
            q = c+np.array([[s, 0, 0], [-s, 0, 0], [0, s, 0], [0, -s, 0], [0, 0, s*1.2], [0, 0, -s*.8]])
            push(q, [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)], mix(tone, "ffd9f2", t*.5+.2*rng.random()))
        for i in range(9):
            a = i*2.4
            d = np.array([cos(a), sin(a), .5])*.24
            s = np.array([-sin(a), cos(a), 0])*.035
            b = at+(0, 0, h*.12+.03*i)
            push([b, b+d*.6+s, b+d*.6-s, b+d], [(0, 1, 2), (1, 3, 2)], rgb("6d9a3a"))
    free = lambda p, z, c: np.max(c, 0) < .2
    for box, count, size in (((-12, 12, -11.5, -7.2), 330, .95), ((-20, 20, -7.2, 3), 420, .85), ((-26, 26, 3, 20), 420, .95)):
        p, z = scatter(count, box, free)
        field = noise(np.column_stack([p, z]), .5, 41)
        for (x, y), h, f in zip(p, z, field):
            k = rng.random()*.6+f*.5
            r = size*rng.uniform(.8, 1.2)
            at = np.array([x, y, h])
            if k < .3:
                daisy(at, .42*r, .085*r, 12, "fffdf4", "ffb81f", .1)
            elif k < .55:
                daisy(at, .46*r, .095*r, 5, "ef3a2c", "3a1626", .55)
            else:
                daisy(at, .44*r, .07*r, 9, "7b86f0", "5a3aa8", .5)
    for cx, cy, n in ((-7.6, -8.6, 9), (-12.6, -2.6, 9), (8.4, -7.9, 9), (12.6, -1.2, 6), (-7.2, 3.4, 5)):
        for _ in range(n):
            x, y = cx+rng.normal(0, .55), cy+rng.normal(0, .4)
            lupin(np.array([x, y, float(ground([[x, y]])[0])]), rng.uniform(.8, 1.25), ("8d63d8", "b476e0", "e58ac8", "6f6fe0")[rng.integers(4)])
    raw("Blumen", np.concatenate(points), np.concatenate(faces), np.concatenate(colors), SURFACES.index("leaf"))


# --- light and camera -------------------------------------------------------

def light():
    world = scene.world = bpy.data.worlds.new("Himmel")
    tree = world.node_tree
    sky = tree.nodes.new('ShaderNodeValToRGB')
    ramp = sky.color_ramp
    for pos, tone in ((0, "ffe6c2"), (.09, "e9ead9"), (.24, "93c3ee"), (1, "3b7bd0")):
        e = ramp.elements.new(pos) if pos not in (0, 1) else ramp.elements[-int(pos)]
        e.position, e.color = pos, (*rgb(tone), 1)
    where = tree.nodes.new('ShaderNodeTexCoord')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(where.outputs['Generated'], split.inputs[0])
    tree.links.new(split.outputs['Z'], sky.inputs[0])
    tree.links.new(sky.outputs[0], tree.nodes['Background'].inputs['Color'])
    tree.nodes['Background'].inputs['Strength'].default_value = 1.75
    bpy.ops.object.light_add(type='SUN')
    sun = bpy.context.object
    # Low from the left, a little from the front, so faces are lit and shadows stay long.
    sun.rotation_euler = V((.62, .5, -.56)).to_track_quat('-Z', 'Y').to_euler()
    sun.data.energy, sun.data.angle, sun.data.color = 7.5, .025, (1, .84, .62)


def camera():
    bpy.ops.object.camera_add(location=(.4, -20.5, 5.6))
    eye = scene.camera = bpy.context.object
    target = V((.4, 0, 3.95))
    eye.rotation_euler = (target-eye.location).to_track_quat('-Z', 'Y').to_euler()
    eye.data.lens_unit = 'FOV'
    eye.data.angle = radians(67)
    eye.data.clip_end = 2000
    eye.data.dof.use_dof = True
    eye.data.dof.focus_distance = (V((0, 0, 1))-eye.location).length
    eye.data.dof.aperture_fstop = 1.1


def render():
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == 'METAL'
    scene.cycles.device = 'GPU'
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.view_settings.view_transform = 'Khronos PBR Neutral'
    scene.view_settings.exposure = -.15
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, round(WIDTH*9/16)
    scene.render.filepath = str(OUT)
    bpy.ops.render.render(write_still=True)
    grade()


def grade():
    """A breath of glow round the brightest spots and slightly darker corners."""
    image = bpy.data.images.load(str(OUT))
    w, h = image.size
    pixels = np.empty(w*h*4, np.float32)
    image.pixels.foreach_get(pixels)
    pixels = pixels.reshape(h, w, 4)
    u, v = np.fft.rfftfreq(w)[None, :], np.fft.fftfreq(h)[:, None]
    bright = np.maximum(pixels[:, :, :3]-.72, 0)
    for size, amount in ((.004, .35), (.02, .3)):
        blur = np.exp(-2*(pi*size*w)**2*(u*u+v*v))
        for c in range(3):
            pixels[:, :, c] += amount*np.fft.irfft2(np.fft.rfft2(bright[:, :, c])*blur, (h, w))
    x, y = np.linspace(-1, 1, w)[None, :], np.linspace(-1, 1, h)[:, None]
    pixels[:, :, :3] *= (1-.16*np.clip(x*x*.8+y*y*.6-.35, 0, 1))[:, :, None]
    image.pixels.foreach_set(np.clip(pixels, 0, 1).ravel())
    image.save()


def facing(at, target, more=0.):
    """The turn that makes a figure look from one spot to another."""
    return np.degrees(np.arctan2(target[0]-at[0], at[1]-target[1]))+more


def throw(a, b, high, n, name, part, size, spin=0.):
    """Things in the air on a curve from a to b."""
    a, b = V(a), V(b)
    for i in range(n):
        t = (i+.6)/n
        p = a.lerp(b, t)+V((0, 0, high*4*t*(1-t)))
        put(name, p, spin*i, size*(1+.25*sin(i*2.3)), only=(part,), pose={part: (i*1.3, i*.7, 0)})


def stage():
    put("alpen", (0, 45, -13), 0, .92, flat=.52)
    act("knoedel", (-1.3, 0), 6, 1.75)
    put("knoedel", (-1.3, 0), 6, 1.75, only=("Decke", "Schale"))
    # The hamlet, seen across its cobbled lane.
    put("haus", (-13.2, 10.), 16)
    put("hausrosa", (-19.6, 4.4), 46)
    put("glockenturm", (-10.6, 18.5), 14)
    put("backstube", (-20.5, 14.5), 38)
    put("scheune", (-24, 26), 26)
    put("hausblau", (-4.8, 21.5), 4)
    put("markt", (-10., 5.2), 34)
    # The bridge joins both shoulders of the gorge.
    put("bruecke", (4.4, 25.5, 5.6), 0, 1.12)
    act("tante", (-.4, 25.2, 7.45), 12, 1.05)
    # Orchard on its terraces, with a hat for a lookout.
    put("aussicht", (22.5, 20), -24, 1.15)
    for i, (x, y) in enumerate(((13.6, 7.4), (17.4, 4.4), (15.6, 13), (21.4, 10), (24.5, 5), (13., 19.5), (27.5, 13), (19.6, 16.5))):
        put("kirsche", (x, y), i*77, .95+.08*(i % 3))
    put("obstgarten", (13.6, 7.4), 0, 1, only=("Leiter", "Korb"))
    put("obstgarten", (17.4, 4.4), 150, 1, only=("Schaukel", "Korb"))
    for x, y, turn in ((11.6, .1, -8), (14.6, .9, -20), (-8., -2.2, 14), (-11., -1.6, 8)):
        put("zaun", (x, y), turn)
    # Bunting from pole to pole, scaled with the hero below it.
    for x, y, turn in ((-7.2, 2.6, 0), (2.5, 6.9, 24), (-14.6, 1.6, 7)):
        put("mast", (x, y), turn, 1.75)
    for x, y, turn, k in ((-7.2, 2.6, 23.9, 2.07), (-14.6, 1.6, 7.7, 1.46)):
        put("wimpel", (x, y, float(ground([[x, y]])[0])+3.35*1.75), turn, k)
    for i in range(110):
        x, y = rng.uniform(-60, 60), rng.uniform(28, 74)
        if abs(x-4.4) > 9.5:
            put("tanne", (x, y), rng.uniform(0, 360), rng.uniform(.8, 1.5))
    for i, (x, y) in enumerate(((-29, 30), (-13.5, 29), (17, 29), (24.5, 27), (33, 24), (-31, 18))):
        put("birke", (x, y), i*50, 1.1)
    for i, (x, y, k) in enumerate(((.4, 19.8, 1.2), (9.6, 18.4, 1.5), (12, 25, 1.7), (-10.8, -8., .9), (11.2, -6.2, .9), (15.6, -2.2, 1.2))):
        put("stein", (x, y), i*67, k)
    # Thieves pour out of the gorge towards the bowl, the king behind them.
    bowl = (.4, .2)
    act("riese", (7.4, 13.4), -20, 1.75)
    for x, y, k, more in ((3.4, 1., "laeufer0", 8), (5.9, 2.2, "sieb", 14), (8.1, 1.6, "laeufer1", 26), (4.7, 5.2, "laeufer2", 4), (7.4, 5.6, "sahne", 18),
                          (9.8, 5.4, "laeufer0", 22), (5.6, 8.8, "holzfaeller", 6), (8.4, 9.2, "laeufer1", 16), (3.4, 12.2, "laeufer2", 0), (3.6, 17.2, "laeufer0", 0)):
        act(k, (x, y), facing((x, y), bowl, more), 1.4)
    act("segler", (4., 10, 10.3), 12, 1.5)
    act("segler", (11.4, 11, 9.2), -28, 1.5)
    act("ballon", (-7.4, 30, 10.4), 16, 1.7)
    act("maulwurf", (7.9, -2.2), -22, 1.3)
    # The defence and what it throws.
    act("muehle", (12., 3.2), facing((12, 3.2), (7, 8)), 1.15)
    act("besen", (11.6, 9.2), facing((11.6, 9.2), (7, 6)), 1.15)
    act("brause", (-8.8, 8.8), facing((-8.8, 8.8), (4, 9)), 1.15)
    act("gelee", (1.2, 10.6), facing((1.2, 10.6), (6, 9)), 1.1)
    act("bienenstock", (-.4, 15.6), facing((-.4, 15.6), (5, 14)), 1.15)
    throw((11., 4., 3.6), (7.6, 12.6, 5.), 1.6, 6, "geschosse", "Kern", 2.6)
    throw((-7.4, 8.8, 4.2), (3.6, 11.4, 3.4), 3.6, 13, "geschosse", "Tropfen", 4.)
    act("graben", (-4.6, -6.1), 50, 1.45)
    act("schaufeln", (3.8, -5.8), -58, 1.45)
    act("ritter", (4.9, -1.9), 118, 1.45)
    act("schiessen", (11.6, -1.3), 236, 1.45)
    act("laufen", (-7.6, -1.), 62, 1.45)
    # Those who live here.
    put("reh", (13.4, -3.8), -50, 1.15)
    put("hase", (-1.6, -8.3), 24, 1.1)
    put("goldhase", (6.8, -7.6), -30, 1.1)
    put("waschbaer", (-5.4, -2.6), 38, 1.15)
    put("vogelhaus", (-12.4, -2.2), 16, 1.15)
    put("schatz", (-.2, -6.), 14, 1.4)
    for x, y in ((-9.8, -7.4), (9.6, -6.9), (-13.6, 1.4)):
        put("pilze", (x, y), x*40, 1.1)
    for x, y in ((-7.2, 5.6), (13.2, 1.2), (14.2, 1.6)):
        put("kuerbis", (x, y), x*31, 1.1)
    for x, y, turn in ((-9.6, 2.6, 150), (-13.4, 6.4, 130)):
        put("laterne", (x, y), turn, 1.2)
    for x, y in ((9.4, 14.6), (10.4, 15.2)):
        put("pulverfass", (x, y), x*50, 1.3)


if __name__ == "__main__":
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    land()
    meadow()
    flowers()
    roots()
    clouds()
    stage()
    light()
    camera()
    render()
