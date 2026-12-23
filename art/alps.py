"""A continuous, inward-facing panorama in metres. +Y follows the gorge north.

valley.gd stretches it to the size of the pitch: WIDE times across, not in height.
Look for the castle, the pilgrims' chapel, the summit cross, the ravine fall and the
cable car, whose cabin is a node of its own.
"""
from math import cos, pi, sin, tau
from random import Random

import numpy as np
from mathutils.bvhtree import BVHTree

from clay import mix, noise
from forms import Part, V, Z, angles, radial

WIDE = 1.75


def ramp(lo, hi, x):
    t = min(1, max(0, (x-lo)/(hi-lo)))
    return t*t*(3-2*t)


def lerp(a, b, t):
    return a+(b-a)*t


def direction(a):
    return V((sin(a),cos(a),0))


# Where the lanes of game/map.gd leave the valley: x and north in metres, height of the bed,
# half width of the corridor, run of its slopes. The gorge, the farm road, the cherry gardens.
LANES = [(13, 114, 7.4, 12, 6), (-114, -57, 5, 10, 12), (114, -88, 9.6, 9, 9)]
SPRING = -15


def rim(x, north):
    """Height of the ground at the square edge of the valley, in metres, and how near a lane is."""
    r = (x*x+north*north)**.5
    h = 5.8+4.5*ramp(62, 104, r)+7.2*ramp(34, 60, north)+6.4*ramp(66, 104, north)
    near = 0
    for lx, ln, bed, half, run in LANES:
        w = ramp(half+run, half, ((x-lx)**2+(north-ln)**2)**.5)
        h, near = lerp(h, bed, w), max(near, w)
    return h, near


def passes(a):
    """How close a direction is to one of the roads, and the height where that road starts."""
    best = (0, 0)
    for x, north, bed, *_ in LANES:
        v = direction(a)
        off = abs(v.x*north-v.y*x)/(x*x+north*north)**.5 if v.x*x+v.y*north > 0 else 1
        best = max(best, (ramp(.17, .04, off), bed))
    return best


def apron(a, t):
    # The grass skirt starts under the square edge of the playable valley.
    v = direction(a)
    d = 63.34/max(abs(v.x),abs(v.y))
    x, y = (v*d)[:2]
    h, near = rim(x*WIDE, y*WIDE)
    # Run the skirt beneath the brook and its source rocks on the east edge.
    h -= 16*ramp(19, 10, abs(y*WIDE-SPRING))*ramp(52,63,x)
    top = 25+5*cos(a)+6*sin(3*a)-7*ramp(0,1,-v.y)+2*sin(17*a)
    saddle, bed = passes(a)
    return v*lerp(d,94,t) + Z*lerp(h-lerp(6, .45, near), lerp(top, bed+9, saddle), t)


def meadow(a, t):
    v = direction(a)
    foot = apron(a,1)
    ridge = 32 + 11*cos(a) + 5*sin(6*a) + 4*sin(11*a+.6) + 5*sin(4*a+2)
    ridge += 4*sin(17*a) + 2*sin(23*a+.81) - 11*ramp(.45,0,abs(sin(a)))
    saddle, bed = passes(a)
    ridge = lerp(ridge, bed+17, .85*saddle)
    width = 25 + sin(7*a)*5
    return v*(94+t*width) + Z*lerp(foot.z,ridge,t)


def roads(p, ground):
    """The lanes go on beyond the edge of the valley and wind over the passes."""
    for i, (x, north, *_) in enumerate(LANES):
        way = V((x, north, 0)).normalized()
        side = V((way.y, -way.x, 0))
        start = V((x, north, 0))*(63.6/max(abs(x), abs(north)))
        line = [start+way*q+side*(3.2*sin(q*.13+i)-3.2*sin(i))*ramp(0, 14, q) for q in range(0, 58)]
        points, paint = [], []
        for k, c in enumerate(line):
            along = (line[min(k+1, len(line)-1)]-line[max(k-1, 0)]).normalized()
            for s in (-1, -.72, -.4, .4, .72, 1):
                q = c+V((along.y, -along.x, 0))*s*3.3/WIDE
                hit = ground.ray_cast(V((q.x, q.y, 200)), V((0, 0, -1)))[0]
                points.append(V((q.x, q.y, (hit.z if hit else 0)+.34)))
                paint.append((.30, .175, .075) if abs(s) == .72 else (.46, .29, .13))
        faces = [(k*6+j, k*6+j+1, (k+1)*6+j+1, (k+1)*6+j) for k in range(len(line)-1) for j in range(5)]
        p.use("plaster").add(points, faces, paint, True, 0)


