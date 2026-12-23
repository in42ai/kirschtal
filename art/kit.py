"""Building kit for the village: hewn beams, laid tiles, trowelled walls, flowers.

Everything is crooked on purpose. Call reseed() first in a builder so its model comes
out the same every time.

Pieces are built against a wall that faces -y. placed() turns and moves them, facades()
walks round a house and names the sections fracture.py cuts. lining() gives the breakable
version thick walls with a room behind them.
"""
from contextlib import contextmanager
from math import cos, pi, sin

import numpy as np
from mathutils import Euler, Vector as V

from clay import ell, join, mix, noise, tube
from forms import Z, angles

SIDES = ("S", "E", "N", "W")  # Facades in the order of facades().
BEAM, BEAM_LIT, BEAM_DARK = "6a3a22", "9c5f35", "472518"
PLASTER, PLASTER_LOW = "fff1d3", "f3cf92"
STONES = ("a08a72", "b59d80", "c6ad8c", "8d7c6d", "ab9076", "97887c")
TILES = ("c9502b", "b8432a", "d9653a", "e07a45", "a83b28", "cc5a33", "c04a2c")
MOSS = ("7f9a3c", "93a94a", "6b8636")
SHUTTER, SHUTTER_LIT, SHUTTER_DARK = "2f8577", "4aa893", "1f5d57"
WOODS = ("9a5b30", "ad6b39", "87492a", "b87843")
BRICK = ("b5523a", "c5654a", "a3452f")
IRON = "3b3345"
LEAVES = ("4f8f35", "6aa83c", "3c7432", "86b84a")
BLOOMS = ("e8283f", "ff5668", "c4163a", "ff8a92")

rng = np.random.default_rng(31)
pick = lambda options: options[rng.integers(len(options))]
wobble = lambda a: rng.uniform(-a, a)


def reseed(seed):
    rng.bit_generator.state = np.random.default_rng(seed).bit_generator.state


@contextmanager
def placed(p, turn=0., at=(0, 0, 0)):
    """Build at the origin facing -y, then turn (angle about z or Euler angles) and move it, grain and normals included."""
    start = len(p.points)
    yield
    matrix = Euler(turn if isinstance(turn, tuple) else (0, 0, turn)).to_matrix()
    at = V(at)
    for i in range(start, len(p.points)):
        p.points[i] = matrix @ p.points[i]+at
        p.grain[i] = tuple(matrix @ V(p.grain[i]))
        if p.normals[i]:
            p.normals[i] = tuple(matrix @ V(p.normals[i]))


def facades(p, w, d):
    """Loop over the four walls of a w x d house: index, half width, y of the wall. 0 is the street side."""
    for i, a in enumerate(angles(4)):
        p.section(SIDES[i])
        with placed(p, a):
            yield i, *((w, -d) if i % 2 == 0 else (d, -w))


@contextmanager
def aside():
    """What is built in here does not disturb the dice, so both versions of a model stay the same outside."""
    state = rng.bit_generator.state
    yield
    rng.bit_generator.state = state


def crooked(points, eave, peak, w, d, dip=.27):
    """Settled foundations, a swaying ridge and walls that lean a little."""
    q = np.array(points)
    z = np.clip(q[:, 2], 0, None)
    lift = np.clip((z-eave+.4)/(peak-eave+.15), 0, 1)
    span = np.clip(1-(q[:, 1]/(d+.57))**2, 0, 1)
    q[:, 2] -= dip*lift**1.5*span*(1-np.clip(np.abs(q[:, 0])/(w+.85), 0, 1)*.6)
    q[:, 0] += .012*z+.05*np.sin(q[:, 1]*.9+1)*np.clip(z/5, 0, 1)
    q[:, 1] += .035*np.sin(q[:, 0]*.8+.4)*np.clip(z/5, 0, 1)
    q[:, 2] += .045*np.sin(q[:, 0]*.75+.6)*np.clip((z-1)/3, 0, 1)
    return [V(v) for v in q]


def loft(p, rings, paint, ends=None, smooth=False, grain=None):
    """Quads between rings of points with a colour per face, turned outwards. The grain follows the rings."""
    points, colors, faces = [], [], []
    middle = [sum((V(q) for q in r), V((0, 0, 0)))/len(r) for r in rings]
    n = len(rings[0])

    def face(quad, tone, centre):
        quad = [V(q) for q in quad]
        normal = sum(((quad[i]-quad[0]).cross(quad[i+1]-quad[0]) for i in range(1, len(quad)-1)), V((0, 0, 0)))
        if normal.dot(sum(quad, V((0, 0, 0)))/len(quad)-centre) < 0:
            quad.reverse()
        k = len(points)
        points.extend(quad)
        colors.extend([tuple(tone)]*len(quad))
        faces.append(tuple(range(k, k+len(quad))))
    for i in range(len(rings)-1):
        for j in range(n):
            face((rings[i][j], rings[i][(j+1) % n], rings[i+1][(j+1) % n], rings[i+1][j]),
                 paint(i, j), (middle[i]+middle[i+1])/2)
    if ends is not None:
        inside = (middle[0]+middle[-1])/2
        for r, c in ((rings[0], middle[0]), (rings[-1], middle[-1])):
            face(r, ends, inside if (c-inside).length > 1e-4 else c)
    p.add(points, faces, colors, smooth, 0, grain or (middle[-1]-middle[0] if (middle[-1]-middle[0]).length > 1e-6 else Z))


def hewn(p, a, b, w, depth=None, tone=(BEAM, BEAM_LIT), rough=1., up=None):
    """A beam someone squared with an axe: bevelled, slightly bowed, never identical."""
    a, b, depth = V(a), V(b), depth or w
    d = b-a
    z = d.normalized()
    x = V(up).cross(z).normalized() if up else (V((0, 1, 0)).cross(z) if abs(z.y) < .9 else V((1, 0, 0)).cross(z)).normalized()
    y = z.cross(x)
    n = max(1, round(d.length/.85))
    c = .2*min(w, depth)
    bow = (wobble(.012)*rough*d.length, wobble(.006)*rough*d.length)
    rings = []
    for i in range(n+1):
        t = i/n
        m = a+d*t+x*(bow[0]*sin(t*pi))+y*(bow[1]*sin(t*pi))
        u, v = w/2*(1+wobble(.07)*rough), depth/2*(1+wobble(.05)*rough)
        rings.append([m+x*q*1.+y*r for q, r in ((-u+c, -v), (u-c, -v), (u, -v+c), (u, v-c), (u-c, v), (-u+c, v), (-u, v-c), (-u, -v+c))])
    grain = [[wobble(.22) for _ in range(8)] for _ in range(n)]
    loft(p.use("wood"), rings, lambda i, j: mix(tone[0], tone[1], (.75 if j % 2 else .22)+grain[i][j]), mix(tone[1], "d9a066", .35))
    if p.fracture:  # A closed heart, so a beam that is cut through shows fresh wood.
        p.strips([[m+(q-m)*.95 for q in r] for r in rings for m in [sum(r, V((0, 0, 0)))/8]], "d9a066", False, grain=z)


