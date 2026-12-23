"""Four landmarks and the stone bridge, each with a story that reads from afar.

The barn is so full of hay that it no longer shuts, and a goat is grazing on its roof.
The bell tower is a cuckoo clock for giants. The lookout wears a straw hat and a kerchief,
because the crows would not believe in anything smaller. The miller always wanted to go to
sea: his house has a hull for a roof, a funnel and a paddle wheel. Section names mark the
joints where fracture.py cuts, see WALLS there. The footprints are those of EXTENTS in
valley.gd.
"""
from math import cos, pi, sin

import numpy as np
from mathutils import Vector as V

from clay import Clay, bake, ell, join, mix, noise, tube
from forms import Z, angles
from houses import crockery, hen
from kit import (BEAM, BEAM_LIT, BLOOMS, IRON, LEAVES, PLASTER, STONES, WOODS,
                 Roof, aside, boards, cobble, crooked, cutout, decked, disc, facades, footing, gable,
                 door, heart, hewn, lantern, leafy, lining, loft, oculus, pick, placed, plank, planter, pot, quoins, reseed, rng, sack,
                 shelf, tiled, verge, wall, window, wisp, wobble)

LIMED = ("d9c096", "fff1cf")  # Whitewashed timber.
HAY = ("e8bd55", "f4d27a", "d3a03f", "c98f35")


def settle(p, eave, peak, w, d, dip):
    p.points = [V((q.x, q.y, max(q.z, -.05))) for q in crooked(p.points, eave, peak, w, d, dip)]
    bake([p], reach=.95, rays=36, strength=.86, tint=(.34, .17, .3))


# --- the barn --------------------------------------------------------------

BARN = ("a63a28", "b84a30", "9a3325", "c25a3a", "ad4029")
TURF = ("6f9a35", "a9c44c")


def straw(p, c, n, size, out=(0, -1, 0), spread=.7, tones=HAY, slot="straw", wind=.2, spot=(.1, .05, .1)):
    """A tuft of bent blades from c towards out."""
    c, out = V(c), V(out).normalized()
    for _ in range(n):
        a = c+V([wobble(k) for k in spot])
        d = (out+V((wobble(spread), wobble(spread), wobble(spread)))).normalized()*size*(1+wobble(.35))
        side = d.cross(V((wobble(1), wobble(1), 1))).normalized()*(.03 if slot == "leaf" else .021)
        b = a+d*.55+Z*size*.05
        tone = pick(tones)
        p.use(slot, lambda q: wind*min(1, (q-a).length/size)).add(
            [a-side, a+side, b+side*.8, b-side*.8, a+d-Z*size*.2], [(0, 1, 2, 3), (3, 2, 4)],
            [tuple(mix(tone, "3f7a2c" if slot == "leaf" else "7a4a20", .4))]*2+[tuple(mix(tone, "fff0b8", .15))]*3, False, 0, d)