def hills(p, rng):
    """The skirt continues the meadow, then climbs into pasture and dark forest."""
    n = 224
    points, faces = [], []
    for row in range(11):
        for i in range(n):
            a = tau*i/n
            v = apron(a, row/4) if row < 4 else meadow(a, (row-4)/6)
            if row:
                v.z += rng.uniform(-.6, .6)
            points.append(v)
            if row:
                j, k = row*n+i, row*n+(i+1) % n
                faces += [(j-n, k-n, j), (k-n, k, j)]
    at = np.array(points)
    row = np.repeat(np.arange(11), n)
    paint = mix((.135, .245, .043), (.21, .31, .058), .5+.6*noise(at, .13, 3))
    paint = mix(paint, "3d6b4a", (row-3)/5+.3*noise(at, .09, 5))
    p.use("plaster").add(points, faces, [tuple(c) for c in paint], True, 0)
    roads(p, BVHTree.FromPolygons(points, faces))
    # Whole stands of fir with clearings that open towards the valley.
    count = 0
    while count < 1250:
        a, t = rng.uniform(0, tau), rng.uniform(.03, 1)**.8
        if sin(11*a+t)+.7*sin(23*a+t*.5) < -.75 and rng.random() < .85:
            continue
        count += 1
        if passes(a)[0] > .5:
            continue
        fir(p, meadow(a, t)-Z*.7, rng.uniform(5., 11.5)*(1-.33*t), rng)


def fir(p, base, size, rng):
    r = size*rng.uniform(.19, .25)/WIDE
    dark = mix("1d4a3c", "2f6446", rng.random())
    if rng.random() < .12:
        dark = mix("6c7a2e", "94862f", rng.random())  # A larch turning gold.
    turn = rng.uniform(0, tau)
    for low, high, wide in ((.05, .58, 1.), (.34, .82, .72), (.62, 1.06, .43)):
        rim = [base+radial(turn+a)*r*wide*rng.uniform(.82, 1.15)+Z*size*(low+rng.uniform(-.03, .03)) for a in angles(5)]
        p.add(rim+[base+Z*size*high], [(i, (i+1) % 5, 5) for i in range(5)],
              [tuple(dark*.62)]*5+[tuple(mix(dark, "a5b95a", .28))], False, 0)


def ridged(theta, seed):
    """Between 0 in a gully and 1 on a spur, all the way round a summit."""
    rng = np.random.default_rng(seed)
    n = rng.integers(4, 7)
    knots = np.sort(rng.uniform(0, tau, n))+rng.uniform(0, tau)
    gap = np.min([np.abs((theta-k+pi) % tau-pi) for k in knots], 0)
    return np.exp(-gap*2.6)