def cutout(p, outline, y, color, slot="wood", thick=0., edge=None, wind=0., grain=None):
    """A flat shape of (x, z) points facing -y: painted on for thick 0, else sawn from a board."""
    if thick:
        ring = lambda d, k: [(cx+(x-cx)*k, y-d, cz+(z-cz)*k) for x, z in outline]
        cx, cz = (sum(q[i] for q in outline)/len(outline) for i in (0, 1))
        tone = mix(color, color, 0)
        loft(p.use(slot, wind), [ring(0, 1), ring(thick*.75, 1), ring(thick, .96)], lambda i, j: mix(edge, edge, 0) if edge else tone*(1.1 if i else .75), tone, grain=grain)
        return
    area = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(outline, outline[1:]+outline[:1]))
    p.use(slot, wind).add([(x, y, z) for x, z in outline], [tuple(range(len(outline)))[::1 if area > 0 else -1]], color, False, 0)


def disc(x, z, r, n=14, wobbly=0.):
    """Outline for cutout()."""
    return [(x+cos(a)*r*(1+wobble(wobbly)), z+sin(a)*r*(1+wobble(wobbly))) for a in angles(n)]


def plank(p, c, size, color, rot=0., bevel=.012, slot="wood"):
    """A board in the wall plane with a light rim."""
    x, y, z = size[0]/2, size[1]/2, size[2]/2
    b = min(bevel, x*.6, z*.6, y*.9)
    turn = lambda q: V((c[0]+q[0]*cos(rot)-q[2]*sin(rot), c[1]+q[1], c[2]+q[0]*sin(rot)+q[2]*cos(rot)))
    ring = lambda u, v, h: [turn(q) for q in ((-u, h, -v), (u, h, -v), (u, h, v), (-u, h, v))]
    rings = [ring(x, z, y), ring(x, z, -y+b), ring(x-b, z-b, -y)]
    tone = mix(color, "ffffff", wobble(.05)+.03)
    along = turn((1, 0, 0) if x > z else (0, 0, 1))-turn((0, 0, 0))
    loft(p.use(slot), rings, lambda i, j: mix(tone, "ffe0b0", .2) if i else tone*.82, tone, grain=along)


def cobble(p, x, y, z, w, h, out=.12, color=None):
    """One rounded, irregular field stone set into the wall."""
    n = 8
    outline = []
    for i in range(n):
        a = (i+.5)*2*pi/n
        k = .5/max(abs(cos(a)), abs(sin(a)))**.72*(1+wobble(.09))
        outline.append((cos(a)*k*w*.98, sin(a)*k*h*.98))
    out *= 1+wobble(.3)
    lay = lambda k, d: [(x+u*k, y-d, z+v*k) for u, v in outline]
    tone = mix(color or pick(STONES), "ffffff", wobble(.09)+.04)
    loft(p.use("stone"), [lay(1, -.05), lay(1.0, out*.55), lay(.8, out*.93)],
         lambda i, j: tone*((.82, 1.02)[i]+wobble(.05)), tone*1.08)


def wall(p, width, y, z0, z1, top, low, seed, step=.34, rough=.035):
    """Trowelled plaster. Vertices are dense enough to hold the baked shadows. rough: depth of the dents."""
    n, m = max(2, round(2*width/step)), max(2, round((z1-z0)/step))
    q = np.array([(width*(2*i/n-1), y, z0+(z1-z0)*j/m) for j in range(m+1) for i in range(n+1)])
    edge = np.minimum(1, (width-np.abs(q[:, 0]))*4)
    dent = rough*noise(q, 3.1, seed)*edge
    tone = mix(low, top, (q[:, 2]-z0)/(z1-z0)*.8+.2+.14*noise(q, 2.2, seed+4))
    tone = mix(tone, "b98a55", .32*np.clip(noise(q, 1.7, seed+9)-.35, 0, 1))
    q[:, 1] -= dent
    p.use("plaster").add([tuple(v) for v in q], [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(m) for i in range(n)],
                       [tuple(c) for c in tone], True, 0)


def lining(p, width, f, z0, z1, windows=(), decor=None, tone="f2dcb2"):
    """The room side of a wall: thick, with timbers and daylight in its windows (x, z, w, h).

    Only the breakable version has it. decor(p) hangs things on the inner face, built like
    everything else facing -y at y 0. Up to half a metre deep the opening stays walkable.
    """
    if not p.fracture:
        return
    with aside(), placed(p, pi, (0, f+.28, 0)):
        n, m = max(2, round(width/.35)), max(2, round((z1-z0)/.5))
        heights = [z0+(z1-z0)*j/m for j in range(m+1)]
        rings, tones = [], []
        for i in range(n+1):
            x = width*(1-2*i/n)
            rings.append([(x, 0, z) for z in heights]+[(x, .2, z) for z in heights[::-1]])
            tones += [tuple(mix("b98a55", tone, .45+.5*j/m+wobble(.12))) for j in range(m+1)]+[tuple(mix(BRICK[0], "d9a878", .4+wobble(.2)))]*(m+1)
        p.use("plaster").strips(rings, tones, False, shade=0)
        for z in (z0+.17, z1-.12):
            hewn(p, (-width, -.02, z), (width, -.02, z), .2, .16)
        for s in (-1, 1):
            hewn(p, (s*(width-.12), -.03, z0), (s*(width-.12), -.03, z1), .2, .18)
            hewn(p, (s*(width-.16), -.02, z1-.85), (s*(width-.95), -.02, z1-.16), .13, .13)
        for x, z, w, h in windows:
            x = -x
            p.use("glow").box((x, -.005, z), (w, .02, h), "e9edd2")
            for s in (-1, 1):
                plank(p, (x+s*(w/2+.04), -.04, z), (.1, .08, h+.18), BEAM_LIT)
                plank(p, (x, -.04, z+s*(h/2+.04)), (w, .08, .1), BEAM_LIT)
            plank(p, (x, -.03, z), (.05, .05, h), "f4e3c0")
            plank(p, (x, -.03, z+h*.12), (w, .05, .05), "f4e3c0")
        if decor:
            decor(p)


