"""Animals of the cherry valley: a nervous hare, his porcelain cousin, the roe deer, the raccoon.

Every animal is a set of nodes that game/gait.gd moves. The hidden end of each limb
sits deep in the coat, so hips and shoulders may slide without opening a gap.
"""
from math import cos, pi, sin

import numpy as np

from forms import angles, rgb, Part, V, INK
from clay import Clay, bake, both, curve, cut, ell, half, hoop, join, mirrored, mix, noise, tube

SIDES = ((-1, "L"), (1, "R"))
NOSE = "2a1a24"


# --- shared by all animals, art/river.py uses it for the bear ---------------

def coat(back, flank, belly, z0, z1, seed=1):
    """Dark along the spine, pale underneath, with brushed patches in between."""
    def paint(p, n):
        speck = .12*noise(p, 15, seed)+.07*noise(p, 43, seed+1)
        c = mix(flank, back, (p[:, 2]-z0)/(z1-z0)*.75+.3*n[:, 2]+speck)
        return mix(c, belly, (-n[:, 2]-.22)*2.4+speck*1.6)
    return paint


def spot(p, c, r, soft=.35):
    """1 inside an ellipsoid of the paint, 0 outside, with a soft edge."""
    d = np.linalg.norm((p-np.array(c, float))/np.array(r, float), axis=1)
    return np.clip((1-d)/soft+.5, 0, 1)


def flow(centre, lift=0.):
    """Fur grows away from a point, usually the nose."""
    def grain(p):
        d = p-np.array(centre, float)+(0, 0, lift)
        return d/np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    return grain


def patch(shape, region, lift=.006, k=.01):
    """A crisp field of other fur, lying on the shape."""
    return both(shape.shift(lambda q: lift+0*q[:, 0]), region, k)


def tufts(k, *rows, flat=None):
    """Pointed locks. Each row is a list of x, y, z, radius."""
    return join(k, *[tube(row, 4, flat) for row in rows])


def twins(part, field, *args, **kw):
    """The same piece on both sides. field takes the side."""
    for s, _ in SIDES:
        part.clay(field(s), *args, **kw)


def dab(part, shape, origin, way, r, color, slot="fur", n=9, lift=.004, wobble=.12, seed=0):
    """A flat blot of paint that follows the surface."""
    way = np.array(way, float)
    mid = shape.on(origin, [way])[0]
    out = shape.normal(mid[None])[0]
    u = np.cross(out, (.3, .2, 1))
    u /= np.linalg.norm(u)
    v = np.cross(out, u)
    rx, ry = r if isinstance(r, tuple) else (r, r)
    rim = np.array([mid+out*.04+(u*cos(a)*rx+v*sin(a)*ry)*(1+wobble*sin(a*3+seed)) for a in angles(n)])
    for _ in range(6):
        rim -= shape.normal(rim)*shape(rim)[:, None]
    points = np.vstack([mid[None], rim])
    normals = shape.normal(points)
    points += normals*np.array([lift]+[lift*.25]*n)[:, None]
    part.use(slot).add([V(q) for q in points], [(0, i+1, (i+1) % n+1) for i in range(n)], color, True, 0,
                       normals=[tuple(q) for q in normals])


def cap(part, c, radius, way, spread, color, n=16, rings=3):
    """A round piece of a sphere: iris, pupil or catchlight that hugs the eyeball."""
    way = V(way).normalized()
    u = way.cross(V((0, 0, 1))).normalized()
    v = u.cross(way)
    points, colors = [V(c)+way*radius], [rgb(color[0])]
    for j in range(1, rings+2):
        t = spread*min(j, rings)/rings
        r = radius*(.95 if j > rings else 1)
        for a in angles(n):
            points.append(V(c)+(way*cos(t)+(u*cos(a)+v*sin(a))*sin(t))*r)
            low = .5-.5*sin(a)*min(j, rings)/rings
            colors.append(tuple(x+(y-x)*low for x, y in zip(rgb(color[0]), rgb(color[1]))))
    faces = [(0, 1+i, 1+(i+1) % n) for i in range(n)]
    for j in range(rings):
        a, b = 1+j*n, 1+(j+1)*n
        faces += [(a+i, b+i, b+(i+1) % n, a+(i+1) % n) for i in range(n)]
    # The rings above run clockwise seen from outside.
    middle = V(c)
    first = points[faces[0][1]]-points[0], points[faces[0][2]]-points[0]
    if first[0].cross(first[1]).dot(points[0]-middle) < 0:
        faces = [tuple(reversed(f)) for f in faces]
    part.use("gloss").add(points, faces, colors, True, 0, normals=[tuple((q-middle).normalized()) for q in points])


def eye(head, look, s, c, r, way, iris, wide=.72, pupil=.5, white="fffaf0"):
    """Eyeball in the head, iris and catchlights on the gaze node."""
    way = V((s*way[0], way[1], way[2])).normalized()
    head.use("gloss").ball(c, r, white, 18, shade=.1)
    cap(look, c, r*1.012, way, wide*1.1, (INK, INK), 18, 2)
    cap(look, c, r*1.025, way, wide, iris, 18)
    cap(look, c, r*1.04, way, pupil, ("120a14", "120a14"), 16)
    # The light comes from the same side for both eyes.
    side = way.cross(V((0, 0, 1))).normalized()
    up = side.cross(way)
    cap(look, c, r*1.06, way+side*-.3+up*.32, .24, ("ffffff", "ffffff"), 10, 2)
    cap(look, c, r*1.06, way+side*.27+up*-.3, .11, ("ffffff", "ffffff"), 8, 1)


