"""Giant kitchen machines on farmyard foundations.

The family shares one foundation (plinth), a stove with a pressure gauge, enamel in cream
and cherry red, honey brass, rivets and a pennant. All helpers here are meant for
art/specials.py too. Front is -Y, the spindle is the Z axis. Angles named `a` count from
the front, anticlockwise seen from above.
"""
from contextlib import contextmanager
from math import cos, pi, sin

import numpy as np
from mathutils import Matrix, Vector as V

from clay import Clay, bake, curve, ell, hoop, join, mix, noise, tube
from forms import Part, Y, Z, angles
from kit import (IRON, LEAVES, SHUTTER, bloom, cobble, hewn, leafy, loft, pick, plank,
                 reseed, rng, wobble)

CREAM, CREAM_LOW = "fff0d0", "ecc78e"
CHERRY, CHERRY_DEEP, CHERRY_LIT = "e32543", "8f0f2c", "ff6a6e"
BRASS, BRASS_LOW = "ffbe4a", "b8702a"
COPPER, COPPER_LOW = "f58a55", "c2552f"
STEEL, STEEL_LOW = "ece6df", "8d8794"
NAVY = "2c4379"
OAK = ("9a5b30", "cf8a48")
JAM, JAM_DEEP, JAM_LIT = "e3175a", "8d0637", "ff5c8c"
SPINDLE = (0, 0, 1.091)
GAUGE, GAUGE_TILT = V((0, -.81, .785)), .5  # game/tower_art.gd turns the needle about this tilt.


# --- shared toolbox ----------------------------------------------------------

def out(a, r=1., z=0.):
    """The point at radius r in direction a. 0 is the front, pi/2 is +X."""
    return V((sin(a)*r, -cos(a)*r, z))


@contextmanager
def turned(p, a, pivot=(0, 0, 0), axis=Z):
    """Build something at the front, this swings it round the spindle (or any other axis)."""
    start = len(p.points)
    yield
    m, shift = Matrix.Rotation(a, 3, axis), V(pivot)-p.origin
    for i in range(start, len(p.points)):
        p.points[i] = m@(p.points[i]-shift)+shift
        p.grain[i] = tuple(m@V(p.grain[i]))
        p.normals[i] = p.normals[i] and tuple(m@V(p.normals[i]))


def spin(p, at, profile, color, n=20, slot="enamel", axis=Z, dent=0., shade=.1):
    """Turned or beaten sheet metal: rows of (radius, height) from bottom to top.

    Bends over 40 degrees stay crisp, the rest is smooth. color: hex or function(points, normals).
    dent lets the light wander over the surface like on hammered copper.
    """
    q = np.array(profile, float)
    step = np.diff(q, axis=0)
    flat = np.stack([step[:, 1], -step[:, 0]], 1)/np.linalg.norm(step, axis=1, keepdims=True)
    m = V(axis).to_track_quat('Z', 'Y').to_matrix()
    points, normals, faces, rows = [], [], [], []

    def row(i, normal):
        rows.append(len(points))
        for a in angles(n):
            points.append(V(at)+m@V((q[i, 0]*cos(a), q[i, 0]*sin(a), q[i, 1])))
            normals.append(m@V((normal[0]*cos(a), normal[0]*sin(a), normal[1])))
    for i in range(len(step)):
        def soft(j):
            if 0 <= j < len(step) and flat[i]@flat[j] > .76:
                return flat[i]+flat[j]
            return flat[i]
        row(i, soft(i-1))
        row(i+1, soft(i+1))
        a, b = rows[-2:]
        for j in range(n):
            k = (j+1) % n
            quad = [a+j, a+k, b+k, b+j]
            if q[i, 0] < 1e-4:
                quad.pop(1)
            elif q[i+1, 0] < 1e-4:
                quad.pop(2)
            faces.append(tuple(quad))
    normals = np.array(normals)
    grid = np.array(points)
    if dent:
        normals += dent*np.stack([noise(grid, 17, s) for s in (1, 2, 3)], 1)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    paint = color(grid, normals) if callable(color) else mix(color, "ffffff", .05+.05*noise(grid, 5, 8))
    p.use(slot).add(points, faces, [tuple(c) for c in paint], True, shade, axis, [tuple(v) for v in normals])


def glaze(top, low, z0, z1, chips=0.):
    """Enamel with colour pooling towards the lower edge. chips lets dark iron show through."""
    def paint(q, n):
        c = mix(low, top, (q[:, 2]-z0)/(z1-z0)+.12*noise(q, 4, 3))
        return mix(c, IRON, np.clip(noise(q, 13, 6)*2-1.6+chips, 0, 1)) if chips else c
    return paint


def beaten(q, n):
    """Hammered copper. The horizon it mirrors is painted on: a bright and a dark belt."""
    v = n[:, 2]+.05*noise(q, 13, 4)
    glint, dusk = (np.exp(-((v-m)/w)**2) for m, w in ((-.06, .13), (-.38, .17)))
    return mix(mix(mix(COPPER_LOW, COPPER, .8+.3*v), "ffe0bd", .7*glint), "8a2f22", .45*dusk)


def band(p, at, r, w, color=BRASS, slot="gold", n=20, axis=Z, k=6):
    """A rolled bead or pipe collar round a body."""
    p.use(slot).ring(at, r, w, color, n, V(axis).to_track_quat('Z', 'Y').to_matrix(), k)


def rivets(p, at, r, n, size=.026, color=BRASS, axis=Z, slot="gold", start=0.):
    m = V(axis).to_track_quat('Z', 'Y').to_matrix()
    for a in angles(n):
        p.use(slot).ball(V(at)+m@V((cos(a+start)*r, sin(a+start)*r, 0)), size, color, 6)


def bore(p, at, r, axis, depth=.05):
    """A dark opening. The rim of the barrel hides the edge."""
    d = V(axis).normalized()
    p.use("steel").rod(V(at)-d*depth, V(at)-d*(depth-.004), r, "1c1226", 14, None, False)


def decal(p, profile, a, z, outline, color, lift=.007, slot="enamel"):
    """Paint a flat shape (rows of sideways, up) onto a body made by spin() round the spindle."""
    q = np.array(profile, float)
    q = q[np.argsort(q[:, 1], kind="stable")]
    shape = np.array(outline, float)
    middle, n = shape.mean(0), len(shape)
    small = np.ptp(shape, axis=0).max() < .18
    rows = np.vstack([[middle], *([] if small else [middle+(shape-middle)*.55]), shape])
    points, normals = [], []
    for u, v in rows:
        r = np.interp(z+v, q[:, 1], q[:, 0])
        slope = (np.interp(z+v+.01, q[:, 1], q[:, 0])-np.interp(z+v-.01, q[:, 1], q[:, 0]))/.02
        b = a+u/r
        normal = (out(b)-Z*slope).normalized()
        points.append(out(b, r, z+v)+normal*lift)
        normals.append(tuple(normal))
    faces = [(0, i+1, (i+1) % n+1) for i in range(n)]
    if not small:
        faces += [(i+1, i+1+n, (i+1) % n+1+n, (i+1) % n+1) for i in range(n)]
    # Outlines may run either way round.
    if (points[1]-points[0]).cross(points[2]-points[0]).dot(V(normals[0])) < 0:
        faces = [f[::-1] for f in faces]
    p.use(slot).add(points, faces, color, True, 0, normals=normals)


def oval(w, h, n=10, u=0., v=0.):
    return [(u+cos(t)*w, v+sin(t)*h) for t in angles(n)]


def crest(p, profile, a, z, s=1.):
    """The mark of the defenders: two cherries on a cream plate."""
    decal(p, profile, a, z, oval(.17*s, .15*s, 14), CHERRY, .006)
    decal(p, profile, a, z, oval(.15*s, .13*s, 14), CREAM, .012)
    for u, v, top in ((-.055, -.045, .03), (.06, -.03, .035)):
        decal(p, profile, a, z, [(u*s-.007*s, v*s), (u*s+.007*s, v*s), (top*s+.006*s, .085*s), (top*s-.006*s, .085*s)], "5f7a2c", .015)
        decal(p, profile, a, z, oval(.05*s, .048*s, 9, u*s, v*s), CHERRY, .019)
    decal(p, profile, a, z, [(.03*s, .085*s), (-.01*s, .105*s), (-.085*s, .07*s), (-.03*s, .06*s)], LEAVES[1], .019)


def cherry(p, at, r, stem=None, leaf=False, n=8):
    """One glossy cherry. stem: vector from its top."""
    at = V(at)
    p.use("gloss").ball(at, (r, r, r*.93), pick((CHERRY, CHERRY, "c4163a", "f03a4c")), n, (wobble(.5), wobble(.5), 0), shade=.45)
    if stem:
        tip = at+Z*r*.8+V(stem)
        p.use("leaf").path([at+Z*r*.8, at+Z*r+V(stem)*.5+V((r*.2, 0, 0)), tip], r*.11, "6d7a2e", 5)
        if leaf:
            leafy(p, tip, r*2.1, LEAVES[1])