def shelf(p, x, z, w, thing, count, deep=.3):
    """A board on the inner face of a lining with thing(p, x, y, z, i) standing on it."""
    plank(p, (x, -deep/2, z), (w, deep, .05), pick(WOODS), wobble(.01))
    for s in (-1, 1):
        hewn(p, (x+s*w*.4, -.02, z-.2), (x+s*w*.4, -deep+.04, z-.03), .05)
    for i in range(count):
        thing(p, x+w*((i+.5)/count-.5), -deep/2-.01, z+.025, i)


def bricks(p, x, y, z, rows, seed=0):
    """Plaster has flaked off and shows the masonry."""
    for i in range(rows):
        k = max(1, rows-abs(i-rows//2)*2+int(rng.integers(0, 2)))
        for j in range(k):
            plank(p, (x+(j-(k-1)/2)*.225+.1*(i % 2)+wobble(.012), y-.012, z+i*.108), (.205, .07, .088), pick(BRICK), wobble(.03), .014, "tile")


def leafy(p, c, size, color):
    """A folded leaf. Parts with wind are drawn from both sides."""
    a = V((wobble(1), -.55-rng.random()*.5, wobble(1)-.25)).normalized()*size
    s = a.cross(V((wobble(.5), .4, 1))).normalized()*size*.44
    c = V(c)
    top = [c, c+a*.5+s, c+a, c+a*.5-s, c+a*.48+V((0, -size*.12, 0))]
    faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    tones = [tuple(mix(color, "d8ec7a", t)) for t in (0, .12, .3, .12, .22)]
    p.use("leaf", lambda q: .1+.25*min(1, (q-c).length/size)).add(top, faces, tones, False, 0)


def bloom(p, c, r, color):
    p.use("leaf", .3).ball(c, (r, r*.8, r*.9), color, 6, (wobble(1), wobble(1), 0), smooth=False, shade=.3)


def planter(p, x, y, z, w, blooms=BLOOMS):
    """Geraniums spilling over a carved box."""
    plank(p, (x, y-.17, z), (w, .3, .22), "a8622f", 0, .03)
    plank(p, (x, y-.2, z+.115), (w+.08, .37, .05), "c98546", 0, .012)
    for i in range(3):
        plank(p, (x+(i-1)*w*.31, y-.335, z-.005), (.1, .02, .1), "e9b567", pi/4, .008)
    for i in range(int(w*17)):
        a = V((x+wobble(w*.5), y-.2+wobble(.13), z+.15+rng.random()*.16))
        leafy(p, a, .19+rng.random()*.07, pick(LEAVES))
    for i in range(int(w*5)):  # Trailing over the front.
        leafy(p, (x+wobble(w*.47), y-.35, z+.08-rng.random()*.25), .15, pick(LEAVES))
    for i in range(int(w*10)):
        high = rng.random() > .3
        c = (x+wobble(w*.49), y-(.27 if high else .39)+wobble(.07), z+(.25+rng.random()*.17 if high else .1-rng.random()*.2))
        bloom(p, c, .062+rng.random()*.03, pick(blooms))


def heart(p, x, y, z, s, color=SHUTTER_DARK):
    points = [(x+s*16*sin(t)**3/17, y, z+s*(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))/17) for t in np.linspace(0, 2*pi, 16, endpoint=False)]
    p.use("wood").add([(x, y, z)]+points, [(0, (i+1) % 16+1, i+1) for i in range(16)], color, False, 0)


def shutter(p, x, y, z, w, h, swing, paint=(SHUTTER, SHUTTER_LIT, SHUTTER_DARK)):
    """Three boards, two battens, a heart and hinges. swing opens it off the wall."""
    start = len(p.points)
    for i in range(3):
        plank(p, ((i-1)*w/3, -.02, 0), (w/3-.012, .055, h*(1+wobble(.008))), mix(paint[0], paint[1], rng.random()*.45), wobble(.006), .01)
    for s in (-1, 1):
        plank(p, (0, -.063, s*h*.34), (w*.96, .036, .1), paint[1], wobble(.02), .01)
        plank(p, (np.sign(swing)*w*.3, -.09, s*h*.34), (w*.42, .014, .035), IRON, 0, .004, "steel")
    heart(p, 0, -.0505, .02, .098, paint[2])
    for q in p.points[start:]:
        u, v = q.x-np.sign(swing)*w/2, q.y
        a = swing
        q.x, q.y, q.z = x+np.sign(swing)*w/2+u*cos(a)-v*sin(a), y+u*sin(a)+v*cos(a), z+q.z


def pane(p, x, y, z, w, h):
    """Warm light inside, a curtain either side, thick glazing bars."""
    n, m = 6, 6
    q = [(x+w*(i/n-.5), y+.012, z+h*(j/m-.5)) for j in range(m+1) for i in range(n+1)]
    tone = [tuple(mix("22304f", "c98a4e", .8*max(0, 1-((i/n-.5)**2+(j/m-.36)**2)*6))) for j in range(m+1) for i in range(n+1)]
    p.use("glass").add(q, [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(m) for i in range(n)], tone, False, 0)
    for s in (-1, 1):  # Curtains, gathered at the side.
        row = []
        for j, (t, k) in enumerate(((.5, .4), (.22, .27), (-.04, .13), (-.13, .1), (-.46, .19))):
            row.append([(x+s*w*(.5-k*i/4), y-.004-.014*(i % 2), z+h*t) for i in range(5)])
        points = [v for r in row for v in r]
        order = 1 if s < 0 else -1
        p.use("cloth").add(points, [(j*5+i, (j+1)*5+i, (j+1)*5+i+1, j*5+i+1)[::order] for j in range(4) for i in range(4)],
                           [("fffaf0", "ead9c4")[i % 2] and tuple(mix("fffaf0", "e2cdb4", i % 2)) for _ in range(5) for i in range(5)], False, .1)


def window(p, x, y, z, w=.86, h=1.12, box=True, shutters=True, sill=True,
           paint=(SHUTTER, SHUTTER_LIT, SHUTTER_DARK), frame=(BEAM, BEAM_LIT), blooms=BLOOMS):
    """Casement with curtains. paint: board, batten and heart of the shutters. box: geraniums."""
    y0 = y-.03
    pane(p, x, y0, z, w, h)
    for s in (-1, 1):
        hewn(p, (x+s*(w/2+.045), y0-.045, z-h/2-.05), (x+s*(w/2+.045), y0-.045, z+h/2+.05), .125, .16, frame, .4)
    plank(p, (x, y0-.032, z), (.055, .055, h), "f4e3c0", 0, .012)
    for t in (-.15, .2):
        plank(p, (x, y0-.03, z+h*t), (w, .048, .046), "f4e3c0", 0, .012)
    # Slightly arched lintel.
    n = 5
    arch = [[(x+(w+.34)*(i/n-.5), y0-d, z+h/2+k+.055*sin(i/n*pi)) for d, k in ((-.03, .02), (.13, .02), (.15, .045), (.15, .15), (.13, .175), (-.03, .175))] for i in range(n+1)]
    loft(p.use("wood"), arch, lambda i, j: mix(*frame, .35+.4*(j in (1, 3))+wobble(.15)), mix(frame[1], "d9a066", .3))
    if sill:
        plank(p, (x, y0-.09, z-h/2-.085), (w+.34, .26, .09), "d8c3a0", 0, .025)
    if shutters:
        for s in (-1, 1):
            shutter(p, x+s*(w/2+.325), y0-.055, z, .46, h+.08, s*(.17+rng.random()*.16), paint)
    if box:
        planter(p, x, y0-.1, z-h/2-.2, w+.22, blooms)


def oculus(p, x, y, z, r, frame=("a8622f", "d6934e")):
    """A round window in a turned frame, for gables."""
    n = 18
    glow = [tuple(mix("22304f", "c98a4e", .15))]*n+[tuple(mix("22304f", "e0a25c", .8))]
    p.use("glass").add([(x+cos(a)*r, y-.02, z+sin(a)*r) for a in angles(n)]+[(x, y-.02, z-r*.15)], [(i, (i+1) % n, n) for i in range(n)], glow, False, 0)
    p.use("wood").ring((x, y-.05, z), r+.03, .065, frame[1], n, (pi/2, 0, 0), 6)
    for size in ((.05, .05, 2*r), (2*r, .05, .05)):
        plank(p, (x, y-.045, z), size, "f4e3c0", 0, .01)


def door(p, x, y, boards=("a9552c", "b9632f", "9a4a28"), roses=("ff7f92", "ffb3bb", "f2506c"), stones=None, step=.95):
    """Round-topped planks, strap hinges and roses round a stone arch. roses=None leaves the arch bare. step: depth of the threshold."""
    r, top = .63, 1.62
    p.use("wood").box((x, y+.02, .95), (1.3, .1, 1.9), BEAM_DARK)
    n = 6
    for i in range(n):
        u0, u1 = -r+2*r*i/n+.008, -r+2*r*(i+1)/n-.008
        steps = np.linspace(u0, u1, 3)
        edge = [(u, top+max(0, r*r-u*u)**.5) for u in steps]
        ring = lambda d, k: [(x+(u-(u0+u1)/2)*k+(u0+u1)/2, y-d, v) for u, v in [(u0, .2), (u1, .2)]+edge[::-1]]
        tone = mix(pick(boards), "ffffff", wobble(.04)+.02)
        loft(p, [ring(.02, 1), ring(.085, 1), ring(.1, .82)], lambda a, b: tone*(1.16 if a else .8), tone, grain=Z)
    for z in (.62, 1.5):
        plank(p, (x-.1, y-.112, z), (.96, .022, .07), IRON, 0, .008, "steel")
        for u in (-.45, -.15, .15):
            p.use("steel").ball((x+u, y-.13, z), .018, "8d8796", 6)
        p.use("steel").ball((x+.39, y-.115, z), (.05, .02, .05), IRON, 8)
    p.use("gold").ring((x+.39, y-.15, 1.04), .066, .013, "ffb52e", 14, (pi/2, 0, 0), 6)
    p.use("gold").ball((x+.39, y-.135, 1.105), .032, "ffb52e", 8)
    # A small lit window in the door.
    p.use("glass").rod((x, y-.1, 1.72), (x, y-.112, 1.72), .14, "8a6a5c", 14, None, False)
    p.use("wood").ring((x, y-.114, 1.72), .15, .026, BEAM_LIT, 16, (pi/2, 0, 0), 6)
    plank(p, (x, y-.122, 1.72), (.026, .02, .28), BEAM_LIT)
    plank(p, (x, y-.122, 1.72), (.28, .02, .026), BEAM_LIT)
    for s in (-1, 1):
        for i in range(5):
            cobble(p, x+s*.79, y-.02, .2+i*.33, .32+.06*(i % 2), .33, .16, stones)
    for i in range(9):
        a = (i+.5)*pi/9
        c, s = cos(a), sin(a)
        start = len(p.points)
        cobble(p, 0, 0, 0, .29, .36 if i != 4 else .46, .17, "d8c09a" if i == 4 else stones)
        for q in p.points[start:]:
            u, v = q.x, q.z+.8
            q.x, q.y, q.z = x+u*s+v*c, y-.02+q.y, top-u*c+v*s
    for i, (w, d, h) in enumerate(((2.0, step, .1), (1.6, .62, .21))):
        p.use("stone").box((x, y-d/2, h/2), (w, d, h), ("b9a184", "cbb394")[i], (0, 0, wobble(.015)), .035)
    if not roses:
        return
    for s, count in ((-1, 34), (1, 24)):
        for i in range(count):
            t = i/count
            a = pi-t*1.75 if s < 0 else t*1.2
            if t < .45:
                c = (x+s*(.97+wobble(.1)), y-.2, .25+t/.45*1.35)
            else:
                b = (t-.45)/.55*(1.35 if s < 0 else .8)
                c = (x+s*cos(b)*(1.0+wobble(.09)), y-.22, top+sin(b)*(1.0+wobble(.08)))
            for _ in range(3):
                leafy(p, (c[0]+wobble(.13), c[1]+wobble(.05), c[2]+wobble(.13)), .2, pick(LEAVES))
            if i % 2:
                bloom(p, (c[0]+wobble(.12), c[1]-.07, c[2]+wobble(.12)), .075, pick(roses))


def lantern(p, x, y, z):
    p.use("steel").path([(x, y, z+.1), (x, y-.2, z+.16), (x, y-.34, z+.1), (x, y-.34, z+.02)], .02, IRON, 6)
    p.use("glow").lathe((x, y-.34, z-.3), [(.055, 0), (.088, .05), (.078, .23), (.05, .25)], "ffcf6a", 8, None, False, 0)
    for a in angles(4):
        c = (x+cos(a+.4)*.09, y-.34+sin(a+.4)*.09)
        p.use("steel").rod((*c, z-.29), (x+(c[0]-x)*.85, y-.34+(c[1]-y+.34)*.85, z-.06), .011, IRON, 4)
    p.lathe((x, y-.34, z-.07), [(.125, 0), (.1, .035), (.035, .1), (.02, .13)], IRON, 8, None, False)
    p.lathe((x, y-.34, z-.34), [(.06, 0), (.1, .02), (.1, .045)], IRON, 8, None, False)


class Roof:
    """Shape of two mirrored slopes with the ridge along y, from y0 to y1.

    Straight ones pass eave height over the wall and flare out beyond it. profile(t) bends
    them freely instead: 1 at the ridge (t 0), 0 at the edge (t 1). Places on it are given
    as the way down from the ridge in metres, run is the whole way.
    """

    def __init__(self, w, y0, y1, eave, peak, over, flare=0., sag=0., profile=None):
        self.y0, self.y1, self.sag, self.reach = y0, y1, sag, w+over
        t = np.linspace(0, 1, 160)
        self.u = t*self.reach
        self.z = eave+(peak-eave)*np.array([profile(k) for k in t]) if profile else \
            peak-(peak-eave)/w*self.u+flare*(np.clip(t-.62, 0, None)/.38)**2
        self.way = np.concatenate([[0], np.cumsum(np.hypot(np.diff(self.u), np.diff(self.z)))])
        self.run = self.way[-1]

    def height(self, u, y):
        """The surface u metres off the ridge line."""
        dip = self.sag*(1-((2*y-self.y0-self.y1)/(self.y1-self.y0))**2)*(1-min(u, self.reach)/self.reach)
        return np.interp(u, self.u, self.z)-dip

    def on(self, s, down, y, lift=0.):
        """The point on side s (-1 or 1), lift above the surface."""
        i = np.clip(np.searchsorted(self.way, down), 2, len(self.u)-1)
        du, dz = (np.array((k[i]-k[i-2])) for k in (self.u, self.z))
        size = np.hypot(du, dz)
        past = max(0, down-self.run)
        u = np.interp(down, self.way, self.u)
        return V((s*(u+(du*past-dz*lift)/size), y, self.height(u, y)+(dz*past+du*lift)/size))


def decked(p, roof, s, tails=True):
    """Boards and rafter tails under one slope, visible below the eaves."""
    y0, y1 = roof.y0, roof.y1
    n, m = 8, 6
    for top in (0, 1):
        q = [roof.on(s, roof.run*i/n, y0+(y1-y0)*j/m, 0. if top else -.13) for j in range(m+1) for i in range(n+1)]
        f = [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(m) for i in range(n)]
        if (s < 0) == bool(top):
            f = [k[::-1] for k in f]
        p.use("wood").add(q, f, BEAM, False, 0)
    lip = [[roof.on(s, roof.run, y0+(y1-y0)*j/m, k) for k in (-.13, .02)] for j in range(m+1)]
    for a, b in zip(lip, lip[1:]):
        p.add([a[0], b[0], b[1], a[1]], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], BEAM_LIT, False, 0)
    for j in range(round((y1-y0)/.62) if tails else 0):
        y = y0+.35+j*.62
        if y < y1-.2:
            hewn(p, roof.on(s, roof.run-1.2, y, -.2), roof.on(s, roof.run-.06, y, -.19), .12, .15, (BEAM, BEAM_LIT), .5)


