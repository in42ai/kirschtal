"""Boulders of the meadow: chiselled blocks under felted moss, with whatever grows round them.

All three fill the same collision box as the old sphere, 2 m wide and 1.5 m high.
"""
from math import cos, pi, sin

import numpy as np
from mathutils import Vector as V

from clay import Clay, Field, bake, both, join, mix, noise
from forms import Z, angles, radial
from kit import pick, reseed, rng, wobble

LICHEN = "e8b13c"


def block(c, r, seed, faces=15, soft=.028):
    """A lump of rock cut by random planes, edges rounded like clay."""
    dice = np.random.default_rng(seed)
    c, r = np.array(c, float), np.array(r, float)
    i = np.arange(faces)+.5
    lift, turn = 1-2*i/faces, pi*(1+5**.5)*i
    d = np.stack([np.sqrt(1-lift**2)*np.cos(turn), np.sqrt(1-lift**2)*np.sin(turn), lift], 1)
    d += dice.normal(size=d.shape)*.2
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    far = dice.uniform(.78, 1., faces)

    def f(p):
        q = ((p-c)/r)@d.T-far
        return soft*np.log(np.exp(np.clip(q/soft, -60, 60)).sum(1))*r.min()
    return Field(f, c-r*1.25, c+r*1.25)


def rock_paint(seed, light="b9a98f", dark="6f6474"):
    def paint(p, n):
        tone = .40+.42*n[:, 2]+.34*noise(p*(1, 1, 2.6), 3.2, seed)+.14*noise(p, 13, seed+9)
        c = mix(dark, light, tone)
        c = mix(c, "d9c6a0", .5*np.clip(noise(p, 7, seed+1)*2-.5, 0, 1))
        return mix(c, LICHEN, .75*np.clip((noise(p, 11, seed+2)-.72)*7, 0, 1)*(n[:, 2] > -.1))
    return paint


def moss(p, stone, seed, low, tris=420, h=.034, wide=1.):
    """Felt cushions on top that hang down in tongues and leave bald patches. wide: size of the pattern."""
    def edge(q):
        q = q/wide
        return (low/wide-q[:, 2]+.34*noise(q*(1, 1, .2), 7.5, seed)+.2*noise(q, 3.1, seed+4))*.5*wide
    lump = lambda q: (.022+.020*noise(q/wide, 10, seed+5))*wide
    cap = both(stone.shift(lump), Field(edge, stone.lo-.1*wide, stone.hi+.1*wide), .035*wide)

    def paint(q, n):
        q = q/wide
        c = mix("46692a", "8ba23c", .45+.5*noise(q, 6, seed+6)+.4*(n[:, 2]-.6))
        return mix(c, "bdb84c", .7*np.clip(noise(q, 13, seed+7)*2-.8, 0, 1))
    p.clay(cap, paint, tris, h, "fur", shade=.1, grain=Z)


def tuft(p, at, size, count=7, tones=("5b8a2c", "86ab3a", "6f9a32")):
    at = V(at)
    for i in range(count):
        d = radial(i*2.4+wobble(.4))
        tip = at+d*size*(.3+.3*rng.random())+Z*size*(.75+.4*rng.random())
        side = d.cross(Z)*size*.07
        mid = at.lerp(tip, .5)+Z*size*.12
        p.use("leaf", lambda q: .3*max(0, (q[2]-at.z)/size)).add(
            [at-side, at+side, mid+side*.9, tip, mid-side*.9], [(0, 1, 2, 4), (4, 2, 3)], pick(tones), False, .5)


def fern(p, at, size, count=6):
    at = V(at)
    for i in range(count):
        d = radial(i*2*pi/count+wobble(.3))
        s = d.cross(Z)
        last = at
        for k in range(1, 10):
            t = k/9
            c = at+d*size*t+Z*size*(.95*sin(t*2.4)*.8)
            w = size*.21*sin(min(1, t*1.3)*2.6)+.008
            m = last.lerp(c, .55)-Z*w*.25+d*size*.07
            p.use("leaf", lambda q: .22*(q-at).length/size).add([last, m+s*w, c, m-s*w], [(0, 1, 2), (0, 2, 3)],
                                                                 [tuple(mix("3f7a2c", "8fb63e", t))]*4, False, .1)
            last = c


def flower(p, at, height, kind):
    at = V(at)
    lean = V((wobble(.06), wobble(.06), height))
    head = at+lean
    sway = lambda q: .32*max(0., (q[2]-at.z)/height)
    side = V((.008, 0, 0))
    p.use("leaf", sway).add([at-side, at+side, head+side*.6, head-side*.6], [(0, 1, 2, 3)], "5f8c30", False, 0)
    petals, r, tone, heart = {"daisy": (9, .062, "fff8e6", "ffb52e"), "bell": (5, .05, "7b6be0", "f4e9ff"),
                              "pink": (6, .046, "e8548f", "ffd0e0")}[kind]
    up = V((wobble(.5), -.45+wobble(.4), 1)).normalized()
    a = up.orthogonal().normalized()
    b = up.cross(a)
    for i in angles(petals):
        d = a*cos(i)+b*sin(i)
        w = (a*-sin(i)+b*cos(i))*r*2.3/petals
        p.add([head, head+d*r*.7-w+up*.012, head+d*r+up*.006, head+d*r*.7+w+up*.012], [(0, 1, 2, 3)], tone, False, 0)
    p.ball(head+up*.01, (.018, .018, .015), heart, 6)