def lids(head, c, r, open_at, color, slot="fur", tilt=0.):
    """Both upper lids on one hinge through the centres of the eyes. Closed at +70 degrees."""
    lid = Clay("Lid", (0, c[1], c[2]), head)
    n = V((0, -sin(open_at), -cos(open_at)))
    for s, _ in SIDES:
        at = (s*c[0], c[1], c[2])
        lid.clay(both(ell(at, r*1.12), half(at, (s*tilt, n.y, n.z)), .008), color, 130, r*.11, slot, .02, .05)
    return lid


# --- hare ------------------------------------------------------------------

def _ear(head, s, side, outer, inner, tip, slot):
    ear = Clay("Ohr"+side, (s*.08, -.2, .785), head)
    if s < 0:
        row = [(-.08, -.2, .775, .042), (-.108, -.19, .9, .068), (-.148, -.165, 1.07, .088),
               (-.183, -.13, 1.22, .076), (-.2, -.1, 1.35, .04), (-.204, -.09, 1.395, .012)]
        face = (.1, -1, 0)
    else:
        # The other one has given up half way.
        row = [(.08, -.2, .775, .042), (.112, -.185, .9, .068), (.155, -.17, 1.035, .084),
               (.215, -.215, 1.115, .078), (.275, -.31, 1.085, .068), (.302, -.375, .985, .044), (.304, -.385, .94, .012)]
        face = (-.25, -1, 0)
    q = curve(row, 6)
    shell = tube(q, 0, (face, .46))
    push = np.array([0, -.052, .0])
    lift = np.gradient(q[:, :3], axis=0)
    lift /= np.linalg.norm(lift, axis=1, keepdims=True)
    front = push-(lift*(lift@push)[:, None])
    front = front/np.linalg.norm(front, axis=1, keepdims=True)*.045
    hollow = tube(np.column_stack([q[:, :3]+front, q[:, 3]*.72])[3:-4], 0, (face, .5))
    ear_shape = cut(shell, hollow, .02)
    if s < 0:
        ear_shape = cut(ear_shape, ell((-.262, -.13, 1.2), (.03, .1, .038)), .01)
    end = np.array(row[-1][:3])

    def paint(p, n):
        c = mix(outer, tip, np.clip(1.25-np.linalg.norm(p-end, axis=1)/.21+.25*noise(p, 30, 4), 0, 1))
        return mix(c, inner, np.clip(.7-hollow(p)*60, 0, 1))
    ear.clay(ear_shape, paint, 620, .011, slot, .04, grain=lambda p: lift[np.argmin(np.linalg.norm(p[:, None]-q[None, :, :3], axis=2), 1)])


def _crown(head):
    base, lean = V((.012, -.262, .818)), (.1, .1, 0)
    head.use("cloth").ball(base+V((0, 0, .035)), (.062, .062, .05), "24568f", 14)
    head.use("gold")
    head.lathe(base, [(.07, 0), (.08, .004), (.08, .03), (.074, .034)], "ffb52e", 20, lean)
    points, faces, n = [], [], 40
    for i, a in enumerate(angles(n)):
        peak = .036+.066*(1-abs((i % 8)/4-1))**.75
        for r, z in ((.077, .026), (.09, peak), (.082, peak), (.07, .026)):
            points.append(base+V((r*cos(a), r*sin(a), z)))
    for i in range(n):
        for k in range(3):
            faces.append((i*4+k, (i+1) % n*4+k, (i+1) % n*4+k+1, i*4+k+1))
    head.add(points, faces, "ffc23c", False)
    for i in range(5):
        a = (i*8+4)*2*pi/n
        head.use("enamel").ball(base+V((.088*cos(a), .088*sin(a), .112)), .0155, "fffaf0", 8)
        b = a+pi/5
        head.use("gloss").ball(base+V((.081*cos(b), .081*sin(b), .018)), (.012, .012, .013), "e32543" if i % 2 else "2f8577", 8)


def _vine(part, shape, origin, rows, r=.0065, color="ffb52e"):
    """Raised gold line drawn on the glaze. Rows of directions from the origin."""
    way = curve(rows, 6)
    q = shape.on(origin, way)
    part.clay(tube([(*p, r*(1.15 if 1 < i < len(q)-2 else .5)) for i, p in enumerate(q)], 0), color, 26*len(rows), .0055, "gold", 0, 0)