def tiled(p, roof, rows, cols, moss=.12, tones=TILES, paint=None, tails=True, ridge=True):
    """Barrel tiles laid one by one. paint(s, down, y) may return a colour for single tiles."""
    y0, y1 = roof.y0, roof.y1
    for s in (-1, 1):
        decked(p, roof, s, tails)
        step = roof.run/rows
        wide = (y1-y0)/cols
        for i in range(rows):
            for j in range(cols):
                yc = y0+(j+.5)*wide+wobble(.018)
                a0, a1 = max(0, i*step-.03), (i+1)*step+.09+wobble(.04)
                lift = .015+rng.random()*.022+(rng.random() > .955)*.06
                tilt = wobble(.024)
                old = rng.random() < moss*(1.7 if i > rows-4 else .8)
                tone = mix(pick(tones), "ffd9a8", rng.random()*.14)
                tone = mix(tone, pick(MOSS), .72 if old else rng.random()*.08)
                own = paint and paint(s, (i+.5)*step, yc)
                if own is not None and own is not False:
                    tone = mix(own, "ffffff", rng.random()*.1)
                rows3 = []
                for a, rise in ((a0, .0), (a0+(a1-a0)*.55, .02), (a1, .05+lift)):
                    rows3.append([roof.on(s, a, yc-cos(pi*k/4)*wide*.535+tilt*(a-a0)*2, sin(pi*k/4)*.09*(1+.12*(a == a1))+rise) for k in range(5)])
                points, colors, faces = [], [], []
                turned = lambda k, m: (k+m, k+5+m, k+6+m, k+1+m) if s > 0 else (k+m+1, k+6+m, k+5+m, k+m)
                for a, b, dim in ((rows3[0], rows3[1], .84), (rows3[1], rows3[2], 1.)):
                    k = len(points)
                    points += a+b
                    colors += [tuple(tone*dim*(.93+.1*(m == 2))) for m in range(5)]+[tuple(tone*min(1, dim+.1)*(.96+.12*(m == 2))) for m in range(5)]
                    faces += [turned(k, m) for m in range(4)]
                k = len(points)  # The butt end gives each course its shadow line.
                inward = roof.on(s, a1, yc, -.05)-roof.on(s, a1, yc)
                points += rows3[2]+[q+inward for q in rows3[2]]
                colors += [tuple(mix(tone, "ffcf9a", .3))]*5+[tuple(tone*.6)]*5
                faces += [turned(k, m) for m in range(4)]
                p.use("tile").add(points, faces, colors, True, 0)
    count = round((y1-y0)/.42)
    for i in range(count if ridge else 0):
        a, b = y0+(y1-y0)*i/count-.03, y0+(y1-y0)*(i+1)/count+.045
        tone = mix(pick(tones), pick(MOSS), .5*(rng.random() < moss))
        ring = lambda y, r: [(cos(t)*r, y, roof.height(0, y)+.03+sin(t)*r*.92) for t in np.linspace(-.35, pi+.35, 7)]
        loft(p.use("tile"), [ring(a, .165), ring(b-.05, .19), ring(b, .205)], lambda k, j: tone*(1+.1*k+wobble(.03)), tone*.7)