def hay(p, body, n=900, h=.055, seed=3):
    """A bulging heap of it."""
    body = body.shift(lambda q: .06*noise(q, 7, seed)+.03*noise(q*(1, 1, 2.2), 13, seed+1))
    p.clay(body, lambda q, m: mix(mix("a9702a", HAY[0], .55+.6*m[:, 2]), HAY[1], .3+.9*noise(q*(1, 1, 3), 10, seed+2)), n, h, "straw", grain=(1, .2, .3))
    lo, hi = (np.array(v) for v in (body.lo, body.hi))
    middle = (lo+hi)/2
    for _ in range(n//14):  # Loose ends all over it.
        a = rng.normal(size=3)
        a[1] = -abs(a[1])
        a /= np.linalg.norm(a)
        spot = middle+a*(hi-lo)*.5*rng.uniform(.8, .95)
        straw(p, spot, 2, .24, a+(0, 0, -.25), .8)


def bale(p, c, size, turn=0.):
    with placed(p, turn, c):
        x, y, z = size
        p.use("straw").box((0, 0, z/2), size, pick(HAY[:3]), (0, 0, 0), .05)
        for s in (-1, 1):
            p.use("cloth").box((s*x*.24, 0, z/2), (.03, y+.02, z+.02), "a5432f")
        straw(p, (0, -y/2, z*.5), 5, .13, spot=(x*.4, .01, z*.35))


def cow(p, c, turn):
    """Looks out all day and has an opinion on everybody. Facing -y, c is where the neck enters."""
    with placed(p, turn, c):
        def coat(q, n):
            blaze = np.clip((.075+.1*np.clip(-q[:, 1]-.42, 0, 1)-np.abs(q[:, 0]-.015))*30+noise(q, 9, 2)*.6, 0, 1)*(q[:, 1] < -.3)
            t = mix(mix("9c4b26", "bd6636", .5+.5*n[:, 2]), "fff3dc", blaze)
            return mix(t, "f2a79c", np.clip((-q[:, 1]-.74)*14, 0, 1))
        skull = join(.09, ell((0, -.44, .1), (.2, .2, .21)), ell((0, -.62, -.02), (.135, .18, .14)), ell((0, -.78, -.075), (.165, .115, .115)))
        p.clay(join(.12, skull, tube([(0, .25, -.38, .27), (0, 0, -.2, .25), (0, -.3, .0, .19)])), coat, 1500, .03, "fur")
        for s in (-1, 1):
            p.clay(ell((s*.3, -.38, .14), (.16, .05, .075), (0, s*.35, s*.2)), lambda q, n: mix("9c4b26", "f2b9a4", np.clip(-n[:, 1]*1.5-.4, 0, 1)), 200, .022, "fur")
            p.use("gloss").path([(s*.11, -.42, .28), (s*.21, -.44, .35), (s*.235, -.48, .47)], [.05, .036, .01], "f1dcae", 7)
            p.use("gloss").ball((s*.155, -.575, .15), (.05, .045, .062), "fffaf0", 10)
            p.ball((s*.168, -.603, .147), (.034, .031, .045), "2b1626", 10)
            p.ball((s*.163, -.633, .168), .011, "ffffff", 6)
            p.use("fur").path([(s*.1, -.62, .2), (s*.16, -.635, .222), (s*.215, -.58, .2)], .02, "7d3a1c", 5)  # Lids, half closed.
            p.use("skin").ball((s*.062, -.885, -.055), (.026, .014, .03), "9c4a4c", 7)
        p.use("skin").path([(-.1, -.86, -.125), (-.03, -.89, -.14), (.05, -.89, -.135), (.12, -.85, -.1)], .011, "8a3f42", 5)
        for i in range(7):
            p.use("fur").path([(wobble(.05), -.5, .3), (wobble(.07), -.58, .31), (wobble(.09), -.62, .22+wobble(.03))], [.035, .03, .008], pick(("fff3dc", "f2dcb4")), 5)
        # A daisy, stolen from the lawn.
        p.use("leaf").path([(.07, -.87, -.125), (.17, -.95, -.13), (.27, -.96, -.08)], .011, LEAVES[0], 5)
        with placed(p, (.4, .3, .3), (.29, -.97, -.07)):
            for a in angles(8):
                p.use("leaf").ball((cos(a)*.05, 0, sin(a)*.05), (.024, .009, .024), "fffaf0", 5)
            p.ball((0, -.012, 0), .024, "ffc02e", 6)
        p.use("leather").ring((0, -.17, -.12), .235, .032, "e32543", 16, (-1.05, 0, 0), 6)
        p.use("gold").lathe((0, -.36, -.5), [(.105, 0), (.1, .03), (.075, .13), (.03, .16)], "ffb52e", 12)
        p.ball((0, -.36, -.5), .03, "8a5a20", 6)


def goat(p, c, turn, s=1.):
    """The grass is always greener up here. The cloth was the tailor's."""
    with placed(p, turn, c):
        body = join(.09*s, ell((0, .05*s, .62*s), (.21*s, .4*s, .23*s)), ell((0, -.24*s, .7*s), (.17*s, .18*s, .2*s)),
                    tube([(0, -.3*s, .78*s, .13*s), (0, -.46*s, .98*s, .1*s), (0, -.52*s, 1.06*s, .1*s)]))
        spots = lambda q, n: mix(mix("f3e6cd", "fffaf0", .5+.5*n[:, 2]), "8a4c2a", np.clip(noise(q/s, 5.5, 8)*3-1.1, 0, 1)*(q[:, 1] > -.3*s))
        p.clay(body, spots, 900, .034*s, "fur")
        head = join(.05*s, ell((0, -.56*s, 1.1*s), (.105*s, .13*s, .115*s)), ell((0, -.7*s, 1.02*s), (.07*s, .1*s, .068*s)))
        p.clay(head, lambda q, n: mix("fffaf0", "f0b3a4", np.clip((-q[:, 1]/s-.73)*16, 0, 1)), 520, .022*s, "fur")
        for k in (-1, 1):
            for y in (-.24, .32):
                lift = .06*(k*y > 0)
                p.use("fur").path([(k*.11*s, y*s, .5*s), (k*.13*s, (y+.03)*s, .26*s), (k*.14*s, y*s, (.05+lift)*s)], [.075*s, .045*s, .04*s], "f3e6cd", 7)
                p.use("gloss").lathe((k*.14*s, y*s, (-.03+lift)*s), [(.055*s, 0), (.045*s, .1*s)], "4a2c30", 7)
            horn = [(k*(.045+.05*t)*s, (-.53+.3*sin(t*2.2))*s, (1.19+.24*sin(t*2.4))*s) for t in np.linspace(0, 1, 7)]
            p.use("wood").path(horn, [.038*s*(1-i*.13) for i in range(7)], "b99566", 7)
            p.use("fur").ball((k*.16*s, -.52*s, 1.09*s), (.085*s, .025*s, .04*s), "e9d3b4", 7, (0, k*.5, k*.3))
            p.use("gloss").ball((k*.082*s, -.635*s, 1.125*s), (.026*s, .03*s, .032*s), "ffd257", 8)
            p.ball((k*.095*s, -.65*s, 1.125*s), (.017*s, .02*s, .013*s), "24162e", 6)
        p.use("fur", .3).path([(0, -.74*s, .97*s), (0, -.76*s, .86*s), (.02*s, -.73*s, .74*s)], [.035*s, .032*s, .005*s], "fffaf0", 6)
        p.use("fur").path([(0, .42*s, .74*s), (0, .5*s, .88*s), (0, .46*s, .95*s)], [.045*s, .04*s, .01*s], "f3e6cd", 6)
        # A piece of polka dot dress.
        rows = [[(x*s*(.05+.12*t), (-.8-.07*t+.03*sin(x*3+t*4))*s, (1.0-.4*t)*s) for x in (-1, -.3, .4, 1)] for t in (0, .33, .66, 1)]
        p.use("cloth", lambda q: .8*min(1, max(0, (1.0-(q[2])/s)/.4))).add(sum(rows, []), [(i*4+j, i*4+4+j, i*4+5+j, i*4+1+j) for i in range(3) for j in range(3)], "e32543", False, 0)
        for x, t in ((-.4, .35), (.35, .55), (-.3, .8), (.55, .9), (.1, .2)):
            cutout(p, disc(x*s*(.05+.12*t), (1.0-.4*t)*s, .021*s, 7), (-.815-.07*t+.03*sin(x*3+t*4))*s, "fff3d8", "cloth", wind=.8*t)


def turf(p, roof, bitten=None):
    """A meadow on birch bark, held by a log along the eaves."""
    y0, y1 = roof.y0+.06, roof.y1-.06
    n, m = 13, 22
    for s in (-1, 1):
        decked(p, roof, s)
        q = [roof.on(s, roof.run*min(1, i/n), y0+(y1-y0)*j/m, .2 if i <= n and 0 < j < m else .17) for j in range(m+1) for i in range(n+1)]
        lump = noise(np.array(q), 2.3, 12)
        q = [v+Z*.055*k if i % (n+1) else V((0, v.y, roof.height(0, v.y)+.23)) for i, (v, k) in enumerate(zip(q, lump))]
        tone = mix(*TURF, .45+.55*noise(np.array(q), 1.5, 14))
        bare = np.clip(noise(np.array(q), 1.9, 21)*2.6-1.5, 0, 1)
        tone = mix(tone, "b08a4c", bare*.8)
        f = [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(m) for i in range(n)]
        p.use("leaf").add(q, f if s > 0 else [k[::-1] for k in f], [tuple(c) for c in tone], True, 0)
        # Earth shows at the cut edges.
        for ends in ([j*(n+1)+n for j in range(m+1)], list(range(n+1)), list(range(m*(n+1), (m+1)*(n+1)))):
            top = [q[i] for i in ends]
            low = [v-Z*.2 for v in top]
            k = len(top)
            faces = [(i, i+1, k+i+1, k+i) for i in range(k-1)]
            out = V((s, 0, 0)) if ends[0] == n else V((0, -1 if ends[0] == 0 else 1, 0))
            if (top[1]-top[0]).cross(low[1]-top[0]).dot(out) < 0:
                faces = [g[::-1] for g in faces]
            p.use("stone").add(top+low, faces, [tuple(mix("8a6a3a", TURF[0], .5))]*k+[tuple(mix("6a4526", "8a5e35", rng.random())) for _ in low], False, 0)
        a, b = roof.on(s, roof.run-.02, y0-.1, .2), roof.on(s, roof.run-.02, y1+.1, .2)
        hewn(p, a, b, .17, .2, ("7a4a2b", "b87843"), .5)
        for i in range(5):
            y = y0+.5+i*(y1-y0-1)/4
            p.use("wood").path([roof.on(s, roof.run-.5, y, .1), roof.on(s, roof.run+.04, y, -.02), roof.on(s, roof.run+.1, y, .14), roof.on(s, roof.run+.07, y, .3)], .035, BEAM_LIT, 5)
        for i in range(330):
            edge = i % 3 == 0
            down, y = (roof.run*(.93+wobble(.03)), rng.uniform(y0, y1)) if edge else (roof.run*rng.random()**.8*.9, rng.uniform(y0+.05, y1-.05))
            c = roof.on(s, down, y, .19)
            tall = noise(np.array([c]), 1.5, 14)[0]*.06+.17
            straw(p, c, 2, tall*(1.3 if edge else 1), (s*(.9 if edge else .25), 0, .7 if edge else 1), .55, ("8fb43f", "a9c84c", "6f9a35", "b4cf58"), "leaf", .5, (.09, .09, 0))
        for i in range(34):
            c = roof.on(s, roof.run*rng.uniform(.03, .9), rng.uniform(y0+.2, y1-.2), .19)
            h = .13+rng.random()*.1
            p.use("leaf", .4).path([c, c+Z*h], .008, LEAVES[0], 3)
            color = pick(("fffaf0", "fffaf0", "ff5668", "ffc02e", "8f8cf0"))
            p.use("leaf", .5).ball(c+Z*h, (.055, .055, .022), color, 7, (wobble(.5), wobble(.5), 0), smooth=False)
            p.ball(c+Z*(h+.018), .02, "ffb52e", 5)
    for y in np.linspace(y0+.1, y1-.1, 34):
        straw(p, (wobble(.1), y, roof.height(0, y)+.18), 3, .2, (0, 0, 1), .6, ("8fb43f", "a9c84c", "b4cf58"), "leaf", .5)


def cartwheel(p, c, r, turn=0., lean=.16):
    """Leans on the wall, resting on the ground below c. Facing -y."""
    with placed(p, (lean, turn, 0), c):
        p.use("wood").ring((0, 0, 0), r-.07, .062, "a8622f", 24, (pi/2, 0, 0), 6)
        p.use("steel").ring((0, 0, 0), r, .028, IRON, 24, (pi/2, 0, 0), 5)
        for i in range(10):
            a = i*2*pi/10+.1
            if i != 6:  # One spoke went into the stove.
                hewn(p, (cos(a)*.1, 0, sin(a)*.1), (cos(a)*(r-.08), 0, sin(a)*(r-.08)), .055, .05, ("a8622f", "d6934e"), .4)
        p.use("wood").lathe((0, .1, 0), [(.12, 0), (.15, .06), (.15, .15), (.1, .22)], "c67c3c", 12, (pi/2, 0, 0))
        p.use("steel").ring((0, -.06, 0), .145, .02, IRON, 12, (pi/2, 0, 0), 5)


def fork(p, x, f, h, tines=3, lean=.12, tone="c67c3c"):
    """A hay fork, tines up, leaning on the wall at x."""
    hewn(p, (x, f-.4, .02), (x+lean, f-.09, h), .045, None, (tone, "e3a35c"), .4)
    for i in range(tines):
        u = (i-(tines-1)/2)*.11
        p.use("steel").path([(x+lean, f-.1, h-.03), (x+lean+u, f-.13, h+.08), (x+lean+u*1.1, f-.1, h+.42)], [.02, .018, .007], "8d8796", 5)


def milkcan(p, x, y, s=1., tone="b9b4c4"):
    p.use("steel").lathe((x, y, 0), [(.17*s, 0), (.19*s, .03*s), (.19*s, .4*s), (.1*s, .54*s), (.1*s, .62*s), (.14*s, .64*s), (.14*s, .69*s), (.03*s, .73*s)], tone, 14)
    p.ring((x, y, .25*s), .19*s, .012*s, "8d8796", 14, None, 4)
    for k in (-1, 1):
        p.path([(x+k*.12*s, y, .52*s), (x+k*.24*s, y, .5*s), (x+k*.19*s, y, .36*s)], .014*s, "8d8796", 5)


def leafdoor(p, x, z, w, h, swing=0., braces=1, tones=("b9632f", "c98546", "a9552c", "d6934e")):
    """A plank door in the wall plane, limed frame and cross. x, z is its middle, swing opens it about its right edge."""
    with placed(p, swing, (x+w/2, 0, 0)):
        k = round(w/.24)
        for i in range(k):
            plank(p, (-w+(i+.5)*w/k, -.04, z), (w/k-.01, .06, h), pick(tones), wobble(.004), .01)
        for s in (-1, 1):
            hewn(p, (-w/2+s*(w/2-.07), -.09, z-h/2), (-w/2+s*(w/2-.07), -.09, z+h/2), .13, .06, LIMED, .3)
        for i in range(braces+1):
            v = z-h/2+.07+i*(h-.14)/braces
            hewn(p, (-w+.02, -.095, v), (-.02, -.095, v), .14, .06, LIMED, .3)
            if i:
                u = v-(h-.14)/braces
                hewn(p, (-w+.1, -.1, u+.05), (-.1, -.1, v-.05), .12, .05, LIMED, .4)
                hewn(p, (-w+.1, -.085, v-.05), (-.1, -.085, u+.05), .12, .05, LIMED, .4)


def owl(p, c, s=1.):
    """Works nights. Do not knock."""
    x, y, z = c
    p.clay(join(.04*s, ell((x, y, z), (.15*s, .12*s, .2*s)), ell((x, y-.03*s, z+.19*s), (.135*s, .1*s, .115*s))),
           lambda q, n: mix(mix("d99a4c", "f0c987", .5+.5*noise(q, 22)), "fff8ea", np.clip(-n[:, 1]*2-.7, 0, 1)*(np.abs(q[:, 0]-x) < .11*s)), 480, .022*s, "fur")
    face = [(x+k*1.05*s, w) for k, w in ((0, z+.23*s), (.055, z+.285*s), (.11, z+.265*s), (.118, z+.19*s), (.07, z+.11*s), (0, z+.065*s), (-.07, z+.11*s), (-.118, z+.19*s), (-.11, z+.265*s), (-.055, z+.285*s))]
    cutout(p, face[::-1], y-.125*s, "fffaf0", "fur", .02*s, "c98a45")
    for k in (-1, 1):  # Eyes shut.
        p.use("gloss").path([(x+k*.085*s, y-.152*s, z+.205*s), (x+k*.055*s, y-.156*s, z+.185*s), (x+k*.025*s, y-.152*s, z+.2*s)], .008*s, "4a2418", 4)
    p.use("gloss").lathe((x, y-.145*s, z+.17*s), [(.018*s, 0), (.004*s, -.055*s)], "f0b45a", 6)


def tools(p):
    """Hung up in the only corner with any order in it."""
    plank(p, (0, -.04, 2.35), (1.5, .06, .12), "c67c3c")
    hewn(p, (-.55, -.12, .95), (-.55, -.12, 2.5), .04, None, ("a8622f", "d6934e"), .4)  # A scythe.
    p.use("steel").path([(-.55, -.14, 2.45), (-.3, -.14, 2.62), (.0, -.14, 2.55), (.22, -.14, 2.36)], [.03, .045, .035, .006], "b9b4c4", 4)
    hewn(p, (.2, -.12, 1.15), (.2, -.12, 2.3), .04, None, ("a8622f", "d6934e"), .4)
    for i in range(7):
        plank(p, (.2+(i-3)*.07, -.12, 1.08), (.02, .03, .14), "e3a35c")
    plank(p, (.2, -.12, 1.16), (.5, .05, .05), "c67c3c")
    p.use("leather").ring((.6, -.09, 2.08), .16, .035, "7a3f24", 14, (pi/2, 0, 0), 6)


def bales(p):
    for i, (x, z, a) in enumerate(((-.62, 0, .02), (.2, 0, -.03), (-.2, .4, .05))):
        bale(p, (x, -.24, z), (.8, .44, .39), a)


def scheune():
    reseed(162)
    p = Clay("Scheune")
    w, d, eave, peak = 3.86, 2.86, 4.1, 6.72
    roof = Roof(w, -d-.5, d+.5, eave, peak, .4, .1)
    slope = lambda x: roof.height(abs(x), -d)-.05
    for idx, width, f in facades(p, w, d):
        wall(p, width-.02, f+.05, 0, eave+.03, "5a241c", "3d1a1a", 30+idx, .6, 0)
        boards(p, width-.05, f, .3, eave, BARN, .3, .04, Z)
        footing(p, width+.05, f, (-1.75, 1.75) if idx == 0 else (0, 0), 2)
        hewn(p, (-width-.05, f-.05, eave-.12), (width+.05, f-.05, eave-.12), .2, .2, LIMED)
        for s in (-1, 1):
            hewn(p, (s*(width-.08), f+.02, .1), (s*(width-.08), f+.02, eave), .28, .26)
            if idx % 2:
                hewn(p, (s*(width-.2), f-.05, .55), (s*.12, f-.05, eave-.2), .15, .1, LIMED)
        hewn(p, (0, f-.05, .4), (0, f-.05, eave-.15), .16, .12, LIMED) if idx % 2 else None
        opening = []
        if idx == 0:
            # Double doors under a shallow arch. The left one is wedged, the right one is inhabited.
            cutout(p, [(-1.7, .08), (1.64, .08), (1.64, 3.25), (0, 3.45), (-1.7, 3.25)], f-.035, "2b1420")
            with placed(p, 0, (0, f-.02, 0)):
                leafdoor(p, -.82, 1.66, 1.6, 3.12, .05, 2)
                leafdoor(p, .82, .92, 1.6, 1.62, 0, 1)
            with placed(p, 0, (.82, f-.04, 2.5)):  # The upper half stands open against the wall.
                for s in (-1, 1):
                    hewn(p, (s*.8, -.02, -.8), (s*.8, -.02, .75), .12, .12, LIMED, .3)
            with placed(p, 0, (2.52, f-.06, 0)):
                leafdoor(p, 0, 2.5, 1.5, 1.45, .06, 1)
            hay(p, join(.1, ell((.8, f+.02, 1.75), (.7, .16, .22)), ell((1.25, f+.02, 1.95), (.3, .16, .42))), 420, .06, 5)
            for x in (.3, .6, 1.1, 1.35):
                straw(p, (x, f-.16, 1.8), 7, .24, (wobble(.5), -.6, .3))
            cow(p, (.72, f-.0, 2.34), -.16)
            loft(p.use("wood"), [[(x, f-.02-o, 3.28+.2*(1-(x/1.75)**2)+k) for o, k in ((0, 0), (.16, 0), (.16, .2), (0, .2))] for x in np.linspace(-1.9, 1.9, 9)],
                 lambda i, j: mix(*LIMED, .4+wobble(.2)), mix(*LIMED, .8))
            for z in (.55, 2.75):  # Strap hinges.
                plank(p, (-1.25, f-.17, z), (.75, .02, .08), IRON, wobble(.01), .005, "steel")
            heart(p, -.82, f-.115, 2.5, .3, "2b1420")
            straw(p, (-.82, f-.1, 2.42), 9, .22, spot=(.12, .02, .06))
            hewn(p, (-1.0, f-.55, .03), (-.55, f-.12, 1.05), .1, .12)  # Something has to hold it shut.
            straw(p, (-.03, f-.1, 1.4), 26, .24, spot=(.02, .02, 1.1))
            straw(p, (-.5, f-.2, .06), 22, .28, (0, -1, .1), spot=(1.0, .15, .02))
            cartwheel(p, (-2.72, f-.3, .8), .76)
            hen(p, (-2.72, f-.22, 1.52), 1.1, .95, "f0a030")
            lantern(p, -1.98, f+.03, 3.05)
            milkcan(p, 2.3, f-.38, 1.05)
            milkcan(p, 2.78, f-.32, .85)
        elif idx == 1:
            # The hens have their own entrance, with a ladder and a front garden.
            for z, h in ((1.75, .95),):
                cutout(p, [(-.95, z-h/2), (.35, z-h/2), (.35, z+h/2), (-.95, z+h/2)], f-.07, "2b1420")
                for i in range(2):
                    x = -.63+i*.66
                    hay(p, ell((x, f-.1, z-.32), (.28, .16, .13)), 160, .06, 8+i)
                    for s in (-1, 1):
                        plank(p, (x+s*.32, f-.16, z), (.06, .22, h+.06), "e3a35c")
            plank(p, (-.3, f-.2, 1.25), (1.5, .4, .06), "c98546")
            plank(p, (-.3, f-.18, 2.27), (1.6, .42, .06), "c98546", 0, .02)
            hen(p, (-.62, f-.12, 1.42), 0, .9, "f0a030")
            for i in range(3):
                p.use("enamel").ball((.03+(i-1)*.08, f-.16+.04*(i % 2), 1.6), (.045, .045, .06), "fff3dc", 8)
            hewn(p, (.6, f-.42, 1.22), (1.45, f-.46, .02), .3, .05, ("c67c3c", "e3a35c"), .3)
            for i in range(6):
                t = (i+.6)/6.5
                p.use("wood").box((.6+.85*t, f-.42, 1.27-1.2*t), (.05, .3, .04), "8a4f28", (0, .95, 0))
            hen(p, (1.05, f-.42, .68), -1.35, .82, "f0a030")
            fork(p, -1.75, f, 2.3)
            fork(p, -2.05, f, 2.0, 4, -.1)
            straw(p, (-1.8, f-.25, .05), 20, .26, (0, -1, .2), spot=(.6, .1, .02))
            window(p, 1.6, f-.04, 2.9, .74, .8, False, False, True, frame=LIMED)
            opening = [(1.6, 2.9, .74, .8)]
        elif idx == 2:
            for s in (-1, 1):
                window(p, s*2.2, f-.04, 2.35, .84, .95, s > 0, False, True, frame=LIMED)
            opening = [(s*2.2, 2.35, .84, .95) for s in (-1, 1)]
            hay(p, join(.12, ell((-.4, f-.12, .4), (.95, .36, .5)), ell((.4, f-.1, .25), (.8, .4, .32))), 700, .07, 9)
            fork(p, -.35, f-.02, 1.6)
            for i in range(3):  # Mended with whatever was there.
                plank(p, (.75+wobble(.1), f-.06, 1.75+i*.34), (1.0+wobble(.15), .04, .26), pick(("d6934e", "e3a35c", "6fa8bd")), wobble(.09))
            straw(p, (-.3, f-.3, .4), 30, .26, spot=(.9, .1, .25))
        else:
            window(p, 0.9, f-.04, 2.5, .8, .9, False, False, True, frame=LIMED)
            opening = [(.9, 2.5, .8, .9)]
        w2 = width-(.12 if idx % 2 == 0 else .42)
        lining(p, w2, f, 0, eave-.05, opening, (None, tools, bales, bales)[idx], "c99a62")
    for s in (-1, 1):
        p.section("D_GiebelS" if s == 1 else "D_GiebelN")
        with placed(p, 0 if s == 1 else pi):
            f = -d
            boards(p, w-.1, f, eave-.02, slope, BARN, .3, .04, Z)
            with aside():
                ring = lambda y: [(x, y, max(eave, slope(x)-.02)) for x in np.linspace(-w+.1, w-.1, 13)]+[(x, y, eave-.02) for x in (w-.1, -w+.1)]
                p.use("wood").strips([ring(f+.3), ring(f+.02)], "6a2c20", False, shade=0)
            for t in (-1, 1):
                hewn(p, (t*1.02, f-.05, eave), (t*1.02, f-.05, slope(1.02)-.05), .14, .1, LIMED)
                hewn(p, (t*2.9, f-.05, eave+.02), (t*1.1, f-.05, eave+1.15), .14, .1, LIMED)
            cutout(p, [(-.8, 4.3), (.8, 4.3), (.8, 5.35), (.45, 5.72), (-.45, 5.72), (-.8, 5.35)], f-.04, "2b1420")
            for a, b in zip([(-.85, 4.25), (-.85, 5.38), (-.47, 5.8), (.47, 5.8), (.85, 5.38)], [(-.85, 5.38), (-.47, 5.8), (.47, 5.8), (.85, 5.38), (.85, 4.25)]):
                hewn(p, (a[0], f-.07, a[1]), (b[0], f-.07, b[1]), .13, .13, LIMED, .3)
            hay(p, join(.14, ell((-.25, f-.08, 4.72), (.55, .4, .45)), ell((.4, f-.06, 4.6), (.42, .34, .36)), ell((0, f-.02, 5.2), (.5, .2, .35))), 900, .065, 11)
            straw(p, (0, f-.35, 4.7), 46, .3, (0, -1, -.1), .8, spot=(.65, .1, .4))
            straw(p, (0, f-.3, 4.3), 34, .42, (0, -.5, -1), .5, spot=(.75, .1, .05))
            plank(p, (0, f-.2, 4.2), (2.0, .42, .09), LIMED[0], 0, .02)
            if s == 1:
                cutout(p, disc(0, 6.2, .2, 12), f-.045, "2b1420")
                p.use("wood").ring((0, f-.05, 6.2), .21, .04, LIMED[1], 14, (pi/2, 0, 0), 5)
    p.section("D_Kran")
    hewn(p, (0, -d+.4, 5.9), (0, -4.02, 5.96), .17, .2, ("7a4a2b", "b87843"), .3)
    hewn(p, (0, -d-.1, 5.35), (0, -d-.75, 5.86), .1, None, ("7a4a2b", "b87843"), .3)
    p.use("wood").rod((-.06, -3.86, 5.72), (.06, -3.86, 5.72), .15, "c67c3c", 14)
    p.use("steel").ring((0, -3.86, 5.72), .15, .022, IRON, 14, (0, pi/2, 0), 5)
    p.use("straw").path([(0, -4.0, 5.72), (0, -4.0, 4.55)], .024, "d9b27a", 5)
    p.path([(0, -3.72, 5.72), (.05, -3.7, 4.9), (.35, -3.3, 4.2), (.62, -3.02, 3.95)], .024, "d9b27a", 5)
    hay(p, ell((0, -4.0, 4.05), (.42, .34, .36)), 420, .05, 15)
    straw(p, (0, -4.0, 3.98), 26, .26, (0, 0, -.4), 1.2, spot=(.25, .2, .2))
    for a in (0, pi/2):
        p.use("straw").path([V((sin(t)*.44*cos(a), -4.0+sin(t)*.44*sin(a)*.84, 4.07-cos(t)*.4)) for t in np.linspace(0, 2*pi, 15)], .026, "c98a45", 5)
    owl(p, (0, -3.62, 6.22), 1.15)
    p.section("Roof")
    turf(p, roof)
    for y, s in ((roof.y0-.02, -1), (roof.y1+.02, 1)):
        verge(p, roof, y, s, ("7a4a2b", "c67c3c"))
    p.section("D_Ziege")
    goat(p, (0, .35, roof.height(0, .35)+.17), .62, 1.12)
    settle(p, eave, peak, w, d, .62)


# --- the bell tower --------------------------------------------------------

CASE = ("7a4527", "a3622f")
CARVED = ("b87238", "e0a355")
GLAZE = ("2f8577", "3b9584", "27736a", "4aa893", "347f8c")


def carving(p, c, size, turn, tones=CARVED, lobes=3):
    """A thick carved leaf on a wall facing -y, stalk at c. turn 0 points up, positive to the right."""
    rim = [(0, 0)]
    for i in range(lobes):
        t = (i+.6)/(lobes+.3)
        k = .34*sin(pi*min(1, t*.85+.18))
        rim += [(k*.62, t-.13), (k, t+.05)]
    rim += [(.05, .93)]
    rim = [(-x, z) for x, z in rim[:0:-1]]+[(0, 0)]+rim[1:]+[(0, 1.05)]
    n = len(rim)
    with placed(p, (0, turn, 0), c):
        lay = lambda k, y: [(x*size*k, y*size, z*size) for x, z in rim]
        spine = [(0, -.2*size, z*size) for z in (.12, .5, .9)]
        points = lay(1, 0)+lay(1, -.09)+spine
        s = 2*n
        near = [s+min(2, max(0, int(z*3))) for _, z in rim]
        faces = [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
        for i in range(n):
            j = (i+1) % n
            faces.append(tuple(dict.fromkeys((n+i, n+j, near[j], near[i]))))
        p.use("wood").add(points, faces, [tuple(mix(tones[0], "3d2016", .3))]*n+[tuple(mix(*tones, .25+.5*(i % 2))) for i in range(n)]+[tuple(mix(tones[1], "ffe0a0", .35))]*3, False, 0)


def gear(p, x, y, z, r, tone="e0a53a", n=None):
    """Clockwork on the inner wall."""
    n = n or round(r*26)
    p.use("gold" if tone == "e0a53a" else "steel").ring((x, y, z), r*.82, r*.13, tone, 2*n, (pi/2, 0, 0), 4)
    for i in range(n):
        a = i*2*pi/n
        p.box((x+cos(a)*r*.98, y, z+sin(a)*r*.98), (r*.16, .06, 2*r/n*1.5), tone, (0, -a, 0))
    for a in angles(5):
        p.beam((x, y, z), (x+cos(a)*r*.8, y, z+sin(a)*r*.8), r*.12, tone, .03)
    p.lathe((x, y+.03, z), [(r*.2, 0), (r*.2, .09), (r*.06, .13)], "b9682b", 9, (pi/2, 0, 0))


def cuckoo(p, c, out=.42, cap=False):
    """Shoots out on a bellows. The one with the nightcap is late."""
    x, y, z = c
    for i in range(6):
        p.use("cloth").box((x, y-out*(i+.5)/7, z+.02), (.1+.035*(i % 2), out/8, .1+.035*(i % 2)), ("e32543", "fff3d8")[i % 2])
    y -= out
    body = join(.05, ell((x, y, z), (.13, .19, .125)), ell((x, y-.12, z+.14), (.105, .105, .1)), tube([(x, y+.12, z+.02, .07), (x, y+.27, z+.07, .03)]))
    p.clay(body, lambda q, n: mix(mix("4c78a8", "7fb6c6", .5+.5*n[:, 2]), "fff3d8", np.clip((-n[:, 2]*1.6+.1)*(1+noise(q, 40)*.6), 0, 1)*(q[:, 2] < z+.09)), 620, .02, "fur")
    for s in (-1, 1):
        p.use("fur").ball((x+s*.12, y+.04, z+.03), (.03, .15, .075), "35588a", 8, (-.35*(out > .3), 0, s*(.75 if out > .3 else .1)))
        p.use("gloss").ball((x+s*.07, y-.185, z+.175), .033, "fffaf0", 8)
        p.ball((x+s*.078, y-.207, z+.178), .02 if not cap else .014, "24162e", 7)
    if cap:
        p.use("cloth").path([(x, y-.1, z+.2), (x+.01, y-.08, z+.3), (x+.09, y-.08, z+.38), (x+.18, y-.12, z+.32)], [.105, .075, .045, .014], "e32543", 9)
        p.ring((x, y-.105, z+.215), .098, .026, "fff3d8", 12, (.15, 0, 0), 5)
        p.ball((x+.19, y-.13, z+.3), .04, "fff3d8", 7)
    for k, a in ((1, .28), (-1, -.42)) if not cap else ((1, .06), (-1, -.1)):
        p.use("gloss").lathe((x, y-.2, z+.14+.012*k), [(.036, 0), (.004, .15)], "f0a030", 6, (pi/2+a, 0, 0))


def cone(p, x, y, z, s=1.):
    """A fir cone for a clock weight, cast in iron and painted by someone with patience."""
    p.use("wood").lathe((x, y, z-.3*s), [(.02*s, 0), (.12*s, .1*s), (.15*s, .27*s), (.11*s, .48*s), (.04*s, .6*s)], "6b3a20", 9)
    for j in range(7):
        t = j/7
        r = (.06+.115*sin(pi*min(1, t*.8+.18)))*s
        for i in range(8):
            a = (i+.5*(j % 2))*2*pi/8
            d = V((cos(a), sin(a), 0))
            u = V((-sin(a), cos(a), 0))*.055*s
            c = V((x, y, z+(-.24+t*.5)*s))+d*r
            p.add([c+Z*.06*s-d*.03*s-u, c+Z*.06*s-d*.03*s+u, c-Z*.03*s+d*.035*s, c-Z*.03*s-d*.03*s], [(0, 2, 1), (0, 3, 2), (1, 2, 3)],
                  [tuple(mix("7a4527", "8a5230", rng.random()))]*2+[tuple(mix("d9974c", "f0c078", rng.random()))]*2, False, 0)
    p.use("gold").ring((x, y, z+.34*s), .05*s, .014*s, "e0a53a", 9, (pi/2, 0, 0), 5)


def chain(p, x, y, z0, z1):
    n = round((z1-z0)/.12)
    for i in range(n):
        p.use("gold").ring((x, y, z0+(i+.5)*(z1-z0)/n), .042, .013, "d99a35", 7, (pi/2, 0, pi/2*(i % 2)), 4)


def cherries(p, x, y, z, s, thick=.5):
    """The village crest."""
    for k, tone in ((-1, "e32543"), (1, "c81d3a")):
        p.use("gloss").ball((x+k*.5*s, y, z-.35*s+.08*s*k), (.42*s, .42*s*thick, .42*s), tone, 12)
        p.use("wood").path([(x+k*.48*s, y, z+.02*s), (x+k*.3*s, y-.02, z+.45*s), (x+.05*s, y, z+.85*s)], .055*s, "5d8f35", 5)
    p.use("leaf").ball((x+.42*s, y, z+.84*s), (.4*s, .06*s, .17*s), "6aa83c", 8, (0, .2, 0))


def dial(p, z, r, hour, minute):
    """The hands of the two clocks never agree. Both are wrong, on principle."""
    p.use("wood").lathe((0, 0, z), [(r*1.17, 0), (r*1.2, .07), (r*1.12, .16), (r*1.02, .13), (r, .09)], CARVED[0], 32, (pi/2, 0, 0))
    p.use("enamel").lathe((0, -.08, z), [(r*1.03, 0), (r*.8, .008), (r*.55, .014), (r*.3, .02), (.01, .03)], "fff6df", 28, (pi/2, 0, 0))
    for k, tone in ((.56, "2f8577"), (.5, "f4c866")):
        p.use("enamel").ring((0, -.092, z), r*k, .018, tone, 28, (pi/2, 0, 0), 4)
    for a in angles(6):
        with placed(p, (0, a, 0), (0, -.112, z)):
            heart(p, 0, 0, r*.36, r*.085, "e32543")
    p.use("gold").ring((0, -.13, z), r*1.03, .03, "ffb93d", 32, (pi/2, 0, 0), 6)
    y = -.12
    for i in range(1, 12):
        a = pi/2-i*pi/6
        with placed(p, (0, pi/2-a, 0), (cos(a)*r*.8, y, z+sin(a)*r*.8)):
            big = i % 3 == 0
            cutout(p, [(-.035-.02*big, -.09), (.035+.02*big, -.09), (.05+.02*big, .1), (-.05-.02*big, .1)], 0, "24315b", "enamel", .02)
    cherries(p, 0, y-.02, z+r*.76, r*.16)
    for a, long, wide in ((hour, .5, .085), (minute, .82, .06)):
        with placed(p, (0, a, 0), (0, y-.03-.02*(long > .6), z)):
            shape = [(-wide*.35, -.12*r), (wide*.35, -.12*r), (wide*.45, long*r*.62), (wide*1.5, long*r*.74), (0, long*r), (-wide*1.5, long*r*.74), (-wide*.45, long*r*.62)]
            cutout(p, shape, 0, "24315b", "enamel", .02)
    p.use("gold").ball((0, y-.07, z), .055, "ffb93d", 9)


def clockcase(p, f, hour, minute, late):
    """Black Forest craftsmanship, scaled up by a factor of twenty."""
    z = 4.72
    cutout(p, [(-1.05, 3.72), (1.05, 3.72), (1.05, 5.8), (0, 6.62), (-1.05, 5.8)], f-.02, CASE[0], "wood", .1, grain=Z)
    for s in (-1, 1):
        hewn(p, (s*1.02, f-.13, 3.7), (s*1.02, f-.13, 5.8), .15, .14, CASE)
        for i, (v, a, k) in enumerate(((3.75, 1.9, .55), (4.3, .75, .46), (4.95, .45, .52), (5.5, .1, .42))):
            carving(p, (s*(.72+.12*(i in (1, 2))), f-.16, v), k, s*a)
        carving(p, (s*.12, f-.16, 3.82), .62, s*2.5)
    carving(p, (0, f-.2, 3.9), .5, pi, ("9a5b30", "d6934e"))
    with placed(p, 0, (0, f-.12, 0)):
        dial(p, z, .74, hour, minute)
        # The cuckoo's front door under its own little roof.
        c = 5.86
        cutout(p, [(-.24, c-.24), (.24, c-.24), (.24, c+.12), (.13, c+.26), (-.13, c+.26), (-.24, c+.12)], -.015, "24121c")
        for a, b in (((-.28, c-.26), (-.28, c+.13)), ((.28, c-.26), (.28, c+.13)), ((-.28, c+.13), (0, c+.36)), ((.28, c+.13), (0, c+.36))):
            hewn(p, (a[0], -.05, a[1]), (b[0], -.05, b[1]), .08, .1, LIMED, .4)
        plank(p, (0, -.12, c-.29), (.74, .24, .06), CARVED[0])
        for s in (-1, 1):
            with placed(p, s*(2.0 if not late else 1.15), (s*.27, -.05, c-.03)):
                plank(p, (-s*.12, -.02, 0), (.22, .04, .4), "e32543", 0, .01)
                heart(p, -s*.12, -.045, 0, .06, "fff3d8")
        cuckoo(p, (0, -.03, c-.08), .2 if late else .44, late)
    roof = Roof(.93, f-.52, f+.1, 5.82, 6.6, 0, .05)
    tiled(p, roof, 4, 3, .1, ("c9502b", "d9653a", "b8432a"), tails=False)
    verge(p, roof, f-.55, -1, CARVED)


def belfry(p, f, z0, z1):
    """An open arch with a carved railing, plastered outside and in."""
    r, foot, n = .95, 8.0, 12
    arc = [(-cos(pi*i/n)*r, foot+sin(pi*i/n)*r) for i in range(n+1)]
    for y, tone in ((f, PLASTER), (f+.62, "e8c99a")):
        flip = 1 if y == f else -1
        for i in range(n):  # Fine enough strips to keep the baked shade in the corners.
            (x0, a), (x1, b) = arc[i:i+2]
            rows = [[((x0+(x1-x0)*u)*(1+.35*v), y, (a+(b-a)*u)*(1-v)+z1*v) for u in (0, 1)] for v in (0, .33, .67, 1)]
            p.use("plaster").add(sum(rows, []), [(k*2, k*2+1, k*2+3, k*2+2)[::flip] for k in range(3)], tone, False, .1)
        for s in (-1, 1):
            zs = [z0, (z0+foot)/2]+[foot+(z1-foot)*v for v in (0, .33, .67, 1)]
            inner = lambda z: r*(1+.35*max(0, z-foot)/(z1-foot))
            p.add([(s*(inner(z)+(1.8-inner(z))*u), y, z) for z in zs for u in (0, .33, .67, 1)], [(k*4+i, k*4+i+1, k*4+i+5, k*4+i+4)[::flip*s] for k in range(5) for i in range(3)], tone, False, .1)
    side = [(-r, z0)]+arc+[(r, z0)]
    q = [(x, y, z) for y in (f, f+.62) for x, z in side]
    k = len(side)
    p.use("plaster").add(q, [(i, k+i, k+i+1, i+1) for i in range(k-1)], "d9b98a", False, 0)
    for i in range(11):
        a = (i+.5)*pi/11
        with placed(p, (0, pi/2-a, 0), (cos(a)*(r+.13), f, foot+sin(a)*(r+.13))):
            plank(p, (0, -.03, 0), (.27, .16, .33 if i != 5 else .46), ("fff1cf", "c9502b")[i % 2], wobble(.02), .025, "stone")
    for s in (-1, 1):
        p.use("stone").box((s*(r+.13), f, foot-.07), (.36, .2, .13), "d8c09a", None, .025)
    hewn(p, (-r, f+.06, z0+.62), (r, f+.06, z0+.62), .12, .13, CARVED, .4)
    hewn(p, (-r, f+.06, z0+.2), (r, f+.06, z0+.2), .1, .1, CARVED, .4)
    for i in range(7):
        x = -r+.14+i*(2*r-.28)/6
        c = .1
        cutout(p, [(x-c, z0+.2), (x+c, z0+.2), (x+c*.45, z0+.32), (x+c, z0+.46), (x+c*.6, z0+.62), (x-c*.6, z0+.62), (x-c, z0+.46), (x-c*.45, z0+.32)], f+.04, pick(("c67c3c", "d6934e", "b87238")), "wood", .035)


def pigeon(p, c, turn, tone="b9b4c4"):
    with placed(p, turn, c):
        p.clay(join(.04, ell((0, .02, .1), (.075, .14, .08)), ell((0, -.09, .2), (.05, .055, .055)), tube([(0, .1, .1, .045), (0, .24, .08, .03)])),
               lambda q, n: mix(tone, "4a9a8a", np.clip(1-abs(q[:, 2]-.155)*22, 0, 1)*(q[:, 1] < 0)), 260, .022, "fur")
        p.use("gloss").lathe((0, -.135, .195), [(.016, 0), (.003, .05)], "f0a030", 5, (pi/2, 0, 0))
        for s in (-1, 1):
            p.ball((s*.04, -.11, .215), .012, "24162e", 5)


def bell(p, z, r, tilt):
    """In full swing. The clapper is a cherry."""
    hewn(p, (-1.15, 0, z+.08), (1.15, 0, z+.08), .2, .24)
    with placed(p, tilt, (0, 0, z)):
        shape = [(.0, 1.52), (.2, 1.5), (.42, 1.38), (.5, 1.2), (.55, .8), (.68, .4), (.9, .12), (1.0, 0)]
        p.use("gold").lathe((0, 0, -1.62*r), [(k*r, h*r) for k, h in shape[::-1]], "e8a838", 26)
        p.lathe((0, 0, -1.62*r), [(.96*r, 0), (.8*r, .2*r), (.5*r, .8*r), (.01, 1.3*r)], "8a5a20", 22)
        for h, k in ((.13, .9), (.42, .685), (1.15, .52)):
            p.ring((0, 0, (h-1.62)*r), k*r, .03*r, "ffcf6a", 26, None, 5)
        for a in angles(6):
            with placed(p, a, (0, 0, 0)):
                heart(p, 0, -.585*r, -.86*r, .13*r, "ffdf8a")
        p.use("steel").rod((0, 0, -.5*r), (0, 0, -1.55*r), .035, IRON, 6)
        p.use("gloss").ball((0, 0, -1.72*r), .24*r, "e32543", 12)
        p.use("wood").box((0, 0, .02), (.62, .26, .24), BEAM, None, .04)


def spire(p, z0, z1, wide):
    """Scale by scale round a centre line that has had enough of standing straight."""
    knots = np.array([(0, wide), (.06, wide*.86), (.14, wide*.74), (.3, wide*.575), (.5, wide*.4), (.72, wide*.22), (.9, wide*.095), (1, wide*.045)])

    def on(t, a, lift=0.):
        r = np.interp(t, *knots.T)+lift
        k = 7-4.8*min(1, t*2.6)  # From a square eave to a round tip.
        r /= (abs(cos(a))**k+abs(sin(a))**k)**(1/k)
        b = max(0, t-.22)/.78
        return V((cos(a)*r+1.2*b**1.9, sin(a)*r-.45*b**1.9, z0+(z1-z0)*t-.2*b**3+.09*lift))
    shade = [[on(t, a, -.03) for a in angles(28)] for t in np.linspace(0, 1, 22)]
    p.use("wood").strips(shade, "1f4a48", False, shade=0)
    p.strips([[(x*wide*k, y*wide*k, z0+h) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, h in ((.8, -.16), (.97, -.14), (.985, .03), (.8, .04))], BEAM_LIT, False)
    rows = 21
    for i in range(rows):
        t = i/rows
        round_ = np.interp(t, *knots.T)*2*pi*1.12
        n = max(6, round(round_/.34))
        for j in range(n):
            a = (j+.5*(i % 2))*2*pi/n+wobble(.012)
            h = pi/n*1.06
            low, high = t-.012+wobble(.004), min(1, t+1.75/rows)
            out = .035+rng.random()*.03
            tone = mix(pick(GLAZE), "d8f0d0", rng.random()*.12)
            zig = (j*2+(i % 2)) % 6 if i in (6, 7, 8) else None
            if zig is not None and zig in {6: (0,), 7: (0, 1, 5), 8: (2, 3, 4)}[i]:
                tone = mix("f4c866", "fff1cf", rng.random()*.5)
            elif i in (14, 15):
                tone = mix(("e32543", "fff1cf")[(j+i) % 2], "ffffff", rng.random()*.08)
            elif rng.random() < .1*(i < 7):
                tone = mix(tone, "8fa844", .7)
            q = [on(high, a-h*.92, .012), on(high, a+h*.92, .012), on(t+.35/rows, a+h, out), on(low+.12/rows, a+h*.6, out+.015), on(low-.1/rows, a, out+.02), on(low+.12/rows, a-h*.6, out+.015), on(t+.35/rows, a-h, out)]
            under = [v-(on(t, a, .05)-on(t, a, 0)) for v in q[2:]]
            p.use("tile").add(q+under, [(0, 6, 2, 1), (6, 5, 4, 3, 2)]+[(2+m, 3+m, 8+m, 7+m) for m in range(4)],
                              [tuple(tone*.72)]*2+[tuple(tone)]*5+[tuple(tone*.5)]*5, False, 0)
    return on


def weathercock(p, base, tip):
    """He points to where the wind was yesterday, and he found a cherry."""
    p.use("steel").rod(base, tip, .045, IRON, 7, .03)
    p.use("gold").ball(V(base).lerp(V(tip), .22), .13, "ffb93d", 12)
    with placed(p, (0, .16, -.5), tip):
        y = -.02
        shape = [(-.1, .02), (.1, .02), (.3, .12), (.38, .3), (.4, .47), (.5, .5), (.41, .56), (.4, .62), (.35, .58), (.3, .64), (.26, .57), (.24, .46), (.14, .33), (-.08, .28), (-.2, .42), (-.22, .62), (-.36, .66), (-.5, .56), (-.42, .54), (-.56, .42), (-.44, .42), (-.52, .26), (-.36, .24), (-.25, .1)]
        for s in (-1, 1):
            with placed(p, pi*(s > 0), (0, 0, 0)):
                # Two shells back to back, bulging in the middle.
                rim = [(x*(-s), z) for x, z in shape]
                fan = [(0, -.07, .19)]+[(x, y, z) for x, z in rim]
                n = len(rim)
                p.use("gold").add(fan, [(0, 1+i, 1+(i+1) % n)[::1 if s < 0 else -1] for i in range(n)], [tuple(mix("ffe08a", "ffb93d", .2))]+[tuple(mix("e09a2a", "ffc65a", .5*(i % 2))) for i in range(n)], False, 0)
        p.use("gloss").ball((.55, 0, .37), .075, "e32543", 10)
        p.use("wood").path([(.55, 0, .43), (.51, 0, .52)], .012, "5d8f35", 4)


def glockenturm():
    reseed(621)
    p = Clay("Glockenturm")
    h = 1.84
    for idx, width, f in facades(p, h, h):
        wall(p, width, f, 0, 3.3, PLASTER, "eebf80", 40+idx, .34, .03)
        footing(p, width+.05, f, (-.98, .98) if idx == 0 else (0, 0), 3)
        quoins(p, width, f, .95, 3.2, "dcc49c")
        # Set back: it follows the bend of the tower, the long boards cannot.
        wall(p, width-.02, f+.1, 3.2, 6.7, "3d2016", "2b1420", 50+idx, .6, 0)
        boards(p, width+.06, f+.02, 3.2, 6.6, CASE+("8a5230", "96592e"), .31, .16, Z)
        hewn(p, (-width-.14, f-.06, 3.48), (width+.14, f-.06, 3.48), .17, .22, CARVED)
        for s in (-1, 1):
            hewn(p, (s*(width-.02), f, 3.3), (s*(width-.02), f, 6.62), .26, .24, CASE)
            hewn(p, (s*(width-.1), f-.1, 3.42), (s*(width-.1), f-.16, 3.0), .13, .14, CARVED, .5)
        p.use("stone").box((0, f+.12, 6.72), (2*width+.36, .6, .16), "d8c09a", (0, 0, 0), .04)
        low, high = [], []
        if idx == 0:
            door(p, 0, f, ("c98546", "b9632f", "a9552c"), None, None, .62)
            clockcase(p, f, -.62, -.12, False)
            for x, z in ((-1.0, 2.55), (1.0, 2.05)):
                cone(p, x, f-.3, z, .95)
                chain(p, x, f-.3, z+.35, 3.8)
            lantern(p, 1.42, f, 1.75)
            pot(p, -.93, f-.36, .8, ("ffc23a", "ffdc6a", "ff9c2f"))
        elif idx == 1:
            clockcase(p, f, -.12, .5, True)
            for x, z in ((-.78, 1.35), (.78, 2.2)):
                cone(p, x, f-.27, z, 1.15)
                chain(p, x, f-.27, z+.42, 3.8)
            # The pendulum, caught on its way back.
            with placed(p, (0, .16, 0), (0, f-.2, 3.72)):
                hewn(p, (0, 0, -1.7), (0, 0, .1), .08, .05, CARVED, .3)
                p.use("gold").lathe((0, .05, -1.95), [(.02, 0), (.4, .02), (.42, .07), (.33, .13), (.02, .17)], "ffb93d", 24, (pi/2, 0, 0))
                cherries(p, 0, -.13, -1.95, .2)
            for x, s in ((-.9, .85), (.88, .95)):  # On a corner they would swell the post's collider.
                pot(p, x, f-.36, s)
        else:
            low = [(0, 1.75, .8, 1.05)]
            high = [(0, 4.95, .84, 1.1)]
            window(p, 0, f, 1.75, .8, 1.05, False, paint=("e32543", "ff5668", "fff3d8"))
            window(p, 0, f-.03, 4.95, .84, 1.1, paint=("e32543", "ff5668", "fff3d8"), frame=LIMED)
            for s in (-1, 1):
                carving(p, (s*.12, f-.06, 5.85), .55, s*.95)
            carving(p, (0, f-.08, 5.8), .5, 0)
        belfry(p, f+.04, 6.78, 9.4)
        w = width-(.12 if idx % 2 == 0 else .42)
        lining(p, w, f, 0, 3.24, low, (lambda p: shelf(p, 0, 1.7, 1.1, crockery, 5)) if idx < 2 else None)
        lining(p, w, f, 3.24, 6.65, high, clockwork if idx < 2 else None)
    # Both swing out of their windows, or nobody down there would see them.
    bells = []
    for title, a, at, z, r, tilt in (("Glocke", 0, (0, -1.32, 0), 8.72, .64, (-.5, 0, 0)),
                                     ("Gloeckchen", pi/2, (1.36, 0, 0), 8.68, .5, (.35, 0, 0))):
        part = p
        if p.fracture:
            p.section("D_"+title)
        else:  # On pivots of their own the game can ring them.
            part = Clay(title, (0, 0, 0), p)
            bells.append(part)
        with placed(part, a, at):
            bell(part, z, r, tilt)
        if part is not p:
            part.origin = V(at)+Z*z
            part.points = [q-part.origin for q in part.points]
    p.section("Roof")
    on = spire(p, 9.5, 13.35, 2.27)
    for a in (-pi/2, 0):
        with placed(p, a+pi/2, on(.2, a)):
            p.use("wood").lathe((0, .3, .1), [(.32, 0), (.32, .5), (.02, .5)], CASE[0], 14, (pi/2, 0, 0))
            p.use("glow").lathe((0, -.21, .1), [(.24, 0), (.01, .01)], "ffd27a", 14, (pi/2, 0, 0))
            p.use("wood").ring((0, -.22, .1), .27, .06, CARVED[1], 16, (pi/2, 0, 0), 6)
            for size in ((.04, .04, .5), (.5, .04, .04)):
                plank(p, (0, -.24, .1), size, LIMED[1])
    pigeon(p, on(.02, -.9, .1), 2.4)
    p.section("D_Spitze")
    tip = on(.985, 0)-V((np.interp(.985, (0, 1), (0, .1)), 0, 0))
    weathercock(p, tip-V((.05, 0, .1)), tip+V((.12, -.05, .42)))
    p.section("W_S_2_0")
    pigeon(p, (.5, -h+.1, 7.48), .5, "fff3dc")
    pigeon(p, (.22, -h+.1, 7.48), -.6)
    q = np.array(p.points)
    z = q[:, 2]
    q[:, :2] *= (1+.035*np.clip(1-z/1.6, 0, 1)**2)[:, None]
    q[:, 0] += .1*np.sin(z*.42-.3)*np.clip(z/3, 0, 1)
    q[:, 1] += .05*np.sin(z*.55)
    q[:, 2] = np.maximum(z, -.05)
    p.points = [V(v) for v in q]
    bake([p, *bells], reach=.95, rays=36, strength=.86, tint=(.34, .17, .3))


def clockwork(p):
    gear(p, -.45, -.1, 4.7, .5)
    gear(p, .33, -.13, 5.12, .36, "b9b4c4")
    gear(p, .42, -.09, 4.3, .4)
    gear(p, -.2, -.14, 5.6, .28, "b9b4c4")


# --- the lookout -----------------------------------------------------------

TIMBER = ("8a5230", "c08048")
WOVEN = ("e8c06a", "f6da92", "d4a24a")


def trunk(p, a, b, r0, r1, tone=("8a5a38", "b98452"), stubs=0):
    """A peeled log with the stumps of its branches."""
    a, b = V(a), V(b)
    d = b-a
    u = d.orthogonal().normalized()
    v = d.normalized().cross(u)
    n = max(3, round(d.length/.6))
    bow = wobble(.05)
    rings = []
    for i in range(n+1):
        t = i/n
        r = r0+(r1-r0)*t
        rings.append([a+d*t+u*bow*sin(pi*t)+(u*cos(q)+v*sin(q))*r*(1+wobble(.07)) for q in angles(9)])
    tint = [[wobble(.25) for _ in range(9)] for _ in range(n)]
    loft(p.use("wood"), rings, lambda i, j: mix(*tone, .45+tint[i][j]), mix("e6b878", "f5d6a0", .5), True, d)
    for i in range(stubs):
        t = .2+.6*(i+rng.random())/stubs
        q = rng.uniform(0, 2*pi)
        w = u*cos(q)+v*sin(q)
        c = a+d*t+w*r0*.7
        p.rod(c, c+w*.14+Z*.07, .055, tone[1], 7, .04)


def lashing(p, c, axis, r):
    """Rope wound round a joint."""
    q = V(axis).to_track_quat("Z", "Y").to_matrix()
    for i in range(4):
        p.use("straw").ring(V(c)+V(axis).normalized()*(i-1.5)*.05, r, .028, ("e3c07c", "c99f58")[i % 2], 10, q, 4)


def strawhat(p, z, reach):
    """The biggest hat in the valley, plaited in one piece."""
    n, turns = 40, 17

    def on(t, a):
        # t from 0 at the crown to 1 at the brim, which waves and droops.
        if t < .42:
            r, h = 1.1*(t/.42)**.62, 1.72-.24*(t/.42)**2.4
        elif t < .58:
            u = (t-.42)/.16
            r, h = 1.1+.16*u, 1.48-1.06*u
        else:
            u = (t-.58)/.42
            r = 1.26+(reach-1.26)*u
            h = .42-.36*u**1.3+u*u*(.13*sin(a*3+.8)+.07*sin(a*5+2))
        dent = .26*max(0, 1-(t/.3)**2)*max(0, 1-abs(sin(a))*.8)
        return V((cos(a)*r, sin(a)*r*(.98 if t < .5 else 1), z+h-dent))
    rows = [i/(turns*2) for i in range(turns*2+1)]
    q, tones = [], []
    for i, t in enumerate(rows):
        for a in angles(n):
            q.append(on(max(t, .012), a)+Z*(.028 if i % 2 else 0))
            tones.append(tuple(mix(pick(WOVEN), "a9702a", .1 if i % 2 else .5)))
    faces = [(i*n+j, (i+1)*n+j, (i+1)*n+(j+1) % n, i*n+(j+1) % n) for i in range(len(rows)-1) for j in range(n)]
    p.use("straw").add(q+[on(0, 0)+Z*.02], faces+[(len(q), j, (j+1) % n) for j in range(n)], tones+[tones[0]], True, 0)
    under = [on(.012+t*.988, a)-Z*.05 for t in (0, .2, .42, .5, .58, .72, .86, 1) for a in angles(n)]
    p.add(under, [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(7) for j in range(n)], [tuple(mix("c48f42", "e8c06a", rng.random())) for _ in under], True, 0)
    rim = [on(1, a) for a in angles(n)]
    p.path([v-Z*.02 for v in rim+rim[:1]], .05, "c98f3c", 5)
    for i in range(46):  # It has seen better days.
        a = rng.uniform(0, 2*pi)
        straw(p, on(1, a), 1, .24, (cos(a), sin(a), -.5), .5, WOVEN, spot=(0, 0, 0))
    band = [on(t, a)+V((cos(a), sin(a), 0))*.035 for t in (.485, .52, .572) for a in angles(n)]
    p.use("cloth").add(band, [(i*n+j, (i+1)*n+j, (i+1)*n+(j+1) % n, i*n+(j+1) % n) for i in range(2) for j in range(n)], "e32543", True, .1)
    return on


def crow(p, c, turn, s=1., cherry=False):
    """Not impressed by the hat."""
    with placed(p, turn, c):
        p.clay(join(.05*s, ell((0, .02*s, .17*s), (.11*s, .19*s, .12*s)), ell((0, -.14*s, .33*s), (.085*s, .09*s, .085*s)), tube([(0, .12*s, .16*s, .07*s), (0, .36*s, .08*s, .035*s)])),
               lambda q, n: mix("2b2440", "5a5590", .5+.5*n[:, 2]), 420, .024*s, "fur")
        p.use("gloss").lathe((0, -.2*s, .32*s), [(.034*s, 0), (.004*s, .16*s)], "f0a030", 6, (pi/2+.1, 0, 0))
        for k in (-1, 1):
            p.use("gloss").ball((k*.055*s, -.195*s, .36*s), .026*s, "fffaf0", 7)
            p.ball((k*.06*s, -.215*s, .36*s), .014*s, "24162e", 6)
            p.use("fur").ball((k*.1*s, .05*s, .19*s), (.03*s, .17*s, .08*s), "3a3258", 7, (.2, 0, 0))
            p.use("gloss").rod((k*.045*s, 0, .08*s), (k*.05*s, -.01*s, 0), .012*s, "f0a030", 4)
        if cherry:
            p.use("gloss").ball((.0, -.33*s, .2*s), .06*s, "e32543", 9)
            p.use("wood").path([(0, -.33*s, .26*s), (.02*s, -.32*s, .33*s)], .009*s, "5d8f35", 4)


def spyglass(p, c, turn, tilt):
    x, y, z = c
    for a in angles(3):
        hewn(p, (x, y, z), (x+cos(a+.5)*.3, y+sin(a+.5)*.3, z-.92), .045, None, TIMBER, .3)
    with placed(p, (tilt, 0, turn), (x, y, z+.06)):
        for r, y0, y1, tone in ((.1, -.5, -.08, "2f8577"), (.078, -.1, .28, "fff3d8"), (.058, .26, .5, "2f8577")):
            p.use("enamel").rod((0, y0, 0), (0, y1, 0), r, tone, 12)
            p.use("gold").ring((0, y0, 0), r, .018, "ffb93d", 12, (pi/2, 0, 0), 5)
        p.use("glass").rod((0, -.505, 0), (0, -.512, 0), .088, "8fd0e0", 12)


def basket(p, x, y, z, s=1.):
    p.use("straw").lathe((x, y, z), [(.17*s, 0), (.23*s, .1*s), (.25*s, .24*s), (.27*s, .27*s), (.23*s, .26*s), (.19*s, .12*s)], "c98a45", 13)
    for i in range(3):
        p.ring((x, y, z+(.06+.08*i)*s), (.21+.018*i)*s, .016*s, ("e3b36a", "a9702a")[i % 2], 13, None, 4)
    p.path([(x-.25*s, y, z+.24*s), (x-.17*s, y, z+.5*s), (x+.17*s, y, z+.5*s), (x+.25*s, y, z+.24*s)], .018*s, "a9702a", 5)
    for i in range(9):
        a = i*2.4
        r = .05*i**.6*s
        p.use("gloss").ball((x+cos(a)*r, y+sin(a)*r, z+(.29-.2*r)*s), .065*s, pick(("e32543", "c81d3a", "f0405a")), 8)


def aussicht():
    reseed(37)
    p = Clay("Aussicht")
    corners = ("SW", "SE", "NE", "NW")
    for i, a in enumerate(angles(4)):
        with placed(p, a):
            p.section("S_"+corners[i])
            for k, (dx, dy, w) in enumerate(((0, 0, .66), (-.18, .16, .36), (.16, -.18, .34))):
                p.use("stone").ball((-1.64+dx, -1.64+dy, .1+.12*(k == 0)), (w*.5, w*.48, .28), pick(STONES), 9, (0, 0, wobble(1)), .8, False)
            trunk(p, (-1.64, -1.64, .1), (-1.4, -1.4, 5.38), .185, .15, stubs=3)
            lashing(p, (-1.52, -1.52, 2.82), (.24, .24, 5.3), .19)
            p.section("W_"+"SENW"[i]+"_0_0")
            trunk(p, (-1.6, -1.66, .78), (1.4, -1.42, 4.9), .1, .085, TIMBER)
            trunk(p, (1.6, -1.8, .78), (-1.4, -1.55, 4.9), .1, .085, TIMBER)
            lashing(p, (.02, -1.63, 2.86), (1, .1, 1.3), .15)
            trunk(p, (-1.86, -1.7, 2.82), (1.86, -1.7, 2.82), .095, .085, TIMBER)
            hewn(p, (-2.03, -1.5, 5.02), (2.03, -1.5, 5.02), .24, .25, TIMBER)
            for x in (-1.5, 1.5):
                hewn(p, (x, -1.45, 4.1), (x, -2.12, 5.08), .15, None, TIMBER)
            p.section("W_"+"SENW"[i]+"_1_0")
            trunk(p, (-1.7, -1.7, 5.2), (-1.7, -1.7, 7.84), .12, .1)
            for z, r in ((5.6, .055), (6.32, .075)):
                trunk(p, (-1.9, -1.75, z), (1.9, -1.75, z+wobble(.03)), r, r, TIMBER)
            for j in range(9):
                x = (j-4)*.36+wobble(.03)
                trunk(p, (x, -1.75, 5.42), (x+wobble(.05), -1.75, 6.3), .045, .038, ("b87843", "e3a35c"))
            hewn(p, (-1.9, -1.74, 7.74), (1.9, -1.74, 7.74), .14, .15, TIMBER)
            for s in (-1, 1):
                hewn(p, (s*1.68, -1.7, 6.95), (s*1.02, -1.71, 7.68), .1, None, TIMBER)
            if i == 0:
                # The kerchief makes it a scarecrow. Knotted over the railing, facing the orchard.
                cols, rows = 14, 6
                q = []
                for t in np.linspace(0, 1, rows):
                    for u in np.linspace(-1, 1, cols+1):
                        x = u*1.5*(1-.93*t)
                        q.append((x, -1.86-.05*sin(u*7+t*3)*t, 6.42-.1*(1-u*u)*(1-t)-1.12*t))
                p.use("cloth", lambda v: .5*max(0, min(1, (6.3-v[2])/1.1))).add(q, [(k*(cols+1)+j, (k+1)*(cols+1)+j, (k+1)*(cols+1)+j+1, k*(cols+1)+j+1) for k in range(rows-1) for j in range(cols)], "e32543", True, .1)
                for k in range(1, 5):
                    t = k*.19
                    m = 5-k
                    for j in range(m):
                        x = ((j+.5)/m-.5)*2.5*(1-.93*t)
                        cutout(p, disc(x, 6.36-1.12*t, .06, 8), -1.94, "fff3d8", "cloth", wind=.5*t)
                for s in (-1, 1):
                    p.use("cloth").ball((s*1.5, -1.83, 6.4), (.13, .1, .12), "c81d3a", 8)
                    p.use("cloth", .5).path([(s*1.5, -1.84, 6.36), (s*1.62, -1.87, 6.16), (s*1.58, -1.9, 5.95)], [.05, .075, .02], "e32543", 6)
            elif i == 1:
                lantern(p, .7, -1.72, 7.42)
                basket(p, -.6, -1.35, 5.33, 1.1)
            elif i == 2:
                # Tin lids on strings. The crows like the music.
                for j in range(4):
                    x = -1.1+j*.7
                    p.use("straw").path([(x, -1.8, 7.7), (x, -1.8, 7.3-.1*(j % 2))], .009, "f6e7c4", 3)
                    p.use("steel", .25).rod((x, -1.815, 7.14-.1*(j % 2)), (x, -1.79, 7.14-.1*(j % 2)), .15, "b9b4c4", 12)
            else:
                for x in (-.9, -.55):  # The watchman's socks.
                    p.use("cloth").path([(x, -1.86, 6.36), (x, -1.9, 6.0), (x+.15, -1.9, 5.86)], [.07, .08, .05], "f4c866", 7)
    for i in range(13):
        x = (i-6)*.307
        tone = mix("c98a4c", "e3b06a", rng.random())
        if abs(x) < .571:
            for s in (-1, 1):
                p.section("W_N_1_0" if s > 0 else "W_S_1_0")
                plank_floor(p, x, s*1.3, 1.4, tone)
        else:
            p.section("W_E_1_0" if x > 0 else "W_W_1_0")
            plank_floor(p, x, wobble(.03), 3.92, tone)
    p.section("W_E_1_0")
    spyglass(p, (1.12, -.98, 6.3), .5, -.1)
    p.section("W_S_0_1")
    for s in (-1, 1):
        trunk(p, (s*.45, -1.04, .1), (s*.45, -.08, 5.27), .055, .048, TIMBER)
    for j in range(14):
        trunk(p, (-.52, -1.034+j*.0665, .32+j*.346), (.52, -1.034+j*.0665, .32+j*.346+wobble(.015)), .042, .04, ("c98546", "e3a35c"))
    p.section("Roof")
    on = strawhat(p, 7.82, 2.24)
    crow(p, on(.93, -1.15)+Z*.03, .5, .95, True)
    crow(p, on(.9, 2.5)+Z*.03, 2.0, .9)
    p.section("D_Fahne")
    trunk(p, (.0, 0, 9.15), (.06, 0, 10.72), .05, .035, TIMBER)
    p.use("gloss").ball((.06, 0, 10.75), .085, "e32543", 10)
    cols = 9
    q = []
    for t in np.linspace(0, 1, 5):
        for u in np.linspace(0, 1, cols+1):
            q.append((.07+u*1.55, .16*sin(u*6+t), 10.6-.75*t*(1-.62*u)-.18*u+.05*sin(u*5)))
    p.use("cloth", lambda v: .8*min(1, max(0, (v[0]-.1)/1.4))).add(q, [(k*(cols+1)+j, (k+1)*(cols+1)+j, (k+1)*(cols+1)+j+1, k*(cols+1)+j+1) for k in range(4) for j in range(cols)], "e32543", True, .1)
    bake([p], reach=.95, rays=36, strength=.86, tint=(.34, .17, .3))


def plank_floor(p, x, y, long, tone):
    loft(p.use("wood"), [[(x-.147, y+s*long/2, 5.15), (x+.147, y+s*long/2, 5.15), (x+.147, y+s*long/2, 5.335), (x-.147, y+s*long/2, 5.335)] for s in (-1, 1)],
         lambda i, j: tone*(1+wobble(.06)), mix("e6b878", "f5d6a0", .5), grain=(0, 1, 0))


# --- the mill --------------------------------------------------------------

MILL_W, MILL_D = 3.346, 2.828
ENAMEL = ("fffaf0", "f4e4c4")
KEEL = ("2c6f78", "3b8791", "255f69", "4a9a9a")
BRASS = "e0a53a"


class Hull:
    """An upturned boat, bow towards -y. It answers the questions Roof answers for gable()."""
    y0, y1 = -4.5, 3.3

    def beam(self, y):
        return 3.86*(1-min(1, max(0, (-y-1.2)/3.3))**2.4)**.6*(1-.1*max(0, y/3.3)**2)

    def keel(self, y):
        return 2.55*(1-min(1, max(0, (-y-1.6)/2.9))**3)**.55-.12*max(0, y/3.3)**2

    def rail(self, y):
        return 5.02-.36*(y/4.2)**2

    def on(self, s, u, y, lift=0.):
        """u runs from 0 at the keel to 1 at the gunwale, on side s."""
        b, h = self.beam(y), self.keel(y)
        a = u*pi/2
        x, z = b*sin(a)**.82, h*max(0, cos(a))**.8
        n = V((x/max(b, .1)**2, 0, z/max(h, .1)**2+.001)).normalized()
        return V((s*(x+n.x*lift), y, self.rail(y)+z+n.z*lift))

    def height(self, x, y):
        b = self.beam(y)
        return self.rail(y)+self.keel(y)*max(0, 1-min(1, x/b)**(1/.41))**.4


def hull(p, boat):
    ys = np.concatenate([np.linspace(3.3, -1.8, 13), np.linspace(-2.2, -4.0, 7), (-4.25, -4.42, -4.499)])
    n, strakes = len(ys), 10
    for s in (-1, 1):
        for i in range(strakes):
            u0, u1 = max(0, i/strakes-.012), (i+1)/strakes
            base = "e32543" if i == 6 else None
            shade = base or pick(KEEL if i < 6 else ENAMEL)
            for a in range(0, n-1, 3):  # Planks end to end, no two the same.
                part = ys[a:min(n, a+4)]
                tone = mix(shade, "ffffff" if i > 5 else "8fc0b8", rng.random()*.1)
                rows = [[boat.on(s, u, y, out) for u, out in ((u0, .015), ((u0+u1)/2, .05), (u1, .075), (u1, 0))] for y in part]
                k = len(part)
                rust = [np.clip(noise(np.array([tuple(q) for q in r[:3]]), 2.1, 31)-.45, 0, 1)*(.8 if i < 6 else .25) for r in rows]
                paint = [tuple(mix(tone*(.86, 1., 1.06)[j], "c98a5a" if i > 5 else "9fc0a0", rust[m][j])) if j < 3 else tuple(tone*.45) for m in range(k) for j in range(4)]
                turned = -1 if s > 0 else 1
                p.use("wood" if i < 6 else "enamel").add(sum(rows, []), [(m*4+j, m*4+j+1, m*4+j+5, m*4+j+4)[::turned] for m in range(k-1) for j in range(3)], paint, False, 0, (0, 1, 0))
        inside = [boat.on(s, u, y, -.09) for y in ys for u in (0, .25, .5, .75, 1)]
        p.use("wood").add(inside, [(m*5+j, m*5+j+1, m*5+j+6, m*5+j+5)[::-turned] for m in range(n-1) for j in range(4)], BEAM_LIT, False, 0, (0, 1, 0))
        for y in np.linspace(2.9, -3.7, 9):  # Ribs, seen from below.
            p.path([boat.on(s, u, y, -.12) for u in (.02, .3, .6, .85, .99)], .05, BEAM, 4)
        rail = [boat.on(s, 1, y, .06) for y in ys]
        loft(p.use("wood"), [[q+V((s*x, 0, z)) for x, z in ((-.13, -.09), (.05, -.09), (.05, .1), (-.13, .1))] for q in rail], lambda i, j: mix("a8622f", "d6934e", .4+wobble(.3)), mix("e6b878", "e6b878", 0), grain=(0, 1, 0))
    # Keel and stem, one long timber.
    line = [V((0, 3.42, boat.height(0, 3.3)+.06))]+[V((0, y-(.06 if y < -4 else 0), boat.height(0, y)+.06)) for y in ys]+[V((0, -4.6, boat.rail(-4.5)-.12))]
    rings = []
    for i, q in enumerate(line):
        d = (line[min(i+1, len(line)-1)]-line[max(i-1, 0)]).normalized()
        up = V((1, 0, 0)).cross(d).normalized()
        up = up if up.z > 0 or (abs(up.z) < .3 and up.y < 0) else -up
        rings.append([q+V((x, 0, 0))+up*k for x, k in ((-.1, -.12), (.1, -.12), (.08, .15), (-.08, .15))])
    loft(p.use("wood"), rings, lambda i, j: mix("a8622f", "e0a355", .45+wobble(.3)), mix("e6b878", "e6b878", 0), grain=(0, 1, 0))
    # A tin patch and some passengers from the last voyage.
    for s, u, y, w in ((1, .34, -.6, .5), (-1, .42, 1.6, .42)):
        q = [boat.on(s, u+a*.055, y+b*w/2, .1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        p.use("steel").add(q, [(0, 1, 2, 3)[::s]], "b9b4c4", False, 0)
        for a, b in zip(q, q[1:]+q[:1]):
            for k in (.12, .5, .88):
                p.ball(a.lerp(b, k)*.94+sum(q, V((0, 0, 0)))/4*.06, .024, "8d8796", 5)
    for _ in range(34):
        s, u, y = pick((-1, 1)), rng.uniform(.03, .5), 1.9+wobble(1.1)
        q = boat.on(s, u, y, .05)
        p.use("stone").lathe(q, [(.05, 0), (.025, .045), (.012, .04)], pick(("e9ddc6", "d8c8b0", "fff6e6")), 6)


def funnel(p, x, y, z0, z1):
    """Flour dust goes up here. She has never moved an inch."""
    p.use("enamel").lathe((x, y, z0), [(.5, 0), (.44, .12), (.42, z1-z0-.12)], "fff3d8", 20)
    for k, w, tone in ((.42, .34, "e32543"), (.8, .1, "24315b")):
        z = z0+(z1-z0)*k
        p.use("enamel").lathe((x, y, z), [(.43, 0), (.45, .01), (.45, w-.01), (.43, w)], tone, 20, None, True)
    p.use("enamel").lathe((x, y, z1-.16), [(.42, 0), (.54, .06), (.54, .16), (.4, .2), (.36, .05), (.01, 0)], "24315b", 20)
    with placed(p, 0, (x, y-.46, z0+(z1-z0)*.42+.19)):
        cherries(p, 0, 0, 0, .13, .4)
    p.use("gold").path([(x+.4, y-.2, z0+.1), (x+.54, y-.24, z0+.2), (x+.54, y-.24, z1-.5)], .035, BRASS, 7)
    p.lathe((x+.54, y-.24, z1-.52), [(.04, 0), (.075, .06), (.075, .22), (.02, .3)], BRASS, 9)
    for i in range(3):
        wisp(p, x+(i-1)*.14, y+.1*(i % 2), z1+.02, .85+.15*i, .2, .5)


def lifering(p, x, y, z, r=.3):
    for i in range(8):
        arc = [(x+cos(a)*r, y, z+sin(a)*r) for a in np.linspace(i*pi/4, (i+1)*pi/4, 4)]
        p.use("cloth").path(arc, .075, ("e32543", "fff3d8")[i % 2], 8)
    p.use("straw").ring((x, y-.03, z), r+.09, .013, "d9b27a", 16, (pi/2, 0, 0), 4)


def dinghy(p, c, long=2.3):
    """The lifeboat, slung from davits, keel down and along x."""
    with placed(p, 0, c):
        n = 9
        half = lambda t: .37*(1-abs(t)**2.6)**.7+.012
        rings = lambda k, drop: [[(t*long/2, sin(a)*half(t)*k, .2+.16*t*t-cos(a)*(.4*(1-abs(t)**4)+.02)*k+drop) for a in np.linspace(-pi/2, pi/2, 7)] for t in np.linspace(-1, 1, n)]
        for k, drop, flip in ((1, 0, 1), (.88, .02, -1)):
            r = rings(k, drop)
            q = sum(r, [])
            tone = [tuple(mix("fff3d8", "e32543", float(k == 1 and j in (0, 6)))) if k == 1 else tuple(mix("b87843", "d6a25e", rng.random())) for _ in range(n) for j in range(7)]
            p.use("wood").add(q, [(i*7+j, (i+1)*7+j, (i+1)*7+j+1, i*7+j+1)[::flip] for i in range(n-1) for j in range(6)], tone, False, .1, (1, 0, 0))
        for s in (-1, 1):
            p.use("wood").path([(t*long/2, s*half(t), .215+.16*t*t) for t in np.linspace(-1, 1, n)], .032, "a8622f", 5)
        for x in (-.45, .4):
            plank(p, (x, 0, .12), (.2, .62, .05), "d6934e")
        for s in (-1, 1):
            p.use("wood").rod((-.85, s*.1, .27), (.75, s*.14, .3), .022, "e3a35c", 6)
            plank(p, (.92, s*.15, .3), (.42, .13, .03), "e32543")
        # The night watch.
        duck(p, (-.05, 0, .13), 1.4, .95)


def duck(p, c, turn, s=1., small=False):
    with placed(p, turn, c):
        body, head = ("ffd257", "ffdf7a") if small else ("a9754a", "2f7a4c")
        p.clay(join(.03*s, ell((0, .03*s, .13*s), (.13*s, .21*s, .12*s)), tube([(0, .17*s, .15*s, .06*s), (0, .3*s, .24*s, .015*s)])), lambda q, n: mix(body, "f3e2c4", np.clip(-n[:, 2]+.1, 0, 1)*.8), 260, .026*s, "fur")
        p.clay(join(.03*s, ell((0, -.17*s, .34*s), (.08*s, .09*s, .08*s)), tube([(0, -.09*s, .18*s, .06*s), (0, -.14*s, .3*s, .05*s)])), lambda q, n: mix(head, "fff3d8", np.clip(1-abs(q[:, 2]-.225*s)*40/s, 0, 1)*(not small)), 240, .022*s, "fur")
        p.use("gloss").ball((0, -.275*s, .32*s), (.045*s, .07*s, .018*s), "f0a030", 7)
        for k in (-1, 1):
            p.ball((k*.06*s, -.225*s, .365*s), .016*s, "24162e", 6)
            p.use("fur").ball((k*.115*s, .05*s, .15*s), (.03*s, .15*s, .07*s), body, 7, (.2, 0, 0))


def anchor(p, x, y, z, s=1.):
    p.use("steel").rod((x, y, z-.75*s), (x, y, z), .045*s, IRON, 7)
    p.ring((x, y, z+.08*s), .09*s, .025*s, IRON, 10, (pi/2, 0, 0), 5)
    p.rod((x-.25*s, y, z-.12*s), (x+.25*s, y, z-.12*s), .032*s, IRON, 6)
    arc = [(x+sin(a)*.42*s, y, z-.36*s-cos(a)*.42*s) for a in np.linspace(-1.25, 1.25, 9)]
    p.path(arc, [.02*s, .035*s, .045*s, .05*s, .055*s, .05*s, .045*s, .035*s, .02*s], IRON, 6)
    for k in (-1, 1):
        q = V(arc[0 if k < 0 else -1])
        p.add([q+V((-k*.16*s, -.03, -.05*s)), q+V((k*.06*s, -.03, -.13*s)), q+V((k*.03*s, -.03, .16*s)), q+V((-k*.03*s, .04, 0))], [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)][:: k], IRON, False, 0)


def millstone(p, x, y, r, lean=.2, turn=0.):
    """Furrowed, with a crack, and retired."""
    with placed(p, (lean, turn, 0), (x, y, r)):
        p.use("stone").lathe((0, .1, 0), [(.12, 0), (r*.97, 0), (r, .03), (r, .19), (r*.96, .22), (.14, .22), (.12, .1)], "c9bba4", 26, (pi/2, 0, 0))
        p.use("stone").lathe((0, -.06, 0), [(.13, 0), (.02, .001)], "5a4a48", 12, (pi/2, 0, 0))
        for i in range(12):
            a = i*pi/6
            with placed(p, (0, a, 0), (0, -.122, 0)):
                cutout(p, [(-.012, .18), (.02, .18), (.075, r*.93), (.045, r*.93)], -.002, "8d7c6d", "stone")


def porthole(p, x, f, z, r):
    oculus(p, x, f-.03, z, r, ("a8622f", BRASS))
    for a in angles(8):
        p.use("gold").ball((x+cos(a+.4)*(r+.035), f-.135, z+sin(a+.4)*(r+.035)), .022, "ffe08a", 5)


def millwheel(p):
    """Paddles in the colours of the shipping line. Turned by arena.gd about its own x."""
    cx, cz = 4.061, .91
    c = V((cx, 0, cz))
    lay = lambda a, r, x=0.: c+V((x, cos(a)*r, sin(a)*r))
    p.use("wood").rod((3.21, 0, cz), (4.86, 0, cz), .2, "8a4f28", 12)
    for x in (3.5, 4.62):
        p.use("steel").ring((x, 0, cz), .2, .05, IRON, 12, (0, pi/2, 0), 5)
    p.use("gold").ball((4.86, 0, cz), (.07, .17, .17), BRASS, 10)
    n = 16
    for s in (-1, 1):
        x = s*.44
        for i in range(n):  # Felloes, each cut from one piece.
            a0, a1 = i*2*pi/n+.008, (i+1)*2*pi/n-.008
            for r, w, tone in ((2.3, .13, ("9a5b30", "c98546")), (1.25, .07, ("8a4f28", "b87843"))):
                ring = lambda a: [lay(a, r+u*w, x+v*.065) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                if r > 2 or i % 2 == 0:
                    b = a1 if r > 2 else (i+2)*2*pi/n-.008
                    loft(p.use("wood"), [ring(a0), ring((a0+b)/2), ring(b)], lambda i, j: mix(*tone, .5+wobble(.3)), mix(*tone, .9), grain=lay(a1, 1)-lay(a0, 1))
        for i in range(n//2):
            a = (i+.5)*4*pi/n
            hewn(p, lay(a, .15, x), lay(a, 2.4, x), .13, .1, ("9a5b30", "d6934e"), .4)
        p.use("wood").rod(c+V((x-.11, 0, 0)), c+V((x+.11, 0, 0)), .36, "7a4527", 14)
        p.use("steel").ring(c+V((x+s*.11, 0, 0)), .3, .035, IRON, 14, (0, pi/2, 0), 5)
    for i in range(n):
        a = (i+.5)*2*pi/n
        t, o = V((0, -sin(a), cos(a))), V((0, cos(a), sin(a)))
        tone = mix(("e32543", "fff1cf")[i % 2], "8a4f28", .12+rng.random()*.2)
        wet = mix(tone, "5f8a3a", .65)
        ring = lambda r, k: [c+o*r+V((k*x, 0, 0))+t*(y+.09*(r > 2.3)) for x, y in ((-.55, -.035), (.55, -.035), (.55, .035), (-.55, .035))]
        loft(p.use("wood"), [ring(1.98, 1), ring(2.36, 1), ring(2.575, .97)], lambda i, j: wet if i else tone, wet, grain=(1, 0, 0))
        if i % 3 == 0:  # Weed that came along for the ride.
            for _ in range(3):
                q = c+o*2.5+V((wobble(.5), 0, 0))
                p.use("leaf").path([q, q-t*.12+o*.03, q-t*.25-o*.05], [.03, .022, .006], "5f8a3a", 4)


def paddlebox(p):
    """The arch over the wheel, with ducks on the promenade deck."""
    cx, cz = 4.061, .91
    lay = lambda a, r, x: V((x, cos(a)*r, cz+sin(a)*r))
    a0, a1, n = .42, pi-.42, 14
    step = (a1-a0)/n
    for i in range(n):
        a, b = a0+i*step+.006, a0+(i+1)*step-.006
        ring = lambda q: [lay(q, r, x) for r, x in ((2.71, 3.4), (2.71, 4.86), (2.78, 4.86), (2.78, 3.4))]
        tone = pick(("d6a25e", "c98546", "e3b06a"))
        loft(p.use("wood"), [ring(a), ring(b)], lambda i, j: mix(tone, "ffffff", .05+wobble(.05)), mix(tone, tone, 0), grain=(1, 0, 0))
        front = lambda q: [lay(q, r, x) for r, x in ((2.62, 4.86), (2.62, 4.94), (2.86+.05*abs(sin(q*7)), 4.94), (2.86+.05*abs(sin(q*7)), 4.86))]
        loft(p.use("enamel"), [front(a0+i*step), front(a0+(i+.5)*step), front(a0+(i+1)*step)], lambda i, j: mix("fff3d8", "f0dcb4", rng.random()), mix("fff3d8", "fff3d8", 0))
        with placed(p, pi/2, lay(a0+(i+.5)*step, 2.75, 4.945)):
            cutout(p, disc(0, 0, .045, 8), -.004, "e32543", "enamel")
    with placed(p, pi/2, (4.95, 0, cz+2.76)):
        cutout(p, disc(0, .05, .3, 16), 0, "24315b", "enamel", .03, "ffb93d")
        cherries(p, 0, -.05, .02, .19, .35)
    for s in (-1, 1):
        hewn(p, lay(pi/2-s*(pi/2-.45), 2.72, 3.55), V((3.4, s*2.3, 2.5)), .12, None, TIMBER)
    duck(p, (4.1, -.55, cz+2.72), 1.35, 1.05)
    for i in range(2):
        duck(p, (4.05+.08*(i % 2), .02+i*.34, cz+2.77-.055*i*i), 1.45+wobble(.4), .5, True)


def sluice(p, y):
    """The gate upstream of the wheel, left half open."""
    for x in (3.42, 4.74):
        p.use("wood").box((x, y, -.3), (.15, .2, 2.6), TIMBER[0], None, .02)
        p.use("enamel").box((x, y, 1.03), (.2, .25, .07), "e32543")
    p.use("wood").box((4.08, y, .8), (1.42, .22, .14), TIMBER[1], None, .02)
    for i in range(4):
        plank(p, (4.08, y, -.95+i*.27), (1.17, .07, .255), mix(pick(WOODS), "5f8a3a", max(0, .6-.25*i)))
    plank(p, (4.08, y+.06, .4), (.13, .06, 1.9), "8a4f28")
    for i in range(5):
        p.use("steel").box((4.08, y+.1, .86+i*.11), (.11, .03, .045), IRON)
    with placed(p, 0, (4.42, y+.17, .95)):
        p.use("gold").ring((0, 0, 0), .17, .025, BRASS, 12, (pi/2, 0, 0), 4)
        for a in (.4, .4+pi/2):
            p.rod((-cos(a)*.17, 0, -sin(a)*.17), (cos(a)*.17, 0, sin(a)*.17), .015, BRASS, 4)


def flour(p, x, f, z):
    """Somebody opened the window at the wrong moment."""
    for i in range(7):
        k = .16+.1*rng.random()
        cx, cz = x+wobble(.42), z-.1-i*.17
        p.use("plaster").ball((cx, f-.015, cz), (k*(1.5-.12*i), .035, k*1.1), "fffaf0", 9)
    for i in range(6):
        p.use("cloth").ball((x+(i-2.5)*.15, f-.16+wobble(.04), z+.07+wobble(.02)), (.13, .1, .09), "fffaf0", 8)


def muhlhaus():
    reseed(369)
    p = Clay("Muehlenhaus")
    w, d = MILL_W, MILL_D
    boat = Hull()
    for idx, width, f in facades(p, w, d):
        wall(p, width-.02, f+.1, -1.4 if idx == 1 else 0, 2.75, "d9b98a", "a9835c", 60+idx, .4, .02)
        # The bank falls away towards the lake, so the footings on that side go deeper.
        shore = {0: 1.1, 1: -width-.04, 2: -width-.04, 3: width}[idx]
        for r in range(0 if idx == 3 else -4, 8):  # Rubble below, a ship above.
            x = -width-.04 if r >= 0 else shore
            while x < width:
                k = min(rng.uniform(.36, .7), width+.04-x)
                if width+.04-x-k < .22:
                    k = width+.04-x
                cx, cz = x+k/2, .17+r*.325
                door_gap = idx == 0 and abs(cx+1.34) < .98 and cz < 2.6
                pane_gap = any(abs(cx-q) < .72 and .85 < cz < 2.4 for q in ((1.38,) if idx in (0, 2) else (-1.2, 1.2) if idx == 3 else ()))
                if not door_gap and not pane_gap and not (r < 0 and idx == 2 and cx > -1.2):
                    cobble(p, cx, f+.06, cz, k-.02, .32, .1, pick(STONES+("d8c09a",)))
                x += k
        wall(p, width-.04, f+.03, 2.7, 5.1, "b98a5a", "7a4a2b", 70+idx, .6, 0)
        for r in range(8):
            z = 2.95+r*.275
            cuts = [-width-.03, *sorted(rng.uniform(-width*.7, width*.7, 2)), width+.03]
            for a, b in zip(cuts, cuts[1:]):
                with placed(p, (-.13, 0, 0), ((a+b)/2, f-.02, z)):
                    plank(p, (0, 0, 0), (b-a-.012, .06, .3), mix(*ENAMEL, rng.random()), 0, .012, "plaster")
        hewn(p, (-width-.14, f-.06, 2.72), (width+.14, f-.06, 2.72), .22, .26, ("8a4f28", "c98546"))
        plank(p, (0, f-.06, 2.9), (2*width+.2, .16, .08), "e32543", 0, .01)
        hewn(p, (-width-.08, f, 4.98), (width+.08, f, 4.98), .19, .2, ("8a4f28", "c98546"))
        for s in (-1, 1):
            hewn(p, (s*(width-.04), f-.01, 2.85), (s*(width-.04), f-.01, 5.0), .22, .22, ("24486a", "35628a"))
        low, high = [], []
        blue = ("24486a", "35628a", "fff3d8")
        if idx == 0:
            door(p, -1.34, f, ("35628a", "24486a", "2f5a80"), None, None, .8)
            window(p, 1.38, f+.03, 1.6, .84, 1.05, paint=blue)
            low = [(1.38, 1.6, .84, 1.05)]
            for x in (-2.1, 0.02):
                porthole(p, x, f-.05, 4.0, .36)
            window(p, 2.0, f-.04, 3.95, .8, 1.0, False, paint=blue, frame=LIMED)
            high = [(-2.1, 4.0, .6, .6), (.02, 4.0, .6, .6), (2.0, 3.95, .8, 1.0)]
            flour(p, 2.0, f-.09, 3.38)
            lifering(p, -.1, f-.16, 2.05)
            millstone(p, .28, f-.45, .52)
            for x, y, s, a in ((2.15, .42, 1.1, .3), (2.68, .38, .95, 1.4), (2.42, .72, .8, 2.6)):
                sack(p, x, f-y, s, a)
            p.use("cloth").ball((2.2, f-.8, .02), (.34, .2, .06), "fffaf0", 9)
            for i in range(5):  # A landing stage where the lawn gives out.
                plank(p, (2.42, f-.1-i*.21, -.03), (1.5+wobble(.12), .2, .07), pick(WOODS))
            for x in (1.8, 3.05):
                trunk(p, (x, f-.92, -1.5), (x, f-.92, .02), .09, .08, TIMBER)
            lantern(p, -2.42, f, 2.35)
        elif idx == 1:
            for x in (-1.7, 1.7):
                porthole(p, x, f-.05, 4.25, .3)
            high = [(s*1.7, 4.25, .5, .5) for s in (-1, 1)]
            p.use("stone").lathe((0, f+.1, .91), [(.62, 0), (.6, .16), (.3, .2)], "b59d80", 18, (pi/2, 0, 0))
        elif idx == 2:
            window(p, 1.38, f+.03, 1.6, .84, 1.05, box=False, paint=blue)
            low = [(1.38, 1.6, .84, 1.05)]
            for x in (-2.0, 0, 2.0):
                porthole(p, x, f-.05, 4.0, .36)
            high = [(x, 4.0, .6, .6) for x in (-2.0, 0, 2.0)]
            anchor(p, -.55, f-.17, 2.15, 1.25)
            pot(p, .35, f-.35, .9)
        else:
            for x in (-1.2, 1.2):
                window(p, x, f+.03, 1.6, .84, 1.05, box=x > 0, paint=blue)
            low = [(x, 1.6, .84, 1.05) for x in (-1.2, 1.2)]
            high = [(0, 4.3, .5, .5)]
            porthole(p, 0, f-.05, 4.3, .3)
            for x in (-.95, .95):
                p.use("steel").path([(x, f, 3.1), (x, f-.12, 4.2), (x, f-.3, 4.62), (x, f-.52, 4.6), (x, f-.56, 4.45)], .04, "fff3d8", 7)
                p.use("straw").path([(x, f-.56, 4.45), (x*.85, f-.56, 3.66)], .018, "d9b27a", 4)
            dinghy(p, (0, f-.56, 3.42))
        w2 = width-(.12 if idx % 2 == 0 else .42)
        lining(p, w2, f+.1, 0, 2.7, low, (None, driven, sacks, sacks)[idx])
        lining(p, w2, f, 2.7, 5.0, high, (lambda p: shelf(p, 0, 3.4, 1.3, crockery, 5)) if idx % 2 else None)
    for s in (1, -1):
        p.section("D_GiebelS" if s == 1 else "D_GiebelN")
        with placed(p, 0 if s == 1 else pi):
            f = -d
            # Seen from behind, the boat ends in a flat transom.
            end = boat if s == 1 else Stern(boat)
            gable(p, end, w-.1, f, 4.95, ENAMEL[0], "e3c08a", 85+s)
            for i in range(7):
                z = 5.2+i*.3
                half = max([x for x in np.linspace(0, w-.1, 60) if end.height(x, f)-.12 > z+.12], default=0)
                if half > .25:
                    plank(p, (0, f-.03, z), (2*half, .06, .285), mix(*ENAMEL, rng.random()), 0, .012)
            if s == 1:
                oculus(p, 0, f-.06, 6.05, .5, ("a8622f", "d6934e"))
                for a in angles(8):  # The window frame is his old steering wheel.
                    c, k = cos(a+.2), sin(a+.2)
                    p.use("wood").rod((c*.5, f-.13, 6.05+k*.5), (c*.86, f-.13, 6.05+k*.86), .035, "c98546", 7, .05)
                    p.ball((c*.88, f-.13, 6.05+k*.88), .055, "e3a35c", 7)
            else:
                # Rudder, hung on the transom.
                y = f-.5
                cutout(p, [(-.07, 5.0), (.07, 5.0), (.07, 7.5), (-.07, 7.5)], y, "a8622f", "wood", .1)
                p.use("gold")
                for z in (5.5, 6.6):
                    plank(p, (0, y-.06, z), (.3, .12, .1), BRASS, 0, .01, "gold")
                cutout(p, [(-1.25, 5.35), (1.25, 5.35), (1.2, 5.75), (-1.2, 5.75)], y+.02, "24486a", "wood", .05, "ffb93d")
                for i in range(5):
                    cherries(p, -.8+i*.4, y-.06, 5.52, .13, .4)
    p.section("Roof")
    hull(p, boat)
    wide = lambda z: max([x for x in np.linspace(0, 3.6, 90) if boat.height(x, 3.3) > z], default=0)
    with placed(p, pi, (0, 3.32, 0)):
        for i in range(9):  # The transom, closed with planks.
            z = 4.72+i*.3
            a, b = wide(z), wide(z+.29)
            cutout(p, [(-a, z), (a, z), (b, z+.29), (-b, z+.29)], 0, "24486a" if i == 0 else "e32543" if i == 5 else mix(*ENAMEL, rng.random()), "enamel", .07)
    p.section("D_Kamin")
    funnel(p, 1.15, .9, 6.85, 8.75)
    p.section("D_Sack")  # Grain comes aboard over the bow.
    p.use("steel").path([(0, -4.6, 4.72), (0, -4.74, 4.6), (0, -4.66, 4.48), (0, -4.56, 4.54)], .03, IRON, 6)
    p.use("straw").path([(0, -4.66, 4.5), (.02, -4.66, 4.0)], .022, "d9b27a", 5)
    with placed(p, .5, (-.05, -4.66, 3.42)):
        sack(p, 0, 0, .95)
    p.section("W_E_Rad")
    paddlebox(p)
    sluice(p, 2.8)
    wheel = Clay("Rad", (4.061, 0, .91))
    wheel.section("W_E_Rad")
    millwheel(wheel)
    q = np.array(p.points)
    z = np.clip(q[:, 2], 0, None)
    inland = np.clip((3.5-q[:, 0])/1.5, 0, 1)  # The arch over the wheel stays true.
    q[:, 0] += (.012*z+.03*np.sin(q[:, 1]*.9+1)*np.clip(z/5, 0, 1))*inland
    q[:, 1] += .03*np.sin(q[:, 0]*.8+.4)*np.clip(z/5, 0, 1)
    q[:, 2] += .05*np.sin(q[:, 0]*.75+.6)*np.clip((z-1)/3, 0, 1)*inland
    p.points = [V(v) for v in q]
    bake([p, wheel], reach=.95, rays=36, strength=.68, tint=(.34, .17, .3), seen={"Rad": ["Rad"], "Muehlenhaus": ["Muehlenhaus"]})


class Stern:
    """The hull as seen from its other end, for a gable that is built facing -y."""

    def __init__(self, boat):
        self.boat = boat

    def height(self, x, y):
        return self.boat.height(x, -y)


def driven(p):
    """The gear on the wheel's axle and a spare stone."""
    gear(p, 0, -.12, .91, .62, "b9b4c4", 18)
    gear(p, .55, -.2, 1.62, .32)
    millstone(p, -1.1, -.32, .42, .15)


def sacks(p):
    for x, s, a in ((-.6, .95, .2), (-.1, .8, 1.7), (.45, 1.0, 2.9)):
        sack(p, x, -.24, s, a)


# --- the bridge ------------------------------------------------------------

MASONRY = ("c9ae8c", "b89b7b", "d8c09a", "ad9278", "c4a27c", "b7a48c", "cf9f78")
MOSSY = ("7f9a3c", "93a94a")


# The back of the arch: its radius and how far its centre lies below the deck's origin. bridge.gd has the same numbers.
RISE, SUNK = 19.4, 18.83
BANK = 12  # The outermost strip rests on the rock, the others on the arch.


def arch(x, radius):
    """Where the joint above x meets the given radius. bridge.gd cuts its colliders the same way."""
    if abs(x) == .5:
        x *= 1.33
    k = radius/RISE
    return x*k, (RISE*RISE-x*x)**.5*k-SUNK


def bed(j, radius=RISE):
    """What strip j stands on, at both of its joints."""
    if abs(j) == BANK:
        return [(x, -2.2 if abs(x) < BANK else -.4) for x in (j-.5, j+.5)]
    return [arch(x, radius) for x in (j-.5, j+.5)]


def ashlar(p, outline, y0, y1, tone, bevel=.045, belly=.05):
    """A stone with worn edges between the planes y0 (hidden) and y1 (seen) with this outline of (x, z)."""
    out = 1 if y1 > y0 else -1
    cx, cz = (sum(q[i] for q in outline)/len(outline) for i in (0, 1))
    corners = []
    for i, b in enumerate(outline):
        a, c = outline[i-1], outline[(i+1) % len(outline)]
        for o in (a, c):
            d = np.hypot(o[0]-b[0], o[1]-b[1])
            k = min(.32, (.07+rng.random()*.05)/max(d, .01))
            corners.append((b[0]+(o[0]-b[0])*k+wobble(.012), b[1]+(o[1]-b[1])*k+wobble(.012)))
    size = max(.12, min(np.ptp([q[0] for q in corners]), np.ptp([q[1] for q in corners])))
    lay = lambda y, inset: [(cx+(x-cx)*(1-inset/size*2), y, cz+(z-cz)*(1-inset/size*2)) for x, z in corners]
    push = belly*rng.random()
    moss = np.clip(noise(np.array([(cx, y1, cz)]), 1.7, 41)[0]*.9-.25+.2*(cz > .3), 0, .4)
    tone = mix(mix(tone, "ffffff", wobble(.07)+.07), pick(MOSSY), moss)
    loft(p.use("stone"), [lay(y0, 0), lay(y1-out*bevel+out*push*.5, 0), lay(y1+out*push, bevel)],
         lambda i, j: tone*((.8, 1.04)[i]+wobble(.05)), tone*1.07)


def spandrel(p, j, face):
    """Rubble courses over the arch on one face. Stones reach across the joints, so a break leaves teeth."""
    x0, x1 = j-.5, j+.5
    (a, za), (b, zb) = bed(j)
    floor = lambda x: za+(zb-za)*(x-a)/(b-a)
    tooth = lambda x, k: x+(.13*sin(x*12.9+k*4.7+face) if abs(x) < BANK-.5 else 0)
    top, k = .75, 0
    while top > min(za, zb)+.05:
        bottom = top-(.42, .52, .38, .46)[k % 4]
        left, right = tooth(x0, k), tooth(x1, k)
        split = [left+(right-left)*(.5+wobble(.16))] if (k+j) % 2 else []
        for u, v in zip([left, *split], [*split, right]):
            q = [(u, max(bottom, floor(u)-.1)), (v, max(bottom, floor(v)-.1)), (v, top), (u, top)]
            if q[0][1] > top-.07 and q[1][1] > top-.07:
                continue
            q = [(x, min(z, top-.03)) for x, z in q[:2]]+q[2:]
            gap = .012
            q = [(x+(gap if x == u else -gap), z+(gap if i < 2 else -gap)) for i, (x, z) in enumerate(q)]
            ashlar(p, q, -1.9, -2.03, pick(MASONRY))
        top, k = bottom, k+1


def niche(p, z):
    """A round hole that takes weight off the arch. Somebody always moves in."""
    y = -2.1
    cutout(p, disc(0, z, .3, 16), y-.02, "24121c")
    for i in range(12):
        a = i*pi/6
        with placed(p, (0, pi/2-a, 0), (cos(a)*.37, y+.02, z+sin(a)*.37)):
            cobble(p, 0, 0, 0, .19, .15, .13, pick(("d8c09a", "e3d3b4")))


def troll(p, z):
    """He collects the toll. Nobody has told him that the bridge is free."""
    y = -2.1
    niche(p, z)
    skin = lambda q, n: mix("6f8f45", "9dbb62", .5+.5*n[:, 2]+.2*noise(q, 18))
    p.clay(join(.05, ell((0, y+.02, z), (.24, .13, .22)), ell((.0, y-.14, z-.03), (.075, .16, .085))), skin, 420, .028, "skin")
    for s in (-1, 1):
        p.use("gloss").ball((s*.1, y-.1, z+.08), (.055, .045, .06), "fff3c0", 9)
        p.ball((s*.095, y-.138, z+.07), .024, "24162e", 7)
        p.use("skin").path([(s*.03, y-.13, z+.13), (s*.11, y-.15, z+.165), (s*.18, y-.1, z+.14)], .02, "4f6a30", 5)
        for i in range(3):
            p.ball((s*(.13+.055*i), y-.13, z-.25), (.027, .05, .035), "86a552", 6)
    plank(p, (0, y-.1, z-.32), (.86, .24, .07), "c98546", 0, .012)
    # Washing day. One sock, he only owns the one.
    p.use("wood").rod((.52, y+.05, z+.02), (.52, y-.32, z+.06), .02, "a8622f", 5)
    for i in range(5):
        p.use("cloth", .12*i).rod((.52, y-.24-.012*i, z+.03-i*.09), (.52+.02*(i > 3), y-.24-.012*(i+1), z-.06-i*.09), .062, ("e32543", "fff3d8")[i % 2], 7)
    p.use("cloth", .6).path([(.52, y-.3, z-.4), (.6, y-.31, z-.47), (.7, y-.31, z-.47)], [.06, .068, .035], "e32543", 7)
    # Toll plate with a coin nailed on.
    with placed(p, (0, .08, 0), (-.66, y-.01, z-.02)):
        plank(p, (0, 0, 0), (.36, .05, .26), "d6a25e", 0, .01)
        p.use("gold").lathe((0, -.02, 0), [(.08, 0), (.08, .02), (.01, .025)], "ffb93d", 12, (pi/2, 0, 0))


def toll(p, z):
    """His other hole has a door. The basket is for the money, so far somebody has left a cherry."""
    y = -2.1
    niche(p, z)
    for i in range(5):  # Planks cut to a round, a brass knob and a heart to look through.
        x = (i-2)*.116
        half = (.29**2-x*x)**.5
        plank(p, (x, y-.05, z), (.108, .05, half*2), mix("2f8577", "57ac97", rng.random()), 0, .01, "enamel")
    for s in (-1, 1):
        plank(p, (0, y-.085, z+s*.13), (.44, .03, .06), "d6a25e", 0, .008)
    heart(p, 0, y-.106, z+.02, .07, "24121c")
    p.use("gold").ball((.2, y-.1, z), .032, "ffb93d", 8)
    plank(p, (0, y-.12, z-.32), (.8, .3, .07), "c98546", 0, .012)  # The doorstep, with a gallows for the basket.
    hewn(p, (.5, y+.05, z-.3), (.5, y-.52, z-.22), .08, .08, ("a8622f", "d6934e"), .4)
    p.use("wood").lathe((.44, y-.44, z-.2), [(.05, 0), (.05, .12)], "8a5a30", 8, (0, pi/2, 0))
    end = V((.5, y-.48, z-1.95))
    p.use("cloth", lambda q: .5*min(1, max(0, (z-.25-q.z)/1.6))).path([(.5, y-.48, z-.24), (.5, y-.48, z-1.1), end], .016, "e8d3a0", 5)
    sway = lambda q: .5
    for a in angles(4):
        p.use("cloth", sway).path([end, end+V((cos(a)*.15, sin(a)*.15, -.24))], .011, "e8d3a0", 4)
    p.use("straw", sway).lathe(end-Z*.46, [(.01, 0), (.13, 0), (.17, .1), (.185, .22), (.16, .22), (.13, .06), (.01, .05)], "d9a552", 14)
    for k in range(3):
        p.ring(end-Z*(.43-.085*k), .145+.018*k, .014, "f0c987", 14, None, 4)
    p.use("gloss", sway).ball(end-Z*.27, .075, "e32543", 10)
    p.use("leaf", sway).path([end-Z*.21, end-Z*.1+V((.04, 0, 0))], .01, "5d8f35", 4)


def hollow(p, z):
    """Vacant. The rain has planted it."""
    niche(p, z)
    for _ in range(14):
        leafy(p, (wobble(.24), -2.14, z-.2+wobble(.08)), .26, pick(LEAVES))
    for _ in range(5):
        straw(p, (wobble(.2), -2.12, z-.24), 3, .3, (0, -.5, .8), .6, ("8fb43f", "a9c84c", "6f9a35"), "leaf", .5)


def barnowl(p, z):
    """Sublet to the night shift."""
    niche(p, z)
    owl(p, (.02, -2.13, z-.13), 1.05)


def swag(p, j):
    """The village's bunting, one metre of it, slung from post to post."""
    slack = lambda x: V((x, -2.2, .7-.36*4*(x/3 % 1)*(1-x/3 % 1)))
    xs = [x for x in (j-.5, j-.25, j, j+.25, j+.5) if abs(x) <= 9]
    p.use("cloth").path([slack(x) for x in xs], .012, "f6e7c4", 4)
    for i in range(3):
        x = j+(i-1)/3
        if abs(x) > 9:
            continue
        q, r = slack(x-.12), slack(x+.12)
        tone = ("e32543", "fff3d8", "2f8577", "ffc23a")[(3*j+i) % 4]
        p.use("cloth", lambda v: .65*min(1, max(0, (q.z-v.z)/.25))).add([q, (q+r)/2-Z*.3, r], [(0, 1, 2)], tone, False, .15)


def standlight(p, x, y, z):
    """A lantern on a parapet post."""
    p.use("stone").box((x, y, z+.05), (.3, .3, .12), "d8c09a", None, .03)
    p.use("steel").lathe((x, y, z+.1), [(.1, 0), (.03, .04), (.03, .3), (.1, .33), (.14, .36)], IRON, 8)
    p.use("glow").lathe((x, y, z+.46), [(.085, 0), (.13, .28), (.02, .28)], "ffcf6a", 6, None, False, 0)
    for a in angles(6):
        p.use("steel").rod((x+cos(a)*.09, y+sin(a)*.09, z+.45), (x+cos(a)*.138, y+sin(a)*.138, z+.75), .013, IRON, 4)
    p.lathe((x, y, z+.73), [(.19, 0), (.15, .05), (.05, .17), (.02, .19)], IRON, 6, None, False)
    p.use("gloss").ball((x, y, z+.96), .045, "e32543", 8)


def span(j):
    p = Clay(f"K_{j+BANK}")
    x0, x1 = j-.5, j+.5
    vault = abs(j) < BANK
    deep = RISE-(1.02 if j == 0 else .8)
    # The rubble heart shows where a neighbour has gone.
    core = [*bed(j, RISE-.1), (x1, .8), (x0, .8)]
    n = 5
    loft(p.use("stone"), [[(x, y, z) for x, z in core] for y in np.linspace(-1.96, 1.96, n)], lambda a, b: mix("89725e", "a48b72", rng.random()), mix("89725e", "89725e", 0), grain=Z)
    for turn in (0, pi):
        k = j if turn == 0 else -j
        with placed(p, turn):
            spandrel(p, k, turn)
            for m in range(2):  # String course below the parapet.
                p.use("stone").box((k+(m-.5)*.5, -1.98, .816), (.49, .33, .165), mix_all("dcc49c", 16), (0, wobble(.012), 0), .035)
            if vault:
                tall = RISE+(.36 if k == 0 else .24 if k % 2 else .04)
                q = [arch(k-.5, deep), arch(k+.5, deep), arch(k+.5, tall), arch(k-.5, tall)]
                m = (sum(v[0] for v in q)/4, sum(v[1] for v in q)/4)
                q = [(x+(m[0]-x)*.012, z+(m[1]-z)*.012) for x, z in q]
                ashlar(p, q, -1.45, -2.13 if k == 0 else -2.08, "f0deb8" if k == 0 else pick(MASONRY[:5]), .06, .04)
            if k == 0:
                with placed(p, 0, (0, -2.17, .1)):
                    p.use("wood").lathe((0, .02, 0), [(.36, 0), (.36, .04), (.3, .07), (.01, .07)], "a8622f", 20, (pi/2, 0, 0))
                    p.use("gold").ring((0, -.05, 0), .32, .035, "ffb93d", 20, (pi/2, 0, 0), 6)
                    p.use("enamel").lathe((0, -.05, 0), [(.29, 0), (.01, .012)], "fff6df", 18, (pi/2, 0, 0))
                    cherries(p, 0, -.075, -.04, .24, .4)
            if abs(k) <= 9:
                swag(p, k)
    if vault:  # The vault, laid in rows that break joint.
        cuts = [-1.44, -.72+.2*sin(j*2.3), .05*cos(j*3.), .74+.2*sin(j*1.7+1), 1.44]
        q = [arch(x0, deep), arch(x1, deep), arch(x1, RISE-.1), arch(x0, RISE-.1)]
        m = (sum(v[0] for v in q)/4, sum(v[1] for v in q)/4)
        ring = lambda y, k: [(x+(m[0]-x)*k, y, z+(m[1]-z)*k) for x, z in q]
        for a, b in zip(cuts, cuts[1:]):
            tone = mix(pick(MASONRY), "ffffff", wobble(.06)+.06)
            loft(p.use("stone"), [ring(a+.012, .09), ring(a+.06, .012), ring(b-.06, .012), ring(b-.012, .09)], lambda i, k: tone*(1+wobble(.05)), tone*.8)
    # Setts, laid by eye.
    p.use("stone").box((j, 0, .87), (1, 3.7, .2), "7d6a56")
    for r in range(8):
        y = (r-3.5)*.455
        shift = lambda x: x+(.16*sin(x*7.7+r*5.1) if abs(x) < BANK else 0)
        mid = j+.05*sin(j*3+r*2)
        for a, b in ((shift(x0), mid), (mid, shift(x1))):
            tone = mix(mix(pick(MASONRY), "fff1d8", .22+wobble(.12)), pick(MOSSY), max(0, abs(y)-1.35)*rng.random()*2)
            w, h = (b-a)/2-.018, .21
            lay = lambda k, z: [((a+b)/2+cx*w*k, y+cy*h*k, z) for cx, cy in ((-.72, -1), (.72, -1), (1, -.68), (1, .68), (.72, 1), (-.72, 1), (-1, .68), (-1, -.68))]
            loft(p, [lay(1, .97), lay(.86, 1.004)], lambda i, k: tone*(.88+wobble(.04)), tone)
    for s in (-1, 1):  # What grows in the gutter and out of the joints.
        for _ in range(5):
            straw(p, (j+wobble(.45), s*(1.72+wobble(.04)), .97), 2, .15, (0, -s*.3, 1), .5, ("8fb43f", "6f9a35", "a9c84c"), "leaf", .5, (.03, .03, 0))
        for _ in range(3):
            straw(p, (j+wobble(.45), s*2.12, .72+wobble(.1)), 3, .24, (0, s*.8, .3), .7, ("8fb43f", "6f9a35", "a9c84c"), "leaf", .5, (.05, 0, .02))
    if abs(j) >= 10:  # Creepers climb in from the banks and hang down in strands.
        for turn in (0, pi):
            with placed(p, turn):
                for x in (-.24, .22):
                    x += (j if turn == 0 else -j)+wobble(.12)
                    for i in range(rng.integers(5, 14)):
                        leafy(p, (x+.09*sin(i*.7+x)+wobble(.04), -2.1, .86-i*.13), .27-.007*i, pick(LEAVES[:3]))
    if abs(j) == 9:
        guests = {-9: ((0, troll), (pi, hollow)), 9: ((0, toll), (pi, barnowl))}[j]
        for turn, guest in guests:
            with placed(p, turn, (j, 0, 0)):
                start = len(p.points)
                guest(p, 0)
                for i in range(start, len(p.points)):  # Built life-size, but trolls are big.
                    p.points[i] = V((0, -2.1, -.42))+(p.points[i]-V((0, -2.1, 0)))*1.3
    return p


def mix_all(tone, n):
    return [tuple(mix(tone, pick(STONES), rng.random()*.35))]*n


def parapet(j, side):
    """side 1 looks at the lawn, which is -y here."""
    p = Clay(f"R_{j+BANK}_{side}")
    post = j % 3 == 0
    top = .98+(.465 if post else .295)
    with placed(p, 0 if side == 1 else pi):
        k = j if side == 1 else -j
        cuts = [k-.5, k+.5] if post else [k-.5, k+wobble(.12), k+.5]
        for a, b in zip(cuts, cuts[1:]):
            for z0, z1 in ((.98, .98+(top-.98)*.52), (.98+(top-.98)*.52, top)) if post else ((.98, top),):
                p.use("stone").box(((a+b)/2, -2, (z0+z1)/2), (b-a+.004, .31+wobble(.012), z1-z0-.01), mix_all(pick(MASONRY), 16), None, .035)
        w = .2125
        rim = [(-w, .0), (-w, .07), (-w*.55, .112), (w*.55, .112), (w, .07), (w, 0)]
        tone = mix("e6d3ae", pick(STONES), rng.random()*.3)
        for a, b in ((k-.5, k+wobble(.1)), (0, k+.5)):
            a = last+.01 if a == 0 else a
            loft(p.use("stone"), [[(x, -2+y*q, top+z*q) for y, z in rim] for x, q in ((a, .93), (a+.03, 1), (b-.03, 1), (b, .93))], lambda i, m: tone*(1+wobble(.05)), tone*.9)
            last = b
        for _ in range(3):  # Moss cushions.
            if rng.random() < .55:
                p.use("leaf").ball((k+wobble(.4), -2+wobble(.16), top+.1), (.1+rng.random()*.07, .08, .035), pick(MOSSY), 7, smooth=False)
        if post and (j+(side > 0)*3) % 6 == 0 and abs(j) < BANK:
            standlight(p, k, -2, top+.1)
        elif abs(j) in (2, 5, 8):
            planter(p, k, -2.13, 1.17, .84, BLOOMS if j % 2 else ("fff3d8", "ffc23a", "e8283f"))
    return p


def bruecke():
    """Nine hundred stones and three tenants. The names are the sections bridge.gd takes out one by one."""
    reseed(930)
    parts = []
    for j in range(-BANK, BANK+1):
        parts.append(span(j))
        parts += [parapet(j, side) for side in (-1, 1)]
    bake(parts, reach=.7, rays=36, strength=.8, floor=False, tint=(.34, .17, .3))