def _hare(golden):
    fur = "enamel" if golden else "fur"
    if golden:
        rich = coat("ffc130", "f59a12", "fff6e2", .1, .6)
        limb, sock = rich, "fff4dc"
        porcelain = lambda p, n: mix("fff8ea", "dfe6f2", .3-.7*n[:, 2])
        ear, inside, tip = "ffb825", "fff6e6", "ffb825"
    else:
        rich = coat("a9673a", "db9a5e", "fff0d4", .12, .62)
        limb, sock = rich, "fbe0b6"
        porcelain = None
        ear, inside, tip = "bf7c49", "f7a89a", "4a2b2b"
    metal = "gold" if golden else fur

    # --- body: a pear that is mostly haunch
    body = Clay("Koerper", (0, .07, .36))
    trunk = join(.12, ell((0, .135, .33), (.25, .28, .262)), ell((0, -.06, .38), (.18, .2, .2), (.35, 0, 0)))
    trunk = trunk.shift(lambda p: .006*noise(p, 24, 3))
    body.clay(trunk, rich, 1400, .015, metal, .05, grain=flow((0, -.6, .6)))
    bib = tufts(.045, [(0, -.2, .5, .1), (0, -.285, .42, .085), (0, -.315, .32, .04), (.012, -.325, .265, .008)],
                [(-.05, -.2, .48, .085), (-.085, -.26, .39, .06), (-.09, -.28, .305, .01)],
                [(.05, -.2, .48, .085), (.09, -.255, .4, .06), (.1, -.27, .325, .01)],
                [(-.02, -.23, .4, .07), (-.045, -.3, .32, .04), (-.05, -.305, .262, .008)])
    body.clay(bib, porcelain or (lambda p, n: mix("ffe0b2", "fff6e2", .5+.6*n[:, 2]+.3*noise(p, 30, 2))), 520, .012, fur, .07)
    if golden:
        o = (0, .1, .36)
        # Scrolls and cherry blossoms, the way old porcelain is painted.
        for s, _ in SIDES:
            _vine(body, trunk, o, [(s*.3, -.5, .7), (s*.5, -.15, .85), (s*.42, .3, .9), (s*.62, .6, .7), (s*.85, .55, .42)], .008, "fff3d2")
            _vine(body, trunk, o, [(s*.42, .3, .9), (s*.2, .55, .85), (s*.16, .8, .6), (s*.3, .85, .45)], .007, "fff3d2")
            for d in ((s*.5, -.12, .86), (s*.2, .62, .76)):
                _blossom(body, trunk, o, d, .044, "fffaf0", "e32543")
        ribbon = hoop((0, -.15, .5), (.172, .175), (.032, .024), (.55, 0, 0))
        body.clay(ribbon, lambda p, n: mix("173a6b", "2f6fb0", .5+.7*n[:, 2]), 320, .011, "cloth", .05)
        for s, _ in SIDES:
            loop = tube([(s*.02, .035, .62, .018), (s*.09, .06, .68, .036), (s*.145, .085, .64, .04), (s*.08, .055, .6, .024), (s*.02, .035, .615, .016)], 5, ((0, 1, .3), .55))
            body.clay(loop, "2f6fb0", 170, .011, "cloth", .09)
            body.clay(tube([(s*.02, .04, .61, .014), (s*.07, .13, .615, .03), (s*.1, .22, .6, .034)], 5, ((0, .3, 1), .3)), "24568f", 90, .011, "cloth", .07)
        body.use("gold").ball((0, .03, .625), (.028, .026, .028), "ffc23c", 10)
        body.use("gold").ball((0, -.355, .42), (.04, .04, .042), "ffc23c", 14)
        body.use("gold").ring((0, -.355, .418), .041, .006, "fff0b0", 16, None, 6)
        body.use("gloss").ball((0, -.39, .398), (.012, .009, .012), NOSE, 8)

    tail = Clay("Schwanz", (0, .385, .37))
    puff = join(.05, ell((0, .43, .4), (.092, .085, .1)), ell((0, .42, .475), (.06, .06, .06)),
                tube([(0, .43, .47, .05), (.01, .44, .54, .03), (.03, .425, .585, .006)], 4))
    tail.clay(puff.shift(lambda p: .009*noise(p, 48, 6)), "ffc130" if golden else (lambda p, n: mix("e9c49a", "fffaf0", .55+.5*n[:, 1]+.3*n[:, 2])), 260, .012, fur, .07)

    # --- head
    head = Clay("Kopf", (0, -.15, .5))
    skull = join(.075, ell((0, -.245, .65), (.208, .195, .182)), ell((-.088, -.325, .565), (.12, .105, .09)),
                 ell((.088, -.325, .565), (.12, .105, .09)), ell((0, -.39, .6), (.075, .1, .08)))
    whisk = [tube([(s*.16, -.29, .59-.03*i, .05), (s*.21, -.24, .56-.045*i, .032), (s*.245, -.19, .545-.055*i, .005)], 4) for s, _ in SIDES for i in range(2)]
    shape = join(.035, skull, *whisk)

    def face(p, n):
        if golden:
            # A white mask in a golden hood, so he still glitters from far above.
            hood = np.maximum((p[:, 1]+.315)/.03, (p[:, 2]-.765-.5*np.abs(p[:, 0]))/.025)
            return mix(porcelain(p, n), "f8a81a", hood+.5)
        c = mix("d08d54", "a9673a", (p[:, 2]-.6)/.22+.25*noise(p, 18, 5))
        c = mix(c, "e8ae72", spot(p, (0, -.42, .7), (.05, .12, .12), .8))
        for s in (-1, 1):
            c = mix(c, "ffeccb", spot(p, (s*.125, -.4, .665), (.115, .12, .115), .3))
            c = mix(c, "ffeccb", spot(p, (s*.09, -.42, .53), (.14, .13, .08), .5))
        return c
    head.clay(shape, face, 1900, .0115, fur, .045, grain=flow((0, -.5, .6)))
    if golden:
        o = (0, -.25, .63)
        # Broken once, mended with gold.
        _vine(head, shape, o, [(.2, -.4, .9), (.12, -.55, .72), (.2, -.62, .55), (.08, -.68, .42), (.12, -.72, .28)], .0052)
        _vine(head, shape, o, [(.2, -.62, .55), (.02, -.66, .6), (-.07, -.6, .72)], .0045)
        _vine(head, shape, o, [(-.8, -.1, .3), (-.85, .1, .1), (-.75, .3, .25), (-.6, .5, .1)], .006, "fff3d2")
        _crown(head)
    else:
        mop = tufts(.03, [(0, -.24, .8, .05), (.02, -.3, .86, .036), (.055, -.375, .87, .006)],
                    [(-.03, -.22, .8, .05), (-.045, -.25, .88, .034), (-.02, -.33, .93, .006)],
                    [(.03, -.2, .8, .05), (.03, -.2, .89, .03), (.075, -.24, .95, .006)],
                    [(0, -.16, .8, .05), (-.02, -.12, .87, .03), (-.05, -.1, .915, .005)])
        head.clay(mop, lambda p, n: mix("a9673a", "f0b87a", (p[:, 2]-.8)/.13), 330, .011, fur, .07)

    look = Clay("Blick", (0, -.36, .672), head)
    for s, side in SIDES:
        c = (s*.117, -.352, .672)
        eye(head, look, s, c, .088, (.3, -1, .03), ("1f4f8a", "7cc4f2") if golden else ("4a2413", "c9762c"), .8, .5 if golden else .4)
        dab(head, shape, (0, -.25, .6), (s*.62, -.66, -.17), (.036, .026), "f6bdb6" if golden else "f9b295", "skin", 14, wobble=0)
        if not golden:
            # Worried brows.
            head.clay(tube([(s*.045, -.42, .792, .007), (s*.09, -.395, .795, .013), (s*.145, -.345, .772, .006)], 4), "7a4426", 70, .008, "fur", 0, 0)
        _ear(head, s, side, ear, inside, tip, metal)
    lids(head, (.117, -.352, .672), .088, .95, "fff8ea" if golden else "c98a55", fur)

    # --- mouth: the nose never stops
    head.clay(ell((0, -.45, .512), (.043, .022, .03)), "6b2030", 80, .008, "gloss", 0, 0)
    for s in (-1, 1):
        head.clay(ell((s*.0145, -.47, .506), (.0142, .01, .027), (.12, 0, s*.06)), "fffaf0", 60, .0065, "gloss", 0, .1)
    nose = Clay("Nase", (0, -.42, .57), head)
    pads = join(.03, ell((-.04, -.435, .553), (.05, .05, .042)), ell((.04, -.435, .553), (.05, .05, .042)), ell((0, -.44, .585), (.034, .044, .04)))
    nose.clay(pads, porcelain or "fff4dc", 260, .009, fur, .05, .1)
    nose.clay(join(.014, ell((-.014, -.482, .598), (.02, .017, .0145)), ell((.014, -.482, .598), (.02, .017, .0145)), ell((0, -.484, .586), (.011, .014, .015))),
              "ffb52e" if golden else "e8656c", 110, .006, "gold" if golden else "gloss", 0, .1)
    for s in (-1, 1):
        for i in range(3):
            a = (i-1)*.33
            nose.use("gold" if golden else "straw").path([(s*.065, -.465, .56-i*.012), (s*.155, -.475, .572+a*.12-i*.01), (s*.235, -.44, .57+a*.27)],
                                                         [.0036, .003, .001], "ffd56a" if golden else "fff1d8", 3)
    if not golden:
        # Supper: a clover stalk he forgot about.
        head.use("leaf").path([(.03, -.46, .515), (.075, -.515, .515), (.135, -.545, .55)], [.006, .005, .004], "5f9a35", 5)
        for a in (-.9, .3, 1.5):
            head.leaf((.135, -.545, .55), (.135+.055*cos(a), -.555, .55+.055*sin(a)), .026, "7dbb3f")

    # --- legs
    for front in (True, False):
        s = -1
        if front:
            x = s*.105
            leg = Clay("VorderbeinL", (x, -.12, .31))
            leg.clay(join(.05, ell((x, -.115, .32), (.066, .085, .1)), tube([(x, -.12, .27, .055), (x, -.13, .17, .042), (x, -.145, .08, .036)], 4)), limb, 260, .012, metal, .05)
            paw = Clay("VorderpfoteL", (x, -.145, .085), leg)
            foot = join(.02, ell((x, -.165, .048), (.05, .062, .046)), *[ell((x+i*.028, -.215, .036), (.021, .028, .028)) for i in (-1, 0, 1)])
        else:
            x = s*.165
            leg = Clay("HinterbeinL", (x, .17, .3))
            leg.clay(join(.06, ell((s*.192, .13, .235), (.092, .175, .17), (-.3, 0, s*.1)), tube([(s*.19, .18, .17, .07), (s*.185, .235, .117, .05)], 0)), limb, 430, .013, metal, .05)
            paw = Clay("HinterpfoteL", (s*.185, .235, .08), leg)
            foot = join(.03, tube([(s*.185, .24, .062, .05), (s*.187, .13, .05, .053), (s*.19, .01, .046, .053)], 4),
                        *[ell((s*.19+i*.036, -.04, .038), (.027, .042, .034)) for i in (-1, 0, 1)])
        foot = cut(foot, half((0, 0, .004), (0, 0, 1)), .008)
        paw.clay(foot, porcelain or (lambda p, n: mix("e6b27c", sock, .5+(p[:, 2]-.05)*-6+.3*noise(p, 30, 8))), 240 if front else 330, .0105, fur, .05, .1)
        if golden and not front:
            o = (s*.192, .13, .235)
            shell = ell(o, (.092, .175, .17), (-.3, 0, s*.1))
            _vine(leg, shell, o, [(s, -.6, .5), (s, -.1, 1.), (s, .6, .5), (s, .5, -.3), (s, -.1, -.35), (s, -.15, .15), (s, .15, .2)], .0075, "fff3d2")
        mirrored(leg, leg.name[:-1]+"R")
        mirrored(paw, paw.name[:-1]+"R", next(p for p in Part.parts if p.name == leg.name[:-1]+"R"))
    finish(.26)