def verge(p, roof, y, front, tones=("9a5529", "cf8742"), finial=True):
    """Carved barge boards with a wavy lower edge and crossed finials. front: -1 or 1 along y."""
    n = 22
    for s in (-1, 1):
        rings = []
        for i in range(n+1):
            down = roof.run*1.01*i/n
            deep = .17+.065*abs(sin(i*pi/2.75))
            rings.append([roof.on(s, down, y+front*out, lift) for out, lift in ((.05, .085), (.05, -deep), (-.03, -deep), (-.03, .085))])
        loft(p.use("wood"), rings, lambda i, j: mix(*tones, .25+.5*(j == 1)+wobble(.08)), mix(*tones, .4))
        if finial:
            z = roof.height(0, y)
            hewn(p, (s*.17, y+front*.09, z-.14), (-s*.25, y+front*.09, z+.38), .14, .08, tones, .5)
            p.ball((-s*.27, y+front*.09, z+.42), (.09, .055, .09), tones[1], 8)


def gable(p, roof, w, f, z0, top, low, seed, decor=None):
    """Plaster from z0 up to the roof. The breakable version is thick, decor as in lining()."""
    n, m = 2*round(w/.45), 7
    crown = [max(z0+.03, roof.height(abs(x), f)-.03) for x in np.linspace(-w, w, n+1)]
    q = np.array([(w*(2*i/n-1), f, z0+(crown[i]-z0)*j/m) for j in range(m+1) for i in range(n+1)])
    tone = mix(low, top, (q[:, 2]-z0)/(max(crown)-z0)+.1*noise(q, 2.2, seed))
    p.use("plaster").add([tuple(v) for v in q], [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(m) for i in range(n)],
                         [tuple(c) for c in tone], True, 0)
    if p.fracture:
        with aside(), placed(p, pi, (0, f+.28, 0)):
            edge = [(x, z) for x, z in zip(np.linspace(-w, w, n+1), crown)]
            ring = lambda y: [(-w, y, z0-.02), (w, y, z0-.02)]+[(x, y, z-.05) for x, z in edge[::-1]]
            p.use("plaster").strips([ring(.18), ring(0)], "f2dcb2", False)
            hewn(p, (-w, -.02, z0+.1), (w, -.02, z0+.1), .2, .16)
            hewn(p, (0, -.02, z0), (0, -.02, max(crown)-.1), .18, .16)
            if decor:
                decor(p)


