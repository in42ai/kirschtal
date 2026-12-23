"""Knödel, prize glutton of the cherry festival, with everything he needs for a long afternoon.

The dog is modelled around x = 0 and pushed into his chair at the end. His head is
shared with the charging version, so every moving part of the face hangs below "Kopf".
"""
from math import cos, pi, sin, tau
from random import Random

import numpy as np
from mathutils import Euler

from clay import Clay, bake, block, both, curve, cut, ell, half, hoop, join, mirrored, mix, noise, tube
from forms import LEAF, PINE, V, Part, angles, radial, rgb

FUR, FUR_LIT, FUR_DEEP = "e39a55", "fccb86", "b4652f"
SPOT, SPOT_LIT = "7c3b26", "a85a35"
MILK, MILK_DEEP = "fff2d8", "f0c796"
LIP = "54242f"
NOSE = "2b1828"
PAD = "e58a80"
CHERRY, CHERRY_DEEP, CHERRY_LIT = "e32543", "a50d2c", "f2303f"
JUICE = "c80f33"
NAVY = "24408c"
TEAL, TEAL_DEEP = "2f8577", "1f5d57"
CREAM = "fff4d6"
GOLD = "ffb93d"
ENAMEL = "fff6e0"
IRON = "3b3345"
WOOD, WOOD_LIT = "a8622f", "d8954d"

SEAT = V((-.88, 0, 0))
BOWL = V((.926, -.064, .06))