def garland(p, radius, ferns, tufts, flowers, kind, skip=()):
    """Plants round the foot. They sit a little inside, the ground is never level there."""
    for i in range(tufts):
        a = i*2*pi/tufts+wobble(.3)
        tuft(p, radial(a)*radius*(1+wobble(.07))-Z*.06, .24+.12*rng.random())
    for a in ferns:
        fern(p, radial(a)*radius*.98-Z*.05, .46+.1*rng.random())
    for i in range(flowers):
        a = i*2.4+.5
        flower(p, radial(a)*radius*(1.02+wobble(.08))-Z*.04, .24+.16*rng.random(), kind if i % 4 else "daisy")


def stein():
    """A broad boulder with a moss cap, a crack and a snail that has nearly made it."""
    reseed(501)
    p = Clay("Stein")
    big = block((0, 0, .34), (.98, .9, .86), 3, 17)
    low = block((.62, -.52, .06), (.44, .40, .40), 8, 13)
    body = join(.03, big, low, block((-.72, .42, .02), (.40, .44, .36), 5, 12))
    p.clay(body, rock_paint(1), 1500, .036, "stone", shade=.22)
    moss(p, big, 21, .86, 520)
    garland(p, .98, (2.5, 5.6), 9, 7, "bell")
    q = big.on((0, 0, .3), [(-.25, -.9, .62)])[0]
    s = V(q)
    p.use("skin").path([s+V((-.10, -.01, .005)), s+V((0, -.02, .012)), s+V((.09, -.02, .03)), s+V((.13, -.02, .075))], [.008, .026, .024, .016], "e2b98a", 6)
    for k in (-1, 1):
        p.rod(s+V((.13, -.02+k*.01, .08)), s+V((.155, -.02+k*.02, .135)), .004, "e2b98a", 4)
        p.ball(s+V((.156, -.02+k*.02, .138)), .008, "2a1c30", 6)
    p.use("gloss").ball(s+V((-.01, -.02, .068)), (.062, .045, .06), "d9793f", 10)
    p.ring(s+V((-.01, -.055, .068)), .03, .011, "fff0c8", 10, (pi/2, 0, 0), 5)
    bake([p], .5, 40, .7, floor=False)


def steinplatte():
    """Slabs that slid over each other. The hiking club has painted its mark on them."""
    reseed(502)
    p = Clay("Stein")
    slabs = [block((0, .02, .06), (1.0, .92, .40), 11, 15), block((.10, .12, .52), (.84, .74, .36), 14, 14),
             block((-.10, .20, .94), (.56, .52, .30), 17, 14)]
    p.clay(join(.02, *slabs), rock_paint(5, "b5ada0", "68607a"), 1700, .036, "stone", shade=.2)
    moss(p, join(.02, slabs[2], slabs[1]), 33, .98, 460)
    garland(p, .97, (.6, 3.9), 8, 6, "pink")
    for k, tone in enumerate(("e32543", "fff6e4", "e32543")):
        stripe = Field(lambda q, z=.60-.085*k: np.maximum(np.abs(q[:, 0]-.06+.1*q[:, 2])-.19, np.maximum(np.abs(q[:, 2]-z)-.041, q[:, 1])),
                       (-.2, -1., .3), (.3, 0, .75))
        p.clay(both(stripe, slabs[1].shift(lambda q: .012+0*q[:, 0])), tone, 70, .018, "enamel", shade=.05)
    bake([p], .5, 40, .7, floor=False)


def steinmann():
    """Two rocks and the cairn a hiker left behind, one pebble too tall."""
    reseed(503)
    p = Clay("Stein")
    left = block((-.34, .08, .22), (.72, .80, .66), 23, 16)
    right = block((.50, -.16, .08), (.56, .60, .46), 29, 14)
    p.clay(join(.03, left, right), rock_paint(9, "c0a988", "75646e"), 1500, .036, "stone", shade=.22)
    moss(p, left, 45, .62, 380)
    z = .50
    for i, (r, h) in enumerate(((.25, .10), (.20, .085), (.155, .08), (.11, .062), (.07, .06))):
        z += h*.86
        tone = ("a59a92", "c9b697", "8d8290", "d9c9a8", "b98a6e")[i]
        c = (.50+wobble(.035), -.16+wobble(.035), z)
        p.clay(block(c, (r, r*.85, h), 40+i, 13, .07), tone, 90, .022, "stone", shade=.2)
        z += h*.80
    garland(p, .98, (1.4, 4.4), 9, 7, "bell")
    bake([p], .5, 40, .7, floor=False)