def stack(p, x, y, z0, z1, r, bricky=False, cap=True, sides=(0, 1, 2, 3), course=.235):
    """A stone chimney with clay pots under a little tiled hat. sides: 0 street, 1 right, 2 back, 3 left."""
    n = round((z1-z0)/course)
    for i in range(n):
        z = z0+i*course
        k = r-.051*i*course+wobble(.012)
        p.use("stone").box((x, y, z), (2*k-.06, 2*k-.06, course+.015), "8d7c6d")
        for j in sides:
            with placed(p, j*pi/2, (x, y, z)):
                for q in range(2):
                    u, w = (q-.5)*k+(.09 if (i+j) % 2 else -.09), k*(1.12 if (q+i+j) % 2 else .9)
                    if bricky:
                        plank(p, (u, -k+.02, 0), (w-.02, .1, course-.025), pick(BRICK), wobble(.025), .018, "tile")
                    else:
                        cobble(p, u, -k+.05, 0, w, course-.01, .075, pick(STONES+BRICK[:1]))
    top = z0+n*course
    p.use("stone").box((x, y, top-.02), (2.33*r, 2.33*r, .11), "b59d80", (0, 0, .04), .035)
    if cap:
        p.use("tile")
        for a in angles(4):
            p.box((x+.84*r*cos(a+pi/4), y+.84*r*sin(a+pi/4), top+.14), (.14, .14, .24), "a3452f", None, .015)
        for s in (-1, 1):
            for i in range(4):
                p.box((x+s*.56*r, y+(i-1.5)*.65*r, top+.36+wobble(.01)), (1.44*r, .7*r, .05), pick(TILES), (0, s*.62, wobble(.05)), .015)
        p.rod((x, y-1.28*r, top+.36+.42*r), (x, y+1.28*r, top+.36+.42*r), .075, TILES[0], 8, None, True)
    return top


def boards(p, width, f, z0, z1, tones, wide=.3, notch=.07, grain=None):
    """Upright cladding, one board at a time, with a carved lower edge. z1 may be a function of x."""
    top = z1 if callable(z1) else lambda x: z1
    n = round(2*width/wide)
    k = 2*width/n
    for i in range(n):
        x = -width+(i+.5)*k
        c, drop = k/2-.008, wobble(.015)
        cutout(p, [(x-c, top(x-c)), (x-c, z0+notch+drop), (x-c*.4, z0+drop), (x+c*.4, z0+drop), (x+c, z0+notch+drop), (x+c, top(x+c))],
               f+.03, mix(pick(tones), "ffffff", wobble(.05)+.03), "wood", .05+wobble(.012), grain=grain)