def ramp(value, a, b):
    t = np.clip((value-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def fur(p, n):
    """Lit from above, deep in the folds, with a little hand-painted unevenness."""
    base = mix(FUR_DEEP, FUR, .62+.45*n[:, 2]+.16*noise(p, 9, 2))
    return mix(base, FUR_LIT, .55*ramp(n[:, 2], .35, 1))


def milk(p, n):
    return mix(MILK_DEEP, MILK, .82+.3*n[:, 2]+.08*noise(p, 8, 4))


def blend(a, b, t):
    return a+(b-a)*t[:, None]


def spot(p, n):
    return mix(SPOT, SPOT_LIT, .35+.45*n[:, 2]+.12*noise(p, 9, 6))


def cherry(part, at, r, lean=(0, 0, 0), color=CHERRY, stem=0., leaf=False, n=14):
    """Heart shaped with a dimple. The stem grows out of it."""
    at = V(at)
    f = Euler(lean).to_matrix()
    profile = [(0, -.93), (.42, -.86), (.8, -.55), (.99, -.08), (.98, .34), (.77, .72), (.42, .88), (.14, .78), (0, .7)]
    rings = [[at+f @ V((k*r*cos(a), k*r*sin(a), z*r)) for a in angles(n)] if k else [at+f @ V((0, 0, z*r))]
             for k, z in profile]
    part.use("gloss").strips(rings, color, shade=.38)
    if stem:
        tip = at+f @ V((stem*.3, .02, r*.7+stem))
        part.use("leaf").path([at+f @ V((0, 0, r*.66)), at+f @ V((stem*.05, 0, r*.7+stem*.5)), tip],
                              [r*.075, r*.06, r*.12], PINE, 5)
        if leaf:
            side = f @ V((stem*1.05, -.05, -stem*.12))
            part.leaf(tip, tip+side, r*.42, LEAF)


# --- the rug and what is on it ----------------------------------------------

def ground(x, y):
    """Height of the rug: soft waves, pressed flat by the chair and the bowl."""
    flat = max(0, 1-max(0, ((x-.926)**2+(y+.06)**2)**.5-.75)*3)
    flat = max(flat, min(1, max(0, 1.15-abs(x+.88))*2)*min(1, max(0, .85-abs(y))*3))
    return .034+(1-flat)*(.017*sin(x*5.1+y*3)+.012*sin(x*2.3-y*6.4))+.004*flat


def rug():
    p = Clay("Decke")
    p.use("cloth")
    nx, ny = 24, 14

    def at(i, j):
        x, y = (i/nx-.5)*4, (j/ny-.5)*2.4
        # The near left corner has been folded over by somebody's nose.
        fold = x+y+2.62
        x, y = x+.035*sin(j*.9), y+.03*sin(i*.7)
        z = ground(x, y)
        if fold < 0:
            x, y, z = x-fold*1.05, y-fold*1.05, z+.05+min(.05, -fold*.12)
        return V((x, y, z))
    tones = (CREAM, "f27a72", "cf1f3f")
    for j in range(ny):
        for i in range(nx):
            quad = [at(i, j), at(i+1, j), at(i+1, j+1), at(i, j+1)]
            p.add(quad, [(0, 1, 2, 3)], tones[i % 2+j % 2], shade=0, grain=(1, 0, 0))
    for j in range(ny):
        for i, d in ((0, -1), (nx, 1)):
            if i == 0 and j < 2:
                continue
            a, b = at(i, j), at(i, j+1)
            for t in (.2, .5, .8):
                q = a.lerp(b, t)
                p.rod(q, q+V((d*.1, .02*sin(j*5+t*9), .012-q.z)), .011, CREAM if j % 2 else CHERRY, 4, .017)
    for i in range(nx):
        for j in (0, ny):
            p.rod(at(i, j), at(i+1, j), .012, "cf1f3f" if i % 2 else CREAM, 4)
    return p


def thermos(p, x, y):
    z = ground(x, y)
    p.use("enamel").lathe((x, y, z), [(.1, 0), (.112, .02), (.112, .13)], TEAL, 16)
    p.lathe((x, y, z), [(.1125, .13), (.1125, .25)], CREAM, 16)
    p.lathe((x, y, z), [(.112, .25), (.112, .37), (.1, .405), (.07, .43)], TEAL, 16)
    p.use("steel").ring((x, y, z+.13), .113, .008, "dfe9f2", 16, k=5)
    p.ring((x, y, z+.25), .113, .008, "dfe9f2", 16, k=5)
    p.lathe((x, y, z), [(.06, .42), (.062, .47), (.05, .485)], "dfe9f2", 12)
    p.use("wood").ball((x, y, z+.5), (.05, .05, .035), WOOD_LIT, 10)
    p.use("enamel").path([(x-.1, y, z+.33), (x-.18, y-.01, z+.3), (x-.18, y-.01, z+.17), (x-.1, y, z+.11)], .018, TEAL_DEEP, 7)
    # The cup it came with, half full.
    c = (x+.2, y-.2, ground(x+.2, y-.2))
    p.lathe(c, [(.055, 0), (.08, .1), (.074, .102), (.066, .075)], CREAM, 14)
    p.use("gloss").lathe(c, [(.068, .076), (0, .077)], "6b2c1a", 14)


def sandwich(p, x, y, yaw):
    z = ground(x, y)
    f = Euler((0, 0, yaw)).to_matrix()

    def at(a, b, c):
        return V((x, y, z))+f @ V((a, b, c))
    # Greaseproof paper with a crumpled edge.
    n = 18
    edge = [at((.27+.03*(i % 2))*cos(a), (.2+.025*(i % 2))*sin(a), .02+.022*(i % 2)) for i, a in enumerate(angles(n))]
    p.use("cloth").add([at(0, 0, .014), *edge], [(0, i+1, (i+1) % n+1) for i in range(n)], "f3dcae", False, .1)
    rot = (0, 0, yaw)
    bite = [ell(at(.15+.02*k, -.115+.075*k, .1), (.062, .062, .3)) for k in range(3)]

    def slab(c, size, r):
        s = block(at(*c), size, r, rot)
        for b in bite:
            s = cut(s, b, .008)
        return s
    p.clay(slab((0, 0, .055), (.34, .25, .06), .025), lambda q, n: mix("b56a2c", "f8dfa6", ramp(np.abs(n[:, 2]), .5, .85)), 150, .012, "straw")
    p.clay(slab((0, 0, .1), (.37, .28, .022), .01).shift(lambda q: .01*np.sin(q[:, 0]*70+q[:, 1]*40)), "8cc152", 170, .011, "leaf")
    p.clay(slab((.0, .0, .122), (.33, .25, .024), .01), "ff8f86", 90, .012, "skin")
    p.clay(slab((0, 0, .142), (.345, .265, .018), .008), "ffc93f", 90, .012, "skin")
    p.clay(slab((0, .005, .185), (.33, .25, .07), .032), lambda q, n: mix("f8dfa6", "c67a35", ramp(n[:, 2], .1, .7)), 170, .012, "straw")


def newspaper(p, x, y, yaw):
    z = ground(x, y)
    f = Euler((0, 0, yaw)).to_matrix()

    def at(a, b, c):
        return V((x, y, z))+f @ V((a, b, c+.018*sin(a*7)*(b > 0)))
    paper, ink = "f1e6cd", "4a4048"
    p.use("cloth")
    for k in range(3):
        d = k*.012
        p.strips([[at(-.26+d, b, .008+.016*k), at(0, b, .014+.016*k), at(.25-d, b, .008+.016*k),
                   at(.25-d, b, .02+.016*k), at(0, b, .03+.016*k), at(-.26+d, b, .02+.016*k)] for b in (.18-d, 0, -.18+d)],
                 paper, False, shade=.12, grain=(1, 0, 0))

    def ink_at(a, b, w, h, color):
        p.add([at(a-w, b-h, .0645), at(a, b-h, .068), at(a+w, b-h, .0645), at(a+w, b+h, .0645), at(a, b+h, .068), at(a-w, b+h, .0645)],
              [(0, 1, 4, 5), (1, 2, 3, 4)], color, shade=0)
    ink_at(0, .125, .2, .026, ink)
    # Front page: the culprit's portrait.
    ink_at(-.115, .0, .095, .078, "d9c9b0")
    p.ball(at(-.115, -.012, .07), (.045, .05, .006), "7a35b0", 10)
    for s in (-1, 1):
        p.ball(at(-.115+s*.05, .02, .07), (.028, .014, .005), "7a35b0", 6)
        p.ball(at(-.115+s*.016, -.002, .076), (.012, .014, .003), "ffbe2e", 6)
    for k in range(6):
        ink_at(.1, .072-k*.03, .085-.02*(k == 5), .006, "9b8f8c")
    for k in range(2):
        ink_at(-.11, -.108-k*.03, .09, .006, "9b8f8c")


def ants(p):
    """A procession along the front hem. The last one directs the traffic."""
    way = curve([(-.1, -1.03, 0), (.2, -1.09, 0), (.5, -1.05, 0), (.8, -1.1, 0), (1.12, -1.06, 0), (1.45, -1.09, 0)], 8)
    dark = "42202a"
    for k in range(7):
        i = 3+k*5
        here, ahead = way[i], way[i+1]
        d = V(ahead-here).normalized()
        side = V((-d.y, d.x, 0))
        c = V((here[0], here[1], ground(*here[:2])+.034))
        p.use("gloss")
        for t, r in ((-.034, .021), (0, .013), (.031, .017)):
            p.ball(c+d*t, (r*1.12, r*1.12, r), dark, 6)
        for s in (-1, 1):
            for t in (-.018, .002, .02):
                p.path([c+d*t, c+d*t*1.8+side*s*.028+V((0, 0, .008)), c+d*t*2.3+side*s*.042-V((0, 0, .03))], .0035, dark, 3)
        if k in (3, 4):
            continue
        p.path([c+d*.04, c+d*.062+V((0, 0, .02))], .003, dark, 3)
    m = V((*((way[18]+way[23])/2)[:2], ground(*((way[18]+way[23])/2)[:2])+.082))
    p.clay(ell(m, (.105, .06, .036)).shift(lambda q: .011*noise(q, 55, 3)), lambda q, n: mix("c67a35", "ffe3a8", .5+.6*n[:, 2]), 90, .011, "straw")


def stones(p):
    """Cherry stones and stems: he has been at it for a while."""
    rng = Random(12)
    x, y = -.86, -1.0
    p.use("enamel").lathe((x, y, ground(x, y)), [(.08, 0), (.1, .012), (.19, .035), (.186, .043), (.09, .022), (0, .02)], ENAMEL, 20)
    p.ring((x, y, ground(x, y)+.038), .188, .008, NAVY, 20, k=5)
    for k in range(15):
        a, d = rng.random()*tau, .1*rng.random()**.5
        p.use("wood").ball((x+d*cos(a), y+d*sin(a), ground(x, y)+.045+.035*(k % 3)*(1-d*8)), (.026, .022, .021), ("dcae74", "c08a50", "ecc890")[k % 3], 6)
    for k in range(4):
        a = k*1.7+.4
        q = V((x, y, ground(x, y)+.06))+radial(a)*.05
        p.use("leaf").path([q, q+radial(a+.4)*.09+V((0, 0, .03)), q+radial(a+.7)*.17+V((0, 0, -.015))], .006, PINE, 4)


def chair(p):
    """Rated for one small aunt. The rails bow out under the load."""
    x0 = SEAT.x
    for s in (-1, 1):
        def rail(points, r=.038, color=WOOD_LIT):
            p.use("wood").path([V((x0+s*x, y, z)) for x, y, z in curve(points, 4)], r, color, 8)
        rail([(.56, -.5, .06), (.62, -.16, .4), (.7, .2, .78), (.68, .5, 1.12), (.6, .74, 1.56)])
        rail([(.6, .68, .06), (.65, .3, .4), (.7, -.05, .66), (.72, -.4, .8)])
        p.clay(block((x0+s*.75, .02, .82), (.13, .92, .05), .022, (.03, s*.13, s*.02)),
               lambda q, n: mix(WOOD, WOOD_LIT, .5+.5*n[:, 2]), 110, .016, "wood", grain=(0, 1, 0))
        p.use("gold")
        for y, z, x in ((-.05, .62, .7), (.2, .78, .73)):
            p.rod((x0+s*(x-.02), y, z), (x0+s*(x+.05), y, z), .026, GOLD, 8, .02)
        p.use("wood").ball((x0+s*.6, .74, 1.585), .056, CHERRY, 10)
    p.use("wood")
    for x, y, z in ((.57, -.48, .085), (.6, .66, .085), (.66, -.42, .5), (.62, .72, 1.5)):
        p.rod((x0-x, y, z), (x0+x, y, z), .032, WOOD, 8)
    # Mended before: a splint, much string and a sticking plaster.
    a, b = V((x0+.575, -.44, .12)), V((x0+.635, -.1, .47))
    p.beam(a+V((.03, -.045, 0)), b+V((.02, -.045, 0)), .035, "c9803c", .02)
    for t in (.2, .3, .7, .8):
        q = a.lerp(b, t)
        p.use("cloth").ring(q+V((.012, -.02, 0)), .058, .012, CREAM, 10, (b-a).to_track_quat('Z', 'Y'), 5)
    # Canvas: one length of striped cloth from the front rail over the seat to the top.
    line = curve([(-.43, .53), (-.2, .37), (.15, .27), (.52, .3), (.71, .7), (.76, 1.15), (.74, 1.53)], 4)
    n = 10
    p.use("cloth")
    for i in range(n):
        for (y, z), (y2, z2) in zip(line, line[1:]):
            def q(u, y, z):
                w = .585+.03*sin(z*3)
                belly = (1-u*u)*.07*sin(pi*min(1, max(0, (z-.4)/1.1)))
                return V((x0+u*w, y+belly, z))
            u, v = i/n*2-1, (i+1)/n*2-1
            front = [q(u, y, z), q(v, y, z), q(v, y2, z2), q(u, y2, z2)]
            back = [c+V((0, .02, -.012)) for c in front]
            color = CREAM if i % 2 else TEAL
            p.add(front+back, [(0, 1, 2, 3), (7, 6, 5, 4)], color, True, .12, (1, 0, 0))
    # Reserved: his name sign is a bone.
    bone = join(.02, tube([(x0-.17, .872, 1.2, .043), (x0+.17, .872, 1.23, .043)], 0),
                *[ell((x0+s*.19, .872, 1.215+s*.015+t*.04), .055) for s in (-1, 1) for t in (-1, 1)])
    p.clay(bone, CREAM, 220, .012, "enamel", .03)


# --- the dog -----------------------------------------------------------------

def trunk():
    return join(.12, ell((0, .09, .95), (.745, .61, .6)), ell((0, -.1, .85), (.63, .53, .47)),
                ell((0, .06, 1.33), (.5, .42, .2)))


def body():
    p = Clay("Hund", (0, .18, .49))
    solid = trunk()

    def rolls(q):
        a = np.arctan2(q[:, 0], -q[:, 1])
        neck = ramp(q[:, 2], 1.12, 1.3)*(1-ramp(q[:, 2], 1.42, 1.5))
        flank = np.exp(-((np.abs(a)-1.35)/.5)**2)
        return .022*neck*np.sin(q[:, 2]*46)+.017*flank*np.sin(q[:, 2]*24+.8+np.abs(a))*(1-neck)
    solid = join(.03, solid.shift(rolls), ell((0, .18, .57), (.44, .36, .2)))
    solid = cut(solid, ell((0, -.655, .82), (.035, .05, .03)), .04)

    def coat(q, n):
        d = np.hypot(q[:, 0]/.46, (q[:, 2]-.86)/.45)+.05*noise(q, 7, 8)
        belly = (1-ramp(d, .88, 1.06))*ramp(-n[:, 1], -.1, .25)
        return blend(fur(q, n), milk(q, n), belly)
    p.clay(solid, coat, 2600, .018, "fur", .09)
    napkin(p, trunk())
    return p


def napkin(p, solid):
    """Three corners, tied behind the neck. It has seen some cherries."""
    skin = solid.shift(lambda q: .034+.008*np.sin(q[:, 0]*24+q[:, 2]*9)+0*q[:, 0])
    tip = np.array([.03, -.6, .8])
    corner = np.array([.52, -.3, 1.32])
    shape = both(both(skin, half(tip, (corner[2]-tip[2], 0, -(corner[0]-tip[0]))), .015),
                 half(tip, (-(corner[2]-tip[2]), 0, -(corner[0]+tip[0]))), .015)
    shape = both(both(shape, half((0, -.1, 0), (0, 1, 0)), .02), half((0, 0, 1.42), (0, 0, 1)), .02)

    def linen(q, n):
        base = mix("e6d3b8", "fffaf0", .75+.3*n[:, 2]+.1*noise(q, 8, 3))
        rim = np.minimum((q[:, 2]-tip[2])*(corner[0]-tip[0])-np.abs(q[:, 0]-tip[0])*(corner[2]-tip[2]), 1)
        base = blend(base, np.array(rgb(CHERRY)), (1-ramp(rim, .028, .036))*.95)
        for x, z, r in ((-.1, 1.06, .06), (.0, .97, .026), (.15, 1.1, .036), (-.17, 1.13, .022)):
            d = np.hypot(q[:, 0]-x, (q[:, 2]-z)*.9)+.006*noise(q, 40, 2)
            base = blend(base, np.array(rgb("e8587a")), (1-ramp(d, r*.75, r))*.8)
        return base
    p.clay(shape, linen, 1500, .0125, "cloth", .04)
    ring = hoop((0, .05, 1.385), (.485, .43), (.05, .045), (-.12, 0, 0)).shift(lambda q: .007*np.sin(np.arctan2(q[:, 0], q[:, 1])*13+q[:, 2]*60))
    p.clay(ring, lambda q, n: mix("e6d3b8", "fffaf0", .6+.5*n[:, 2]), 420, .015, "cloth", .06)
    # The knot stands up like a second pair of ears.
    p.clay(ell((0, .52, 1.4), (.075, .06, .07)), "fff4e2", 90, .012)
    for s in (-1, 1):
        ear = tube([(s*.03, .53, 1.42, .035), (s*.13, .59, 1.52, .075), (s*.24, .63, 1.59, .085), (s*.31, .65, 1.6, .03)], 5, ((0, 1, -.2), .24))
        p.clay(ear, lambda q, n: mix("fff4e2", CHERRY, ramp(np.abs(q[:, 0]), .24, .27)), 160, .012, "cloth", .08)


def foot(p, c):
    """A sole turned to the viewer: five pink beans on a cream cushion."""
    c = np.array(c)
    toes = [ell(c+(dx, -.045-.02*(abs(dx) < .08), .135-.35*abs(dx)), (.062, .085, .07)) for dx in (-.115, -.04, .04, .115)]
    p.clay(join(.025, ell(c, (.185, .15, .17)), *toes), milk, 620, .013, "fur", .1)
    p.clay(ell(c+(0, -.135, -.03), (.09, .034, .07)).shift(lambda q: -.01*np.exp(-((q[:, 0]-c[0])/.02)**2)*(q[:, 2] < c[2]-.05)), PAD, 130, .01, "skin", .04)
    for dx in (-.115, -.04, .04, .115):
        p.clay(ell(c+(dx, -.118-.024*(abs(dx) < .08), .115-.35*abs(dx)), (.033, .022, .034)), PAD, 52, .009, "skin", .02)


def legs():
    p = Clay("PfoteR", (.41, -.09, .645))
    thigh = join(.1, ell((.43, -.18, .63), (.25, .3, .235)), tube([(.44, -.3, .6, .2), (.47, -.55, .58, .165)], 0))
    thigh = thigh.shift(lambda q: .013*np.sin(q[:, 1]*42)*ramp(-q[:, 1], .3, .4))
    p.clay(thigh, lambda q, n: blend(fur(q, n), milk(q, n), ramp(-q[:, 1]+.03*noise(q, 12, 5), .42, .5)), 620, .016, "fur", .09)
    foot(p, (.475, -.63, .585))
    mirrored(p, "PfoteL")


def arms():
    p = Clay("ArmR", (.56, -.02, 1.17))
    limb = join(.05, tube([(.5, .02, 1.19, .16), (.665, -.17, 1.09, .165), (.63, -.42, 1.0, .145), (.47, -.6, .97, .125)], 6))
    limb = limb.shift(lambda q: .012*np.sin(q[:, 1]*40+q[:, 0]*22))
    p.clay(limb, lambda q, n: blend(fur(q, n), milk(q, n), ramp(-q[:, 1]+.03*noise(q, 12, 5), .43, .5)), 700, .015, "fur", .09)
    c = np.array([.4, -.665, .965])
    toes = [ell(c+(-.075+.012*abs(k), -.05, k*.066), (.07, .062, .043)) for k in (-1, 0, 1)]
    thumb = ell(c+(.0, .0, .12), (.06, .055, .05))
    p.clay(join(.03, ell(c, (.13, .11, .125)), thumb, *toes), milk, 560, .012, "fur", .1)
    for k in (-1, 0, 1):
        p.use("gloss").ball(c+(-.143+.012*abs(k), -.065, k*.068), (.02, .016, .015), LIP, 6)
    mirrored(p, "ArmL")


EYE = np.array([.225, -.278, 1.81])
BALL = .15


def head(body):
    p = Clay("Kopf", (0, .14, 1.25), body)
    face = join(.15, ell((0, .1, 1.76), (.5, .41, .35)), ell((0, -.0, 1.55), (.61, .42, .25)),
                *[ell((s*.36, -.12, 1.44), (.26, .27, .2)) for s in (-1, 1)])
    brows = [tube([(s*.075, -.33, 1.965, .03), (s*.2, -.32, 2.025, .05), (s*.35, -.23, 1.985, .045), (s*.44, -.13, 1.87, .03)], 5) for s in (-1, 1)]
    bags = [tube([(s*.1, -.38, 1.69, .03), (s*.23, -.39, 1.64, .042), (s*.37, -.31, 1.69, .032)], 5) for s in (-1, 1)]
    rope = tube([(-.33, -.34, 1.6, .04), (-.17, -.44, 1.685, .05), (0, -.45, 1.75, .05), (.17, -.44, 1.685, .05), (.33, -.34, 1.6, .04)], 6)
    face = join(.05, face, *brows, *bags, rope, ell((0, -.36, 1.6), (.27, .17, .13)))

    def wrinkles(q):
        front = ramp(-q[:, 1], .05, .25)
        crown = front*np.exp(-((q[:, 2]-2.0)/.07)**2)*np.exp(-(q[:, 0]/.24)**2)
        cleft = front*np.exp(-(q[:, 0]/.022)**2)*ramp(q[:, 2], 1.8, 1.88)
        cheek = np.exp(-((np.abs(q[:, 0])-.5)/.14)**2)*np.exp(-((q[:, 2]-1.5)/.17)**2)
        return .012*crown*np.sin(q[:, 2]*75+4*np.abs(q[:, 0]))-.02*cleft+.013*cheek*np.sin(q[:, 2]*44+q[:, 1]*20)
    face = face.shift(wrinkles)
    gape = ell((0, -.36, 1.44), (.24, .24, .085))
    solid = cut(face, gape, .03)

    def coat(q, n):
        base = fur(q, n)
        x, z = q[:, 0], q[:, 2]
        w = .035*noise(q, 8, 9)
        blaze = (1-ramp(np.abs(x-.03)+w, .06+.05*ramp(z, 1.85, 2.1), .1+.05*ramp(z, 1.85, 2.1)))*ramp(z, 1.76, 1.8)*ramp(-q[:, 1], -.2, .0)
        snout = (1-ramp(np.hypot(x/.36, (z-1.5)/.2)+w, .85, 1.1))*ramp(-q[:, 1], .1, .25)
        patch = 1-ramp(np.sqrt(((x+.3)/.26)**2+((z-1.86)/.24)**2)+w*1.4, .85, .98)
        patch *= ramp(-q[:, 1], -.25, -.1)
        base = blend(base, spot(q, n), patch)
        base = blend(base, milk(q, n), np.maximum(blaze, snout))
        inside = 1-ramp(gape(q), .004, .02)
        return blend(base, np.array(rgb(LIP)), inside)
    p.clay(solid, coat, 3800, .0135, "fur", .12)
    p.clay(ell((0, -.29, 1.375), (.21, .2, .125)), lambda q, n: mix("3a0d1c", "8e2438", (-q[:, 1]-.2)*4), 160, .016, "gloss", 0, 0)  # The gullet.
    # Wet rims below the eyes, the sleepy bulldog look.
    for s in (-1, 1):
        rim = [EYE*(s, 1, 1)+(cos(a)*(BALL+.002), -.085+.05*abs(cos(a)), sin(a)*(BALL+.002)) for a in np.linspace(pi*1.08, pi*1.92, 9)]
        p.clay(tube([(*q, .017) for q in rim], 0), "b8525a" if s > 0 else "8f3d45", 90, .009, "gloss", 0, 0)

    snoot = join(.05, ell((0, -.545, 1.69), (.155, .1, .09)), ell((0, -.55, 1.62), (.07, .07, .06)))
    for s in (-1, 1):
        snoot = cut(snoot, tube([(s*.062, -.66, 1.685, .03), (s*.115, -.62, 1.665, .02)], 0), .02)
    snoot = cut(snoot, tube([(0, -.655, 1.7, .012), (0, -.63, 1.58, .012)], 0), .015)
    p.clay(snoot, lambda q, n: mix(NOSE, "6f5468", .8*ramp(n[:, 2], .45, .95)), 620, .0095, "gloss", .04, 0)
    hat(p)
    return p


def hat(p):
    """Far too small and very important."""
    o, rot = V((.17, .06, 2.09)), (-.1, .3, .15)
    f = Euler(rot).to_matrix()

    def at(x, y, z):
        return o+f @ V((x, y, z))
    c = lambda x, y, z: np.array(at(x, y, z))
    brim = both(ell(c(0, 0, -.03), (.255, .235, .075), rot), half(c(0, 0, 0), (*(f @ V((0, 0, -1))),)), .01)
    brim = cut(brim, ell(c(0, 0, .085), (.25, .23, .075), rot), .015)
    crown = join(.03, ell(c(0, .0, .07), (.155, .145, .13), rot), block(c(0, 0, .07), (.27, .25, .14), .06, rot))
    crown = cut(crown, tube([(*c(-.13, 0, .215), .035), (*c(.13, 0, .215), .035)], 0), .04)
    felt = lambda q, n: mix(CHERRY_DEEP, CHERRY, .6+.6*n[:, 2])
    p.clay(brim, felt, 380, .011, "cloth", .06)
    p.clay(crown, felt, 420, .011, "cloth", .06)
    p.use("cloth").ring(at(0, 0, .035), .148, .021, CREAM, 18, rot, 6)
    # A jay feather, a daisy and two cherries: the full festival licence.
    quill = curve([(*at(-.13, .03, .04),), (*at(-.2, .08, .18),), (*at(-.23, .17, .32),), (*at(-.2, .3, .4),)], 4)
    side = np.array(f @ V((.75, .5, .1)))
    pts, tone = [], []
    for i, q in enumerate(quill):
        t = i/(len(quill)-1)
        w = .062*sin(pi*min(1, .12+t*.88))**.7*(1-.12*(i % 3 == 2))
        pts += [V(q-side*w), V(q+(0, 0, .012)), V(q+side*w), V(q-(0, 0, .012))]
        tone += [mix("2a7fa8", CREAM, np.array([ramp(t, .5, .95)]))[0]]*4
    p.use("cloth").add(pts, [face for i in range(len(quill)-1) for k in range(4) for face in [(i*4+k, i*4+(k+1) % 4, i*4+4+(k+1) % 4, i*4+4+k)]],
                       [tuple(x) for x in tone], True, .05)
    for a in angles(7):
        p.use("cloth").ball(at(.06+.045*cos(a), -.17, .05+.045*sin(a)), (.027, .014, .02), CREAM, 6, (0, -a, 0))
    p.use("gold").ball(at(.06, -.182, .05), (.024, .016, .024), GOLD, 8)
    for x, z in ((-.05, .03), (.0, .0)):
        cherry(p, at(x-.02, -.185, z), .034, (.2, -.2, 0), CHERRY_LIT, .06, n=8)


def eyes(parent):
    p = Clay("AugeR", EYE, parent)
    p.clay(ell(EYE, BALL), "fff8ec", 260, .013, "gloss", 0, .1)
    ahead = V((-.16, -1, .03)).normalized()

    def cap(radius, wide, color, tris):
        disc = tube([(*EYE, wide), (*(EYE+np.array(ahead)*.3), wide)], 0)
        p.clay(both(ell(EYE, radius), both(disc, half(EYE, -ahead)), .004), color, tris, .009, "gloss", 0, 0)
    cap(BALL+.004, .106, lambda q, n: mix("43200f", "a4602a", .5+(EYE[2]-q[:, 2])*6), 150)
    cap(BALL+.008, .072, "170c16", 100)
    left = mirrored(p, "AugeL", parent)
    # One sun, so both catchlights sit on the same side.
    for eye, s in ((p, 1), (left, -1)):
        c = EYE*(s, 1, 1)
        eye.use("gloss")
        for x, z, r in ((-.044, .05, .031), (.036, -.036, .014)):
            d = V((ahead.x*s*BALL+x, ahead.y*BALL, z)).normalized()
            eye.ball(V(c)+d*(BALL+.003), (r, r*.5, r), "ffffff", 8, shade=0)
    lids = Clay("Lider", (0, EYE[1], EYE[2]), parent)
    for s, coat in ((-1, spot), (1, fur)):
        c = EYE*(s, 1, 1)
        plane = np.array([s*.2, .2, 1])
        plane = plane/np.linalg.norm(plane)
        shell = cut(ell(c, BALL+.03), half(c+(0, 0, .042), plane), .012)

        def paint(q, n, c=c, coat=coat, plane=plane):
            return blend(coat(q, n), np.array(rgb(LIP)), 1-ramp((q-c)@plane, .05, .058))
        lids.clay(shell, paint, 330, .0115, "fur", .03, .05)


def mouth(parent):
    flews = Clay("Lefzen", (0, -.42, 1.6), parent)
    sides = [tube([(s*.055, -.535, 1.585, .085), (s*.16, -.54, 1.53, .118), (s*.3, -.445, 1.43, .13), (s*.385, -.335, 1.29, .1), (s*.4, -.29, 1.22, .05)], 6)
             for s in (-1, 1)]
    flews_field = join(.025, *sides).shift(lambda q: .007*np.sin(q[:, 2]*52+np.abs(q[:, 0])*30)*ramp(np.abs(q[:, 0]), .27, .34))

    def velvet(q, n):
        base = milk(q, n)
        hem = ramp(-n[:, 2], .55, .8)
        base = blend(base, np.array(rgb(LIP)), hem)
        d = np.hypot(q[:, 0]-.31, q[:, 2]-1.36)+.01*noise(q, 50, 7)
        return blend(base, np.array(rgb("ee6b8c")), .75*(1-ramp(d, .035, .055))*ramp(-n[:, 1], 0, .3))
    flews.clay(flews_field, velvet, 1500, .0125, "fur", .07)
    for s in (-1, 1):
        for x, z in ((.13, 1.575), (.2, 1.545), (.165, 1.51), (.24, 1.5)):
            q = flews_field.on((s*x, -.45, z), [(0, -1, 0)], .4)[0]
            flews.use("gloss").ball(q, (.013, .007, .013), SPOT, 6)

    jaw = Clay("Kiefer", (0, -.06, 1.46), parent)
    bone = join(.05, ell((0, -.37, 1.345), (.265, .21, .085)), ell((0, -.52, 1.355), (.17, .125, .085)))
    bed = ell((0, -.37, 1.45), (.2, .215, .075))
    bone = cut(bone, bed, .03)

    def chin(q, n):
        base = milk(q, n)
        lip = ramp(q[:, 2], 1.395, 1.415)
        base = blend(base, np.array(rgb(LIP)), lip)
        drip = 1-ramp(np.hypot((q[:, 0]+.05)/1.5, q[:, 2]-1.385), .03, .045)
        base = blend(base, np.array(rgb("ee6b8c")), .8*drip*ramp(-n[:, 1], .1, .4)*(1-lip))
        return blend(base, np.array(rgb("8e2438")), 1-ramp(bed(q), .002, .014))
    jaw.clay(bone, chin, 900, .0115, "fur", .05)
    for x, r, low in ((-.075, .014, 1.335),):
        way = bone.on((x, -.45, 1.36), [(0, -1, z) for z in np.linspace(.3, (low-1.36)/.16, 5)], .4)
        jaw.clay(tube([(*q, r*k) for q, k in zip(way, (1.5, 1.1, .75, .8, 1.35))], 4), "e23a64", 80, .008, "gloss", 0, 0)
    # The famous tooth, and a smaller colleague.
    for x, y, long, wide in ((.105, -.628, .115, .034), (-.12, -.61, .055, .026)):
        jaw.clay(tube([(x, y, 1.39, wide), (x, y-.012, 1.41+long*.5, wide*.85), (x*.97, y-.008, 1.4+long, wide*.35)], 4, ((0, 1, 0), .7)),
                 "fffbe8", 90, .008, "gloss", 0, .1)

    tongue = Clay("Zunge", (0, -.3, 1.4), jaw)
    sheet = tube([(0, -.24, 1.395, .1), (0, -.42, 1.425, .115), (0, -.6, 1.42, .11), (0, -.7, 1.36, .1), (0, -.735, 1.26, .085), (0, -.735, 1.21, .06)], 6, ((0, .55, .83), .28))
    sheet = sheet.shift(lambda q: -.012*np.exp(-(q[:, 0]/.016)**2))
    tongue.clay(sheet, lambda q, n: mix("d9425f", "ff8c98", .5+.4*n[:, 2]), 420, .0115, "gloss", .07, .08)


def ears(parent):
    p = Clay("OhrR", (.41, .1, 1.99), parent)
    # A rose ear: up, out and folded over towards the eye.
    flap = tube([(.36, .12, 1.95, .1), (.48, .1, 2.07, .115), (.61, .03, 2.04, .115), (.675, -.05, 1.91, .09), (.67, -.09, 1.8, .035)], 7, ((.35, .55, .75), .42))
    p.clay(flap, lambda q, n: blend(fur(q, n), spot(q, n), .35+.4*ramp(q[:, 0], .5, .66)), 520, .0125, "fur", .1)
    inner = tube([(.47, -.02, 1.97, .05), (.55, -.05, 1.95, .055), (.6, -.09, 1.88, .03)], 4, ((.4, .8, .3), .3))
    p.clay(inner, "e99a8c", 90, .011, "skin", .03)
    left = mirrored(p, "OhrL", parent)
    dark = np.array(rgb(SPOT))/np.array(rgb(FUR))*1.25
    c = np.array(left.colors).reshape(-1, 4)
    n = len(p.points)
    c[:n, :3] *= np.minimum(dark, 1)
    left.colors = c.ravel().tolist()


def enamel():
    p = Clay("Schale", BOWL)

    def at(x, y, z):
        return BOWL+V((x, y, z))
    p.use("enamel").lathe(at(0, 0, 0), [(.6, .0), (.66, .012), (.692, .06), (.72, .15), (.8, .45), (.853, .74), (.878, .85), (.85, .862), (.82, .78), (.7, .4)],
                          ENAMEL, 40, shade=.3)
    p.ring(at(0, 0, .85), .868, .05, NAVY, 40, k=8)
    p.ring(at(0, 0, .055), .69, .034, NAVY, 36, k=6)

    def on(a, z, out=.0):
        r = np.interp(z, [.06, .15, .45, .74, .85], [.692, .72, .8, .853, .878])+out
        return at(r*sin(a), -r*cos(a), z)
    for s in (-1, 1):
        p.path([at(s*x, y, z) for x, y, z in [(.83, -.16, .73), (.95, -.15, .735), (1.03, -.1, .7), (1.045, 0, .69), (1.03, .1, .7), (.95, .15, .735), (.83, .16, .73)]],
               .04, NAVY, 8)
        # The motif front and back, painted fat enough to read across the valley.
        turn = 0 if s < 0 else pi
        fork = on(turn+.02, .7, .012)
        for t, z in ((-.2, .29), (.17, .23)):
            c = on(turn+t, z, -.02)
            out = V((sin(turn+t), -cos(turn+t), 0))
            rot = (.12, 0, turn+t)
            p.use("enamel").ball(c, (.145, .058, .138), CHERRY, 16, rot, shade=.3)
            p.ball(on(turn+t-.055, z+.055, .034), (.03, .012, .024), "ffc9c4", 8, rot)
            p.path([on(turn+t, z+.11, .024), on(turn+t*.62, z+.28, .016), fork], .015, "3c6a2f", 6)
        for d, w in ((-.27, .6), (.25, .66)):
            p.use("enamel").leaf(fork, on(turn+d, w, .035), .075, "4f9440")
    # Chips where spoons have hit it.
    for a, z, r in ((.62, .8, .04), (-.75, .12, .05), (.5, .1, .03), (2.2, .6, .04), (-2.0, .78, .035)):
        p.use("steel").add([on(a+r*k*cos(b), z+r*k*sin(b)*.9, .004) for b, k in zip(angles(7), (1, .7, 1.1, .8, 1, .65, .9))], [tuple(range(7))], IRON, shade=0)
    rosette(p, on(-.8, .72, .03), -.8)

    rng = Random(954)
    red = (CHERRY, "d8183a", "c9133a", CHERRY_DEEP, CHERRY_LIT)
    p.use("gloss").lathe(at(0, 0, 0), [(.79, .78), (.5, .94), (.0, 1.12)], CHERRY_DEEP, 20)
    for count, dist, z in ((15, .68, .865), (12, .51, 1.0), (8, .345, 1.115), (4, .165, 1.22), (1, 0, 1.32)):
        for a in angles(count):
            a += dist*3
            x, y = dist*cos(a)+rng.uniform(-.025, .025), dist*sin(a)+rng.uniform(-.025, .025)
            r = rng.uniform(.142, .17)
            stem = rng.uniform(.2, .3) if rng.random() < .5 or count == 1 else 0
            lean = (rng.uniform(-.5, .5)+.5*y, rng.uniform(-.5, .5)-.3*x, rng.uniform(0, 6))
            cherry(p, at(x, y, z+rng.uniform(-.03, .035)), r, lean, rng.choice(red), stem, rng.random() < .5 or count == 1, 12)
    return p


def rosette(p, at, turn):
    """First prize, twelve years running. There is no second entry."""
    f = Euler((-.05, 0, turn)).to_matrix()
    q = lambda x, y, z: at+f @ V((x, y, z))
    p.use("cloth")
    for s in (-1, 1):
        p.add([q(s*.01, -.012, 0), q(s*.075, -.012, -.02), q(s*.12, -.03, -.27), q(s*.075, -.03, -.235), q(s*.035, -.03, -.29)],
              [(0, 1, 2, 3, 4) if s < 0 else (4, 3, 2, 1, 0)], CHERRY if s > 0 else "c51736", shade=.2)
    n = 24
    ring = [q((.13 if i % 2 else .115)*cos(a), -.03-.022*(i % 2), (.13 if i % 2 else .115)*sin(a)) for i, a in enumerate(angles(n))]
    core = [q(.06*cos(a), -.05, .06*sin(a)) for a in angles(n)]
    p.add(ring+core, [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)], [rgb(CREAM if (i//2) % 2 else CHERRY) for i in range(n)]*2, shade=0)
    p.use("gold").lathe(q(0, -.035, 0), [(.075, 0), (.075, .025), (.06, .034), (0, .03)], GOLD, 16, (pi/2-.05, 0, turn))
    p.use("enamel").path([q(-.022, -.072, .02), q(.004, -.072, .042), q(.004, -.072, -.04)], .009, "8a3a12", 5)


def knoedel():
    rug_part = rug()
    chair(rug_part)
    thermos(rug_part, -1.73, -.42)
    sandwich(rug_part, -.3, -.98, .35)
    newspaper(rug_part, -1.33, -.96, -.25)
    stones(rug_part)
    ants(rug_part)
    start = len(Part.parts)
    dog = body()
    legs()
    arms()
    skull = head(dog)
    eyes(skull)
    mouth(skull)
    ears(skull)
    crew = Part.parts[start:]
    for part in crew:
        if part.parent is None and part is not dog:
            part.parent = dog
    enamel()
    alone = {p.name: [p.name] for p in Part.parts}
    # The chair stays behind when he charges. Everything else that moves shades only itself.
    bake(Part.parts, seen=alone | {"Decke": ["Decke", "Schale"], "Schale": ["Schale"], "Hund": ["Hund", "Kopf"], "Lefzen": ["Lefzen", "Kopf"],
                                   "Kiefer": ["Kiefer", "Lefzen"]})
    for part in crew:
        part.origin = part.origin+SEAT


def naschen():
    """What passes through his mouth: a cherry, its stone, and a bubble when he snores."""
    p = Part("Kirsche")
    cherry(p, (0, 0, 0), .105, color=CHERRY, stem=.17, leaf=True, n=16)
    p = Part("Kern")
    p.use("wood").ball((0, 0, 0), (.036, .03, .028), "ecc890", 10)
    p = Part("Blase")
    p.use("glass").ball((0, 0, .1), (.1, .1, .1), "bfe9f2", 16, shade=.1)
    p.use("gloss").ball((-.045, -.075, .145), (.022, .012, .026), "ffffff", 8, (.5, 0, -.5), shade=0)


# --- the furry cannonball ------------------------------------------------------

def laufhund():
    p = Clay("Rumpf")
    ball = join(.12, ell((0, .1, .74), (.64, .76, .57)), ell((0, -.3, .76), (.58, .46, .5)))

    def blown(q):
        a = np.arctan2(q[:, 0], q[:, 2]-.74)
        return .016*np.sin(a*13+2*np.sin(q[:, 1]*7))*ramp(q[:, 1], -.35, .2)*(1-ramp(q[:, 1], .4, .7))+.02*np.sin(q[:, 1]*28)*(1-ramp(q[:, 1], -.45, -.15))

    def coat(q, n):
        belly = (1-ramp(q[:, 2]+.05*noise(q, 6, 3), .5, .62))*ramp(-q[:, 1], -.5, -.2)
        saddle = 1-ramp(np.hypot(q[:, 0]-.16, (q[:, 1]-.32)*.9)+.05*noise(q, 6, 7), .24, .31)
        base = blend(fur(q, n), spot(q, n), saddle*ramp(n[:, 2], .1, .4))
        return blend(base, milk(q, n), belly)
    p.clay(ball.shift(blown), coat, 2100, .02, "fur", .1)
    # Fur torn back by the wind, in shingled rows like on a pine cone.
    rng = Random(4)
    for row, y in enumerate((-.14, .06, .26, .44)):
        count = 8-row
        for k in range(count):
            a = ((k+.5*(row % 2))/(count-.5)-.5)*2.9+rng.uniform(-.06, .06)
            root = ball.on((0, y, .74), [(sin(a), 0, cos(a))])[0]
            up = np.array([sin(a), 0, cos(a)])
            long = rng.uniform(.17, .23)
            tip = ball.on((0, y+long*1.3, .74), [(sin(a), 0, cos(a))])[0]+up*.05
            tuft = tube([(*(root-up*.06), .1), (*((root+tip)/2-up*.02), .07), (*tip, .008)], 4, (up, .6))
            p.clay(tuft, coat, 60, .018, "fur", .06)
    leg = Clay("VorneR", (.36, -.44, .64), p)
    runner_leg(leg, .37, -.46, .17)
    mirrored(leg, "VorneL", p)
    leg = Clay("HintenR", (.38, .46, .64), p)
    leg.clay(ell((.42, .42, .58), (.2, .27, .25)), fur, 260, .018, "fur", .06)
    runner_leg(leg, .4, .47, .165)
    mirrored(leg, "HintenL", p)
    tail = Clay("Schwanz", (0, .8, .92), p)
    tail.clay(tube([(0, .76, .9, .1), (0, .92, .99, .095), (.05, .98, 1.12, .08), (.03, .9, 1.2, .06), (-.03, .84, 1.14, .035)], 7), fur, 300, .014, "fur", .08)
    cape()
    scowl()
    bake(Part.parts, floor=False, seen={q.name: [q.name] for q in Part.parts})


def runner_leg(p, x, y, r):
    p.clay(tube([(x, y, .6, r*1.15), (x, y, .36, r), (x, y-.02, .2, r*.9)], 5),
           lambda q, n: blend(fur(q, n), milk(q, n), 1-ramp(q[:, 2]+.02*noise(q, 14, 2), .27, .34)), 260, .016, "fur", .08)
    toes = [ell((x+dx, y-.17-.03*(abs(dx) < .05), .085), (.062, .085, .075)) for dx in (-.09, 0, .09)]
    p.clay(join(.03, ell((x, y-.04, .12), (.17, .18, .115)), *toes), milk, 380, .014, "fur", .1)
    for dx in (-.09, 0, .09):
        p.use("gloss").ball((x+dx, y-.248-.03*(abs(dx) < .05), .075), (.017, .03, .017), LIP, 6)


def cape():
    """His napkin, blown round to the back. He will deny that this was on purpose."""
    p = Part("Umhang", (0, -.3, 1.16))
    p.use("cloth", lambda q: .75*min(1, max(0, (q[1]+.15)/1.2))**1.5)
    nx, ny = 10, 10
    for j in range(ny):
        for i in range(nx):
            quad = []
            for a, b in ((i, j), (i+1, j), (i+1, j+1), (i, j+1)):
                u, v = a/nx*2-1, b/ny
                w = .3+.36*v
                hem = .1*v*(1-abs(u))
                quad.append(V((u*w, -.28+1.28*v+hem, 1.2+.24*v-.16*u*u*(1.2-v)+.05*v*sin(u*7+v*5))))
            rim = i in (0, nx-1) or j == ny-1
            check = (i+j) % 2
            p.add(quad, [(0, 1, 2, 3)], CHERRY if rim else ("fffaf0" if check else "ffdcd2"), True, 0, (1, 0, 0))
    p.use("cloth").ball((0, -.3, 1.17), (.09, .07, .06), "fff4e2", 10)


def scowl():
    """Laid over the face in place of the sleepy brows. Shares the pivot of the head."""
    p = Clay("Brauen", (0, .14, 1.25))
    for s, coat in ((-1, spot), (1, fur)):
        brow = tube([(s*.045, -.445, 1.845, .06), (s*.17, -.43, 1.91, .072), (s*.33, -.32, 1.985, .062), (s*.42, -.2, 2.0, .03)], 6)
        p.clay(brow, coat, 240, .0125, "fur", .08)


# --- endings -------------------------------------------------------------------

def sieg():
    """The golden spoon of honour, a wreath for the bowl, a medal and what is thrown."""
    p = Clay("Loeffel", (0, 0, 0))
    scoop = cut(ell((0, 0, 1.42), (.25, .11, .32)), ell((0, -.085, 1.43), (.215, .105, .285)), .015)
    stem = tube([(0, .01, -.3, .055), (0, 0, -.2, .038), (0, 0, .4, .034), (0, .01, .95, .04), (0, .03, 1.15, .06)], 6)
    p.clay(join(.06, scoop, stem), lambda q, n: mix("d98a1c", "ffd25a", .6+.4*n[:, 2]-.2*n[:, 1]), 900, .013, "gold", .06)
    for x, z, r in ((-.08, 1.38, .1), (.08, 1.36, .1), (0, 1.52, .105)):
        cherry(p, (x, -.07, z), r, (.5, x*3, 0), CHERRY if x else CHERRY_LIT, .16 if x >= 0 else 0, x == 0)
    p.use("cloth")
    for s in (-1, 1):
        p.clay(tube([(0, -.03, .98, .03), (s*.1, -.05, 1.05, .06), (s*.2, -.05, 1.02, .065), (s*.12, -.06, .97, .045), (0, -.04, .97, .03)], 5, ((0, 1, 0), .4)), CHERRY, 130, .013, "cloth", .06)
        p.clay(tube([(0, -.04, .96, .03), (s*.07, -.05, .84, .045), (s*.12, -.04, .7, .05)], 4, ((0, 1, 0), .3)), "c51736", 80, .013, "cloth", .05)
    p.clay(ell((0, -.05, .985), (.05, .045, .045)), CHERRY_LIT, 50, .012)

    p = Part("Kranz", BOWL)
    rng = Random(8)
    for i, a in enumerate(angles(96)):
        c = BOWL+radial(a)*.8+V((0, 0, .1+.05*sin(i*2.4)))
        along = V((-sin(a), cos(a), 0))
        out = radial(a)
        d = (along*(1 if cos(a) > 0 else -1)*.6+out*rng.uniform(.1, .5)+V((0, 0, rng.uniform(-.25, .8)))).normalized()
        p.use("leaf").leaf(c, c+d*.25, .07, ("4f8f35", "6aa83c", "3c7432", "86b84a")[i % 4])
        if i % 12 == 2:
            cherry(p, c+out*.1+V((0, 0, .05)), .062, (0, .4, a), CHERRY, 0, n=10)
        elif i % 12 == 8:
            for b in angles(6):
                p.use("cloth").ball(c+out*.13+along*(.035*cos(b))+V((0, 0, .05+.035*sin(b))), .022, "fffaf0", 6)
            p.use("gold").ball(c+out*.145+V((0, 0, .05)), .022, GOLD, 6)

    p = Clay("Orden", (0, .18, .49))
    p.use("cloth")
    for s in (-1, 1):
        p.strips([[V((s*(x-.05), y, z)), V((s*(x+.05), y, z+.03)), V((s*(x+.05), y-.014, z+.03)), V((s*(x-.05), y-.014, z))]
                  for x, y, z in ((.36, -.44, 1.36), (.24, -.62, 1.17), (.045, -.72, .98))], NAVY, False)
    p.use("gold").lathe((0, -.715, .86), [(.15, 0), (.16, .015), (.15, .04), (.12, .045), (.115, .03), (0, .03)], GOLD, 24, (pi/2, 0, 0))
    for x in (-.04, .04):
        p.use("enamel").ball((x, -.752, .84), (.037, .014, .037), CHERRY, 10)
        p.path([(x, -.757, .87), (x*.4, -.757, .92)], .007, "3c6a2f", 5)

    p = Part("Blatt")
    petal = [V((-.045, 0, 0)), V((0, -.03, .014)), V((.045, 0, 0)), V((0, .03, .014))]
    p.use("cloth").add(petal*2, [(0, 1, 2, 3), (7, 6, 5, 4)], "ffffff", shade=0)


def scherben():
    """The bowl in nine pieces. Every shard has its pivot in the middle and starts out in place."""
    outer = [(.66, .012), (.692, .06), (.72, .15), (.8, .45), (.853, .74), (.878, .85)]
    height = [z for _, z in outer]
    wall = lambda a, z, inside: BOWL+V((0, 0, z))+radial(a)*(np.interp(z, height, [r for r, _ in outer])-.03*inside)
    zig = [(0, .02), (.25, -.055), (.5, .06), (.75, -.05), (1, .03)]
    cuts = [.1, .95, 1.55, 2.4, 3.05, 3.9, 4.6, 5.4]
    top = .87

    def crack(a):
        """Height of the jagged edge that stays on the base."""
        return .24+.1*abs(((a*2.4) % 2)-1)+.07*sin(a*3)

    def seam(k, z):
        return cuts[k % 8]+(tau if k == 8 else 0)+np.interp(z/top, [t for t, _ in zig], [d for _, d in zig])*(1 if k % 2 else -1)

    def plate(p, corner, nu, nv):
        """Two skins and the raw iron between them."""
        grid = [[corner(i/nu, j/nv) for i in range(nu+1)] for j in range(nv+1)]
        for inside, color in ((0, ENAMEL), (1, "fff0d0")):
            points = [wall(a, z, inside) for row in grid for a, z in row]
            faces = [(j*(nu+1)+i, j*(nu+1)+i+1, (j+1)*(nu+1)+i+1, (j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]
            p.use("enamel").add(points, [f[::-1] for f in faces] if inside else faces, color, True, .1)
        edge = [grid[0][i] for i in range(nu)]+[grid[j][nu] for j in range(nv)]+[grid[nv][i] for i in range(nu, 0, -1)]+[grid[j][0] for j in range(nv, 0, -1)]
        n = len(edge)
        p.use("steel").add([wall(a, z, s) for s in (0, 1) for a, z in edge], [(i+n, (i+1) % n+n, (i+1) % n, i) for i in range(n)], IRON, shade=0)

    p = Part("Rest", BOWL)
    plate_top = lambda u, v: (u*tau, .012+v*(crack(u*tau)-.012))
    plate(p, plate_top, 40, 4)
    p.use("enamel").ring(BOWL+V((0, 0, .055)), .69, .034, NAVY, 36, k=6)
    p.use("gloss").lathe(BOWL, [(.68, .07), (.3, .1), (0, .11)], JUICE, 24)
    rng = Random(3)
    for k in range(8):
        a, d = k*2.4, .16+.05*k
        cherry(p, BOWL+V((d*cos(a), d*sin(a), .19)), rng.uniform(.13, .15), (rng.uniform(-1, 1), 1, k), (CHERRY, CHERRY_DEEP)[k % 2], .22*(k % 3 == 0), k % 3 == 0, 12)
    # Juice runs out over the rug.
    n = 30
    for x, y, r, seed in ((.34, -.84, .3, 1), (1.6, -.62, .22, 5), (.9, .78, .2, 9)):
        edge = [V((x+(r+.1*r*sin(a*3+seed)+.14*r*sin(a*5+seed*2))*cos(a), y+(r*.62+.08*r*sin(a*4+seed))*sin(a), 0)) for a in angles(n)]
        rim = [q+V((0, 0, ground(q.x, q.y)+.006)) for q in edge]
        inner = [V((x, y, 0)).lerp(q, .86)+V((0, 0, ground(q.x, q.y)+.02)) for q in edge]
        p.use("gloss").add(rim+inner, [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]+[tuple(range(n, 2*n))], JUICE, True, 0)

    for k in range(8):
        def corner(u, v, k=k):
            a = (1-u)*seam(k, .3)+u*seam(k+1, .3)
            z = crack(a % tau)*(1-v)+top*v
            return (1-u)*seam(k, z)+u*seam(k+1, z), z
        a, z = corner(.5, .5)
        p = Part(f"Scherbe{k}", wall(a, z, .5))
        plate(p, corner, 7, 4)
        p.use("enamel").path([wall(corner(u, 1)[0], .85, 0) for u in np.linspace(.01, .99, 8)], .05, NAVY, 7)

    p = Part("Kirsche")
    cherry(p, (0, 0, 0), .14, color=CHERRY, stem=.2, leaf=True, n=14)
    p = Part("Traene")
    p.use("glass").lathe((0, 0, 0), [(0, -.045), (.028, -.032), (.036, -.008), (.024, .025), (0, .065)], "9edcf2", 10)