def finish(reach):
    """Bake creases. A joint may only shade what moves along with it."""
    face = [p.name for p in Part.parts if p.name == "Kopf" or p.parent and p.parent.name == "Kopf"]
    seen = {p.name: [p.name] for p in Part.parts}
    seen["Kopf"] = [n for n in face if n not in ("Lid", "Blick")]
    for name in face:
        if name.startswith("Ohr") or name in ("Nase", "Kiefer"):
            seen[name] = [name, "Kopf"]
    bake([p for p in Part.parts if p.name != "Blick"], reach, strength=.72, seen=seen)


def _blossom(part, shape, origin, way, r, petal, heart, wind=0.):
    """Five petals pressed onto a surface."""
    mid = shape.on(origin, [way])[0]
    out = shape.normal(mid[None])[0]
    flower(part, V(mid)+V(out)*.004, out, r, petal, heart, wind)


def flower(part, at, out, r, petal, heart, wind=0., n=5, slot="enamel"):
    at, out = V(at), V(out).normalized()
    u = out.cross(V((.2, .1, 1))).normalized()
    v = out.cross(u)
    part.use(slot, wind)
    for a in angles(n):
        d, e = u*cos(a)+v*sin(a), v*cos(a)-u*sin(a)
        rim = [d*.15, d*.55+e*.34, d*.95+e*.26, d*.86, d*.95-e*.26, d*.55-e*.34]
        height = [.05, .16, .3, .22, .3, .16]
        part.add([at+(d*.55+out*.1)*r, *[at+(q+out*h)*r for q, h in zip(rim, height)]],
                 [(0, (i+1) % 6+1, i+1) for i in range(6)], petal, True, .1)
    part.use("gloss" if slot == "enamel" else slot, wind).ball(at+out*r*.12, r*.21, heart, 8)