def massif(p, peaks, near, far, across, deep, snowline, rock, seed, firs=0):
    """Every summit is a pyramid with its own spurs. Where they meet they leave saddles."""
    rng = np.random.default_rng(seed)
    # Staggered rows, about as far apart up the slope as along it. A coarser
    # grid would draw every flank as a curtain of tall narrow faces.
    row = np.arange(deep)
    a = (np.arange(across)[:, None]+.5*(row % 2)+rng.uniform(-.3, .3, (across, deep)))*tau/across
    step = (far-near)/(deep-1)
    r = near+step*(row+rng.uniform(-.36, .36, (across, deep)))
    x, y = np.sin(a)*r, np.cos(a)*r
    flat = np.stack([x, y, 0*x], -1).reshape(-1, 3)

    def wave(scale, salt):
        return noise(flat, scale, seed+salt).reshape(x.shape)
    # A low wall closes the gaps between the summits.
    h = 6+snowline*.55*(r-near)/(far-near)+7*wave(.06, 0)
    for i, (degrees, distance, height, slope) in enumerate(peaks):
        u = degrees*pi/180
        dx, dy = x-sin(u)*distance, y-cos(u)*distance
        d = np.hypot(dx, dy)
        spur = ridged(np.arctan2(dy, dx)+.012*d, seed+i)
        cone = height-slope*d*(1.32-.62*spur)+3.2*np.sin(d*.42+i)*(d > 5)
        h = np.maximum(h, cone)
    h += 2.1*wave(.34, 1)
    # Tilted strata: cliffs and ledges that break off and set in again.
    bed = 11.
    tilt = 5*wave(.035, 7)+1.6*wave(.21, 8)
    level = (h+tilt)/bed
    part = level-np.floor(level)
    ledge = (np.floor(level)+np.clip((part-.52)/.36, 0, 1)*.8+.2*part)*bed-tilt
    h += (ledge-h)*np.clip(.62+.6*wave(.12, 9), 0, .95)
    # The foot runs out behind the range in front, or the sky would shine through below.
    t = np.clip((r-near)/26, 0, 1)
    h *= t*(2-t)
    h[:, 0] = 0
    points = np.stack([x, y, h], -1).reshape(-1, 3)
    index = np.arange(across*deep).reshape(across, deep)
    q = []
    for j in range(deep-1):
        low, high = index[:, j], index[:, j+1]
        if j % 2:
            q += [np.stack([low, np.roll(high, -1), high], -1), np.stack([low, np.roll(low, -1), np.roll(high, -1)], -1)]
        else:
            q += [np.stack([low, np.roll(low, -1), high], -1), np.stack([np.roll(low, -1), np.roll(high, -1), high], -1)]
    q = points[np.concatenate(q)]
    normal = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0])
    normal *= np.sign(normal[:, 2:]+1e-9)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    # Drop what only the far side of the ridge would see.
    middle = q.mean(1)
    towards = -(normal[:, :2]*middle[:, :2]).sum(1)/np.linalg.norm(middle[:, :2], axis=1)
    keep = towards > -.42
    q, normal, middle = q[keep], normal[keep], middle[keep]
    z, flatness = middle[:, 2], normal[:, 2]
    tone = .5+.5*noise(middle*(1, 1, 2.2), .16, seed+2)+rng.uniform(-.16, .16, len(q))
    paint = mix(rock[0], rock[1], tone*.6+1.1*(flatness-.3))
    # Every other bed of the cliffs is a warmer, paler stone.
    pale = noise(middle*(.25, .25, 1), .55, seed+6)
    paint = mix(paint, "a08f92", np.clip(pale*2-.5, 0, .55))
    # Rubble gathers on the ledges, forest climbs wherever it finds a hold.
    paint = mix(paint, mix(rock[1], "c9b7a6", .35+.4*tone), (flatness-.5)*4)
    edge = snowline*.8+11*noise(middle, .07, seed+3)+6*noise(middle, .3, seed+5)
    wood = np.clip((edge-z)/7, 0, 1)*np.clip((flatness-.27)*7, 0, 1)
    paint = mix(paint, mix("2f5a48", "557a48", tone), wood)
    line = snowline-46*np.minimum(flatness-.42, .26)+9*noise(middle, .13, seed+4)
    paint = np.where((z > line)[:, None], mix("dfe6fb", "fffaf0", .4+.6*tone), paint)
    flip = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0])[:, 2] < 0
    q[flip] = q[flip][:, ::-1]
    n = len(q)
    p.use("plaster").add([V(v) for v in q.reshape(-1, 3)], np.arange(n*3).reshape(-1, 3).tolist(),
                         [tuple(c) for c in np.repeat(paint, 3, 0)], False, 0)
    if firs:
        chance = np.clip(wood-.2, 0, 1)*(z > 24)
        for k in rng.choice(n, firs, p=chance/chance.sum()):
            spike(p, V(rng.dirichlet((1, 1, 1))@q[k]), rng.uniform(3.6, 7.2), rng)


