"""What the specialists throw, build and stir up: bombs, warnings, bridges, dust and dirt."""
from math import cos, pi, sin

import numpy as np
from mathutils import Vector as V

from forms import Z, angles
from clay import Clay, bake, both, cut, ell, half, hoop, join, mix, noise, tube
from raiders import bomb, cherry, foliage, lit
from thieves import CREAM, SCARF, TUNIC_DEEP


def kirschbombe():
    bomb(Clay("Bombe"), (0, 0, 0), .32)


def zielring():
    """Painted on the lawn by someone with a stencil: band, arrows and a cherry to aim at."""
    p = Clay("Ring")

    def sector(r0, r1, a0, a1, z, color, n):
        rim = [[V((cos(a)*r, sin(a)*r, z)) for r in (r0, r1)] for a in np.linspace(a0, a1, n+1)]
        p.use("glow").add([q for pair in rim for q in pair], [(i*2, i*2+1, i*2+3, i*2+2) for i in range(n)], color, False, 0)
    sector(1.04, 1.32, 0, 2*pi, 0, TUNIC_DEEP, 48)
    for i in range(12):
        sector(1.1, 1.26, (i+.12)*pi/6, (i+.88)*pi/6, .012, SCARF if i % 2 else "f01e3c", 4)
    for i in range(4):
        a = i*pi/2+pi/4
        out, side = V((cos(a), sin(a), 0)), V((-sin(a), cos(a), 0))
        for z, k, color in ((0, 1.28, TUNIC_DEEP), (.012, 1, SCARF)):
            o = out*.84+Z*z
            p.use("glow").add([o+(out*.24+side*.2)*k, o+(out*.24-side*.2)*k, o-out*.28*k], [(1, 0, 2)], color, False, 0)
    for s in (-1, 1):
        c = V((s*.19, -.12, 0))
        for z, r, color in ((0, .24, TUNIC_DEEP), (.012, .19, "f01e3c")):
            p.add([c+Z*z]+[c+V((cos(a)*r, sin(a)*r, z)) for a in angles(14)], [(0, i+1, (i+1) % 14+1) for i in range(14)], color, False, 0)
        for z, w, color in ((-.004, .045, TUNIC_DEEP), (.008, .02, CREAM)):
            a, b = c+V((0, .1, z)), V((.05, .48, z))
            d = (b-a).cross(Z).normalized()*w
            p.add([a-d, a+d, b+d, b-d], [(0, 1, 2, 3)], color, False, 0)


def steg():
    """Two bearers of unit length and one lashed crosspiece. The game stretches and repeats them."""
    p = Clay("Traeger")
    for s in (-1, 1):
        rings = [[(s*.5+cos(a)*.105*k, y, -.215+sin(a)*.095*k) for a in angles(9)] for y, k in ((-.5, .9), (-.47, 1), (.47, 1), (.5, .9))]
        p.use("wood").strips(rings, "7a4a2c", grain=(0, 1, 0))
    q = Clay("Querholz")
    log = tube([(-.76, .012, -.15, .13), (-.3, -.008, -.145, .142), (.2, .01, -.147, .138), (.77, -.012, -.15, .128)], 5)
    log = join(.04, log, tube([(.42, -.06, -.12, .05), (.47, -.17, -.085, .036)], 0))
    log = both(log, both(half((.76, 0, 0), (1, .08, .1)), half((-.75, 0, 0), (-1, .1, .05))), .008)
    log = cut(log, half((0, 0, -.022), (0, 0, -1)), .02)  # Trodden flat by a hundred boots.

    def bark(v, n):
        end = np.clip((np.abs(n[:, 0])-.7)*6, 0, 1)
        rings = .5+.5*np.sin(np.hypot(v[:, 1], v[:, 2]+.147)*130)
        flat = np.clip((n[:, 2]-.93)*20, 0, 1)
        c = mix("5a3423", "a5683c", .35+.3*n[:, 2]+.2*noise(v, 13, 2))
        return mix(mix(c, "d9a066", flat*.8), mix("d99a58", "ffdca0", rings), end)
    q.clay(log, bark, 330, .017, "wood", .1, grain=(1, 0, 0))
    for s in (-1, 1):
        for k in (-.022, .022):
            q.clay(hoop((s*.5+k, 0, -.147), .15, .02, (0, pi/2, .1*s)), lit("9a6428", "f0c67c", .5, .4), 70, .013, "straw", .1)
    foliage(q, (.46, -.15, -.07), (.05, -.12, .05), .04)
    bake(Clay.parts, floor=False, strength=.6)