def hase():
    _hare(False)


def goldhase():
    _hare(True)


# --- roe deer --------------------------------------------------------------

def reh():
    red, dark = "c8713c", "8f4526"
    paint = coat(dark, red, "ffe6bf", .75, 1.3)
    body = Clay("Koerper", (0, .09, 1.))
    trunk = join(.16, ell((0, .4, 1.015), (.235, .3, .245)), ell((0, .08, .97), (.225, .34, .225)), ell((0, -.27, 1.03), (.205, .23, .245)))
    trunk = trunk.shift(lambda p: .005*noise(p, 17, 2))

    def hide(p, n):
        c = paint(p, n)
        return mix(c, "fff6e4", spot(p, (0, .72, 1.03), (.2, .16, .2), .3))
    body.clay(trunk, hide, 2100, .02, "fur", .05, grain=flow((0, -1.4, 1.35)))
    ruff = tufts(.05, *[[(x, -.4, 1.12-abs(x)*.3, .09), (x*1.3, -.485, 1.02-abs(x)*.4, .06), (x*1.4, -.5, .9-abs(x), .008)] for x in (-.075, 0, .07)])
    body.clay(ruff, lambda p, n: mix("f0c08a", "fff3dc", .4-.7*n[:, 1]*.6+.3*noise(p, 20, 3)), 380, .016, "fur", .06)
    for s, _ in SIDES:
        for i, (y, up, r) in enumerate([(-.36, .95, .026), (-.2, 1.5, .03), (-.17, .62, .034), (-.02, 1.05, .037), (.1, 1.9, .03), (.13, .5, .03),
                                        (.24, 1.15, .041), (.36, .6, .035), (.41, 1.75, .033), (.5, 1.05, .034), (.02, .33, .024), (.56, .55, .024)]):
            dab(body, trunk, (0, y, 1.), (s, .05*(i % 3-1), up*.72), (r, r*1.25), "fff3dc", seed=i)

    tail = Clay("Schwanz", (0, .66, 1.12))
    flag = tube([(0, .63, 1.13, .05), (0, .73, 1.13, .075), (0, .82, 1.04, .078), (0, .85, .93, .055), (.01, .845, .84, .008)], 6)
    tail.clay(flag, lambda p, n: mix("fffaf0", dark, n[:, 1]*1.4+n[:, 2]*.5-.35+.2*noise(p, 30, 2)), 200, .013, "fur", .04)

    neck = Clay("Hals", (0, -.33, 1.1))
    throat = tube([(0, -.3, 1.06, .175), (0, -.4, 1.2, .145), (0, -.485, 1.33, .115), (0, -.55, 1.45, .105)], 6)
    neck.clay(throat, lambda p, n: mix(mix(red, dark, n[:, 1]*.8+.15*noise(p, 20, 4)), "ffe9c6", (-n[:, 1]-.55)*3), 480, .016, "fur", .04, grain=(0, .5, -1))

    # --- head: a heart with a long soft nose
    head = Clay("Kopf", (0, -.55, 1.43))
    shape = join(.09, ell((0, -.625, 1.57), (.2, .195, .185)), ell((-.095, -.71, 1.51), (.105, .11, .095)), ell((.095, -.71, 1.51), (.105, .11, .095)),
                 tube([(0, -.72, 1.51, .125), (0, -.85, 1.462, .092), (0, -.94, 1.44, .074)], 5))

    def face(p, n):
        c = mix(red, dark, (p[:, 2]-1.64)/.1+.25*noise(p, 16, 5))
        c = mix(c, "e79a5b", spot(p, (0, -.8, 1.57), (.055, .2, .1), .7))
        c = mix(c, "fff1d8", spot(p, (0, -.9, 1.395), (.13, .22, .065), .35))
        for s in (-1, 1):
            c = mix(c, "ffe3b8", spot(p, (s*.17, -.745, 1.575), (.1, .1, .115), .35))
        return mix(c, "fff1d8", spot(p, (0, -.97, 1.46), (.1, .055, .07), .4))
    head.clay(shape, face, 1700, .0125, "fur", .04, grain=flow((0, -1., 1.45)))
    head.clay(join(.02, ell((-.022, -1.0, 1.475), (.036, .028, .028)), ell((.022, -1.0, 1.475), (.036, .028, .028)), ell((0, -1.004, 1.455), (.02, .02, .022))),
              NOSE, 160, .008, "gloss", 0, .1)
    smile = shape.on((0, -.86, 1.44), [(x, -1, z) for x, z in ((-.62, -.25), (-.4, -.42), (-.12, -.42), (0, -.3), (.12, -.42), (.4, -.42), (.62, -.25))])
    head.clay(tube([(*q, .0055) for q in smile], 4), "5a2a22", 90, .006, "skin", 0, 0)
    head.use("skin").path([(0, -1.008, 1.445), (0, -1.0, 1.42), (0, -.995, 1.408)], .005, "5a2a22", 5)

    look = Clay("Blick", (0, -.71, 1.585), head)
    c, r = (.142, -.705, 1.585), .09
    lid = lids(head, c, r, .78, "e2a56a", tilt=.12)
    for s, side in SIDES:
        eye(head, look, s, (s*c[0], c[1], c[2]), r, (.62, -1, -.02), ("3a1c12", "a8602c"), .95, .62, "fff4e6")
        dab(head, shape, (0, -.72, 1.5), (s*.85, -.7, -.1), (.042, .03), "f3a386", "skin", 14, wobble=0)
        # Lashes ride on the lid.
        for i in range(4):
            a = .2+i*.38
            foot = V((s*(c[0]+r*1.09*sin(a)), c[1]-r*1.09*cos(a)*cos(.8), c[2]+r*1.09*cos(a)*sin(.8)*.93+.004))
            way = V((s*(.25+.9*sin(a)), -.95*cos(a), .42)).normalized()
            lid.use("gloss").path([foot-way*.008, foot+way*.026+V((0, 0, .001)), foot+way*.048+V((0, 0, .018))], [.0085, .0065, .001], NOSE, 5)
        brow = shape.on((0, -.63, 1.57), [(s*.45, -.7, .62), (s*.68, -.6, .68)])
        head.clay(tube([(*brow[0], .012), (*brow[1], .007)], 0), "fff1d8", 60, .009, "fur", 0, 0)

        ear = Clay("Ohr"+side, (s*.15, -.55, 1.68), head)
        lift = .03 if s > 0 else 0
        row = [(s*.14, -.55, 1.67, .04), (s*.215, -.54, 1.76, .082), (s*.31, -.52, 1.86+lift, .1), (s*.4, -.5, 1.945+lift, .066), (s*.46, -.49, 1.995+lift, .01)]
        q = curve(row, 6)
        hollow = tube(np.column_stack([q[:, 0]-s*.004, q[:, 1]-.05, q[:, 2]-.004, q[:, 3]*.74])[2:-3], 0, ((s*.15, -1, 0), .5))
        leaf = cut(tube(q, 0, ((s*.15, -1, 0), .4)), hollow, .02)
        ear.clay(leaf, lambda p, n, h=hollow, e=np.array(row[-1][:3]): mix(mix(red, "5a2f22", 1.1-np.linalg.norm(p-e, axis=1)/.12), "ffd9c0", np.clip(.7-h(p)*55, 0, 1)),
                 520, .0125, "fur", .04, grain=(s*.7, 0, .7))
        ear.clay(tufts(.02, [(s*.19, -.575, 1.735, .025), (s*.25, -.6, 1.8, .018), (s*.3, -.6, 1.86, .004)],
                       [(s*.21, -.57, 1.72, .022), (s*.28, -.592, 1.765, .016), (s*.34, -.585, 1.81, .004)]), "fffaf0", 130, .011, "fur", 0, 0)
    # Vanity: a cherry blossom behind the ear.
    flower(head, (.19, -.655, 1.735), (.45, -.8, .5), .085, "ffc9d6", "ffc23c")
    flower(head, (.115, -.665, 1.775), (.0, -.75, .7), .052, "fff0f2", "ffc23c")
    head.use("leaf")
    head.leaf((.21, -.63, 1.72), (.3, -.7, 1.665), .032, "7dbb3f")
    head.leaf((.15, -.63, 1.77), (.06, -.67, 1.83), .026, "69963a")
    head.clay(tufts(.03, [(0, -.6, 1.74, .045), (-.02, -.68, 1.79, .03), (-.06, -.755, 1.785, .005)],
                    [(-.03, -.58, 1.74, .045), (-.07, -.63, 1.8, .028), (-.13, -.69, 1.8, .005)]), "a95a30", 190, .012, "fur", .06)

    # --- legs like a dancer
    s = -1
    x = s*.135
    for pair, hip, knee, sole in (("Vorder", (x, -.27, 1.), (s*.13, -.315, .5), (s*.13, -.285, 0)),
                                  ("Hinter", (x, .43, 1.02), (s*.145, .575, .52), (s*.145, .465, 0))):
        front = pair == "Vorder"
        leg = Clay(pair+"beinL", hip)
        if front:
            upper = join(.07, ell((x, -.27, .97), (.095, .125, .19)), tube([(x, -.275, .85, .078), (s*.132, -.3, .66, .052), (*knee, .043)], 4))
        else:
            upper = join(.08, ell((x, .43, .97), (.115, .18, .22)), tube([(x, .43, .85, .115), (s*.143, .5, .66, .06), (*knee, .043)], 4))
        leg.clay(upper, lambda p, n: mix(paint(p, n*(1, 1, .3)), "9c4f2b", (.75-p[:, 2])/.25), 460, .016, "fur", .05, 0, grain=(0, .15, -1))
        shin = Clay(pair+"pfoteL", knee, leg)
        k, f = np.array(knee), np.array(sole)
        shin.clay(join(.02, tube([(*k, .045), (*(k*.62+f*.38), .032), (*(k*.25+f*.75), .029), (*(k*.12+f*.88), .036)], 4)),
                  lambda p, n: mix("fff1d8", "9c4f2b", (p[:, 2]-.1)/.13+.4*noise(p, 30, 3)), 240, .011, "fur", .04, 0, grain=(0, 0, -1))
        for d in (-1, 1):
            hoof = cut(ell((sole[0]+d*.021, sole[1]-.018, .028), (.03, .055, .062), (.25, 0, d*.08)), half((0, 0, .002), (0, 0, 1)), .006)
            shin.clay(hoof, "3a2126", 90, .009, "gloss", .04)
        twin = mirrored(leg, pair+"beinR")
        mirrored(shin, pair+"pfoteR", twin)
    finish(.4)


