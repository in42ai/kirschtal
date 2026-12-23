"""Clay: distance fields blended with soft unions, turned into a decimated mesh.

Shapes are functions from an (N,3) array to signed distances. Every vertex keeps the
true surface normal, so few triangles still shade like sculpted clay. bake() casts rays
for occlusion and paints it into the vertex colours.
"""
from math import pi

import bpy
import numpy as np
from mathutils import Euler, Vector as V
from mathutils.bvhtree import BVHTree

from forms import Part, Z, rgb


# --- distance fields -------------------------------------------------------

class Field:
    def __init__(self, f, lo, hi):
        self.f, self.lo, self.hi = f, np.array(lo, float), np.array(hi, float)

    def __call__(self, p):
        return self.f(p)

    def grad(self, p, h=.0015):
        g = np.stack([self.f(p+e)-self.f(p-e) for e in np.eye(3)*h], 1)/(2*h)
        return g

    def normal(self, p):
        g = self.grad(p)
        return g/np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)

    def curvature(self, p, h=.022):
        """Positive on ridges, negative in creases."""
        total = sum(self.f(p+e)+self.f(p-e) for e in np.eye(3)*h)
        return (total-6*self.f(p))/(h*h)*.5

    def shift(self, amount):
        """amount(p) pushes the surface outwards."""
        pad = .04
        return Field(lambda p: self.f(p)-amount(p), self.lo-pad, self.hi+pad)

    def on(self, origin, directions, reach=1.6):
        """Where rays leave the shape. Used to lay seams, rims and belts on it."""
        o = np.array(origin, float)
        d = np.array(directions, float)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        t = np.linspace(0, reach, 260)
        inside = np.stack([self.f(o+d*s) < 0 for s in t], 1)
        last = inside.shape[1]-1-np.argmax(inside[:, ::-1], 1)
        a, b = t[last], t[np.minimum(last+1, len(t)-1)]
        for _ in range(14):
            m = (a+b)/2
            hit = self.f(o+d*m[:, None]) < 0
            a, b = np.where(hit, m, a), np.where(hit, b, m)
        return o+d*a[:, None]


def turn(rot):
    if rot is None:
        return np.eye(3)
    return np.array((Euler(rot) if isinstance(rot, tuple) else rot).to_matrix())


def ell(c, r, rot=None):
    c, r, m = np.array(c, float), np.array((r,)*3 if np.isscalar(r) else r, float), turn(rot)

    def f(p):
        q = (p-c)@m
        k = np.linalg.norm(q/r, axis=1)
        return k*(k-1)/np.maximum(np.linalg.norm(q/(r*r), axis=1), 1e-9)
    reach = np.sqrt(((m*r)**2).sum(1))
    return Field(f, c-reach, c+reach)


