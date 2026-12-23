"""Shared by all trees: gnarled bark, leaf clouds and the sprigs that fray their edge.

A crown is a handful of closed, lumpy clouds with large leaves laid over them. The
clouds carry colour and shadow over any distance, the leaves draw the silhouette.
"""
from math import cos, sin, tau

import numpy as np
from mathutils import Vector as V

from clay import curve, ell, half, join, mix, noise
from forms import angles, radial

PALE = "e9b877"
# Roots reach into the ground far enough for a steep slope.
SOIL = half((0, 0, -.95), (0, 0, -1), 9)


def unit(v):
    return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def spiral(n, seed=0):
    """Evenly spread directions with a little disorder."""
    rng = np.random.default_rng(seed)
    i = np.arange(n)+.5
    z, a = 1-2*i/n, i*2.39996
    r = np.sqrt(1-z*z)
    return unit(np.stack([r*np.cos(a), r*np.sin(a), z], 1)+rng.normal(size=(n, 3))*.35/np.sqrt(n/12))


# --- bark -------------------------------------------------------------------

def along(rows, twist=0.):
    """Grain that follows a limb and winds around it."""
    c = curve(np.array(rows, float), 6)[:, :3]
    middle, d = (c[1:]+c[:-1])/2, unit(np.diff(c, axis=0))

    def grain(points):
        p = np.array(points, float)
        i = np.linalg.norm(p[:, None]-middle, axis=2).argmin(1)
        out = p-middle[i]
        return unit(d[i]+twist*np.cross(d[i], unit(out)))
    return grain


def furrows(field, rows, count, depth, twist, seed=0):
    """Ribs of bark that climb around the trunk like a wrung cloth."""
    c = curve(np.array(rows, float), 6)

    def push(p):
        x = np.interp(p[:, 2], c[:, 2], c[:, 0])
        y = np.interp(p[:, 2], c[:, 2], c[:, 1])
        a = np.arctan2(p[:, 1]-y, p[:, 0]-x)
        wave = np.sin(count*a-twist*p[:, 2]+1.3*noise(p, 2.2, seed))
        return depth*(1-1.6*np.abs(wave)**1.5)+depth*.6*noise(p, 5., seed+1)
    return field.shift(push)


def bark(rows, low, high, moss, amount=.55, seed=0):
    """Dark in the furrows, warm on the ribs, moss on the north side near the ground."""
    def paint(p, n):
        tone = mix(low, high, .5+.42*noise(p, 4.4, seed)+.18*n[:, 0]-.15*n[:, 1])
        green = (n[:, 1]*.8+n[:, 2]*.5+.45*noise(p, 3.4, seed+3)-.34-.2*np.maximum(p[:, 2]-.3, 0))*2.2
        return mix(tone, moss, np.clip(green, 0, amount*1.6))
    return paint


def knothole(p, body, centre, angle, wide, high, color):
    """A dark hollow inside a swollen lip, laid onto the trunk at the given height."""
    n = 11
    out, side = np.array(radial(angle)), np.array(radial(angle+tau/4))
    c = np.array(centre, float)

    def oval(k, lift):
        aim = [out*.3+side*wide*k*cos(a)+np.array([0, 0, high*k*(sin(a)+.18*sin(2*a+1))]) for a in angles(n)]
        return [V(q)+V(out)*lift for q in body.on(c, aim, .9)]
    p.use("wood")
    lip = [oval(1.5, -.02), oval(1.3, .035), oval(1.02, .05), oval(.85, .022)]
    p.strips(lip, color, True, True)
    p.strips([oval(.9, .026), [V(body.on(c, [out], .9)[0])+V(out)*.03]], "24131f", True, True, 0)


def limb(p, rows, color, n=6, steps=2, pale=True):
    """A crooked branch. Its hidden end inside the trunk is fresh wood, seen once it breaks off."""
    q = curve(np.array(rows, float), steps)
    start = len(p.points)
    p.path(q[:, :3].tolist(), q[:, 3].tolist(), color, n)
    if pale:
        tone = mix(PALE, PALE, np.zeros(1))[0]
        for i in range(start, start+n):
            p.colors[4*i:4*i+3] = tone.tolist()
    return q


# --- leaves -----------------------------------------------------------------

def cloud(balls, seed, lump=.07, scale=3.6, k=.25):
    """Soft union of (centre, radii) with a bulging skin."""
    body = join(k, *[ell(c, r) for c, r in balls])
    return body.shift(lambda p: lump*noise(p, scale, seed))


def thicket(p, field, light, sway, tris, h, inset, seed):
    """The shade inside a cloud: a crumpled volume well below the leaves. Its facets differ in
    tone and tilt like leaves in half shade, so that no gap ever shows a plain ball."""
    rng = np.random.default_rng(seed)
    first, face = len(p.points), len(p.faces)
    p.clay(field.shift(lambda q: -inset), lambda q, n: light(q, n, -.3)*rng.uniform(.6, 1.5, (len(q), 1)),
           tris, h, "leaf", 0, 0, wind=sway)
    for i in range(first, len(p.points)):
        p.points[i] += V(p.normals[i])*rng.uniform(-.06, .1)+V(rng.normal(size=3))*.035
        p.normals[i] = None
    p.smooth[face:] = [False]*(len(p.smooth)-face)