# --- raccoon ---------------------------------------------------------------

def _raccoon_tail(dark, pale):
    tail = Clay("Schwanz", (0, .51, .42))
    q = curve([(0, .46, .4, .09), (.0, .62, .44, .13), (.02, .79, .55, .165), (.05, .92, .71, .175), (.07, .97, .89, .16), (.06, 1.0, 1.04, .12), (.03, 1.06, 1.14, .05), (.0, 1.1, 1.17, .008)], 9)
    edge = [0, 9, 17, 25, 33, 41, 49, len(q)-1]
    for i, (a, b) in enumerate(zip(edge, edge[1:])):
        # Each ring of fur bulges and overlaps the next.
        rows = []
        for j in range(a, b+1, 2):
            t = (j-a)/(b-a)
            rows.append((q[j], q[j, 3]*(1+.13*sin(pi*min(1, t*1.05))-.05*(t > .9))))
        if i == 6:
            rows.append((q[-1], .004))
        tail.use("fur").path([p[:3] for p, _ in rows], [float(r) for _, r in rows], dark if i % 2 else pale, 16)


def waschbaer():
    grey, dark, pale = "93837e", "3b2c38", "f7ead2"
    paint = coat("5f5158", grey, "d9c8b4", .2, .75)
    body = Clay("Koerper", (0, .12, .43))
    trunk = join(.15, ell((0, .2, .425), (.325, .36, .315)), ell((0, -.09, .44), (.25, .25, .25)))
    trunk = trunk.shift(lambda p: .008*noise(p, 19, 2))
    body.clay(trunk, paint, 1700, .018, "fur", .06, grain=flow((0, -.9, .8)))
    bib = tufts(.05, *[[(x, -.26, .52-abs(x)*.2, .1), (x*1.35, -.34, .4, .07), (x*1.5, -.335, .27+abs(x)*.3, .008)] for x in (-.1, -.01, .085)])
    body.clay(bib, lambda p, n: mix("d9c8b4", pale, .7+.4*n[:, 2]+.3*noise(p, 25, 3)), 420, .015, "fur", .07)
    for i, (x, z, r) in enumerate(((.05, -.32, .026), (-.045, -.1, .019), (.11, -.02, .015))):
        dab(body, bib, (0, -.24, .42), (x, -.2, z*.3), r, "d81f3f", "gloss", 13, .007, .1, i)
    _raccoon_tail(dark, "a99a92")

    # --- head: one cheek is full of cherries
    head = Clay("Kopf", (0, -.2, .55))
    shape = join(.09, ell((0, -.335, .69), (.285, .25, .235)), ell((-.17, -.4, .59), (.15, .15, .125)), ell((.19, -.415, .585), (.175, .17, .15)),
                 ell((0, -.56, .6), (.105, .13, .085)))
    whisk = [tube([(s*.25, -.36, .64-.05*i, .07), (s*.35, -.31, .605-.06*i, .046), (s*(.425-.015*i), -.26, .6-.075*i, .006)], 4) for s, _ in SIDES for i in range(3)]
    shape = join(.04, shape, *whisk)

    def face(p, n):
        c = mix(grey, "5f5158", (p[:, 2]-.72)/.16+.3*noise(p, 15, 6))
        c = mix(c, "4a3943", spot(p, (0, -.5, .86), (.045, .3, .2), .6))
        for s in (-1, 1):
            c = mix(c, pale, spot(p, (s*.27, -.42, .56), (.2, .22, .13), .35))
        return mix(c, pale, spot(p, (0, -.62, .58), (.15, .14, .11), .3))
    head.clay(shape, face, 2100, .0145, "fur", .05, grain=flow((0, -.7, .62)))
    # Mask and brows as crisp patches.
    twins(head, lambda s: patch(shape, tube([(s*.075, -.56, .7, .075), (s*.17, -.56, .69, .1), (s*.28, -.46, .645, .078), (s*.35, -.4, .6, .03)], 5)),
          lambda p, n: mix(dark, "57424f", .5*n[:, 2]+.2*noise(p, 30, 1)), 330, .0125, "fur", .02)
    twins(head, lambda s: patch(shape, tube([(s*.045, -.57, .785, .02), (s*.15, -.55, .84, .036), (s*.27, -.45, .81, .028), (s*.35, -.36, .75, .008)], 5), .014),
          pale, 200, .012, "fur", .03)

    look = Clay("Blick", (0, -.52, .7), head)
    for s, side in SIDES:
        eye(head, look, s, (s*.142, -.51, .7), .088, (.28, -1, .0), ("7a4a10", "ffc23c"), .74, .48)
        ear = Clay("Ohr"+side, (s*.2, -.28, .86), head)
        q = [(s*.19, -.28, .85, .085), (s*.25, -.27, .94, .096), (s*.3, -.26, 1.02, .062), (s*.315, -.26, 1.055, .016)]
        hollow = tube([(s*.225, -.345, .9, .05), (s*.265, -.34, .96, .058), (s*.295, -.32, 1.015, .022)], 5, ((0, 1, 0), .6))
        outer = cut(tube(q, 6, ((0, 1, 0), .55)), hollow, .02)
        ear.clay(outer, lambda p, n, h=hollow: mix(mix("5f5158", pale, (p[:, 2]-.99)/.05+.3*noise(p, 40, 2)), "c98d84", np.clip(.6-h(p)*60, 0, 1)), 420, .0125, "fur", .05)
        ear.clay(tufts(.02, [(s*.2, -.33, .885, .03), (s*.235, -.36, .93, .022), (s*.26, -.365, .985, .004)]), pale, 80, .012, "fur", 0, 0)
    lids(head, (.142, -.51, .7), .088, .7, dark, tilt=.3)
    head.clay(join(.02, ell((0, -.692, .652), (.05, .036, .036)), ell((0, -.695, .63), (.028, .03, .03))), NOSE, 170, .009, "gloss", 0, .1)
    mouth = shape.on((0, -.5, .6), [(x, -.6, z) for x, z in ((-.42, -.07), (-.3, -.2), (-.14, -.24), (0, -.15), (.14, -.24), (.32, -.19), (.47, -.02))])
    head.clay(tube([(*q, .008) for q in mouth], 5), dark, 130, .0075, "skin", 0, 0)
    head.clay(ell(mouth[1]+(.018, -.006, -.016), (.012, .01, .022)), "fffaf0", 50, .0065, "gloss", 0, 0)
    # The evidence. Glossy, all around the mouth.
    stain = patch(shape, join(.03, ell(mouth[5]+(.01, 0, -.008), (.046, .06, .024), (0, -.55, 0)), ell(mouth[4]+(0, 0, -.024), (.04, .05, .02)), ell(mouth[6]+(.028, .02, .022), (.017, .05, .015)),
                               ell(mouth[4]+(.035, 0, -.075), (.011, .05, .03))), .006)
    head.clay(stain, "d81f3f", 260, .0075, "gloss", 0, .05)
    for i, d in enumerate(((-.33, -.6, -.3), (-.5, -.6, -.17), (.95, -.6, .0), (-.2, -.6, -.42))):
        dab(head, shape, (0, -.5, .6), d, (.017, .014) if i else (.032, .024), "d81f3f", "gloss", 13, .007, .1, i)
    for s in (-1, 1):
        for i in range(2):
            head.use("straw").path([(s*.075, -.645, .595-.02*i), (s*.18, -.68, .6-.035*i), (s*.285, -.665, .605-.06*i)], [.0045, .0036, .001], "fffaf0", 3)
    head.use("leaf").path([(-.115, -.61, .565), (-.16, -.67, .575), (-.2, -.7, .625), (-.205, -.7, .665)], [.007, .006, .006, .008], "6b8f35", 5)
    mop = tufts(.035, [(0, -.33, .9, .06), (-.03, -.39, .97, .036), (-.08, -.46, .985, .006)], [(.03, -.3, .9, .06), (.03, -.33, .985, .034), (0, -.4, 1.035, .006)],
                [(.05, -.27, .89, .06), (.085, -.26, .97, .032), (.09, -.3, 1.03, .005)])
    head.clay(mop, lambda p, n: mix("5f5158", "b3a298", (p[:, 2]-.9)/.12), 280, .013, "fur", .06)

    # --- his cherry, only seen while he washes it
    fruit = Clay("Kirsche", (0, -.38, .3))
    fruit.clay(cut(ell((0, -.38, .3), (.056, .056, .053)), ell((0, -.38, .36), .018), .02), "e32543", 170, .01, "gloss", 0, .3)
    fruit.use("leaf").path([(0, -.38, .335), (.012, -.385, .4), (.045, -.385, .45)], [.005, .004, .006], "6b8f35", 5)

    s = -1
    for pair, x, hip, ankle in (("Vorder", s*.155, (-.13, .38), (-.15, .1)), ("Hinter", s*.18, (.3, .37), (.32, .1))):
        front = pair == "Vorder"
        leg = Clay(pair+"beinL", (x, *hip))
        leg.clay(join(.07, ell((x, hip[0], .33), (.098, .12, .14) if front else (.115, .165, .165)), tube([(x, hip[0], .26, .085), (x, *ankle, .057)], 0)),
                 lambda p, n: mix(dark, paint(p, n), (p[:, 2]-.14)/.09+.4*noise(p, 24, 5)), 380, .014, "fur", .05)
        paw = Clay(pair+"pfoteL", (x, *ankle), leg)
        long = .085 if front else .06
        foot = join(.02, ell((x, ankle[0]-.03, .052), (.062, .09 if front else .115, .052)),
                    *[tube([(x+i*.032, ankle[0]-.09, .042, .024), (x+i*.043, ankle[0]-.09-long+.012*abs(i), .028, .017)], 0) for i in (-1.5, -.5, .5, 1.5)])
        paw.clay(cut(foot, half((0, 0, .004), (0, 0, 1)), .008), lambda p, n: mix(dark, "6d5560", .3+.7*n[:, 2]), 380, .0105, "fur", .06, .1)
        twin = mirrored(leg, pair+"beinR")
        mirrored(paw, pair+"pfoteR", twin)
    finish(.34)
