"""Cut the authored wall skins and timbers at their joints, retaining paint and surface."""
import bmesh

from forms import Part, V
from kit import SIDES


# Cut positions in the source models' local coordinates (Blender Z up).
TRUNKS = {"kirsche": (.77, 1.60), "weide": (.89, 2.56),
          "birke": (.96, 3.24), "tanne": (.82, 3.25)}
COTTAGE = (2.83, 2.31, (2.76,), (-1.02, 1.02))
# Inner edges of corner posts, floor levels, vertical seams within each facade.
WALLS = {
    "haus": COTTAGE, "hausblau": COTTAGE, "hausrosa": COTTAGE, "backstube": COTTAGE,
    "muhlhaus": (2.83, 2.31, (2.77,), (-.06,)),
    "scheune": (3.45, 2.44, (), (-1.93, .01, 1.93)),
    "glockenturm": (1.17, 1.17, (3.24, 6.72), ()),
}
BREAKABLE = set(TRUNKS) | set(WALLS) | {"markt", "aussicht"}


def layers(mesh):
    own = mesh.verts.layers
    return (own.float_color["Color"], own.float_vector["normal"],
            own.float_vector["grain"], own.float_vector["strip"])


def sections(part):
    marks = part.sections + [(None, len(part.points), len(part.faces))]
    assert marks[0][1] == 0
    groups = {}
    for (name, start, face), (_, stop, end) in zip(marks, marks[1:]):
        if name not in groups:
            groups[name] = bmesh.new()
            groups[name].verts.layers.float_color.new("Color")
            for extra in ("normal", "grain", "strip"):
                groups[name].verts.layers.float_vector.new(extra)
        mesh = groups[name]
        colors, normal, grain, strip = layers(mesh)
        vertices = []
        for i in range(start, stop):
            v = mesh.verts.new(part.points[i]+part.origin)
            v[colors] = part.colors[4*i:4*i+4]
            v[normal] = part.normals[i] or (0, 0, 0)
            v[grain] = part.grain[i]
            v[strip] = (part.slots[i], part.sway[i], 0)
            vertices.append(v)
        for i in range(face, end):
            polygon = mesh.faces.new([vertices[j-start] for j in part.faces[i]])
            polygon.smooth = part.smooth[i]
    return groups


def divide(mesh, axis, coords):
    """Seal both halves of each cut so the remaining posts and debris have end grain."""
    normal = V((int(axis==0), int(axis==1), int(axis==2)))
    pieces = []
    for distance in coords:
        lower = mesh.copy()
        for half in [lower, mesh]:
            cut = bmesh.ops.bisect_plane(
                half, geom=[*half.verts, *half.edges, *half.faces],
                dist=.00001, plane_co=normal*distance, plane_no=normal,
                clear_outer=half is lower, clear_inner=half is mesh)
            edges = [e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
            if edges:
                for cap in bmesh.ops.holes_fill(half, edges=edges)['faces']:
                    cap.smooth = False
        pieces.append(lower)
    return pieces + [mesh]


def fragments(kind, groups):
    for name, mesh in groups.items():
        if name == "Trunk":
            for j, piece in enumerate(divide(mesh, 2, TRUNKS[kind])):
                yield f"B_{j}", piece
        elif name == "Counter":
            for i, piece in enumerate(divide(mesh, 0, (-.54,.54))):
                yield f"W_S_0_{i}", piece
        elif name == "Roof":
            for x, slope in enumerate(divide(mesh, 0, (.015,))):
                for y, panel in enumerate(divide(slope, 1, (.023,))):
                    yield f"D_{2*x+y}", panel
        elif name in SIDES:
            x,z,floors,seams = WALLS[kind]
            axis = 0 if name in "NS" else 1
            inset = (x,z)[axis]
            left, wall, right = divide(mesh,axis,(-inset,inset))
            yield "S_"+(name+"W" if axis==0 else "S"+name), left
            yield "S_"+(name+"E" if axis==0 else "N"+name), right
            for floor, band in enumerate(divide(wall,2,floors)):
                for column, panel in enumerate(divide(band,axis,seams)):
                    yield f"W_{name}_{floor}_{column}", panel
        else:
            yield name, mesh


def fracture(kind):
    source = Part.parts[:]
    Part.parts.clear()
    pieces = {}
    for part in source:
        for name, mesh in fragments(kind, sections(part)):
            if name not in pieces:
                pieces[name] = Part(name)
            out = pieces[name]
            colors, normal, grain, strip = layers(mesh)
            for vert in mesh.verts:
                vert.index = len(out.points)
                out.points.append(vert.co.copy())
                out.colors.extend(vert[colors])
                # A cut can only fall between points of the same surface.
                out.slots.append(round(vert[strip].x))
                out.sway.append(vert[strip].y)
                out.grain.append(tuple(vert[grain]))
                out.normals.append(tuple(vert[normal].normalized()) if vert[normal].length > .01 else None)
            for face in mesh.faces:
                out.faces.append(tuple(v.index for v in face.verts))
                out.smooth.append(face.smooth)
            mesh.free()
    for part in pieces.values():
        assert part.faces, part.name
        part.origin = V([(max(axis)+min(axis))*.5 for axis in zip(*part.points)])
        for point in part.points:
            point -= part.origin