def spike(p, base, size, rng):
    """A fir too far away for branches."""
    turn, dark = rng.uniform(0, tau), mix("1f4a3e", "3a6c48", rng.random())
    rim = [base-Z*.8+radial(turn+a)*size*.2/WIDE*1.3 for a in angles(4)]
    p.add(rim+[base+Z*size], [(i, (i+1) % 4, 4) for i in range(4)],
          [tuple(dark*.7)]*4+[tuple(mix(dark, "a5b95a", .2))], False, 0)


def height_at(peaks, degrees, distance):
    return max(h-s*(((degrees-d)*pi/180*distance)**2+(distance-r)**2)**.5 for d, r, h, s in peaks)


def range_of(rng, count, distance, low, high, slope, accents):
    """Uneven company: a few giants, the others lean on them."""
    peaks = [(360*(i+rng.uniform(-.3, .3))/count, distance+rng.uniform(-9, 9),
              low+(high-low)*rng.random()**1.6, slope*rng.uniform(.85, 1.2)) for i in range(count)]
    return [q for q in peaks if all(abs((q[0]-o[0]+180) % 360-180) > 7 for o in accents)]+accents


class Set:
    """Small buildings on the horizon. Widths shrink by WIDE before the game stretches them."""
    def __init__(self, p, degrees, distance, z, scale):
        self.p, self.o, self.s = p, direction(degrees*pi/180)*distance+Z*z, scale
        self.x = direction((degrees+90)*pi/180)
        self.y = direction(degrees*pi/180)

    def at(self, x, y, z):
        return self.o+(self.x*x+self.y*y)*self.s/WIDE+Z*z*self.s

    def prism(self, x, y, r, z0, z1, color, n=8, top=None, slot="plaster"):
        ring = lambda q, z: [self.at(x+q*cos(a), y+q*sin(a), z) for a in angles(n)]
        self.p.use(slot).strips([ring(r, z0), ring(r if top is None else top, z1)], color, False, shade=.1)

    def sheet(self, points, color, slot):
        """A flag or a window, visible from both sides."""
        q = [self.at(*c) for c in points]
        for side in (q, q[::-1]):
            self.p.use(slot).add(side, [tuple(range(len(q)))], color, False, 0)

    def house(self, x, w, d, z0, z1, peak, color, roof):
        c = [self.at(x+i*w, j*d, z) for z in (z0, z1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.p.use("plaster").add(c, [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (2, 3, 7, 6)], color, False, .1)
        e = [self.at(x+i*w*1.14, j*d*1.25, z1-.1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        e += [self.at(x-w*1.14, 0, peak), self.at(x+w*1.14, 0, peak)]
        self.p.use("tile").add(e, [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], roof, False, .1)


def castle(p, degrees, distance, z):
    s = Set(p, degrees, distance, z, 1.)
    s.prism(0, 0, 9, -9, .4, "a59a8c", 9, 6.4, "stone")
    s.house(0, 3.2, 1.9, 0, 5.2, 8.6, "f6e6c8", "4a5f94")
    for x, r, h, tip in ((-4.1, 1.25, 8.2, 12.6), (3.7, 1.5, 10.8, 16.4), (1.2, .8, 9.2, 12.8), (-1.6, .75, 7.6, 11.)):
        s.prism(x, .3, r, -1, h, "fdeed2", 8)
        s.prism(x, .3, r*1.35, h, tip, "3f5a96", 8, .02, "tile")
        s.prism(x, .3, .05, tip-.1, tip+1.5, "ffc94f", 4, None, "gold")
        s.sheet([(x, .3, tip+1.4), (x+1.5, .3, tip+1.05), (x, .3, tip+.7)], "e32543", "cloth")
        for k in range(2):
            s.sheet([(x+i*.22, .3-r*1.02, h*(.55+.2*k)+j*.42) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "ffb54a", "glow")
    for x in (-5.4, -3, 2.4, 5.4):
        s.prism(x, -2.6, .8, -3, 1.7, "d9c6a5", 6)


def chapel(p, degrees, distance, z):
    s = Set(p, degrees, distance, z, 1.15)
    s.prism(0, 0, 6, -7, .2, "7f9a4c", 9, 4.2, "leaf")
    s.house(.8, 2.3, 1.3, 0, 2.8, 4.7, "fff4de", "b8432a")
    s.prism(-2, 0, .95, 0, 5.6, "fff4de", 4)
    # An onion on top, like every pilgrims' church worth its bell.
    for r0, r1, z0, z1 in ((1.05, 1.32, 5.5, 6.2), (1.32, .95, 6.2, 7.), (.95, .28, 7., 7.7), (.28, .04, 7.7, 9.1)):
        s.prism(-2, 0, r0, z0, z1, "c23a35", 8, r1, "tile")
    s.prism(-2, 0, .06, 9, 10.2, "ffc94f", 4, None, "gold")


def ravine(p, peaks, degrees):
    """A thread of water that wanders from ledge to ledge and widens on the way."""
    v = direction(degrees*pi/180)
    side = direction((degrees+90)*pi/180)
    rows = []
    for t in np.linspace(0, 1, 26):
        r = 145-t*30
        w = .22+.5*t+.16*sin(t*31)
        drift = 1.6*sin(t*7)+.5*sin(t*19)
        z = max(height_at(peaks, degrees, q) for q in (r-2, r, r+2))+1.4
        rows.append([v*(r-2.4)+side*(drift+w*x)+Z*(z-.4*x*x) for x in (-1, -.3, .3, 1)])
    p.use("gloss").strips(rows, "d8f0fa", True, True, .1)


def cable_car(p, a, b):
    """Two pylons, a sagging rope and the red cabin that valley.gd sends across."""
    for q in (a, b):
        for s in (-1, 1):
            p.use("wood").rod(q+V((s*1.2, 0, -9)), q+Z*.6, .3, "5b3a2c", 5, .2, False)
    points = [a.lerp(b, i/14)-Z*(7*sin(pi*i/14)) for i in range(15)]
    p.use("steel").path(points, .07, "2d2a45", 3)
    cabin = Part("Gondel", points[0])
    for z0, z1, w, color, slot in ((-4.2, -2.9, 1.5, "e32543", "enamel"), (-2.9, -1.8, 1.42, "ffd88a", "glow"), (-1.8, -1.3, 1.62, "fff1d3", "enamel")):
        cabin.use(slot).box(points[0]+Z*(z0+z1)/2, (2.6*w/WIDE, 1.5*w/WIDE, z1-z0), color, bevel=.12)
    cabin.use("steel").rod(points[0]-Z*1.4, points[0], .1, "2d2a45", 5)
    far = Part("Gegenstation", points[-1])
    far.use("wood").box(points[-1]+Z*.3, (.8, .8, .5), "5b3a2c")


def alpen():
    rng = Random(4731)
    land = Part("Alpen")
    hills(land, rng)
    front = range_of(rng, 25, 152, 34, 72, 1.75, [(318, 150, 88, 2.), (52, 152, 84, 1.9), (118, 150, 74, 1.8), (226, 152, 80, 1.9), (262, 146, 90, 2.)])
    back = range_of(rng, 21, 208, 78, 128, 1.7, [
        (4, 208, 158, 2.1), (338, 212, 142, 1.8), (28, 206, 136, 1.9), (292, 210, 156, 2.),
        (268, 206, 128, 1.7), (70, 210, 140, 1.9), (150, 208, 146, 2.), (196, 210, 134, 1.8)])
    massif(land, front, 98, 160, 240, 30, 74, ("4d5480", "8f8c9f"), 11, 1500)
    far = Part("Ferne")
    massif(far, back, 150, 222, 300, 34, 92, ("5a649b", "9c9fbe"), 23)
    top = direction(292*pi/180)*210+Z*155
    side = direction(292*pi/180+pi/2)
    far.use("wood").beam(top, top+Z*9, .7, "4a3040")
    far.beam(top+Z*6.4-side*2, top+Z*6.4+side*2, .7, "4a3040")
    castle(land, 334, 121, 43)
    chapel(land, 71, 119, 45)
    ravine(land, front, 52)
    cable_car(land, direction(240*pi/180)*118+Z*46, direction(262*pi/180)*146+Z*93)