def footing(p, width, f, skip=(0, 0), rows=3, stones=STONES):
    """Uneven courses of field stones, higher at the corners. skip: gap for a door."""
    for r in range(rows):
        x = -width
        while x < width-.08:
            w = min(rng.uniform(.34, .62), width-x)
            if width-x-w < .2:
                w = width-x
            if not skip[0] < x+w/2 < skip[1]:
                if r < rows-1 or abs(x+w/2) > width-1.0 or rng.random() > .55:
                    cobble(p, x+w/2, f, .15+r*.275+wobble(.015), w-.02, .285, .17, pick(stones))
            x += w


def quoins(p, width, f, z0, z1, tone="e6d3ae", corners=(-1, 1)):
    """Dressed corner stones, long and short in turn."""
    n = round((z1-z0)/.36)
    h = (z1-z0)/n
    for i in range(n):
        for s in corners:
            w = (.62 if i % 2 else .36)+wobble(.03)
            c = V((s*(width-w/2+.05), f, z0+(i+.5)*h))
            p.use("stone").box(c, (w, .14, h-.03), [tuple(mix(tone, pick(STONES), rng.random()*.35))]*16, (0, wobble(.012), 0), .03)


def barrel(p, x, y, r=.36, h=.85, water=False):
    for i in range(12):
        a0, a1 = i*2*pi/12+.02, (i+1)*2*pi/12-.02
        ring = lambda t: [(x+cos(a)*k, y+sin(a)*k, t*h) for a, k in ((a0, r*(.86+.16*sin(t*pi))), (a1, r*(.86+.16*sin(t*pi))), (a1, r*.7), (a0, r*.7))]
        tone = mix(pick(WOODS), "ffffff", wobble(.05))
        loft(p.use("wood"), [ring(t) for t in (0, .25, .5, .75, 1)], lambda k, j: tone*(1+wobble(.04)), tone*1.15)
    for t in (.14, .4, .66, .9):
        k = r*(.875+.16*sin(t*pi))
        p.use("steel").lathe((x, y, t*h-.03), [(k, 0), (k+.012, .012), (k+.012, .05), (k, .062)], "7d7a8c", 18, None, True)
    p.use("gloss" if water else "wood").lathe((x, y, h*.86), [(.01, 0), (r*.8, .002)], "4f94b8" if water else BEAM_DARK, 14)


def pot(p, x, y, s=1., colors=BLOOMS):
    p.use("tile").lathe((x, y, 0), [(.13*s, 0), (.2*s, .26*s), (.235*s, .27*s), (.235*s, .34*s), (.19*s, .35*s), (.18*s, .3*s)], "c9633a", 12)
    for i in range(int(20*s)):
        a = rng.uniform(0, 2*pi)
        r = rng.random()**.5*.24*s
        leafy(p, (x+cos(a)*r, y+sin(a)*r, .36*s+rng.random()*.22*s), .2*s, pick(LEAVES))
    for i in range(int(12*s)):
        a = rng.uniform(0, 2*pi)
        r = rng.random()**.5*.27*s
        bloom(p, (x+cos(a)*r, y-.04+sin(a)*r, (.52+rng.random()*.17)*s), .075*s, pick(colors))


def logs(p, x, y):
    """Firewood stacked under the side windows."""
    z = .1
    for row in range(5):
        n = 11-row % 2
        for i in range(n):
            r = .1+wobble(.014)
            cx = x+(i-(n-1)/2)*.212
            bark = mix(pick(("6f4a30", "7d5638", "5d3d2a")), "ffffff", wobble(.05)+.03)
            ring = lambda d, k: [(cx+cos(a)*r*k, y-d, z+sin(a)*r*k) for a in np.arange(7)*2*pi/7]
            loft(p.use("wood"), [ring(.02, 1), ring(.44+wobble(.03), 1)], lambda a, b: bark*(1+wobble(.1)), mix("e6b878", "f5d6a0", rng.random()))
        z += .182
    for s in (-1, 1):
        hewn(p, (x+s*1.24, y-.22, 0), (x+s*1.24, y-.22, 1.12), .1, .1)


def ivy(p, corner, y, count=260):
    """Creeps up the corner post and spreads under the storey beam."""
    for i in range(count):
        t = rng.random()**.8
        z = .15+t*3.7
        spread = .14+.42*(1-t)*rng.random()+(.24*rng.random() if 2.2 < z < 2.9 else 0)
        leafy(p, (corner+rng.random()*spread*2-.12, y-.16-rng.random()*.05, z), .17+rng.random()*.08, pick(LEAVES[:3]))


def awning(p, x0, x1, top, low, n, colors, sag=.08, hem=.17, wind=.45, patch=None):
    """Striped cloth from the edge top=(y, z) to low=(y, z). It bellies out and its hem flaps."""
    m, h = 6, (x1-x0)/n
    face = 1 if low[0] < top[0] else -1

    def spot(x, t):
        droop = sag*sin(pi*t)+.05*t*sin(pi*(x-x0)/(x1-x0))+.018*t*sin(x*9.)
        return (x, top[0]+(low[0]-top[0])*t, top[1]+(low[1]-top[1])*t-droop)
    drop = lambda q: abs((q[1]-top[0])/(low[0]-top[0]))
    for i in range(n):
        tone = mix(colors[i % len(colors)], "ffe9c0", rng.random()*.07)
        xs = [x0+h*(i+k/2) for k in range(3)]
        q = [spot(x, j/m) for j in range(m+1) for x in xs]
        order = 1 if face > 0 else -1
        p.use("cloth", lambda v: wind*min(1, drop(v))**1.5).add(q, [(j*3+k+3, j*3+k+4, j*3+k+1, j*3+k)[::order] for j in range(m) for k in range(2)],
                                                       [tuple(tone*(1-.12*(k != 1))) for j in range(m+1) for k in range(3)], True, .1, (0, 1, 0))
        edge = spot(xs[1], 1)
        rim = [(xs[0], edge[1], spot(xs[0], 1)[2]), edge, (xs[2], edge[1], spot(xs[2], 1)[2])]
        flap = [(edge[0]-cos(a)*h/2, edge[1]-face*.015, edge[2]-.07-sin(a)*hem) for a in np.linspace(0, pi, 6)]
        p.use("cloth", lambda v: wind*(1+min(1, max(0, edge[2]-v[2])/hem)*.9)).add(
            rim+flap, [tuple([0]+list(range(3, 9))+[2, 1])[::order]], [tuple(tone)]*3+[tuple(tone*.93)]*6, False, 0, (0, 0, 1))
    if patch:
        x, t, r, color = patch
        c = [spot(x+a, t+b) for a, b in ((-r, -r*.8), (r, -r*.7), (r*.9, r*.8), (-r*1.1, r*.7))]
        p.use("cloth", lambda v: wind*min(1, drop(v))**1.5).add([(a, b-face*.012, z+.012) for a, b, z in c], [(3, 2, 1, 0)[::order]], color, False, 0)
        for a, b in zip(c, c[1:]+c[:1]):
            for k in (.2, .5, .8):
                m0 = V(a).lerp(V(b), k)+V((0, -face*.02, .02))
                d = ((V(a)+V(b))/2-sum((V(v) for v in c), V((0, 0, 0)))/4).normalized()*.035
                p.path([m0-d, m0+d], .007, "fff3d3", 4)