def staub():
    """A tuft of cotton wool, the way stop-motion studios make dust."""
    p = Clay("Wolke")
    puff = join(.07, ell((0, 0, -.05), .55), ell((.55, .1, -.1), .42), ell((-.52, .2, -.12), .45), ell((.1, -.5, -.08), .44), ell((-.08, .05, .45), .42), ell((.05, .55, .0), .38))
    p.clay(puff, lit("d9a878", "fff0d2", .55, .45), 170, .06, "straw", .5, 0)


def scholle():
    """A clod with its lawn still on."""
    p = Clay("Erde")
    lump = ell((0, 0, 0), (.9, .75, .62)).shift(lambda q: .2*noise(q, 2.6, 5))
    p.clay(lump, lambda q, n: mix(mix("5a2f1c", "a8623a", .45+.4*n[:, 2]), "7fae38", np.clip((q[:, 2]-.38)*9, 0, 1)), 90, .1, "stone", .2, 0)
    for x, y, a in ((-.3, 0, -.4), (.05, .1, .2), (.3, -.1, .6)):
        foliage(p, (x, y, .5), (a*.5, .1, .62), .12)


def welle():
    """A crown of jam, frozen at its loudest. Radius one, the game blows it up."""
    p = Clay("Krone")
    n = 72
    lash = lambda a: .55+.45*np.cos(a*12+.9*np.sin(a*3))
    rows = []
    for r, z, k in ((.66, .0, 0), (.8, .05, 0), (.93, .12, .5), (1.02, .22, 1), (1.09, .33, 1), (1.05, .31, 1), (.96, .16, .6), (.95, .0, 0)):
        rows.append([V((cos(a)*r*(1+.05*k*lash(a)), sin(a)*r*(1+.05*k*lash(a)), z*(1-k+k*(.35+.95*lash(a))))) for a in angles(n)])
    points = [q for ring in rows for q in ring]
    tones = [tuple(mix("8d0f52", "ff5aa8", np.array(q.z*2.6+.25))) for q in points]
    p.use("gloss").strips(rows, tones, True, True, 0)
    # Every tooth throws off a drop that still trails its thread, every third one a whole cherry.
    for i in range(12):
        a = (i+.02)*pi/6-.075*sin(i*pi/2)
        r, z = 1.24+.06*(i % 3), .42+.1*(i*5 % 4)
        c = V((cos(a)*r, sin(a)*r, z))
        if i % 3 == 1:
            cherry(p, c, .075, (.5*cos(a), .5*sin(a)), n=8)
            continue
        size = .05+.012*(i % 3)
        back = V((cos(a)*-.75, sin(a)*-.75, -.65))
        side = V((-sin(a), cos(a), 0))
        up = back.cross(side)
        rings = [[c+(back*t+(side*cos(b)+up*sin(b))*w)*size for b in angles(8)]
                 for t, w in ((-1, .05), (-.86, .5), (-.45, .9), (.1, 1), (.7, .78), (1.4, .4), (2.3, .16), (3.3, .03))]
        points = [q for ring in rings for q in ring]
        p.use("gloss").strips(rings, [tuple(mix("a3125f", "ff7cba", np.array(.55+(q-c).z/size*.4))) for q in points], shade=0)
        p.ball(c+V((-.35, -.75, .55))*size, (.2*size, .1*size, .16*size), "ffe3ef", 6, shade=0)
