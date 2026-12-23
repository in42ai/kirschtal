"""Small indexed meshes for the cherry festival. Metres, Z up, -Y towards the viewer.

Every point carries vertex paint, a surface (SLOT), the direction of its grain and
how far it gives in the wind. game/paint/paint.gdshaderinc turns that into wood,
cloth, tin or leaves, so a whole part still costs a single draw call.
"""

from functools import lru_cache
from math import copysign, cos, pi, sin, tau

import bpy
import numpy as np
from mathutils import Euler, Vector as V

BARK = "663522"
WOOD = "ab6032"
OAK = "dd9149"
HONEY = "ffbd63"
GOLD = "ffb93d"
BRASS = "c57a34"
IVORY = "fff4d6"
NAVY = "24315b"
IRON = "525275"
TIN = "99b5cf"
SILVER = "e0f6ff"
RED = "e8313c"
RUBY = "a91535"
LEAF = "69963a"
PINE = "2f653a"
DARK = "301f34"
INK = "201831"
Y, Z = V((0, 1, 0)), V((0, 0, 1))

# Same order as the tables in game/paint/paint.gdshaderinc.
SURFACES = ("cloth", "skin", "fur", "gloss", "steel", "gold", "leather", "wood",
            "plaster", "stone", "tile", "leaf", "enamel", "straw", "glass", "glow")
SLOT = {name: i for i, name in enumerate(SURFACES)}
# Joints of a living face or body. game/mimic.gd turns them, the shader bends the mesh.
# A mesh without a face may use the numbers of face joints for its limbs.
JOINT = {"jaw": 1, "mouth_l": 2, "mouth_r": 3, "brow_l": 4, "brow_r": 5,
         "lid_l": 6, "lid_r": 7, "under": 8, "gaze": 9, "pupil": 10,
         "ear_l": 11, "ear_r": 12, "tip": 13, "tongue": 14, "nose": 15,
         "shoulder": 1, "elbow": 11, "hand": 12, "scarf": 13, "crest": 13, "load": 14,
         "knee": 1, "foot": 2, "toe": 3, "leg_l": 2, "leg_r": 3}
BALLS = ("lid_l", "lid_r", "under", "gaze")


@lru_cache(None)
def rgb(code):
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / (255 * 12.92)
                 for v in bytes.fromhex(code))


def angles(n):
    return [i * tau / n for i in range(n)]


def radial(a):
    return V((cos(a), sin(a), 0))


def octahedral(directions):
    """Unit vectors as two numbers from 0 to 1, flipped for glTF. Godot has Y up."""
    d = np.array(directions, float)[:, [0, 2, 1]]*(1, 1, -1)
    d /= np.abs(d).sum(1, keepdims=True)
    sign = np.where(d < 0, -1, 1)
    flat = np.where(d[:, 2:] < 0, (1-np.abs(d[:, [1, 0]]))*sign[:, :2], d[:, :2])*.5+.5
    return flat*(1, -1)+(0, 1)


def signed_pow(value, exponent):
    return copysign(abs(value) ** exponent, value)


def along(path, reach):
    """How far a point has come along a polyline, from 0 to 1. Only points within reach count."""
    q = np.array(path, float)
    d = np.diff(q, axis=0)
    long = np.linalg.norm(d, axis=1)
    start = np.concatenate([[0], np.cumsum(long)])

    def share(p):
        t = np.clip(((np.array(p)-q[:-1])*d).sum(1)/long**2, 0, 1)
        far = np.linalg.norm(q[:-1]+d*t[:, None]-p, axis=1)
        i = np.argmin(far)
        return float((start[i]+t[i]*long[i])/start[-1])*ease((reach-far[i])/reach*3)
    return share


def ease(x):
    x = min(1., max(0., x))
    return x*x*(3-2*x)