def garland(p, a, b, sag, colors, size=.17, gap=.24):
    """A slack string with pennants that flutter."""
    a, b = V(a), V(b)
    n = max(3, round((b-a).length/gap))
    line = lambda t: a+(b-a)*t-Z*sag*4*t*(1-t)
    p.use("cloth").path([line(i/12) for i in range(13)], .011, "f6e7c4", 4)
    for i in range(n):
        q, r = line((i+.18)/n), line((i+.82)/n)
        tip = (q+r)/2-Z*size*1.35
        p.use("cloth", lambda v: .65*min(1, max(0, (q.z-v.z)/size))).add([q, tip, r], [(0, 1, 2)], colors[i % len(colors)], False, .15)


def bracket(p, x, y, z, out):
    """A wrought iron arm with a curl. Returns the point where the sign hangs."""
    p.use("steel").path([(x, y+.05, z), (x, y-out, z)], .024, IRON, 6)
    p.path([(x, y, z-.42), (x, y-out*.35, z-.36), (x, y-out*.72, z-.03)], .018, IRON, 6)
    curl = [(x, y-out*.3+cos(a)*(.13-a*.014), z+.12+sin(a)*(.13-a*.014)) for a in np.linspace(-1.6, 5.2, 11)]
    p.path(curl, .014, IRON, 5)
    p.ball((x, y-out, z), .045, IRON, 6)
    return V((x, y-out+.06, z))


def crate(p, x, y, z, w, d, h):
    """An open fruit box of rough slats. y is its middle."""
    p.use("wood").box((x, y, z+.02), (w-.05, d-.05, .04), BEAM_LIT)
    for s in (-1, 1):
        for k in range(2):
            plank(p, (x, y+s*(d/2-.015), z+h*(.27+.5*k)), (w, .03, h*.42), pick(WOODS+("d6a25e",)), wobble(.015), .008)
            p.box((x+s*(w/2-.015), y, z+h*(.27+.5*k)), (.03, d-.05, h*.42), pick(WOODS), None, .008)


def heap(p, x, y, z, w, d, fruit, n):
    """fruit(p, x, y, z) piled up in a crate, higher in the middle."""
    k = max(1, round((n*w/d)**.5))
    rows = max(1, round(n/k))
    for j in range(rows):
        for i in range(k):
            u, v = (i+.5+wobble(.22))/k-.5, (j+.5+wobble(.22))/rows-.5
            fruit(p, x+u*w, y+v*d, z+.09*(1-3*(u*u+v*v))+wobble(.015))


def loaf(p, x, y, z, size=.2, kind=0, turn=0.):
    """Bread standing on z: 0 round, 1 long, 2 bun."""
    long, wide, high = ((1, 1, .62), (1.75, .62, .55), (.62, .62, .48))[kind]
    crust = pick(("dc9644", "cb8036", "e6a955", "c0722f"))
    with placed(p, turn, (x, y, z)):
        p.use("skin").ball((0, 0, size*high*.45), (size*long, size*wide, size*high), crust, 10, shade=.3)
        for i in range((2, 4, 1)[kind]):
            u = (i-((2, 4, 1)[kind]-1)/2)*size*(.55, .72, 1)[kind]
            lift = size*high*(1.42-.5*(u/(size*long))**2)
            p.use("skin").box((u, 0, lift), (size*.13, size*wide*1.05, size*.09), "f4d79c", (0, 0, .45), size*.04)


def sack(p, x, y, s=1., turn=0., tone="ead9b4"):
    """A tied flour sack, slumped to one side."""
    with placed(p, turn, (x, y, 0)):
        body = join(.1*s, ell((0, 0, .22*s), (.31*s, .25*s, .25*s)), ell((.03*s, 0, .42*s), (.23*s, .19*s, .17*s)),
                    tube([(.05*s, 0, .52*s, .1*s), (.08*s, -.01, .6*s, .055*s), (.13*s, -.03*s, .68*s, .085*s)]))
        body = body.shift(lambda q: .012*s*np.sin(np.arctan2(q[:, 1], q[:, 0])*7+q[:, 2]*4)*np.clip(q[:, 2]/s, 0, .8))
        p.clay(body, lambda q, n: mix(mix(tone, "b9935c", .5), tone, q[:, 2]/(.5*s)+.1*noise(q, 9)), 540, .022*s)
        p.use("cloth").ring((.08*s, -.01, .59*s), .078*s, .022*s, "c0392f", 10, (0, .3, 0), 5)


def wisp(p, x, y, z, h, size=.12, lean=.25):
    """The smell of something good, cut from felt: a curling ribbon that sways."""
    n = 14
    a = rng.uniform(0, 6)
    left, right = [], []
    for i in range(n+1):
        t = i/n
        c = V((x+lean*t+sin(t*7.5+a)*size*(.4+t), y+cos(t*5+a)*size*.35, z+h*t))
        w = size*.75*sin(pi*min(1, t*.96+.04))**.6
        left.append(c-V((w, w*.5*sin(t*4+a), w*.3*cos(t*7.5+a))))
        right.append(c+V((w, w*.5*sin(t*4+a), w*.3*cos(t*7.5+a))))
    tone = [tuple(mix("f2dfc0", "fffaf0", i/n)) for i in range(n+1)]
    p.use("cloth", lambda q: .25+.75*min(1, max(0, (q[2]-z)/h))).add(left+right, [(i, n+1+i, n+2+i, i+1) for i in range(n)], tone*2, True, 0)