def pennant(p, foot, h=.5, size=.34, color=CHERRY):
    """A small swallow-tailed flag on a brass-tipped pole. It flutters by itself."""
    foot = V(foot)
    top = foot+Z*h
    p.use("wood").rod(foot, top, .017, OAK[1], 6)
    p.use("gold").ball(top+Z*.02, .032, BRASS, 8)
    n = 5

    def at(i, s):
        t = i/n
        notch = .22*size*(1-abs(s))*(i == n)
        return top+V((t*size-notch, .015*sin(t*6), -.02-size*.27+s*size*.27*(1-.35*t)-.05*t*t))
    wave = lambda q: .75*min(1, max(0, (q[0]-top.x)/size))
    p.use("cloth", wave)
    for i in range(n):
        tone = CREAM if i == 1 else color
        p.add([at(i+a, s) for a in (0, 1) for s in (-1, 0, 1)], [(j, 3+j, 4+j, 1+j) for j in (0, 1)], tone, True, .12)
    p.use("cloth")


def gingham(p, f, n, m, size=1, colors=(CREAM, CHERRY), wind=0.):
    """Checked kitchen cloth. f(u, v) from 0 to 1 gives the surface."""
    points, tones, faces = [], [], []
    for i in range(n):
        for j in range(m):
            k = len(points)
            points += [V(f((i+a)/n, (j+b)/m)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            tones += [tuple(mix(colors[0], colors[1], ((i//size) % 2+(j//size) % 2)/2))]*4
            faces.append((k, k+1, k+2, k+3))
    p.use("cloth", wind).add(points, faces, tones, True, .05)
    p.use("cloth")


def crate(p, x, y, yaw, s=1., z=0.):
    """A slatted fruit crate, open at the top. Returns its centre at the level of the filling."""
    w, d, h = .44*s, .32*s, .23*s
    with turned(p, yaw, (x, y, 0)):
        p.use("wood").box((x, y, z+.02), (w*.94, d*.94, .03), "6a3a22")
        for k in (-1, 1):
            for i in range(2):
                plank(p, (x, y+k*d/2, z+h*(.27+.5*i)), (w, .026, h*.4), pick(("d99a55", "c98546", "e2ab66")), wobble(.025), .006)
            p.use("wood").box((x+k*w/2, y, z+h*.5), (.026, d, h*.92), pick(("c98546", "d99a55")), (0, wobble(.03), 0), .006)
            for q in (-1, 1):
                p.use("wood").box((x+k*(w/2-.03), y+q*(d/2-.03), z+h*.5), (.04, .04, h), "9a5b30")
    return V((x, y, z+h*.8))


def heap(p, at, w, d, r, yaw=0., n=10):
    """Cherries tipped into a crate or bowl."""
    with turned(p, yaw, at):
        for i in range(n):
            t = i/n*2*pi*1.62
            k = (i/n)**.5
            cherry(p, V(at)+V((cos(t)*w*k, sin(t)*d*k, (1-k*k)*r*1.3+wobble(.01))), r*(1+wobble(.1)), (wobble(.05), wobble(.05), .07) if i % 3 == 1 else None, n=7)


def fork(p, foot, tip, s=1.):
    """A big table fork, tines at the tip, flat side towards -Y."""
    foot, tip = V(foot), V(tip)
    d = (tip-foot).normalized()
    x = d.cross(Y).normalized()
    neck = tip-d*.2*s
    p.use("steel").path([foot, foot.lerp(neck, .5), neck], [.026*s, .015*s, .02*s], STEEL, 5)
    p.path([neck-x*.055*s+d*.05*s, neck-d*.005*s, neck+x*.055*s+d*.05*s], .021*s, STEEL, 5)
    for i in (-1, 0, 1):
        p.path([neck+x*.055*s*i+d*.045*s*abs(i), tip+x*.055*s*i-d*.04*s, tip+x*.05*s*i], [.018*s, .015*s, .003], STEEL, 4)


def wrench(p, at, yaw):
    """Someone forgot this one."""
    at = V(at)
    with turned(p, yaw, at):
        p.use("steel").box(at, (.3, .035, .022), STEEL_LOW, None, .008)
        for s in (-1, 1):
            p.ring(at+V((.17*s, 0, 0)), .034, .014, STEEL, 8)


def flame(p, at, h, r, lean=0.):
    """One tongue of fire in the glow surface."""
    rings = []
    for t, k in ((0, .35), (.16, .95), (.36, 1.), (.62, .55), (.84, .2)):
        c = V(at)+V((lean*t*t+.12*r*sin(t*7), 0, h*t))
        rings.append([c+V((cos(a)*r*k, sin(a)*r*k*.7, 0)) for a in angles(7)])
    rings.append([V(at)+V((lean, 0, h))])
    colors = [tuple(mix(a, b, .5)) for a, b in (("fff3a0", "ffd84a"), ("ffe066", "ffc02e"), ("ffb52e", "ff9a1c"),
                                              ("ff8a1c", "ff6a1a"), ("ff5a1c", "f03a1c"))]
    p.use("glow").strips(rings, [c for c in colors for _ in range(7)]+[tuple(mix("e8301c", "c81e24", .5))], shade=0)


def puff(name, at, r, parent=None, tris=150, color="fffcf5"):
    """A cotton-wool cloud of its own, for steam, smoke and foam."""
    q = Clay(name, at, parent)
    c = np.array(at, float)
    lumps = join(r*.14, *[ell(c+np.array(o)*r, r*k) for o, k in (
        ((0, 0, 0), .66), ((.62, .1, -.16), .42), ((-.6, -.2, -.1), .46), ((.1, -.56, .02), .42), ((-.1, .56, .06), .44), ((.3, .1, .46), .4),
        ((-.26, -.1, .5), .44), ((.46, -.4, .2), .32))])
    q.clay(lumps, lambda s, n: mix("dfd3dc", color, .7+.45*n[:, 2]), tris, r*.12, "skin", .12)
    return q


def gauge(p, needle="Nadel", at=GAUGE, r=.15, tilt=GAUGE_TILT):
    """Pressure gauge facing the front, leaning back by tilt. The needle is a node of its own."""
    d = V((0, -cos(tilt), sin(tilt)))
    up = V((0, sin(tilt), cos(tilt)))
    x = V((1, 0, 0))
    spin(p, at-d*.12, [(r*.55, 0), (r*.8, .05), (r*1.02, .08), (r*1.12, .1), (r*1.12, .13), (r*.98, .145), (r*.95, .125)], BRASS, 18, "gold", d)
    face = at+d*.006
    spin(p, face, [(r*.98, -.002), (r*.7, -.001), (0, 0)], "fffdf4", 18, axis=d, shade=0)
    for i in range(9):
        t = -2.1+i*4.2/8
        v = up*cos(t)+x*sin(t)
        tone = CHERRY if i > 5 else "3b2a3c"
        p.use("enamel").beam(face+v*r*(.68 if i % 2 else .6)+d*.003, face+v*r*.86+d*.003, r*(.12 if i > 5 else .075), tone, .006)
    q = Clay(needle, face+d*.016, p)
    q.use("steel").path([face+d*.016-up*r*.25, face+d*.016, face+d*.016+up*r*.76], [.012, .015, .004], CHERRY_DEEP, 5)
    q.use("gold").ball(face+d*.02, r*.15, BRASS, 8)
    return q


def lamp(p, s):
    """Cage and arm for the globe that Weather.illuminate() hangs at (s*.66, -.65, 1)."""
    c = V((s*.66, -.65, 1.))
    p.use("steel").path([V((s*.5, -.5, .72)), V((s*.6, -.6, .69)), V((s*.67, -.66, .74)), c-Z*.17], .02, IRON, 6)
    spin(p, c-Z*.18, [(.03, 0), (.1, .03), (.115, .075), (.1, .08)], BRASS, 10, "gold")
    spin(p, c+Z*.095, [(.15, 0), (.155, .02), (.1, .07), (.045, .1), (.03, .14), (0, .15)], CHERRY, 10)
    for a in angles(4):
        v = V((cos(a+.4), sin(a+.4), 0))*.148
        p.use("steel").path([c+v*.7-Z*.12, c+v, c+v*.9+Z*.1], .008, IRON, 4)


def plinth(lacquer):
    """Foundation of every tower: field stones round a stove, an oak frame, an enamel drum,
    two lamp arms, a gauge and the turntable. Free top at z=1.09, radius .74.

    Leaves the nodes Sockel, Feuer, Nadel and Dampf, all animated by game/tower_art.gd, and
    returns the Rotor to build the machine on. Room for loot at the foot: a=+-2.36, r 1.2.
    """
    reseed(12)
    p = Clay("Sockel")
    spin(p, (0, 0, 0), [(.98, 0), (.95, .3), (.86, .52), (.6, .56)], "7d6656", 22, "stone")
    # Field stones in two rough courses, open at the front for the stove.
    for count, r, z, h, gap in ((10, .955, .145, .31, .33), (11, .9, .395, .22, .31)):
        wide = 2*(pi-gap)/count
        for i in range(count):
            a = gap+(i+.5)*wide+wobble(.02)
            with turned(p, a):
                cobble(p, 0, -r, z+wobble(.012), wide*(r+.1)*(1+wobble(.05)), h*(1+wobble(.1)), .13)
    # The stove mouth, an arch with embers inside.
    n = 9
    rim = [(cos(pi*i/(n-1))*.2, .25+sin(pi*i/(n-1))*.19) for i in range(n)]
    arch = [(-.2, .03)]+rim[::-1]+[(.2, .03)]
    points = [(0, -.985, .1)]+[(x, -.985, z) for x, z in arch]
    p.use("glow").add(points, [(0, i, i+1) for i in range(1, len(arch))]+[(0, len(arch), 1)],
                      [tuple(mix("ffa02e", "ff7a1c", .3))]+[tuple(mix("c03a18", "2a0d1c", (z-.02)/.24)) for x, z in arch], True, 0)
    for i in range(7):
        a = (i+.5)*pi/7
        c = V((cos(a)*.275, 0, .25+sin(a)*.265))
        with turned(p, pi/2-a, c, Y):
            cobble(p, c.x, -.93, c.z, .135 if i != 3 else .16, .16 if i != 3 else .21, .18, "d8c09a" if i == 3 else None)
    for s in (-1, 1):
        cobble(p, s*.275, -.93, .12, .15, .25, .18)
    p.use("steel").box((0, -1.06, .025), (.46, .2, .045), IRON, None, .012)
    for x, y, yaw in ((-.07, -1.03, .5), (.08, -1.04, -.35)):
        v = V((sin(yaw), -cos(yaw), .12))*.1
        p.use("wood").rod(V((x, y, .075))-v, V((x, y, .075))+v, .036, "6f4a30", 7)
        p.rod(V((x, y, .075))+v, V((x, y, .075))+v*1.02, .03, "f0b060", 7)
    with turned(p, .42):  # The stove door stands open.
        plank(p, (0, -1.115, .22), (.24, .026, .32), IRON, .04, .01, "steel")
        for z in (.13, .31):
            plank(p, (0, -1.135, z), (.26, .014, .03), STEEL_LOW, .04, .004, "steel")
        p.use("gold").ball((.08, -1.15, .22), .024, BRASS, 6)
    # Oak frame. The ends overlap like on a log cabin.
    for i in range(8):
        with turned(p, (i+.5)*pi/4):
            hewn(p, (-.44, -.875, .575+.012*(i % 2)), (.44, -.875, .575+.012*(i % 2)), .16, .15, OAK)
    spin(p, (0, 0, .57), [(.85, 0), (.6, .02)], "6a3a22", 16, "wood")
    for i in range(4):
        with turned(p, (i+.5)*pi/2):
            hewn(p, (0, -.85, .62), (0, -.67, .95), .11, .1, OAK, .5)
            p.use("steel").ball((0, -.83, .74), .024, STEEL, 6)
    # Enamel drum
    drum = [(.72, .59), (.665, .67), (.63, .78), (.645, .87), (.69, .93)]
    spin(p, (0, 0, 0), drum, glaze(lacquer, mix(lacquer, "1c1030", .35), .6, .85), 24)
    band(p, (0, 0, .615), .705, .024, CREAM, "enamel", 24)
    band(p, (0, 0, .905), .67, .022, BRASS, "gold", 24)
    for a in (pi/2, pi, 3*pi/2):
        crest(p, drum, a, .765, .82)
    # Turntable with its ring gear
    spin(p, (0, 0, 0), [(.7, .925), (.715, .94), (.715, .995), (.7, 1.01), (.6, 1.012)], STEEL_LOW, 24, "steel")
    for i in range(20):
        with turned(p, i*pi/10):
            p.use("steel").box((0, -.735, .967), (.085, .06, .058), STEEL, None, .012)
    spin(p, (0, 0, 0), [(.655, 1.005), (.665, 1.03), (.62, 1.06), (.5, 1.085), (0, 1.09)], "8a5a3a", 20, "steel")
    lamp(p, -1)
    lamp(p, 1)
    # Stove pipe at the back
    p.use("steel").path(curve([(0, .84, .44), (0, .98, .45), (0, 1.07, .53), (0, 1.09, .68), (0, 1.09, .96)], 2), .075, "5b5468", 9)
    band(p, (0, 1.09, .7), .082, .017, BRASS, n=10)
    band(p, (0, 1.09, .955), .078, .014, STEEL_LOW, "steel", 10)
    for a in angles(3):
        p.use("steel").rod((cos(a)*.06, 1.09+sin(a)*.06, .95), (cos(a)*.08, 1.09+sin(a)*.08, 1.04), .009, IRON, 4)
    spin(p, (0, 1.09, 1.03), [(.13, 0), (.13, .012), (.0, .085)], "5b5468", 10, "steel")
    # Grass and daisies between the stones
    for a in (.62, 1.25, 1.9, 2.8, 3.6, 4.5, 5.2, 5.75):
        for _ in range(3):
            leafy(p, out(a+wobble(.09), 1.04, .02), .17, pick(LEAVES[1:]))
    for a, z in ((1.28, .13), (3.7, .12), (5.16, .15)):
        bloom(p, out(a, 1.12, z), .042, "fffaf0")
    for a, z in ((1.05, .3), (2.2, .29), (4.1, .31), (4.95, .3)):
        leafy(p, out(a, 1., z), .13, LEAVES[2])
    gauge(p)
    fire = Clay("Feuer", (0, -1.03, .08), p)
    for x, h, r, lean in ((-.085, .2, .055, -.03), (.0, .3, .075, .02), (.09, .17, .05, .03)):
        flame(fire, (x, -1.03-.02*(x == 0), .07), h, r, lean)
    puff("Dampf", (0, 1.09, 1.24), .1, p, 170)
    return Clay("Rotor", SPINDLE)


def finish(parts=None, floor=True, **seen):
    """Paint the soft shadows. Parts move, so each shades only itself. seen: Name=["Rotor"] adds others."""
    parts = [p for p in parts or Part.parts if p.name not in ("Feuer", "Dampf")]
    bake(parts, floor=floor, rays=44, seen={p.name: [p.name]+seen.get(p.name, []) for p in parts})


# --- the four machines -------------------------------------------------------

def sail(p, hub, a, red):
    """Oak spar, laths and stretched canvas, slightly twisted into the wind."""
    x, y, z = hub
    face = CHERRY if red else CREAM
    with turned(p, a, hub, Y):
        hewn(p, (x, y, z+.1), (x, y, z+.93), .062, .05, OAK, .5)
        bulge = lambda u, v: V((x+.045+v*(.245-.03*u), y+.012+.07*(v-.35)*(1.1-u)-.045*sin(pi*u)*sin(pi*v), z+.27+u*.6))
        for i in range(4):
            u = i/3*.94+.03
            p.use("wood").path([bulge(u, -.2)+Y*.03, bulge(u, 1.04)+Y*.03], .014, OAK[1], 5)
        p.use("cloth", .1)
        hem = CREAM if red else CHERRY
        for u0, u1, tone in ((0, .09, hem), (.09, .36, face), (.36, .64, face), (.64, .91, face), (.91, 1, hem)):
            points = [bulge(u, j/3) for u in (u0, u1) for j in range(4)]
            p.add(points, [(j, j+1, j+5, j+4) for j in range(3)], tone, True, 0)
        p.use("cloth")
        if not red:  # Mended with whatever was at hand.
            at = [bulge(u, v)-Y*.024 for u, v in ((.3, .3), (.33, .78), (.62, .74), (.58, .26))]
            p.add(at, [(0, 1, 2, 3)], SHUTTER, True, 0)
            for u, v in ((.3, .5), (.6, .5), (.45, .27), (.47, .78)):
                c = bulge(u, v)-Y*.03
                p.beam(c-Z*.022, c+Z*.022, .008, CHERRY)


def sparrow(at, parent):
    """Lives on the mill, eats the profit and jumps at every shot."""
    q = Clay("Spatz", at, parent)
    c = np.array(at, float)
    body = join(.05, ell(c+(0, 0, .085), (.068, .095, .066), (-.35, 0, 0)), ell(c+(0, -.06, .165), .052))
    q.clay(body, lambda s, n: mix(mix("8a5230", "c58a52", .5+.5*noise(s, 60, 2)), "fff0d8", (-n[:, 1]*.8-n[:, 2]*.6-.25)*3), 130, .011, "fur", .02)
    q.use("fur").box(c+(0, .13, .075), (.05, .13, .016), "6a3a22", (-.35, 0, 0), .005)
    q.use("gold").rod(c+(0, -.1, .165), c+(0, -.145, .158), .017, BRASS, 6, .002)
    for s in (-1, 1):
        q.use("gloss").ball(c+(s*.034, -.092, .178), .013, "1c1226", 6)
        q.use("fur").ball(c+(s*.062, .012, .088), (.018, .07, .04), "6a3a22", 7, (-.4, 0, 0))
        q.use("gold").rod(c+(s*.022, 0, .03), c+(s*.024, -.012, 0), .007, BRASS_LOW, 4)
    return q


def muehle():
    """A coffee grinder that wanted to be a windmill. Cherries in, cherry stones out."""
    p = plinth("2f8577")
    k = .43
    slab = lambda z, h, w, color, slot: loft(p.use(slot), [[(sx*(w-b), sy*(w-b), z+t) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                                                          for t, b in ((0, .015), (h*.3, 0), (h*.75, 0), (h, .02))], lambda i, j: mix(color, "ffffff", .04+.1*(i == 2)), mix(color, "ffffff", .1))
    slab(1.095, .075, .56, "8a4c28", "wood")
    slab(1.165, .05, .5, CHERRY, "enamel")
    for i in range(4):
        with turned(p, i*pi/2):
            for j in range(4):
                plank(p, ((j-1.5)*.2, -k, 1.6), (.193, .05, .78), pick(("f6e3bd", "ecd3a4", "f9ead0", "e8cf9e")), wobble(.006), .01)
        with turned(p, (i+.5)*pi/2):
            hewn(p, (0, -.6, 1.2), (0, -.6, 2.), .12, .12, ("8a4c28", "b87038"), .4)
    slab(1.985, .1, .57, CHERRY, "enamel")
    slab(2.08, .03, .5, CREAM, "enamel")
    for i in range(4):
        with turned(p, (i+.5)*pi/2):
            p.use("gold").ball((0, -.755, 2.05), .05, BRASS, 8)
    # Enamel plates with the cherry mark on the left and at the back above the drawer.
    for a, z, s in ((-pi/2, 1.62, 1.25), (pi, 1.76, .95)):
        with turned(p, a):
            spin(p, (0, -k-.02, z), [(.225*s, 0), (.235*s, .02), (.21*s, .032), (0, .034)], CREAM, 16, axis=(0, -1, 0))
            band(p, (0, -k-.045, z), .222*s, .016, CHERRY, "enamel", 16, (0, -1, 0))
            for x, h in ((-.07, -.06), (.075, -.045)):
                p.use("gloss").ball((x*s, -k-.055, z+h*s), (.066*s, .03, .064*s), CHERRY, 10)
                p.use("leaf").path([(x*s, -k-.06, z+h*s+.05*s), (.03*s, -k-.06, z+.12*s)], .011, "6d7a2e", 5)
            p.leaf((.03*s, -k-.06, z+.125*s), (-.11*s, -k-.07, z+.1*s), .04, LEAVES[1])
    # The drawer full of roasted stones never quite shuts.
    plank(p, (0, .53, 1.37), (.5, .22, .03), "8a4c28")
    for s in (-1, 1):
        p.use("wood").box((s*.25, .53, 1.41), (.03, .22, .15), OAK[1])
    with turned(p, pi):
        plank(p, (0, -.65, 1.41), (.56, .035, .2), "da9a58", .01, .012)
    p.use("gold").ball((0, .69, 1.41), .04, BRASS, 8)
    for i in range(11):
        p.use("wood").ball((wobble(.2), .54+wobble(.06), 1.5+rng.random()*.03), (.042, .055, .036), pick(("d08a4a", "b06a34", "e0a060")), 6, (0, 0, wobble(3)))
    # Copper hopper
    spin(p, (0, 0, 0), [(.3, 2.1), (.27, 2.15), (.33, 2.23), (.56, 2.44), (.6, 2.47), (.615, 2.5), (.59, 2.52), (.5, 2.44), (.0, 2.42)], beaten, 22, "gold", dent=.16)
    band(p, (0, 0, 2.12), .3, .03, n=16)
    rivets(p, (0, 0, 2.36), .485, 12, .02)
    # Barrel through the front board
    spin(p, (0, -k, 1.83), [(.27, 0), (.27, .05), (.2, .08), (.17, .1), (.17, .29), (.19, .3), (.19, .33), (.1, .33)], beaten, 16, "gold", (0, -1, 0), .1)
    rivets(p, (0, -k-.055, 1.83), .235, 8, .02, axis=(0, -1, 0))
    pennant(p, (-.44, .44, 2.1), .62, .36)
    sparrow((.42, .4, 2.11), p)

    wheel = Clay("Muehlrad", (0, -.853, 1.83), p)
    hub = wheel.origin
    spin(wheel, hub+Y*.075, [(.1, 0), (.17, .01), (.17, .1), (.12, .115), (.105, .16), (.125, .225), (.16, .262), (.165, .272), (.13, .272), (.1, .2)], BRASS, 16, "gold", (0, -1, 0))
    bore(wheel, hub-Y*.197, .125, (0, -1, 0), .06)
    band(wheel, hub-Y*.09, .115, .018, CHERRY, "enamel", 14, (0, -1, 0))
    for i in range(4):
        sail(wheel, hub, pi/4+.1+i*pi/2, i % 2 == 0)

    crop = Clay("Vorrat", (0, 0, 2.44), p)
    for r, count, z in ((.46, 11, 2.5), (.29, 7, 2.6), (.12, 3, 2.69)):
        for i in range(count):
            a = (i+.4*(count % 2))*2*pi/count+wobble(.08)
            cherry(crop, (cos(a)*r, sin(a)*r, z+wobble(.02)), .118+wobble(.01), (wobble(.08), wobble(.08), .1) if i % 4 == 1 else None)
    cherry(crop, (.02, -.02, 2.76), .1, (.05, .02, .09), True)

    crank = Clay("Kurbel", (.525, .02, 1.6), p)
    c = crank.origin
    spin(crank, c-V((.045, 0, 0)), [(.2, 0), (.205, .02), (.18, .035), (.06, .04), (.055, .09), (0, .1)], BRASS, 14, "gold", (1, 0, 0))
    for a in angles(9):
        crank.use("gold").box(c+V((-.03, cos(a)*.21, sin(a)*.21)), (.03, .05, .05), BRASS, (a, 0, 0))
    crank.use("steel").path([c+V((.04, 0, 0)), c+V((.075, .02, .12)), c+V((.075, .0, .28))], .024, STEEL, 7)
    crank.use("wood").rod(c+V((.07, 0, .28)), c+V((.12, 0, .28)), .02, OAK[1], 6)
    crank.use("enamel").ball(c+V((.175, 0, .28)), (.075, .06, .06), CHERRY, 10)

    base = Part.parts[0]
    reseed(4)
    for x, y, yaw, s in ((.86, .84, .75, 1.), (-.85, .86, -.6, .92)):
        heap(base, crate(base, x, y, yaw, s), .13*s, .08*s, .062, yaw, 9)
    base.use("wood")
    wrench(base, (.42, -1.13, .02), .5)
    finish(Vorrat=["Rotor"])


POT = curve([(.42, 1.2), (.62, 1.24), (.78, 1.38), (.87, 1.56), (.9, 1.74), (.885, 1.88), (.9, 1.93)], 2)


def gelee():
    """Grandmother's copper jam pan, one size too large and boiling over."""
    p = plinth("b82a5c")
    for i in range(3):  # Trivet
        with turned(p, i*2*pi/3+.5):
            p.use("steel").path([(0, -.3, 1.12), (0, -.55, 1.13), (0, -.64, 1.2), (0, -.72, 1.35)], [.05, .05, .045, .03], IRON, 7)
    band(p, (0, 0, 1.16), .52, .045, IRON, "steel", 18)
    spin(p, (0, 0, 0), POT, lambda q, n: mix(beaten(q, n), "4a1c2c", np.clip((1.36-q[:, 2])*4, 0, .6)), 28, "gold", dent=.2)
    rivets(p, (0, 0, 1.84), .893, 26, .02)
    band(p, (0, 0, 1.93), .9, .035, BRASS, "gold", 28)
    for s in (-1, 1):
        p.use("gold").path(curve([(s*.84, -.2, 1.76), (s*1.02, -.19, 1.8), (s*1.1, -.1, 1.83), (s*1.12, 0, 1.84), (s*1.1, .1, 1.83), (s*1.02, .19, 1.8), (s*.84, .2, 1.76)], 2), .038, BRASS, 7)
        with turned(p, s*pi/2):
            for u in (-.21, .21):
                spin(p, (u, -.86, 1.75), [(.075, 0), (.075, .025), (.05, .035), (0, .036)], BRASS, 10, "gold", (u*1.1, -1, 0))
                p.use("gold").ball((u, -.905, 1.75), .024, BRASS_LOW, 6)
    crest(p, POT, pi, 1.6, 1.5)
    # Pot cloth over one handle
    gingham(p, lambda u, v: (1.135+.03*sin(pi*v*2)*(1 if v < .5 else -1)-.075*(v > .5)+.02*sin(u*9), -.13+.26*u, 1.87-.34*abs(v-.45)-.03*sin(u*7)), 6, 8, 1, wind=lambda q: .3*max(0, 1.8-q[2])/.2)
    # Sugar thermometer
    q0, q1 = V((-.52, -.66, 1.8)), V((-.68, -.84, 2.42))
    p.use("wood").beam(q0, q1, .09, OAK[1], .03)
    p.use("glass").rod(q0.lerp(q1, .1)+V((-.02, -.03, 0)), q0.lerp(q1, .94)+V((-.02, -.03, 0)), .02, "f3f4ff", 6)
    p.use("gloss").rod(q0.lerp(q1, .1)+V((-.023, -.034, 0)), q0.lerp(q1, .74)+V((-.023, -.034, 0)), .02, CHERRY, 6)
    p.use("gold").ball(q1, .045, BRASS, 8)
    pennant(p, (.62, .68, 1.9), .72, .36)

    jam = Clay("Gelee", (0, 0, 1.92), p)
    prof = np.array(POT)
    flow = [ell((0, 0, 1.93), (.865, .865, .15)), ell((-.2, .12, 1.98), (.45, .42, .15)), ell((.25, -.22, 1.97), (.4, .4, .15))]
    runs = ((.25, .46, .075), (-.42, .22, .06), (.95, .3, .065), (-1.15, .56, .085), (2.0, .4, .07), (2.55, .2, .055), (-2.3, .34, .07), (-2.8, .5, .075), (3.25, .16, .05))
    for a, drop, r in runs:
        path = [(*out(a, .76, 1.99), r*1.2), (*out(a, .9, 1.985), r*1.25), (*out(a, .965, 1.93), r*1.05)]
        for t in (.45, .8, 1.):
            z = 1.93-drop*t
            path.append((*out(a+.03*sin(t*5+a), np.interp(z, prof[:, 1], prof[:, 0])+.028, z), r*(.72 if t < 1 else 1.08)))
        flow.append(tube(path, 4))
    jam.clay(join(.09, *flow), lambda q, n: mix(mix(JAM_DEEP, JAM, .3+(q[:, 2]-1.35)/.55), JAM_LIT, .55*np.clip(noise(q, 6, 5), 0, 1)*(n[:, 2] > .4)), 1900, .024, "gloss", .06)
    for x, y, z in ((.5, .36, 2.03), (-.38, -.5, 2.03), (-.62, .22, 2.0), (.12, .62, 2.03)):
        cherry(jam, (x, y, z), .095, (.03, .02, .08) if x > 0 else None)

    # The bubble that flies off, ready at the muzzle. The thread still hangs in the pan.
    blob = Clay("Blase", (0, 0, 2.45), p)
    blob.clay(join(.06, ell((0, 0, 2.46), (.225, .21, .2)), ell((.09, .03, 2.54), .15), tube([(0, 0, 2.38, .12), (.03, 0, 2.2, .035), (0, 0, 2.04, .17)], 5), hoop((0, 0, 2.06), .27, .035)),
              lambda q, n: mix(mix(JAM_DEEP, JAM, .3+(q[:, 2]-2.05)*2), JAM_LIT, np.clip(n[:, 2]-.3, 0, .8)), 460, .018, "gloss")
    blob.use("enamel").ball((-.085, -.14, 2.575), (.04, .03, .03), "fff6f0", 7, (.6, .4, 0))
    for i, (x, y, r) in enumerate(((.42, -.34, .13), (-.5, -.12, .105))):
        dome = Clay("Blubb%d" % (i+1), (x, y, 2.03), p)
        dome.use("gloss").ball((x, y, 2.05), (r, r, r*.95), JAM_LIT, 10, shade=.35)
        dome.use("enamel").ball((x-r*.4, y-r*.5, 2.05+r*.7), r*.2, "fff6f0", 6)

    spoon = Clay("Loeffel", (0, 0, 1.98), p)
    a, b = V((.3, .1, 1.9)), V((.66, .2, 2.86))
    spoon.clay(tube([(*a, .055), (*a.lerp(b, .3), .036), (*a.lerp(b, .7), .04), (*a.lerp(b, .93), .055), (*b, .035)], 5),
               lambda q, n: mix(JAM, mix(OAK[0], "e8b070", .6+.3*noise(q, 20, 2)), (q[:, 2]-2.17-.03*noise(q, 14, 3))*25), 220, .017, "wood", grain=b-a)
    band(spoon, a.lerp(b, .9), .054, .012, CHERRY, "enamel", 10, b-a)

    base = Part.parts[0]
    for x, y, r, h, tone in ((.8, .92, .12, .24, JAM), (1.02, .74, .1, .2, "f0922a"), (.98, .97, .09, .17, "7fae3a")):
        spin(base, (x, y, 0), [(r*.9, 0), (r, .02), (r, h*.75), (r*.82, h*.88), (r*.82, h)], lambda q, n: mix(tone, "ffffff", .06+.08*noise(q, 9, 2)), 12, "gloss")
        spin(base, (x, y, h-.02), [(r*1.2, -.035), (r*1.02, .01), (r*.9, .045), (0, .055)], lambda q, n: mix(CREAM, CHERRY, (np.round(np.arctan2(q[:, 1]-y, q[:, 0]-x)*12/2/pi) % 2)*.9), 12, "cloth")
        band(base, (x, y, h-.012), r*.9, .012, OAK[1], "straw", 12)
        with turned(base, 2.4, (x, y, 0)):
            plank(base, (x, y-r-.002, h*.42), (r*1.05, .008, h*.34), CREAM, wobble(.05), .003, "cloth")
    # Sugar sack, already slumped
    sack = join(.05, ell((-.88, .88, .14), (.2, .17, .16)), ell((-.88, .88, .28), (.13, .12, .09)))
    base.clay(sack.shift(lambda q: .01*np.sin(np.arctan2(q[:, 1]-.88, q[:, 0]+.88)*9)), lambda q, n: mix("c99a5c", "f0d6a0", .5+.5*n[:, 2]+.2*noise(q, 30, 1)), 260, .02, "straw")
    base.clay(ell((-.88, .88, .335), (.115, .105, .05)), "fffaf0", 60, .016, "cloth")
    finish(Gelee=["Rotor"], Loeffel=["Gelee"])


KETTLE = curve([(.52, 1.14), (.66, 1.2), (.8, 1.36), (.855, 1.54), (.84, 1.72), (.75, 1.92), (.6, 2.07), (.47, 2.14)], 2)


def brause():
    """A dotted enamel kettle full of shaken soda. Do not lift the lid."""
    p = plinth("d9822b")
    band(p, (0, 0, 1.12), .55, .04, IRON, "steel", 18)
    spin(p, (0, 0, 0), KETTLE, glaze(CHERRY, "a5122f", 1.1, 1.95, .25), 28)
    band(p, (0, 0, 1.2), .665, .026, CREAM, "enamel", 26)
    band(p, (0, 0, 2.14), .47, .03, CREAM, "enamel", 22)
    for row, (z, n, s) in enumerate(((1.4, 13, .07), (1.61, 13, .078), (1.81, 12, .07), (1.98, 9, .055))):
        for i in range(n):
            a = (i+.5*(row % 2))*2*pi/n
            if abs(sin(a/2)) < .2 and row in (0, 1):
                continue  # The spout grows here.
            decal(p, KETTLE, a, z, oval(s*(1+wobble(.1)), s*(1+wobble(.1)), 12), CREAM)
    # Swan neck
    neck = [(0, -.62, 1.46, .2), (0, -.86, 1.52, .165), (0, -.965, 1.68, .13), (0, -.935, 1.87, .11), (0, -.95, 2.0, .115)]
    p.clay(tube(neck, 6), lambda q, n: mix("a5122f", CHERRY, (q[:, 2]-1.1)/.85), 420, .022, "enamel")
    lip = V((0, -.42, 1)).normalized()
    tip = V((0, -1.024, 2.137))
    spin(p, tip-lip*.16, [(.112, 0), (.12, .05), (.155, .12), (.185, .155), (.18, .168), (.15, .16), (.12, .1)], CREAM, 16, axis=lip)
    bore(p, tip, .14, lip, .045)
    band(p, tip-lip*.15, .125, .02, BRASS, n=14, axis=lip)
    # Bail handle with a turned grip
    for s in (-1, 1):
        spin(p, (s*.7, .08, 1.93), [(.1, 0), (.1, .05), (.06, .07), (0, .072)], BRASS, 12, "gold", (s, 0, .55))
    arc = curve([(-.77, .08, 1.95), (-.86, .12, 2.2), (-.74, .2, 2.55), (-.42, .25, 2.77), (0, .27, 2.83), (.42, .25, 2.77), (.74, .2, 2.55), (.86, .12, 2.2), (.77, .08, 1.95)], 2)
    p.use("gold").path([V(q) for q in arc], .032, BRASS, 7)
    grip = [V(q) for q in curve([(-.38, .25, 2.785), (0, .27, 2.835), (.38, .25, 2.785)], 4)]
    p.use("wood").path(grip, [.045, .062, .07, .068, .074, .068, .07, .062, .045], OAK[1], 9)
    for i in (1, 7):
        band(p, grip[i], .064, .013, CHERRY, "enamel", 10, grip[i]-grip[i-1])
    pennant(p, (.8, .15, 2.4), .46, .3)

    lid = Clay("Deckel", (0, 0, 2.17), p)
    dome = [(.46, 2.165), (.475, 2.185), (.43, 2.24), (.3, 2.31), (.12, 2.35), (0, 2.355)]
    spin(lid, (0, 0, 0), dome, glaze(CREAM, CREAM_LOW, 2.15, 2.3), 24)
    band(lid, (0, 0, 2.18), .468, .02, CHERRY, "enamel", 24)
    spin(lid, (0, 0, 2.34), [(.07, 0), (.045, .03), (.05, .07), (.085, .1), (.085, .14), (.04, .165), (0, .168)], BRASS, 12, "gold")
    # A straw and a slice of orange. It is still a drink.
    straw = [V((.2, -.1, 2.28)), V((.27, -.16, 2.62)), V((.31, -.2, 2.72)), V((.48, -.29, 2.79))]
    for a, b in zip(straw, straw[1:]):
        n = 4 if a is straw[0] else (1 if a is straw[1] else 2)
        for i in range(n):
            lid.use("enamel").rod(a.lerp(b, i/n), a.lerp(b, (i+1)/n), .043, CHERRY if i % 2 else CREAM, 8)
    c, d = V((-.27, -.1, 2.42)), V((-.35, -.8, .3)).normalized()
    side = d.cross(Z).normalized()
    up = side.cross(d)
    lid.use("fur").rod(c-d*.02, c+d*.02, .17, "f08a1c", 16)
    for s in (-1, 1):
        lid.use("enamel").rod(c, c+d*s*.023, .152, "fff0c0", 16)
        for a in angles(7):
            v, w = side*cos(a)+up*sin(a), up*cos(a)-side*sin(a)
            e = c+d*s*.026
            wedge = [e+v*.025, e+v*.12+w*.05, e+v*.14, e+v*.12-w*.05]
            lid.use("gloss").add(wedge, [(0, 1, 2, 3)[::s]], "ff9a24", False, 0)

    foam = Clay("Schaum", tuple(tip), p)
    t = np.array(tip)
    foam.clay(join(.03, *[ell(t+np.array(o), r) for o, r in (((0, 0, .0), .11), ((.07, -.04, .045), .07), ((-.07, -.02, .05), .075), ((.0, -.08, .02), .07), ((.02, .05, .07), .07), ((-.01, -.04, .11), .055))]),
              lambda q, n: mix("ff9a2a", "fff2d4", .3+.6*n[:, 2]), 260, .014, "gloss")

    base = Part.parts[0]
    c = crate(base, .87, .86, .78, 1.06)
    for i, (tone, u, v) in enumerate((("f58a1e", -.13, .06), ("7fae3a", .0, .06), ("e32543", .13, .06), ("f5b52e", -.07, -.07), ("f58a1e", .08, -.07))):
        with turned(base, .78, c):
            o = V((c.x+u, c.y+v, .04))
            spin(base, o, [(.058, 0), (.06, .2), (.045, .26), (.024, .31), (.022, .36), (.03, .365), (.03, .385)], tone, 9, "gloss")
            base.use("enamel").ball(o+Z*.4, (.026, .026, .022), CREAM, 7)
            base.use("steel").ring(o+Z*.375, .036, .006, STEEL, 8, (.5, 0, 0), 4)
    # Fizz bottle, plumbed straight into the stove
    o = V((-.9, .88, 0))
    spin(base, o, [(.13, 0), (.135, .03), (.135, .3), (.11, .37), (.05, .41), (.045, .44)], glaze(SHUTTER, "1f5d57", 0, .3), 14)
    band(base, o+Z*.1, .137, .014, CREAM, "enamel", 14)
    band(base, o+Z*.27, .137, .014, CREAM, "enamel", 14)
    base.use("gold").rod(o+Z*.43, o+Z*.49, .03, BRASS, 8)
    band(base, o+Z*.5, .055, .013, CHERRY, "enamel", 10)
    base.use("leather").path(curve([o+V((.03, -.02, .46)), o+V((.14, -.12, .5)), o+V((.2, -.24, .38)), o+V((.33, -.32, .44)), o+V((.4, -.4, .66))], 3), .022, IRON, 6)
    finish(Deckel=["Rotor"])


def egg(p, at, r, n=8):
    p.use("skin").ball(at, (r, r, r*1.28), pick(("fff0dc", "f3cda0", "e8b080")), n, (wobble(.25), wobble(.25), 0))


def besen():
    """A rotary egg beater, stood on its head to whip whatever comes flying."""
    p = plinth(NAVY)
    blue, deep = "3f7fbf", "27508c"
    bell = [(.6, 1.1), (.62, 1.13), (.6, 1.17), (.45, 1.25), (.33, 1.37), (.235, 1.55), (.215, 1.68), (.25, 1.76), (.265, 1.83), (.2, 1.87)]
    spin(p, (0, 0, 0), bell, glaze(blue, deep, 1.1, 1.6), 24)
    band(p, (0, 0, 1.135), .62, .028, CREAM, "enamel", 24)
    band(p, (0, 0, 1.69), .22, .024, BRASS, n=16)
    band(p, (0, 0, 1.8), .262, .02, CREAM, "enamel", 16)
    # Eggs in brass cups, ready to be beaten
    for i in range(7):
        a = i*2*pi/7+.45
        if i == 1:
            continue
        c = out(a, .6, 1.27)
        spin(p, c-Z*.09, [(.05, -.05), (.03, 0), (.075, .05), (.095, .1), (.085, .1)], BRASS, 10, "gold")
        egg(p, c+Z*.055, .083, 10)
    # Frame that carries the big gear, and a pinion on the spindle
    for s in (-1, 1):
        p.use("steel").path([(.2, s*.1, 1.45), (.33, s*.1, 1.5), (.33, s*.035, 1.55)], .024, STEEL_LOW, 6)
    spin(p, (0, 0, 1.87), [(.13, 0), (.14, .015), (.14, .055), (.12, .07)], STEEL_LOW, 12, "steel")
    # The other hand holds on here.
    p.use("steel").path([(-.18, 0, 1.6), (-.42, 0, 1.63), (-.55, 0, 1.66)], .035, STEEL, 7)
    p.clay(tube([(-.53, 0, 1.655, .045), (-.62, 0, 1.68, .066), (-.72, 0, 1.7, .055), (-.8, 0, 1.72, .064), (-.85, 0, 1.73, .04)], 4),
           lambda q, n: mix(OAK[0], OAK[1], .6+.4*noise(q, 22, 1)), 130, .017, "wood", grain=(1, 0, .2))
    band(p, (-.55, 0, 1.66), .05, .016, CHERRY, "enamel", 10, (1, 0, .2))
    pennant(p, (-.82, 0, 1.75), .5, .3)

    gear = Clay("Zahnrad", (.42, 0, 1.56), p)
    c = gear.origin
    x = V((1, 0, 0))
    band(gear, c, .33, .038, CHERRY, "enamel", 24, x)
    for i in range(22):
        a = i*2*pi/22
        gear.use("enamel").box(c+V((0, cos(a)*.385, sin(a)*.385)), (.05, .06, .05), CHERRY, (a, 0, 0), .012)
    for i in range(5):
        a = i*2*pi/5
        v = V((0, cos(a), sin(a)))
        gear.use("enamel").path([c+v*.06, c+v*.2, c+v*.32], [.045, .028, .04], CHERRY, 6)
    spin(gear, c-x*.05, [(.09, 0), (.095, .02), (.095, .08), (.05, .11), (0, .115)], BRASS, 12, "gold", x)
    gear.use("steel").path([c+x*.05, c+V((.09, .1, .1)), c+V((.1, .2, .19))], .024, STEEL, 7)
    gear.use("wood").path([c+V((.09, .2, .19)), c+V((.15, .2, .19)), c+V((.21, .2, .19)), c+V((.26, .2, .19))], [.025, .05, .055, .03], OAK[1], 8)

    whisk = Clay("Quirl", (0, 0, 1.94), p)
    spin(whisk, (0, 0, 0), [(.11, 1.93), (.16, 1.96), (.165, 2.03), (.13, 2.07), (0, 2.08)], BRASS, 14, "gold")
    shape = [(.1, 2.03), (.3, 2.13), (.47, 2.32), (.545, 2.52), (.5, 2.72), (.33, 2.88), (.13, 2.945), (.02, 2.955)]
    for i in range(9):
        a = i*2*pi/9
        whisk.use("steel").path([out(a+.035*j, r, z) for j, (r, z) in enumerate(shape)], .028, STEEL if i % 3 else "f4f8ff", 6)
    whisk.use("gold").ball((0, 0, 2.955), (.06, .06, .035), BRASS, 10)
    # Whipped cream with a proper peak
    coil = [(cos(t*2*pi)*(.235*(1-t/3.3)), sin(t*2*pi)*(.235*(1-t/3.3)), 2.16+.135*t, .115-.024*t) for t in np.linspace(0, 3.1, 26)]
    peak = join(.025, tube(coil+[(.03, .02, 2.66, .03), (.09, .02, 2.71, .012)], 0), tube([(0, 0, 2.12, .22), (0, 0, 2.34, .15), (0, 0, 2.5, .07)], 0))
    whisk.clay(peak, lambda q, n: mix("dcb9bb", "fffaf0", .5+.6*n[:, 2]), 1000, .017, "enamel", .25)
    # All that is left of the last glider: a scrap of mustard scarf.
    r, z = shape[4]
    k = out(.14+.6, r, z)
    grid = [k+out(.74, .02+t*.3)+V((.05*sin(t*5), 0, s*.085*(1-t*.4)-.16*t)) for t in (0, .33, .66, 1) for s in (-1, 1)]
    whisk.use("cloth", lambda q: 1.*min(1, (V(q)-k).length/.32)).add(grid, [(i*2, i*2+2, i*2+3, i*2+1) for i in range(3)], "ffbe2e", True, 0)
    whisk.use("cloth").ball(k, .036, "e07f16", 6)

    base = Part.parts[0]
    c = crate(base, .87, .86, .78, 1.02)
    base.use("straw").ball(c-Z*.03, (.17, .15, .05), "e8c065", 8, power=.7)
    with turned(base, .78, c):
        for i, (u, v) in enumerate(((-.12, .06), (.0, .065), (.12, .05), (-.07, -.06), (.06, -.055))):
            egg(base, c+V((u, v, .035)), .064)
    # Trophy: a glider's pot lid with a whisk-shaped dent
    with turned(base, -2.36):
        d = V((0, -1, .45))
        spin(base, (0, -1.06, .3), [(.27, 0), (.285, .015), (.265, .03), (.17, .07), (.1, .055), (0, .05)], STEEL, 18, "steel", d, .3)
        base.use("gold").ball(V((.02, -1.06, .3))+d.normalized()*.08, .04, BRASS, 8)
        band(base, (0, -1.06, .3), .277, .014, CHERRY, "enamel", 18, d)
    finish()


# --- fittings for every tower --------------------------------------------------

def ausbau():
    """Clip-on fittings, made to fit plinth(). Barrels are in the rotating turret's local frame.

    Panzer from level 2, Triebwerk from 4, Krone at 5. Schwungrad and Qualm belong to the engine.
    """
    reseed(9)
    armor = Clay("Panzer")
    for i in range(8):  # Steel over the oak frame, bright enough to count from above
        with turned(armor, (i+.5)*pi/4):
            plank(armor, (0, -.965, .575), (.72, .03, .15), STEEL, wobble(.012), .01, "steel")
            armor.use("steel").box((0, -.885, .665), (.7, .17, .022), STEEL, (.05, 0, 0), .008)
            for s in (-1, 1):
                armor.use("gold").ball((s*.27, -.985, .575), .032, BRASS, 6)
                armor.use("gold").ball((s*.25, -.89, .68), .03, BRASS, 6)
    d = V((0, -1, .38)).normalized()
    for a, enamel in ((.88, CHERRY), (-.88, CHERRY), (1.57, CREAM), (-1.57, CREAM)):
        with turned(armor, a):  # Captured pot lids make fine shields.
            c = V((0, -1.045, .31))
            trim = CREAM if enamel == CHERRY else CHERRY
            spin(armor, c, [(.27, -.02), (.29, 0), (.285, .02), (.2, .062), (.07, .08), (0, .082)], enamel, 15, axis=d)
            band(armor, c+d*.005, .284, .02, STEEL, "steel", 15, d, 5)
            band(armor, c+d*.062, .185, .012, trim, "enamel", 14, d, 4)
            armor.use("gold").rod(c+d*.07, c+d*.11, .03, BRASS, 8)
            armor.use("gold").ball(c+d*.125, .045, BRASS, 8)
            fork(armor, (-.17, -1.03, .3), (-.25, -1.075, .83), .95)
    for a in (2.8, -2.8):
        with turned(armor, a):
            plank(armor, (0, -1.09, .27), (.3, .035, .4), COPPER, wobble(.05), .014, "steel")
            for x in (-.11, .11):
                for z in (.13, .41):
                    armor.use("gold").ball((x, -1.11, z), .022, BRASS, 6)

    # Six barrels round a red press, the seventh in the middle does the aiming.
    drum = Clay("Trommel", (0, -.83, .739))
    here, ahead = drum.origin, V((0, -1, 0))
    spin(drum, here-ahead*.3, [(.12, 0), (.36, .02), (.4, .05), (.4, .1), (.31, .14), (.31, .3), (.4, .33), (.4, .43), (.36, .45), (.12, .46)], glaze(CHERRY, CHERRY_DEEP, .3, .9), 22, axis=ahead)
    band(drum, here+Y*.225, .4, .026, BRASS, n=22, axis=ahead)
    band(drum, here-Y*.08, .4, .026, BRASS, n=22, axis=ahead)
    for i in range(6):
        a = i*pi/3
        v = V((cos(a), 0, sin(a)))
        cherry(drum, here+v*.33+Y*.08, .085)  # The next round, plain to see
        c = here+v*.265
        spin(drum, c-Y*.14, [(.09, 0), (.075, .02), (.07, .36), (.092, .38), (.092, .45), (.06, .452), (.055, .4)], beaten, 10, "gold", ahead)
        bore(drum, c-Y*.592, .062, ahead, .02)
    spin(drum, here-Y*.36, [(.35, 0), (.36, .02), (.36, .06), (.35, .08)], CREAM, 22, axis=ahead)
    spin(drum, here-Y*.44, [(.35, 0), (.09, .001)], CREAM, 22, axis=ahead)
    spin(drum, here-Y*.36, [(.09, 0), (.35, .001)][::-1], CREAM_LOW, 22, axis=-ahead)
    spin(drum, here-Y*.14, [(.12, 0), (.1, .03), (.09, .44), (.125, .47), (.13, .55), (.09, .55), (.08, .5)], BRASS, 14, "gold", ahead)
    bore(drum, here-Y*.69, .085, ahead, .03)

    # A mortar slipped over the kettle spout
    barrel = Clay("Granate", (0, -.93, 1.046))
    here = barrel.origin
    spin(barrel, here+Y*.23, [(.2, 0), (.28, .015), (.32, .06), (.33, .3), (.36, .5), (.43, .64), (.48, .74), (.485, .79), (.45, .81), (.36, .81), (.3, .7), (.27, .55)], glaze(NAVY, "1a2550", .6, 1.3), 24, axis=ahead)
    for y, r, tone in ((.14, .335, BRASS), (-.09, .35, BRASS), (-.33, .425, CHERRY)):
        band(barrel, here+Y*y, r, .034, tone, "gold" if tone == BRASS else "enamel", 24, ahead)
    band(barrel, here-Y*.545, .465, .036, BRASS, n=26, axis=ahead)
    rivets(barrel, here-Y*.555, .415, 12, .026, CREAM, ahead, "enamel")
    bore(barrel, here-Y*.58, .33, ahead, .16)
    for s in (-1, 1):  # Trunnions and a fuse box
        spin(barrel, here+V((s*.3, .03, 0)), [(.12, 0), (.12, .08), (.08, .11), (0, .112)], BRASS, 12, "gold", (s, 0, 0))
    barrel.use("wood").box(here+V((0, .02, .37)), (.2, .22, .1), OAK[1], (.05, 0, 0), .02)
    for i in (-1, 0, 1):
        cherry(barrel, here+V((i*.055, .02+.03*(i == 0), .44)), .045)

    boost = Clay("Triebwerk")
    for s in (-1, 1):
        c = V((s*.99, .06, .66))
        spin(boost, c, [(.12, 0), (.17, .02), (.18, .08), (.18, .4), (.15, .48), (.08, .53), (0, .54)], beaten, 16, "gold", dent=.18)
        for z, tone in ((.1, BRASS), (.38, CHERRY)):
            band(boost, c+Z*z, .184, .018, tone, "gold" if tone == BRASS else "enamel", 16)
        rivets(boost, c+Z*.24, .18, 8, .018)
        boost.use("steel").path(curve([c+V((0, .05, .45)), c+V((s*.02, .17, .5)), c+V((s*.05, .24, .62)), c+V((s*.07, .25, .8))], 2), .052, "5b5468", 8)
        spin(boost, c+V((s*.07, .25, .76)), [(.055, 0), (.06, .04), (.1, .12), (.105, .14), (.075, .14)], CHERRY, 12)
        boost.use("gold").path(curve([c+V((0, -.12, .42)), c+V((s*.02, -.27, .4)), c+V((0, -.3, .2)), c+V((-s*.12, -.26, .06))], 2), .024, BRASS, 6)
        boost.use("steel").rod(c+V((s*.14, -.0, .22)), c+V((s*.24, -.0, .22)), .03, STEEL_LOW, 8)
        boost.use("steel").box(c+V((-s*.05, 0, -.02)), (.3, .34, .05), IRON, None, .012)
    wheels = Clay("Schwungrad", (0, .06, .88), boost)
    for s in (-1, 1):
        c = V((s*1.21, .06, .88))
        band(wheels, c, .185, .026, CHERRY, "enamel", 18, (1, 0, 0))
        wheels.use("gold").ball(c, (.04, .055, .055), BRASS, 8)
        for i in range(4):
            v = V((0, cos(i*pi/2), sin(i*pi/2)))
            wheels.use("enamel").rod(c, c+v*.18, .018, CREAM, 6)
        wheels.use("gold").ball(c+V((s*.03, .1, .1)), .035, BRASS, 7)
    puff("Qualm", (1.06, .31, 1.6), .13, boost, 170)

    # The crown floats above everything, cherries for jewels.
    crown = Clay("Krone", (0, 0, 3.23))
    here = crown.origin
    n, teeth = 40, 8
    lower, edge, thick = [], [], .035
    for i in range(n):
        a = i*2*pi/n
        t = abs((i/n*teeth) % 1-.5)*2  # 1 between two points
        h = .17+.27*(1-t)**1.25
        lower.append((a, .455))
        edge.append((a, .475+.2*h, h))
    ring = lambda rows: [here+V((cos(a)*r, sin(a)*r, z)) for a, r, z in rows]
    skin = [ring([(a, r, 0) for a, r in lower]), ring([(a, r*.55+.485*.45, h*.45) for a, r, h in edge]), ring(edge),
            ring([(a, r-thick, h) for a, r, h in edge]), ring([(a, .43, .0) for a, r in lower])]
    crown.use("gold").strips(skin, [tuple(c) for c in np.vstack([mix(BRASS, "ffe08a", np.full(n, t)) for t in (.1, .5, .95, .8, .1)])], True, True, .1)
    band(crown, here+Z*.012, .455, .04, BRASS, n=32)
    band(crown, here+Z*.135, .487, .024, "ffe08a", n=32)
    for i in range(teeth):
        a = (i+.5)*2*pi/teeth
        v = V((cos(a), sin(a), 0))
        cherry(crown, here+v*.575+Z*.5, .078, (0, 0, .06) if i % 2 else None, i % 4 == 1, 10)
        crown.use("gloss").ball(here+v*.49+Z*.075, (.045, .045, .04), SHUTTER if i % 2 else CHERRY, 8)
        w = V((cos(a+pi/teeth), sin(a+pi/teeth), 0))
        crown.use("enamel").ball(here+w*.49+Z*.075, .026, CREAM, 6)
    crown.clay(ell(here+Z*.13, (.42, .42, .13)).shift(lambda q: .018*np.cos(np.arctan2(q[:, 1], q[:, 0])*8)), lambda q, m: mix(CHERRY_DEEP, CHERRY, .4+.7*m[:, 2]), 260, .035, "cloth")
    finish(floor=False)


# --- projectiles and the crumbs they leave ---------------------------------------

def geschosse():
    """One node per projectile (Kern Klecks Wirbel Flasche) and per particle. Never shown as a whole."""
    reseed(3)
    o = np.zeros(3)
    pit = Clay("Kern")  # A roasted stone, seam first, with some flesh left on it
    groove = lambda q: .012*np.exp(-(q[:, 0]/.022)**2)-.006*np.clip(noise(q, 30, 4), 0, 1)
    pit.clay(ell(o, (.15, .165, .23)).shift(groove), lambda q, n: mix(mix("a45a26", "f0a04c", .5+.5*noise(q, 26, 2)), CHERRY, np.clip((q[:, 2]-.1+.03*noise(q, 20, 7))*-20-3.2, 0, 1)), 260, .017, "gloss", .08)

    blob = Clay("Klecks")
    blob.clay(join(.12, ell(o, (.25, .25, .27)), ell((.14, .05, -.12), .12), ell((-.13, -.06, -.17), .1), tube([(0, 0, -.1, .14), (.02, .02, -.34, .06), (0, 0, -.46, .015)], 4)),
              lambda q, n: mix(mix(JAM_DEEP, JAM, .5+q[:, 2]*2), JAM_LIT, np.clip(noise(q, 9, 2)*.6, 0, 1)), 380, .025, "gloss")
    blob.use("enamel").ball((-.1, -.17, .13), (.05, .03, .035), "fff6f0", 7, (.5, .5, 0))

    twirl = Clay("Wirbel")
    puffs = join(.05, ell((0, 0, -.06), (.24, .24, .13)), ell((0, 0, .07), (.17, .17, .11)), tube([(0, 0, .1, .11), (.01, 0, .24, .05), (.05, 0, .31, .012)], 4))
    twirl.clay(puffs.shift(lambda q: .028*np.sin(np.arctan2(q[:, 1], q[:, 0])*5+q[:, 2]*16)), lambda q, n: mix("e3cbd0", "fffaf0", .5+.6*n[:, 2]), 420, .02, "skin", .1)
    for s in (0, pi):
        arm = [(cos(s+t*2.4)*(.2+.17*t), sin(s+t*2.4)*(.2+.17*t), -.06+.05*t, .05*(1-t)+.012) for t in np.linspace(0, 1, 7)]
        twirl.clay(tube(arm, 2), "e6f5ff", 90, .018, "skin")

    bottle = Clay("Flasche")
    spin(bottle, (0, 0, -.26), [(.13, 0), (.23, .03), (.29, .12), (.3, .22), (.26, .34), (.15, .44), (.09, .5), (.085, .58), (.105, .585), (.105, .62), (.07, .625)],
         lambda q, n: mix("ff7a14", "ffc24a", .3+q[:, 2]*1.1+.25*noise(q, 11, 2)), 18, "gloss")
    wrap = [(.3, -.1), (.303, -.04), (.27, .06)]
    spin(bottle, o, [(.306, -.12), (.309, -.04), (.287, .05)], CREAM, 18, "cloth")
    for a in (0, pi):
        decal(bottle, wrap, a, -.04, oval(.07, .062, 10), CHERRY, .02)
    bottle.use("enamel").ball((0, 0, .39), (.075, .075, .06), CREAM, 9)
    bottle.use("gloss").rod((0, 0, .35), (0, 0, .37), .085, CHERRY, 10)
    bottle.use("steel").ring((0, 0, .36), .11, .012, STEEL, 12, (.45, 0, 0), 5)

    chip = Clay("Splitter")
    chip.use("wood").add([V(q) for q in ((-.07, 0, -.05), (.06, .01, -.06), (.03, .0, .08), (0, -.04, 0), (0, .02, 0))],
                         [(0, 1, 3), (1, 2, 3), (2, 0, 3), (1, 0, 4), (2, 1, 4), (0, 2, 4)], "e0964c", False, .2)
    drop = Clay("Tropfen")
    drop.use("gloss").lathe((0, 0, -.09), [(.02, 0), (.065, .025), (.075, .065), (.045, .13), (.004, .21)], JAM, 8)
    splat = Clay("Fladen")
    legs = [ell((0, 0, 0), (.52, .5, .07))]
    for i, a in enumerate(angles(9)):
        r = .55+.3*((i*5) % 4)/3
        legs += [tube([(*(V((cos(a), sin(a), 0))*.35), .09), (*(V((cos(a), sin(a), 0))*r), .045)], 0, (Z, .6)), ell((cos(a)*r, sin(a)*r, 0), (.085, .085, .05))]
    splat.clay(join(.08, *legs), lambda q, n: mix(JAM_DEEP, JAM, .3+.7*n[:, 2]), 520, .026, "gloss", .06)
    puff("Flocke", (0, 0, 0), .13, None, 150)
    bubble = Clay("Perle")
    bubble.use("gloss").ball(o, .1, "ffa22e", 10)
    bubble.use("enamel").ball((-.035, -.055, .055), .026, "fffdf4", 5)
    star = Clay("Stern")
    rim = [V((cos(pi/2+i*pi/5), 0, sin(pi/2+i*pi/5)))*(.14 if i % 2 == 0 else .062) for i in range(10)]
    star.use("glow").add(rim+[V((0, -.035, 0)), V((0, .035, 0))], [f for i in range(10) for f in ((10, i, (i+1) % 10), (11, (i+1) % 10, i))],
                         [tuple(mix("ffb52e", "ffd866", .5))]*10+[tuple(mix("fff3b0", "ffffff", .3))]*2, False, 0)
    bolt = Clay("Schraube")
    bolt.use("steel").rod((0, 0, -.08), (0, 0, .03), .024, STEEL_LOW, 6)
    bolt.use("gold").rod((0, 0, .03), (0, 0, .07), .055, BRASS, 6, None, False)