def curve(points, n=8):
    """Catmull-Rom through control points, any number of columns."""
    p = np.array(points, float)
    p = np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]])
    out = []
    for i in range(1, len(p)-2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = p[i-1:i+3]
            out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(out+[p[-2]])


def tube(points, smooth=6, flat=None):
    """Rows of x,y,z,radius. flat=(axis vector, factor) squashes the section."""
    q = curve(points, smooth) if smooth and len(points) > 2 else np.array(points, float)
    c, r = q[:, :3], np.maximum(q[:, 3], .001)
    squash = np.eye(3)
    if flat:
        a = np.array(flat[0], float)
        a /= np.linalg.norm(a)
        squash = np.eye(3)+np.outer(a, a)*(1/flat[1]-1)
    cc = c@squash

    def f(p):
        p = p@squash
        best = np.full(len(p), 9.)
        for a, b, ra, rb in zip(cc, cc[1:], r, r[1:]):
            ab = b-a
            h = np.clip((p-a)@ab/max(ab@ab, 1e-9), 0, 1)
            best = np.minimum(best, np.linalg.norm(p-a-h[:, None]*ab, axis=1)-(ra+(rb-ra)*h))
        return best
    return Field(f, (c-r[:, None]).min(0), (c+r[:, None]).max(0))


def block(c, size, r=.02, rot=None):
    c, s, m = np.array(c, float), np.array(size, float)/2, turn(rot)

    def f(p):
        q = np.abs((p-c)@m)-(s-r)
        return np.linalg.norm(np.maximum(q, 0), axis=1)+np.minimum(q.max(1), 0)-r
    reach = np.abs(m)@s
    return Field(f, c-reach, c+reach)


def hoop(c, radius, r, rot=None):
    """A torus, radius and section may both be elliptical."""
    c, m = np.array(c, float), turn(rot)
    rx, ry = radius if isinstance(radius, tuple) else (radius, radius)
    wide, high = r if isinstance(r, tuple) else (r, r)

    def f(p):
        q = (p-c)@m
        k = np.hypot(q[:, 0]/rx, q[:, 1]/ry)
        d = (k-1)*min(rx, ry)
        return (np.hypot(d/wide, q[:, 2]/high)-1)*min(wide, high)
    reach = np.abs(m)@np.array([rx+wide, ry+wide, high])
    return Field(f, c-reach, c+reach)


def join(k, *fields):
    def f(p):
        d = fields[0](p)
        for g in fields[1:]:
            e = g(p)
            h = np.maximum(k-np.abs(d-e), 0)/k if k else 0
            d = np.minimum(d, e)-h*h*k/4
        return d
    return Field(f, np.min([g.lo for g in fields], 0)-k*.3, np.max([g.hi for g in fields], 0)+k*.3)


def cut(a, b, k=.02):
    def f(p):
        d, e = a(p), -b(p)
        h = np.maximum(k-np.abs(d-e), 0)/k
        return np.maximum(d, e)+h*h*k/4
    return Field(f, a.lo, a.hi)


def both(a, b, k=.01):
    def f(p):
        d, e = a(p), b(p)
        h = np.maximum(k-np.abs(d-e), 0)/k
        return np.maximum(d, e)+h*h*k/4
    return Field(f, np.maximum(a.lo, b.lo), np.minimum(a.hi, b.hi))


def half(point, normal, size=3):
    """Everything behind a plane."""
    o, n = np.array(point, float), np.array(normal, float)
    n /= np.linalg.norm(n)
    return Field(lambda p: (p-o)@n, o-size, o+size)


def noise(p, scale, seed=0):
    """Smooth, cheap and repeatable. Roughly -1 to 1."""
    rng = np.random.default_rng(seed)
    total = np.zeros(len(p))
    for _ in range(7):
        d = rng.normal(size=3)
        d *= rng.uniform(.6, 1.5)/np.linalg.norm(d)
        total += np.sin(p@d*scale+rng.uniform(0, 6.28))
    return total/4


# --- surfaces --------------------------------------------------------------

def nets(field, h):
    """Naive surface nets on a dense grid, then pulled onto the true surface."""
    lo, hi = field.lo-h*2.5, field.hi+h*2.5
    n = np.ceil((hi-lo)/h).astype(int)+1
    axes = [lo[i]+h*np.arange(n[i]) for i in range(3)]
    grid = np.stack(np.meshgrid(*axes, indexing='ij'), -1).reshape(-1, 3)
    d = np.concatenate([field(part) for part in np.array_split(grid, max(1, len(grid)//200000))]).reshape(n)
    cells = n-1
    total, count = np.zeros((*cells, 3)), np.zeros(cells)
    corner = lambda o: d[o[0]:o[0]+cells[0], o[1]:o[1]+cells[1], o[2]:o[2]+cells[2]]
    for axis in range(3):
        others = [i for i in range(3) if i != axis]
        for s in range(4):
            a = [0, 0, 0]
            a[others[0]], a[others[1]] = s & 1, s >> 1
            b = a[:]
            b[axis] = 1
            da, db = corner(a), corner(b)
            hit = (da < 0) != (db < 0)
            t = np.where(hit, da/np.where(hit, da-db, 1), 0)
            for i in range(3):
                total[..., i] += hit*(a[i]+(t if i == axis else 0))
            count += hit
    used = count > 0
    index = np.full(cells, -1)
    index[used] = np.arange(used.sum())
    where = np.argwhere(used)
    points = lo+h*(where+total[used]/count[used][:, None])
    faces = []
    for axis in range(3):
        u, v = (axis+1) % 3, (axis+2) % 3
        a = np.moveaxis(d, (axis, u, v), (0, 1, 2))
        ids = np.moveaxis(index, (axis, u, v), (0, 1, 2))
        low, high = a[:-1, 1:-1, 1:-1] < 0, a[1:, 1:-1, 1:-1] < 0
        for flag, order in ((low & ~high, 1), (~low & high, -1)):
            i, j, k = np.nonzero(flag)
            quad = np.stack([ids[i, j, k], ids[i, j+1, k], ids[i, j+1, k+1], ids[i, j, k+1]], 1)
            faces.append(quad[:, ::order])
    return settle(field, points, 3), np.concatenate(faces)


def settle(field, p, times=2):
    for _ in range(times):
        g = field.grad(p)
        step = field(p)[:, None]*g/np.maximum((g*g).sum(1, keepdims=True), .05)
        p = p-np.clip(step, -.02, .02)
    return p


def thin(points, faces, target):
    """Collapse to a triangle budget with Blender's quadric decimator."""
    mesh = bpy.data.meshes.new("ton")
    mesh.from_pydata(points.tolist(), [], faces.tolist())
    obj = bpy.data.objects.new("ton", mesh)
    bpy.context.scene.collection.objects.link(obj)
    mod = obj.modifiers.new("less", 'DECIMATE')
    mod.ratio = min(1, target/(len(faces)*2))
    mod.use_collapse_triangulate = True
    out = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    p = np.empty(len(out.vertices)*3)
    out.vertices.foreach_get('co', p)
    # Collapsing thin tips can leave the same triangle twice.
    f = list({frozenset(q.vertices): tuple(q.vertices) for q in out.polygons if len(set(q.vertices)) > 2}.values())
    obj.to_mesh_clear()
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    return p.reshape(-1, 3), f


def mix(a, b, t):
    a, b = (np.array(rgb(c)) if isinstance(c, str) else np.asarray(c) for c in (a, b))
    t = np.clip(np.asarray(t, float), 0, 1)
    return a+(b-a)*t[..., None]


class Clay(Part):
    def clay(self, field, color, tris, h=.014, slot="cloth", edge=.05, shade=.16, grain=Z, wind=0.):
        """color: hex or function(points, normals) -> linear rgb. edge: painted ridges."""
        points, faces = nets(field, h)
        points, faces = thin(points, faces, tris)
        points = settle(field, points)
        normals = field.normal(points)
        paint = color(points, normals) if callable(color) else np.tile(rgb(color), (len(points), 1))
        bend = np.clip(field.curvature(points)*edge*.1, -.35, .3)
        paint = np.clip(np.asarray(paint)*(1+bend[:, None]), 0, 1)
        before = self.slot, self.wind
        self.use(slot, wind)
        self.add([V(p) for p in points], faces, [tuple(c) for c in paint], True, shade,
                 grain(points) if callable(grain) else grain, [tuple(n) for n in normals])
        self.slot, self.wind = before
        return self


def mirrored(part, name, parent=None):
    """The same limb for the other side, exact to the vertex. Call it before bake()."""
    flip = lambda v: (-v[0], v[1], v[2])
    x, y, z = part.origin
    twin = Clay(name, (-x, y, z), parent)
    twin.points = [V(flip(p)) for p in part.points]
    twin.faces = [tuple(reversed(f)) for f in part.faces]
    twin.colors, twin.smooth = part.colors[:], part.smooth[:]
    twin.slots, twin.sway = part.slots[:], part.sway[:]
    twin.rig = [[(joint, weight, V(flip(pivot))) for joint, weight, pivot in held] for held in part.rig]
    twin.flat = part.flat[:]
    twin.pivots = {name: V(flip(pivot)) for name, pivot in part.pivots.items()}
    twin.normals = [n and flip(n) for n in part.normals]
    twin.grain = [flip(g) for g in part.grain]
    return twin


def bake(parts, reach=.45, rays=56, strength=.8, floor=True, tint=(.30, .13, .34), seen=None):
    """Darken creases. Occluded light shifts towards a warm violet, not black.

    seen: part name -> names of the parts that may shade it. Moving limbs should
    not leave a fixed shadow on the body.
    """
    rng = np.random.default_rng(5)
    u, w = rng.random(rays), rng.random(rays)
    r, a = np.sqrt(u), 2*pi*w
    fan = np.stack([r*np.cos(a), r*np.sin(a), np.sqrt(1-u)], 1)
    trees = {}
    for part in parts:
        names = tuple(sorted((seen or {}).get(part.name, [p.name for p in parts])))
        if names not in trees:
            points, faces = [], []
            for p in parts:
                if p.name in names:
                    base = len(points)
                    points += [v+p.origin for v in p.points]
                    faces += [tuple(i+base for i in f) for f in p.faces]
            trees[names] = BVHTree.FromPolygons(points, faces)
        cast = trees[names].ray_cast
        if not part.points:
            continue
        world = np.array([v+part.origin for v in part.points])
        flat = np.zeros_like(world)
        for f in part.faces:
            q = world[list(f)]
            n = sum((np.cross(q[i]-q[0], q[i+1]-q[0]) for i in range(1, len(f)-1)), np.zeros(3))
            flat[list(f)] += n
        light = np.empty(len(world))
        for i, p in enumerate(world):
            n = np.array(part.normals[i]) if part.normals[i] else flat[i]
            size = np.linalg.norm(n)
            if size < 1e-12:
                light[i] = 1
                continue
            n = n/size
            t = np.cross(n, (1, 0, 0) if abs(n[0]) < .8 else (0, 1, 0))
            t /= np.linalg.norm(t)
            b = np.cross(n, t)
            start = V(p+n*.004)
            dark = 0
            for d in fan@np.stack([t, b, n]):
                hit = cast(start, V(d), reach)[3]
                if floor and d[2] < -.01:
                    ground = -(p[2]+.004)/d[2]
                    if 0 <= ground < reach and (hit is None or ground < hit):
                        hit = ground
                if hit is not None:
                    dark += 1-hit/reach
            light[i] = 1-strength*(dark/rays)**.85
        c = np.array(part.colors).reshape(-1, 4)
        shade = np.array(tint)+(1-np.array(tint))*light[:, None]
        c[:, :3] *= np.where(light[:, None] < 1, shade, 1)
        part.colors = c.ravel().tolist()