def canopy(shadow, body, sun, centre, reach, seed):
    """One light for a whole crown. Tops glow, hollows and undersides turn cool."""
    centre, reach = np.array(centre, float), np.array(reach, float)

    def paint(p, n, lift=0.):
        p, n = np.asarray(p, float), np.asarray(n, float)
        q = (p-centre)/reach
        t = .42+.3*n[:, 2]+.3*q[:, 2]+.18*(np.linalg.norm(q, axis=1)-.8)+.13*noise(p, 2.7, seed)+lift
        return np.where((t < .5)[:, None], mix(shadow, body, t*2), mix(body, sun, t*2-1))
    return paint


def blades(p, base, along_, normal, length, width, color, sway, loose=.3, fold=.18, droop=.2, form="kite"):
    """Leaves in bulk, one row each. They keep the normal of the cloud below and so shade as one mass.

    form: "oval" is folded along a pale midrib, "rhomb" the same with fewer corners, "kite" for
    narrow leaves and petals. color: (rows, 3), sway: weight at every base.
    """
    d = unit(along_)
    n = unit(normal-d*(normal*d).sum(1, keepdims=True))
    s = np.cross(n, d)
    length, width = np.asarray(length)[:, None], np.asarray(width)[:, None]
    at = lambda t, w, h: base+d*length*t+s*width*w+n*length*h
    if form == "oval":
        rows = [at(0, 0, 0), at(.2, .4, fold), at(.58, .46, fold*.8-droop*.3), at(1, 0, -droop),
                at(.58, -.46, fold*.8-droop*.3), at(.2, -.4, fold), at(.45, 0, -droop*.12)]
        faces = [(i, (i+1) % 6, 6) for i in range(6)]
        tone, bend, side = [1.35, .8, .88, 1.25, .82, .74, 1.55], [0, .2, .6, 1, .6, .2, .45], [0, 1, 1, 0, -1, -1, 0]
    elif form == "rhomb":
        rows = [at(0, 0, 0), at(.38, .5, fold), at(1, 0, -droop), at(.38, -.5, fold), at(.45, 0, -droop*.1)]
        faces = [(i, (i+1) % 4, 4) for i in range(4)]
        tone, bend, side = [1.3, .84, 1.2, .78, 1.5], [0, .4, 1, .4, .45], [0, 1, 0, -1, 0]
    else:
        rows = [at(0, 0, 0), at(.42, .5, fold), at(1, 0, -droop), at(.42, -.5, fold)]
        faces = [(0, 1, 2), (0, 2, 3)]
        tone, bend, side = [.74, 1, 1.15, 1], [0, .4, 1, .4], [0, 1, 0, -1]
    k = len(rows)
    points = np.stack(rows, 1).reshape(-1, 3)
    normals = np.stack([unit(normal*1.+n*.5-s*q*.35+d*b*.25) for q, b in zip(side, bend)], 1).reshape(-1, 3)
    paint = np.clip(color[:, None]*np.array(tone)[None, :, None], 0, 1).reshape(-1, 3)
    weight = np.clip(np.asarray(sway)[:, None]+np.array(bend)*loose, 0, None).ravel()
    before = p.wind
    p.use("leaf")
    first = len(p.points)
    p.add([V(q) for q in points], [tuple(i+j*k for i in reversed(f)) for j in range(len(base)) for f in faces],
          [tuple(c) for c in paint], True, 0, np.repeat(d, k, 0), [tuple(q) for q in normals])
    p.sway[first:] = weight.tolist()
    p.wind = before


def sprigs(p, spots, normals, paint, sway, size, rng, leaves=4, down=.35, rise=.3, slim=.5, loose=.3, form="oval", lift=.12):
    """A fan of leaves at every spot, tilted off the cloud and heavy at the tips."""
    count = len(spots)
    n = np.repeat(normals, leaves, 0)
    helper = np.where(np.abs(n[:, 2:]) < .9, np.array([[0., 0, 1]]), np.array([[1., 0, 0]]))
    a = unit(np.cross(helper, n))
    b = np.cross(n, a)
    turn = np.repeat(rng.uniform(0, tau, count), leaves)+np.tile(np.arange(leaves)*tau/leaves, count)+rng.normal(size=count*leaves)*.25
    d = a*np.cos(turn)[:, None]+b*np.sin(turn)[:, None]+n*rng.uniform(.4, 1.6, (count*leaves, 1))*rise
    d[:, 2] -= down
    length = np.repeat(size*rng.uniform(.78, 1.25, count), leaves)*rng.uniform(.68, 1.18, count*leaves)
    base = np.repeat(spots, leaves, 0)+n*.02
    hue = np.repeat(rng.normal(size=count)*.09, leaves)+rng.normal(size=count*leaves)*.05+lift
    weight = np.array([sway(q) for q in base])
    blades(p, base, d, unit(n+unit(d)*.35), length, length*slim*rng.uniform(.85, 1.15, count*leaves),
           paint(base, n, hue), weight, loose, fold=.13, form=form)


def surface(field, centre, count, seed, others=(), hide=.05, keep=None, spare=5):
    """Spots on a cloud that no other cloud covers. Every spare-th one stays anyway: a felled
    tree or a lost branch shows the sides that used to be hidden."""
    spots = field.on(centre, spiral(count, seed), 3.)
    normals = field.normal(spots)
    good = np.ones(len(spots), bool)
    for other in others:
        if other is not field:
            good &= other(spots) > -hide
    if keep:
        good &= keep(spots, normals)
    if spare:
        good[::spare] = True
    return spots[good], normals[good]