def curl(joint, path, strength=1., reach=.2):
    """Bend a long soft thing at its root and again half way."""
    t = along(path, reach)
    middle = V(path[len(path)//2])
    return ((joint, middle, lambda p: strength*max(0, 2*t(p)-1)), (joint, V(path[0]), lambda p: strength*min(1, 2*t(p))))


def transform(origin, rotation):
    centre = V(origin)
    if not rotation:
        return lambda p: centre + V(p)
    matrix = Euler(rotation).to_matrix() if isinstance(rotation, tuple) else rotation
    return lambda p: centre + matrix @ V(p)


class Part:
    """Group all pieces sharing a pivot in a single draw surface."""
    parts = []
    fracture = False

    def __init__(self, name, origin=(0, 0, 0), parent=None):
        self.name, self.origin, self.parent = name, V(origin), parent
        self.points, self.faces, self.colors, self.smooth = [], [], [], []
        # Parallel to points. A normal of None is derived from the faces.
        self.slots, self.normals, self.grain, self.sway = [], [], [], []
        self.slot, self.wind = "cloth", 0.
        self.rig, self.flat, self.joints, self.frame = [], [], (), None
        self.pivots, self.lids = {}, {}
        self.sections = []
        self.parts.append(self)

    def use(self, slot, wind=0.):
        """Surface for everything added next. wind: 0 rigid to 1 loose, or a function of the point."""
        assert slot in SLOT, slot
        self.slot, self.wind = slot, wind
        return self

    def bend(self, *joints, frame=None):
        """Joints for everything added next, the inner one first: name, pivot, weight.

        The weight is a number or a function of the point. Around an eyeball frame gives the
        direction in which it is flattened and by how much, so that lids slide along it.
        """
        assert frame or not any(name in BALLS for name, _, _ in joints)
        self.joints, self.frame = joints, frame
        return self

    def _hold(self, p):
        """The three joints that count most at a point."""
        held = [(JOINT[name], min(1, w(p) if callable(w) else w), V(pivot)-self.origin) for name, pivot, w in self.joints]
        strong = sorted((h for h in held if h[1] > .004), key=lambda h: -h[1])[:3]
        return [h for h in held if h in strong]

    def section(self, name):
        self.sections.append((name, len(self.points), len(self.faces)))

    def shell(self, center, size, color, bevel=0):
        """Only the outside skin of the solid building is visible until a wall breaks."""
        if not self.fracture:
            self.box(center, size, color, bevel=bevel)
            return
        x,y,h = size
        for s in (-1,1):
            self.section('N' if s>0 else 'S')
            self.box((0,s*(y/2-.123),center[2]), (x,.246,h), color, bevel=bevel)
            self._timber(x,y,s,center[2],h,False)
            self.section('E' if s>0 else 'W')
            self.box((s*(x/2-.123),0,center[2]), (.246,y-.492,h), color, bevel=bevel)
            self._timber(y,x,s,center[2],h,True)

    def _timber(self, width, depth, side, middle, height, turn):
        if height < 2:
            return
        # Rails and braces on the exposed interior. Leave the walking space clear.
        start = len(self.points)
        y = side*(depth/2-.292)
        low, high = middle-height/2+.102, middle+height/2-.13
        for z in [low, high]:
            self.box((0,y,z),(width-.54,.151,.184),BARK)
        for s in (-1,1):
            x = s*(width/2-.411)
            self.beam((x,y,low),(x,y,high),.186,WOOD)
            self.beam((x,y,high-.91),(x-s*.911,y,high),.151,WOOD)
            self.beam((x*.386,y,low),(x*.386,y,high),.144,BARK)
        if turn:
            for point in self.points[start:]:
                point.x, point.y = point.y, -point.x

    def mesh(self, material):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.points, [], self.faces)
        if mesh.validate():
            raise ValueError(f"Invalid geometry in {self.name}")
        mesh.polygons.foreach_set('use_smooth', self.smooth)
        colors = mesh.color_attributes.new(name='Color', type='BYTE_COLOR', domain='POINT')
        colors.data.foreach_set("color", self.colors)
        loops = np.empty(len(mesh.loops), int)
        mesh.loops.foreach_get('vertex_index', loops)
        # glTF counts V from the top.
        strip = np.stack([(np.array(self.slots)+.5)/len(SLOT), 1-np.array(self.sway)], 1)
        layers = [("Stoff", strip), ("Maserung", octahedral(self.grain))]
        if any(self.rig):
            assert len({JOINT[name] for name in self.pivots}) == len(self.pivots), f"{self.name}: {list(self.pivots)}"
            joints = np.zeros((len(self.points), 3, 4))
            for row, held, flat in zip(joints, self.rig, self.flat, strict=True):
                assert not flat or len(held) < 3
                for slot, (joint, weight, pivot) in zip(row, held):
                    slot[:] = pivot.x, pivot.z, -pivot.y, joint+weight*.96
                if flat:
                    axis, ratio = flat
                    row[2] = axis[0], axis[2], -axis[1], ratio
            # Godot reads the UV layers from the third on as custom vertex data.
            pairs = joints.reshape(-1, 6, 2)*(1, -1)+(0, 1)
            layers += [(f"Gelenk{i}", pairs[:, i]) for i in range(6)]
        for name, uv in layers:
            mesh.uv_layers.new(name=name).data.foreach_set('uv', uv[loops].ravel())
        if any(n is not None for n in self.normals):
            counts = np.empty(len(mesh.polygons), int)
            mesh.polygons.foreach_get('loop_total', counts)
            exact = np.array([n or (0, 0, 0) for n in self.normals], float)[loops]
            exact[~np.repeat(self.smooth, counts)] = 0
            mesh.normals_split_custom_set(exact.tolist())
        mesh.materials.append(material)
        mesh.update()
        self.obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(self.obj)
        if self.pivots:
            self.obj["joints"] = {name: [p.x, p.z, -p.y] for name, p in self.pivots.items()}
        if self.lids:
            self.obj["lids"] = self.lids
        if self.parent:
            self.obj.parent = self.parent.obj
        self.obj.location = self.origin - self.parent.origin if self.parent else self.origin

    def add(self, points, faces, color, smooth=False, shade=.24, grain=Z, normals=None):
        """grain: one direction or one per point."""
        base = len(self.points)
        self.slots += [SLOT[self.slot]]*len(points)
        self.normals += normals or [None]*len(points)
        self.grain += [tuple(grain)]*len(points) if np.ndim(grain) == 1 else [tuple(g) for g in grain]
        self.sway += [self.wind(p) if callable(self.wind) else self.wind for p in points]
        self.rig += [self._hold(p) for p in points]
        self.pivots.update({name: V(pivot)-self.origin for name, pivot, _ in self.joints})
        self.flat += [self.frame]*len(points)
        palette = [rgb(color)] * len(points) if isinstance(color,str) else color
        z0, z1 = min(p[2] for p in points), max(p[2] for p in points)
        slope = shade / max(.0001, z1 - z0)
        for p,(r,g,b) in zip(points,palette,strict=True):
            light = 1 - (z1 - p[2]) * slope
            self.colors.extend((r * light, g * light, b * light, 1))
            self.points.append(V(p) - self.origin)
        for face in faces:
            self.faces.append(tuple(i + base for i in face))
            self.smooth.append(smooth)

    def strips(self, rings, color, smooth=True, closed=False, shade=.24, grain=Z):
        """Loft equally sampled rings and optional single-point poles."""
        points, faces, prev = [], [], None
        for ring in rings:
            cur = list(range(len(points), len(points) + len(ring)))
            points.extend(ring)
            if prev:
                for i in range(max(len(prev), len(cur))):
                    idx = (prev[i-1 if len(prev)>1 else 0], prev[i % len(prev)],
                           cur[i % len(cur)], cur[i-1 if len(cur)>1 else 0])
                    faces.append(tuple(dict.fromkeys(idx)))
            prev = cur
        if not closed:
            if len(rings[0]) > 1:
                faces.append(tuple(reversed(range(len(rings[0])))))
            if len(prev) > 1:
                faces.append(tuple(prev))
        self.add(points, faces, color, smooth, shade, grain)

    def ball(self, p, r, color, n=10, rot=None, power=1, smooth=True, shade=.24):
        f = transform(p, rot)
        rx, ry, rz = (r, r, r) if isinstance(r, (int, float)) else r
        rings = [[f((0, 0, -rz))]]
        for j in range(1, n // 2):
            t = pi * (j / (n // 2) - .5)
            rings.append([f((rx * signed_pow(cos(a) * cos(t), power),
                             ry * signed_pow(sin(a) * cos(t), power),
                             rz * signed_pow(sin(t), power))) for a in angles(n)])
        rings.append([f((0, 0, rz))])
        self.strips(rings, color, smooth, shade=shade, grain=f((0, 0, 1))-f((0, 0, 0)))

    def lathe(self, p, profile, color, n=12, rot=None, smooth=True, shade=.24):
        f = transform(p, rot)
        rings = [[f((r * cos(a), r * sin(a), z)) for a in angles(n)]
                 for r, z in profile]
        self.strips(rings, color, smooth, shade=shade, grain=f((0, 0, 1))-f((0, 0, 0)))

    def box(self, p, size, color, rot=None, bevel=0):
        f = transform(p, rot)
        x, y, z = (s / 2 for s in size)
        b = min(bevel, x * .9, y * .9, z * .9)
        rings = []
        for h, dx, dy in [(-z, x-b, y-b), (z, x-b, y-b)] if not b else [
                (-z, x-b, y-b), (-z+b, x, y), (z-b, x, y), (z, x-b, y-b)]:
            rings.append([f((sx*dx, sy*dy, h)) for sx, sy in [(-1,-1), (1,-1), (1,1), (-1,1)]])
        # Boards run along their longest side.
        self.strips(rings, color, False, grain=f(V((x >= max(y, z), y > x and y >= z, z > max(x, y))))-f((0, 0, 0)))

    def beam(self, a, b, w, color, depth=None):
        a, b = V(a), V(b)
        d = b - a
        self.box((a+b)*.5, (w, depth or w, d.length), color, d.to_track_quat('Z','Y'))

    def rod(self, a, b, r, color, n=8, end=None, smooth=True):
        a, b = V(a), V(b)
        d = b - a
        self.lathe(a, [(r, 0), (r if end is None else end, d.length)], color, n,
                   d.to_track_quat('Z', 'Y'), smooth)

    def path(self, points, r, color, n=6):
        pts = [V(p) for p in points]
        u = None
        rings, grain = [], []
        for i, p in enumerate(pts):
            tangent = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
            if u is None:
                u = tangent.orthogonal().normalized()
            v = tangent.cross(u).normalized()
            u = v.cross(tangent)
            radius = r[i] if isinstance(r, (tuple,list)) else r
            rings.append([p + radius * (cos(a)*u + sin(a)*v) for a in angles(n)])
            grain += [tangent]*n
        self.strips(rings, color, grain=grain)

    def ring(self, p, radius, width, color, n=14, rot=None, k=6):
        f = transform(p, rot)
        rings = [[f(((radius + width*cos(b))*cos(a), (radius + width*cos(b))*sin(a),
                     width*sin(b))) for a in angles(n)] for b in angles(k)]
        self.strips(rings + [rings[0]], color, closed=True)

    def leaf(self, a, b, w, color):
        a, b = V(a), V(b)
        m = (a + b) / 2
        side = (b-a).cross(Y + Z*.4).normalized() * w
        ridge = (b-a).cross(side).normalized() * w * .4
        self.add([a, m+side, b, m-side, m+ridge, m-ridge],
                 [(i, (i+1)%4, 5) for i in range(4)] + [((i+1)%4, i, 4) for i in range(4)], color)
