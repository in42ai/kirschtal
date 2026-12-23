"""The village street: four houses and the fruit market, each with its own trade.

haus is the half-timbered family home, backstube sleeps under a loaf of bread, hausblau
belongs to a painter who never finishes anything, hausrosa to a tailor. Section names
mark the joints where fracture.py cuts, see WALLS there. The collision boxes in valley.gd
expect the footprint W x D.
"""
from math import cos, pi, sin

import numpy as np
from mathutils import Vector as V

from clay import Clay, bake, ell, hoop, join, mix, noise, tube
from forms import angles
from kit import (BEAM, BEAM_DARK, BEAM_LIT, BRICK, IRON, LEAVES, PLASTER, PLASTER_LOW, STONES, TILES, WOODS,
                 Roof, awning, barrel, boards, bracket, bricks, cobble, crate, crooked, cutout, disc,
                 door, facades, footing, gable, garland, heap, heart, hewn, ivy, lantern, leafy, lining, loaf, loft,
                 logs, oculus, pick, placed, plank, planter, pot, quoins, reseed, rng, sack, shelf, stack,
                 tiled, verge, wall, window, wisp, wobble)

W, D = 3.346, 2.828
EAVE, PEAK = 5.098, 7.75
CLOTHS = ("e32543", "2f8577", "f4c866", "fff3d8", "ef8a8f", "4c78a8")


def finish(p, eave=EAVE, peak=PEAK, dip=.27):
    p.points = crooked(p.points, eave, peak, W, D, dip)
    bake([p], reach=.95, rays=36, strength=.86, tint=(.34, .17, .3))


def lined(p, i, width, f, low, high, decor=None, up=None, zs=(0, 2.7, 5.05)):
    """Both storeys from the inside. The side walls stop at the front and back ones."""
    w = width-(.12 if i % 2 == 0 else .42)
    lining(p, w, f+.12, zs[0], zs[1], low, decor)
    lining(p, w, f, zs[1], zs[2], high, up)


def crockery(p, x, y, z, i):
    if i % 3 == 0:
        p.use("enamel").lathe((x, y+.06, z+.14), [(.01, -.01), (.09, 0), (.145, .03)], ("2f8577", "e32543", "4c78a8")[i//3 % 3], 12, (pi/2+.2, 0, 0))
    elif i % 3 == 1:
        p.use("enamel").lathe((x, y, z), [(.05, 0), (.075, .08), (.06, .15), (.07, .17)], "fff3d8", 9)
        p.ring((x+.09, y, z+.09), .04, .012, "fff3d8", 8, (pi/2, 0, 0), 4)
    else:
        p.use("tile").lathe((x, y, z), [(.06, 0), (.11, .1), (.07, .22), (.085, .25)], "c9633a", 9)


def bread(p, x, y, z, i):
    loaf(p, x, y, z, .15+.02*(i % 2), (0, 2, 1)[i % 3], (i % 3 == 2)*1.2)


def balcony(p, y):
    """A gable balcony with heart cut-outs and more flowers than strictly needed."""
    z = EAVE+.02
    w, out = 1.5, .74
    for s in (-1, 0, 1):
        hewn(p, (s*1.3, y+.1, z-.1), (s*1.3, y-out-.08, z-.1), .15, .18, (BEAM, BEAM_LIT), .4)
        if s:
            hewn(p, (s*1.3, y, z-.75), (s*1.3, y-out+.12, z-.16), .12, None, (BEAM, BEAM_LIT), .6)
    for i in range(4):
        plank(p, (0, y-.12-i*.18, z+.02), (2*w, .17, .05), pick(WOODS))
    for k, h in ((.12, z+.12), (.13, z+.66)):
        hewn(p, (-w-.05, y-out, h), (w+.05, y-out, h), k, .11, ("a8622f", "d6934e"), .3)
        for s in (-1, 1):
            hewn(p, (s*w, y, h), (s*w, y-out, h), .09, .09, ("a8622f", "d6934e"), .3)
    n = 13
    for i in range(n):
        x = -w+.12+(2*w-.24)*i/(n-1)
        plank(p, (x, y-out-.01, z+.39), (.195, .04, .5), mix("c67c3c", "e3a35c", rng.random()), wobble(.012), .014)
        if i % 2 == 0:
            heart(p, x, y-out-.0315, z+.42, .066, BEAM_DARK)
    for s in (-1, 1):
        for i in range(3):
            plank(p, (s*w, y-.15-i*.22, z+.39), (.04, .17, .5), mix("c67c3c", "e3a35c", rng.random()), 0, .01)
    planter(p, 0, y-out-.02, z+.62, 2.5)


def dormer(p):
    """Faces -y while it is built. Sits on the slope that looks at the meadow."""
    y, w = -2.42, .68
    p.use("plaster").box((0, y+.85, 6.15), (2*w, 1.7, 1.35), PLASTER)
    wall(p, w, y-.005, 5.5, 6.8, PLASTER, PLASTER_LOW, 71, .22)
    peak, eave = 7.42, 6.72
    p.use("plaster").add([(-w, y, 6.8), (w, y, 6.8), (0, y, peak)], [(0, 1, 2)], PLASTER, False, 0)
    for s in (-1, 1):
        hewn(p, (s*w, y-.03, 5.45), (s*w, y-.03, 6.82), .15, .15)
        hewn(p, (s*w, y-.05, 6.76), (0, y-.05, peak-.02), .12, .12)
    hewn(p, (-w-.06, y-.04, 6.8), (w+.06, y-.04, 6.8), .13, .14)
    window(p, 0, y-.01, 6.26, .66, .74, True, False)
    roof = Roof(w, y-.3, -.35, eave, peak, .24, .08)
    tiled(p, roof, 4, 6, .1)
    verge(p, roof, y-.33, -1)


def haus():
    reseed(31)
    p = Clay("Haus")
    for idx, width, f in facades(p, W, D):
        wall(p, width-.1, f+.12, 0, 2.72, PLASTER_LOW, "dfae72", 3+idx)
        wall(p, width-.02, f, 2.66, EAVE+.05, PLASTER, "fbe0b0", 13+idx)
        footing(p, width, f+.1, (-.98, .98) if idx == 0 else (0, 0))
        # Storey beams, joist ends, posts and braces.
        hewn(p, (-width-.1, f-.02, 2.665), (width+.1, f-.02, 2.665), .2, .24)
        hewn(p, (-width-.1, f-.05, 2.9), (width+.1, f-.05, 2.9), .17, .2)
        hewn(p, (-width-.08, f-.02, 5.03), (width+.08, f-.02, 5.03), .19, .2)
        for i in range(9):
            x = (i-4)*width/4.25
            p.use("wood").box((x, f-.17, 2.785), (.15, .3, .13), pick(WOODS), None, .025)
        for s in (-1, 1):
            hewn(p, (s*(width-.06), f+.06, .1), (s*(width-.06), f+.06, 2.62), .27, .26)
            hewn(p, (s*(width-.04), f, 2.95), (s*(width-.04), f, 5.0), .23, .22)
            hewn(p, (s*(width-.16), f+.03, 1.95), (s*(width-.78), f+.03, 2.6), .15, .16)
        posts = (-.315, .315) if idx % 2 == 0 else (-.3, .3)
        for k in posts:
            hewn(p, (k*width, f, 2.95), (k*width, f, 5.0), .19, .2)
        if idx % 2 == 0:
            for s in (-1, 1):
                window(p, s*width*.655, f, 3.98)
            window(p, 0, f, 3.98)
        else:
            # A curved St Andrew's cross between the posts.
            for s in (-1, 1):
                q = [(s*(-.76+1.52*t), f-.015-.012*s, 2.98+1.98*t) for t in (0, 1)]
                hewn(p, *q, .16, .16)
            for s in (-1, 1):
                window(p, s*width*.655, f, 3.98)
        if idx == 0:
            door(p, 0, f+.1)
            lantern(p, 1.22, f+.06, 2.2)
            for s in (-1, 1):
                window(p, s*width*.655, f+.12, 1.62)
            bricks(p, -1.18, f+.07, 2.12, 3)
            ivy(p, -width+.05, f)
            barrel(p, 2.75, f-.5, water=True)
            pot(p, 1.36, f-.42, 1.05)
            pot(p, -1.32, f-.4, .95, ("ffc23a", "ffdc6a", "ff9c2f"))
            pot(p, -1.78, f-.5, .7)
        else:
            for s in (-1, 1):
                window(p, s*width*.6, f+.12, 1.62, box=False)
            bricks(p, wobble(.3), f+.07, 1.25, 5)
        if idx == 3:
            logs(p, 0, f)
        low = [(s*width*(.6 if idx else .655), 1.62, .86, 1.12) for s in (-1, 1)]
        high = [(k*width*.655, 3.98, .86, 1.12) for k in ((-1, 0, 1) if idx % 2 == 0 else (-1, 1))]
        lined(p, idx, width, f, low, high, lambda p: shelf(p, 0, 1.75, 1.7, crockery, 7) if idx else None,
              lambda p: heart(p, 0, -.03, 4.0, .3, "e32543") if idx % 2 else None)
    roof = Roof(W, -D-.72, D+.46, EAVE, PEAK, .5, .3)
    for s in (-1, 1):
        p.section("D_GiebelS" if s == 1 else "D_GiebelN")
        with placed(p, 0 if s == 1 else pi):
            f = -D
            gable(p, roof, W, f, EAVE, PLASTER, "fbe0b0", 5+s)
            rise = (PEAK-EAVE)/W
            for t in (-1, 1):
                hewn(p, (t*W, f-.02, EAVE-.02), (0, f-.02, PEAK-.04), .19, .17)
                hewn(p, (t*.72, f-.01, EAVE), (t*.72, f-.01, PEAK-.72*rise), .16, .16)
                hewn(p, (t*2.3, f-.01, EAVE), (t*.8, f-.01, EAVE+1.12), .15, .15)
            hewn(p, (-1.32, f-.03, 6.68), (1.32, f-.03, 6.68), .16, .17)
            hewn(p, (0, f-.01, 6.7), (0, f-.01, PEAK), .15, .15)
            window(p, 0, f, 6.06, .78, .96, s == -1, False)
            if s == 1:
                balcony(p, f)
    p.section("Roof")
    tiled(p, roof, 11, 17, .1)
    for y, s in ((roof.y0-.02, -1), (roof.y1+.02, 1)):
        verge(p, roof, y, s)
    p.section("D_Gaube")
    with placed(p, -pi/2):
        dormer(p)
    p.section("D_Kamin")
    stack(p, 1.62, .95, 6.35, 8.46, .43)
    finish(p)


# --- the bakery ------------------------------------------------------------

CRUST = ("dc9140", "cd8034", "e6a04c", "c07030", "ebb062", "d68838")
CREAM_PAINT = ("ecd7a6", "fff3d6", "b5532f")


TWIST = [(-.62, -.62), (-.1, .02), (.3, .5), (.72, .62), (1.0, .2), (.72, -.4), (0, -.72),
         (-.72, -.4), (-1.0, .2), (-.72, .62), (-.3, .5), (.1, .02), (.62, -.62)]


def pretzel(p, c, r, turn):
    """Glazed and salted. Facing -y, r is half its width."""
    k = np.array([.1, .13, .15, .17, .19, .22, .27, .22, .19, .17, .15, .13, .1])*r
    with placed(p, turn, c):
        points = [(x*r, -.05*r*(1 if i < 6 else -1)*(abs(i-6) > 3), z*r) for i, (x, z) in enumerate(TWIST)]
        p.clay(tube([(*q, a) for q, a in zip(points, k)]), lambda q, n: mix("8c3f16", "e09a45", .35+.4*n[:, 2]+.25*noise(q, 7/r)), 760, .034*r/.45, "gloss")
        for i in range(16):
            x, z = TWIST[2+i % 9]
            t = rng.random()
            x2, z2 = TWIST[3+i % 9]
            p.use("enamel").box(((x+(x2-x)*t+wobble(.05))*r, -.2*r, (z+(z2-z)*t+wobble(.05))*r), (.05*r, .05*r, .05*r), "fffaf0", (1, wobble(1), 0))


def cat(p, c, s=1., turn=0., coat="e08a3c", dark="b4571f"):
    """Curled up asleep, tail over the nose. Its near paw has been in the flour."""
    def fur(q, n):
        a = np.arctan2(q[:, 1], q[:, 0])
        stripe = np.clip(np.sin(a*7+q[:, 2]*8)*3-1.4, 0, 1)*(q[:, 2] > .1*s)
        return mix(mix(coat, dark, stripe*.8), "fff0d8", np.clip((.07*s-q[:, 2])/(.05*s), 0, 1)*.8)
    with placed(p, turn, c):
        body = join(.07*s, hoop((0, 0, .12*s), (.19*s, .15*s), (.12*s, .13*s)), ell((.02*s, .02*s, .13*s), (.22*s, .17*s, .13*s)),
                    ell((.12*s, .1*s, .17*s), (.15*s, .12*s, .13*s)))
        p.clay(body, fur, 700, .022*s, "fur")
        head = join(.03*s, ell((-.17*s, -.14*s, .15*s), (.115*s, .1*s, .09*s)), ell((-.2*s, -.225*s, .125*s), (.05*s, .035*s, .035*s)),
                    tube([(-.25*s, -.12*s, .2*s, .04*s), (-.28*s, -.12*s, .3*s, .008*s)]), tube([(-.11*s, -.15*s, .21*s, .04*s), (-.09*s, -.155*s, .305*s, .008*s)]))
        p.clay(head, coat, 520, .014*s, "fur")
        p.clay(tube([(.28*s, 0, .08*s, .045*s), (.24*s, -.2*s, .07*s, .045*s), (.05*s, -.29*s, .06*s, .043*s), (-.12*s, -.3*s, .055*s, .035*s)]),
               lambda q, n: mix(coat, dark, np.sin(q[:, 0]*34/s) > .3), 260, .02*s, "fur")
        p.use("skin").ball((-.205*s, -.262*s, .137*s), (.014*s, .01*s, .01*s), "e2748a", 6)
        for x in (-.245, -.145):  # Closed, contented eyes.
            p.use("gloss").path([((x-.028)*s, -.226*s, .168*s), (x*s, -.24*s, .153*s), ((x+.028)*s, -.226*s, .168*s)], .0065*s, "4a2418", 4)


def oven(p, x, f):
    """The brick belly of the bakery and the chimney growing out of it."""
    y = f-.3
    with placed(p, 0, (x, y, 0)):
        for r in range(3):  # Field stone plinth.
            for i in range(9):
                a = (i+.5*(r % 2)-4)*.36
                with placed(p, a):
                    cobble(p, 0, -.86, .16+r*.25, .33, .26, .13)
        p.use("stone").lathe((0, 0, 0), [(.9, 0), (.9, .76)], "8d7c6d", 20)
        p.use("stone").lathe((0, 0, .74), [(.98, 0), (1.03, .03), (1.03, .1), (.96, .13)], "cbb394", 24)
        dome = join(.25, ell((0, .1, .95), (.95, .98, .92)), tube([(0, .15, 1.5, .5), (0, .2, 2.05, .4), (0, .24, 2.5, .27)], 0))
        dome = dome.shift(lambda q: .03*noise(q, 3.4, 5))

        def clay(q, n):
            t = mix("e8b57c", "fbe3bb", q[:, 2]*.4-.1+.25*noise(q, 2.6, 9))
            soot = np.clip(1.15-np.linalg.norm((q-(0, -.95, 1.52))*(1.1, .6, 1.), axis=1)*2.6, 0, 1)
            return mix(t, "5a3324", soot*.75)
        p.clay(dome, clay, 2300, .07, "plaster")
        # The mouth: brick arch, fire at the back, two loaves almost done.
        with placed(p, 0, (0, -.86, .9)):
            hole = [(cos(a)*.37, .34*max(0, sin(a))+.14) for a in np.linspace(0, pi, 11)]
            cutout(p, [(-.37, 0)]+hole[::-1]+[(.37, 0)], -.045, "2b1420", "stone")
            for i in range(5):
                h = (.2, .3, .4, .27, .18)[i]
                u = (i-2)*.12
                cutout(p, [(u-.07, .02), (u+.07, .02), (u+.055, h*.45), (u+.02+wobble(.02), h), (u-.06, h*.5)], -.055, ("ff8a2c", "ffb03a", "ffd25c", "ffb03a", "ff7a26")[i], "glow")
            for i in range(9):
                a = (i+.5)*pi/9
                with placed(p, (0, pi/2-a, 0), (cos(a)*.45, 0, .14+sin(a)*.42)):
                    plank(p, (0, -.03, 0), (.145, .16, .2), pick(BRICK), wobble(.05), .02, "tile")
            for s in (-1, 1):
                plank(p, (s*.46, -.03, .06), (.2, .16, .13), pick(BRICK), 0, .02, "tile")
            p.use("stone").box((0, -.14, -.04), (1.12, .4, .09), "d8c09a", None, .025)
            loaf(p, -.17, -.17, .005, .15, 0)
            loaf(p, .17, -.19, .005, .13, 1, .4)
        for u, z, n in ((.72, 1.32, 2), (-.95, 1.12, 2)):
            with placed(p, u, (0, .1, 0)):
                bricks(p, 0, -.82, z, n)
        # The peel leans within reach.
        hewn(p, (.72, -.83, .1), (.98, -.4, 2.1), .05, None, ("a8622f", "d9a066"), .3)
        cutout(p, [(.6, .02), (.86, .02), (.88, .42), (.79, .52), (.68, .5), (.6, .4)], -.84, "d9a066", "wood", .035)
    cat(p, (x-.12, y-.4, 1.66), 1.25, .15)


def cake(p, x, y, z, i):
    """What the window display is made of."""
    k = i % 4
    if k == 0:
        p.use("enamel").lathe((x, y, z), [(.05, 0), (.03, .05), (.03, .1), (.17, .12)], "fff3d8", 12)
        p.use("skin").lathe((x, y, z+.12), [(.145, 0), (.145, .14)], "f0c98a", 14)
        p.use("gloss").lathe((x, y, z+.2), [(.155, 0), (.158, .05), (.13, .09), (.01, .095)], "ef8a8f", 14)
        for a in angles(6):
            p.ball((x+cos(a)*.1, y+sin(a)*.1, z+.315), .03, "e32543", 6)
    elif k == 1:
        bread(p, x, y, z, 0)
        bread(p, x+.05, y+.06, z+.15, 1)
    elif k == 2:
        p.use("straw").lathe((x, y, z), [(.1, 0), (.14, .16), (.15, .16), (.12, .05)], "c98a45", 10)
        for a in angles(5):
            p.use("skin").rod((x+cos(a)*.05, y+sin(a)*.05, z+.05), (x+cos(a)*.13, y+sin(a)*.1, z+.44), .034, "cf8a3e", 6, .024)
    else:
        for j in range(3):
            p.use("skin").ring((x, y, z+.05+j*.085), .085, .045, ("c57a30", "8c3f16", "d99a4c")[j], 10, None, 6)


def shopfront(p, x, f, w=1.75):
    """A bay full of bread under a striped awning."""
    z0, z1 = .92, 2.2
    p.use("glow").box((x, f+.05, (z0+z1)/2), (w, .06, z1-z0), "e2a556")
    p.use("wood").rod((x-w/2, f-.12, z1-.1), (x+w/2, f-.12, z1-.1), .016, BEAM_LIT, 5)
    for i in range(5):
        c, r = V((x+w*((i+.5)/5-.5), f-.12, z1-.24)), .1
        p.use("skin").path([c+V((u*r, -.02*(k % 2), v*r)) for k, (u, v) in enumerate(TWIST)], .02, ("b9682b", "cb8036")[i % 2], 4)
    for s in (-1, 1):
        hewn(p, (x+s*(w/2+.06), f-.02, .1), (x+s*(w/2+.06), f-.02, z1+.12), .16, .2)
        hewn(p, (x+s*(w/2-.02), f-.45, .02), (x+s*(w/2-.02), f-.45, z0-.05), .1, .1)
    hewn(p, (x-w/2-.15, f-.03, z1+.1), (x+w/2+.15, f-.03, z1+.1), .18, .22)
    plank(p, (x, f-.24, z0-.03), (w+.2, .62, .08), "b87843", 0, .02)
    plank(p, (x, f-.13, z0+.62), (w, .3, .045), "c98546", 0, .01)
    for s in (-.5, 0, .5):
        plank(p, (x+s*w*.66, f-.27, (z0+z1)/2), (.045, .045, z1-z0), "f4e3c0", 0, .01)
    for i in range(6):
        cake(p, x+w*((i+.5)/6-.5), f-.28+.1*(i % 2), z0+.01, (0, 1, 2, 0, 3, 1)[i])
    for i in range(6):
        bread(p, x+w*((i+.5)/6-.5), f-.16, z0+.65, i+1)
    for i in range(5):  # Boards below the counter with a carved ear of wheat.
        plank(p, (x+w*((i+.5)/5-.5), f, .48), (w/5-.015, .07, .8), mix("c67c3c", "e3a35c", rng.random()), wobble(.01))
    awning(p, x-w/2-.28, x+w/2+.28, (f-.08, 2.68), (f-1.22, 2.2), 11, ("e32543", "fff3d8"), wind=.3)
    for s in (-1, 1):
        p.use("steel").rod((x+s*(w/2+.2), f, 1.95), (x+s*(w/2+.2), f-1.15, 2.17), .02, IRON, 5)


def score(p, roof, y, reach):
    """The baker's cut across the crust, where the dough burst open."""
    n, rows, tones = 18, [], []
    for i in range(n+1):
        t = 2*i/n-1
        half = .46*(1-abs(t)**2.4)**.6+.01
        for k in (-1, -.72, 0, .72, 1):
            rows.append(roof.on(1 if t > 0 else -1, abs(t)*reach, y+t*.62+k*half, .06 if abs(k) == 1 else (.27 if k else .24)+.05*sin(i*2.1+k)*half))
            tones.append(tuple(mix("a85a1e", "ffe9bf", {0: 1, .72: .8, 1: 0}[abs(k)]-wobble(.1))))
    p.use("skin").add(rows, [(i*5+k, i*5+5+k, i*5+6+k, i*5+1+k) for i in range(n) for k in range(4)], tones, True, 0)


def wheat(p, x, y, z, s, lean):
    """One carved ear."""
    p.use("gold").path([(x, y, z), (x+lean*.3*s, y, z+.5*s), (x+lean*.8*s, y, z+.95*s)], .02*s, "d99a35", 5)
    for i in range(5):
        t = .45+i*.12
        for k in (-1, 1):
            p.ball((x+lean*.8*s*t*t+k*.06*s, y-.02, z+t*s), (.035*s, .03*s, .075*s), "ffc65a", 6, (0, k*.5+lean*.6, 0))


def backstube():
    reseed(87)
    p = Clay("Backstube")
    eave, peak = 4.9, 7.72
    # Baked, not built: the roof has the shape and the colours of a farmhouse loaf.
    roof = Roof(W, -D-.42, D+.42, eave, peak, .44, profile=lambda t: (1-t**2.5)**.62)
    lit = (PLASTER, "f6cf92")
    for idx, width, f in facades(p, W, D):
        wall(p, width-.1, f+.12, 0, 2.75, "f3cf92", "d99f62", 23+idx)
        footing(p, width, f+.1, (-.98, 3) if idx == 0 else (0, 0))
        wall(p, width-.02, f, 2.7, 5.05, *lit, 33+idx)
        boards(p, width+.04, f-.02, 2.62, 3.46, ("c98546", "b87843", "d99a58", "ad6b39"))
        hewn(p, (-width-.1, f-.06, 3.48), (width+.1, f-.06, 3.48), .13, .18)
        hewn(p, (-width-.08, f-.02, 5.02), (width+.08, f-.02, 5.02), .19, .2)
        for s in (-1, 1):
            hewn(p, (s*(width-.06), f+.06, .1), (s*(width-.06), f+.06, 2.7), .29, .28)
            hewn(p, (s*(width-.04), f, 2.7), (s*(width-.04), f, 5.0), .23, .22)
            hewn(p, (s*(width-.16), f, 4.2), (s*(width-.8), f, 4.95), .15, .15)
        look = dict(paint=CREAM_PAINT, blooms=("fff3d8", "ffd75e", "ffb03a"))
        high = [(x, 4.2, .8, .98) for x in ((.25, 2.1) if idx == 0 else (-width*.6, 0, width*.6) if idx == 2 else (-1.5, 1.5))]
        for q in high:
            window(p, q[0], f, *q[1:], **look)
        low = []
        if idx == 0:
            oven(p, -1.95, f)
            stack(p, -1.95, f-.05, 2.6, 5., .39, True, False, (0, 1, 3), .17)
            door(p, 0, f+.1, ("c98546", "b87843", "d99a58"), None)
            shopfront(p, 2.0, f+.06)
            hang = bracket(p, .1, f, 3.3, 1.02)
            p.use("steel").rod(hang, hang-V((0, 0, .16)), .014, IRON, 5)
            pretzel(p, hang-V((0, 0, .5)), .46, .35)
            sack(p, 1.0, f-.42, 1.0, .4)
            lantern(p, -.88, f+.04, 2.45)
        else:
            low = [(s*width*.58, 1.62, .86, 1.05) for s in (-1, 1)]
            for q in low:
                window(p, q[0], f+.12, *q[1:], box=False, **look)
        if idx == 1:
            sack(p, -.5, f-.18, 1.0, .2)
            sack(p, .12, f-.2, .9, 2.4)
            sack(p, -.2, f-.3, .62, 1.2)
        if idx == 2:  # Pies cooling on the sill, one of them already tested.
            for x in (-1.75, -1.4):
                p.use("tile").lathe((x, f-.14, 1.02), [(.1, 0), (.15, .07), (.16, .07)], "c9633a", 10)
                p.use("skin").ball((x, f-.14, 1.09), (.145, .145, .06), "d99a4c", 8)
            for i in range(2):
                wisp(p, -1.75+i*.33, f-.16, 1.2, .75, .13, .12)
            ivy(p, width-.75, f, 90)
        if idx == 3:
            logs(p, 0, f)
        lined(p, idx, width, f, low, high,
              lambda p: [shelf(p, 0, z, 1.35, bread, 5) for z in (.95, 1.5, 2.05)] if idx else None,
              lambda p: shelf(p, 0, 3.6, 1.5, bread, 5) if idx % 2 else None)
    for s in (-1, 1):
        p.section("D_GiebelS" if s == 1 else "D_GiebelN")
        with placed(p, 0 if s == 1 else pi):
            f = -D
            gable(p, roof, W, f, EAVE, *lit, 45+s, lambda p: shelf(p, 0, 5.7, 2.2, crockery, 9))
            boards(p, 2.6, f-.02, 5.02, 5.42, ("c98546", "b87843", "d99a58"))
            oculus(p, .3 if s == 1 else 0, f, 6.3, .42)
            for k in (-1, 1) if s == 1 else ():
                wheat(p, .3+k*.55, f-.06, 5.72, 1.05, k*.42)
    p.section("Roof")

    tiled(p, roof, 11, 16, .03, CRUST, lambda s, down, y: "f6dcae" if rng.random() < .5-down*.4 else None, False, False)
    for y in (-1.95, 0, 1.95):
        score(p, roof, y, 2.5)
    for s in (-1, 1):
        p.use("wood").box((s*(W+.18), 0, eave+.12), (.42, 2*D+.7, .06), BEAM)
    for y, s in ((roof.y0-.02, -1), (roof.y1+.02, 1)):
        verge(p, roof, y, s, ("a8622f", "e0a355"), finial=False)
    p.section("D_Kamin")
    x, y = -1.95, -D-.05
    stack(p, x, y, 4.95, 8.15, .37, True, False, course=.17)
    p.use("tile").lathe((x, y, 8.2), [(.2, 0), (.25, .1), (.2, .34), (.24, .4), (.15, .4), (.14, .1)], "b9532f", 12)
    for i in range(3):
        wisp(p, x+(i-1)*.12, y+(i % 2)*.1, 8.5, 1+.15*i, .17, .4)
    finish(p, eave, peak, .16)
# --- the painter's house ---------------------------------------------------

BLUE = ("6fa8bd", "7fb6c6", "619ab2", "8cc0cb")
CORAL = ("d9694a", "ee8f6c", "fff3d8")
RAINBOW = ("e32543", "f08a3c", "f4c866", "8fb84a", "2f8577", "4c78a8", "ef8a8f")
WHITEWASH = ("d9cbb0", "fbf1dc")


def brush(p, x, y, z, s, color):
    """A painter's brush as a fence post, bristles up."""
    p.use("wood").lathe((x, y, z), [(.05*s, 0), (.085*s, .3*s), (.055*s, .62*s), (.075*s, .8*s)], "d6934e", 9)
    p.use("steel").lathe((x, y, z+.8*s), [(.085*s, 0), (.1*s, .04*s), (.095*s, .2*s), (.11*s, .24*s)], "b9b4c4", 10)
    p.use("gloss").lathe((x, y, z+1.03*s), [(.1*s, 0), (.15*s, .13*s), (.12*s, .3*s), (.02*s, .5*s)], color, 10)


def sunflower(p, x, y, z, h, turn):
    lean = wobble(.12)
    p.use("leaf", lambda q: .35*max(0, q[2]-z)/h).path([(x, y, z), (x+lean, y+wobble(.05), z+h*.6), (x+lean*1.4, y, z+h)], .022, "5d8f35", 5)
    for i in range(4):
        leafy(p, (x+lean*.7, y, z+h*(.2+.17*i)), .3, pick(LEAVES))
    with placed(p, turn, (x+lean*1.4, y, z+h)):
        p.use("leaf", .35)
        for i, a in enumerate(angles(13)):
            r = .25*(1+wobble(.12))
            c, s = cos(a), sin(a)
            p.add([(c*.07-s*.05, -.05, s*.07+c*.05), (c*.07+s*.05, -.05, s*.07-c*.05), (c*r, -.03, s*r)], [(0, 1, 2)], ("ffc02e", "ffd658")[i % 2], False, 0)
        p.ball((0, -.04, 0), (.1, .05, .1), "6a3a1c", 8)


def easel(p):
    """The masterpiece: the Knödel, unfinished as everything here."""
    for s in (-1, 1):
        hewn(p, (s*.42, -.02, 0), (s*.1, .06, 1.75), .055, None, ("a8622f", "d6934e"), .3)
    hewn(p, (0, .55, 0), (0, .08, 1.6), .055, None, ("a8622f", "d6934e"), .3)
    hewn(p, (-.5, -.05, .55), (.5, -.05, .55), .06, .1, ("a8622f", "d6934e"), .3)
    plank(p, (0, -.07, .95), (1.06, .05, .74), "fff8e6", 0, .01, "cloth")
    y = -.1
    cutout(p, [(-.5, .82), (.18, .8), (.12, .95), (.2, 1.12), (.08, 1.29), (-.5, 1.29)], y, "9ed0dc", "cloth")
    cutout(p, [(-.5, .61), (.36, .61), (.3, .8), (.1, .93), (-.15, .86), (-.5, .95)], y-.004, "8fb84a", "cloth")
    cutout(p, disc(-.08, .92, .19), y-.008, "f1cf8d", "cloth")
    for x in (-.15, -.01):
        cutout(p, disc(x, .97, .024, 7), y-.012, "2b1a2e", "cloth")
    cutout(p, [(-.14, .89), (-.02, .89), (-.08, .85)], y-.012, "e32543", "cloth")
    cutout(p, disc(-.06, 1.12, .045, 8), y-.012, "e32543", "cloth")


def hen(p, c, turn, s=1., feet=BLUE[2]):
    """She walked through the blue pot and is not sorry."""
    with placed(p, turn, c):
        body = join(.08*s, ell((0, 0, .27*s), (.13*s, .2*s, .14*s)), tube([(0, -.12*s, .33*s, .085*s), (0, -.17*s, .46*s, .055*s), (0, -.18*s, .52*s, .06*s)]),
                    tube([(0, .14*s, .32*s, .09*s), (0, .25*s, .44*s, .05*s), (0, .28*s, .52*s, .02*s)]))
        p.clay(body, lambda q, n: mix("fff6e2", "e9b98a", .55*(noise(q, 16) > .2)*(q[:, 2] < .42*s)), 620, .02*s, "fur")
        for k in (-1, 1):
            p.use("fur").ball((k*.12*s, .02*s, .29*s), (.035*s, .13*s, .09*s), "f2d3a4", 8, (-.25, 0, 0))
            p.use("gloss").ball((k*.047*s, -.215*s, .535*s), .015*s, "24162e", 6)
            p.use("gloss").rod((k*.05*s, 0, .16*s), (k*.05*s, -.01, .02*s), .013*s, feet, 5)
            for a in (-.5, 0, .5):
                p.rod((k*.05*s, 0, .015*s), ((k*.05+sin(a)*.09)*s, -cos(a)*.09*s, .008*s), .012*s, feet, 4, .006*s)
        p.use("skin").ball((0, -.265*s, .515*s), (.02*s, .045*s, .02*s), "f0a030", 6)
        p.ball((0, -.225*s, .47*s), (.014*s, .02*s, .035*s), "e32543", 6)
        for i in range(3):
            p.ball((0, (-.215+i*.04)*s, (.585+.012*(i == 1))*s), (.013*s, .026*s, .035*s), "e32543", 6)


def staircase(p, f, top, x0, x1, n=12):
    """Runs up the front wall to the roof garden. Every riser was a colour test."""
    y0, y1 = f+.05, f-.74
    run = (x0-x1)/n
    arch = lambda x: .75+max(0, .55**2-(x-x1-.05)**2)**.5 if abs(x-x1-.05) < .55 else 0.
    steps = [(x0-i*run, x0-(i+1)*run, (i+1)*top/n) for i in range(n)]+[(x1, -W-.03, top)]
    for i, (a, b, z) in enumerate(steps):
        parts = max(1, round((a-b)/.13))
        for k in range(parts):
            u, v = a+(b-a)*k/parts, a+(b-a)*(k+1)/parts
            low = [arch(u-.001), arch(v+.001)]
            corners = lambda x, base: [(x, y1, base), (x, y1, z-.03), (x, y0, z-.03), (x, y0, base)]
            tone = [tuple(mix(BLUE[1], BLUE[3], c[2]/top+wobble(.08))) for c in corners(u, low[0])+corners(v, low[1])]
            p.use("plaster").strips([corners(u, low[0]), corners(v, low[1])], tone, False, shade=0)
        p.use("stone").box(((a+b)/2+.015, (y0+y1)/2-.01, z-.01), (a-b+.05, y0-y1+.06, .07), "e3d3b4", (0, 0, wobble(.012)), .018)
        if i < n:
            plank_side = [(a+.006, y0-.04, z-top/n+.03), (a+.006, y1+.04, z-top/n+.03), (a+.006, y1+.04, z-.05), (a+.006, y0-.04, z-.05)]
            p.use("gloss").add(plank_side, [(3, 2, 1, 0)], RAINBOW[i % 7], False, 0)
    # Paint pots live in the arch.
    for i, (x, y, z) in enumerate(((-.25, -.5, 0), (.08, -.56, 0), (.33, -.42, 0), (-.08, -.48, .24))):
        p.use("steel").lathe((x1+.05+x, f+y, z), [(.13, 0), (.13, .22), (.14, .24), (.12, .24), (.12, .2)], "b9b4c4", 10)
        p.use("gloss").lathe((x1+.05+x, f+y, z+.2), [(.12, 0), (.12, .012), (.01, .014)], RAINBOW[(i*3+1) % 7], 10)
        cutout(p, [(x1+.05+x-.05, z+.24), (x1+.05+x+.03, z+.24), (x1+.05+x+.02, z+.1), (x1+.05+x-.02, z+.06)], f+y-.135, RAINBOW[(i*3+1) % 7], "gloss")
    # Rail of rope between brushes.
    tops = []
    for i, k in enumerate((0, 4, 8, 12)):
        a, b, z = steps[k]
        x = (a+b)/2 if k < n else -W+.1
        brush(p, x, y1+.09, z, .82, RAINBOW[(i*2+3) % 7])
        tops.append(V((x, y1+.09, z+.62)))
    for a, b in zip(tops[:2], tops[1:]):
        p.use("straw").path([a+(b-a)*t-V((0, 0, .1*sin(pi*t))) for t in np.linspace(0, 1, 6)], .024, "d9b27a", 5)
    # Blue footprints all the way up, and the culprit.
    for i in range(n):
        a, b, z = steps[i]
        for k in range(2):
            x, y = (a+b)/2+(k-.5)*.1, y1+.3+(k-.5)*.13+wobble(.03)
            p.use("gloss").add([(x, y, z+.029), (x-.07, y-.045, z+.029), (x-.045, y, z+.029), (x-.085, y+.005, z+.029), (x-.045, y+.012, z+.029), (x-.06, y+.055, z+.029)],
                               [(0, 2, 1), (0, 4, 3), (0, 5, 4)], BLUE[2], False, 0)
    hen(p, (x1-.22, y1+.3, top+.03), .55, 1.1)


def railing(p, x0, x1, y, z):
    """Pickets nobody could agree on a colour for."""
    n = round((x1-x0)/.2)
    for h in (.2, .66):
        hewn(p, (x0, y, z+h), (x1, y, z+h), .06, .07, WHITEWASH, .4)
    for i in range(n):
        x = x0+(i+.5)*(x1-x0)/n
        h = .86+wobble(.05)
        cutout(p, [(x-.055, z+.05), (x+.055, z+.05), (x+.055, z+h-.07), (x, z+h), (x-.055, z+h-.07)], y-.03, "fbf1dc" if rng.random() < .62 else pick(RAINBOW), "wood", .03)


def scroll(p, x, y, z, w, h):
    """Painted ornament round a window, as Alpine painters do it."""
    for s in (-1, 1):
        for k, (dx, dz, r) in enumerate(((.0, .0, .13), (.2, .05, .09), (.34, -.03, .06))):
            cutout(p, disc(x+s*(w/2-.02-dx*1.1), z+h/2+.34+dz, r, 9), y-.03-.002*k, ("fbf1dc", "f4c866", "fbf1dc")[k], "plaster")
    heart(p, x, y-.04, z+h/2+.42, .13, "e32543")


def hausblau():
    reseed(44)
    p = Clay("Hausblau")
    eave, peak = 5.05, 8.05
    deck = 2.8
    x0 = -.92  # The upper floor covers only this end, the rest is roof garden.
    half, middle = (W-x0)/2, (W+x0)/2
    # Ridge across the street front, so it turns its long side to the baker.
    roof = Roof(D, -W-.42, -x0+.36, eave, peak, .42, .22)
    white = (PLASTER, "f0d9ae")
    look = dict(paint=CORAL, frame=WHITEWASH, blooms=("ffc23a", "fff3d8", "ef8a8f"))
    for idx, width, f in facades(p, W, D):
        wall(p, width-.02, f, 0, deck, BLUE[1], BLUE[2], 60+idx, .34, .012)
        if idx != 3:
            quoins(p, width, f, .5 if idx else .02, deck-.18, "fbf1dc", (-1, 1) if idx else (1,))
        footing(p, width, f, {0: (-3.4, 2.5)}.get(idx, (0, 0)), 2, ("cbbfae", "b7ab9d", "d8ccb8"))
        hewn(p, (-width-.06, f-.02, deck-.1), (width+.06, f-.02, deck-.1), .16, .18, WHITEWASH)
        low, high = [], []
        if idx == 1:
            hewn(p, (width-.02, f, .3), (width-.02, f, 5.), .18, .18, WHITEWASH, .6)
        with placed(p, 0, ((middle, 0, 0) if idx == 0 else (-middle, 0, 0) if idx == 2 else (0, 0, 0))):
            w = half if idx % 2 == 0 else width
            if idx != 3:
                wall(p, w-.02, f, deck-.05, eave+.02, *white, 70+idx, .34, .012)
                hewn(p, (-w-.05, f-.02, eave-.05), (w+.05, f-.02, eave-.05), .16, .18, WHITEWASH)
                for s in (-1, 1):
                    hewn(p, (s*(w-.03), f, deck), (s*(w-.03), f, eave), .19, .19, WHITEWASH)
                # He got as far up as the ladder reaches.
                n = round(2*w/.17)
                for i in range(n):
                    x = -w+.1+(i+.5)*(2*w-.2)/n
                    t = x/w
                    reach = 3.72+{0: .95*np.exp(-((t-.62)/.36)**2), 1: -.3*t, 2: -.25+.3*t}[idx]+wobble(.13)
                    c = .1+wobble(.02)
                    cutout(p, [(x-c, deck), (x+c, deck), (x+c, reach-.08+wobble(.05)), (x+c*.4, reach), (x-c*.3, reach-.05+wobble(.04)), (x-c, reach-.02)],
                           f-.022-.004*(i % 3), pick(BLUE), "plaster")
        if idx == 0:
            high = [(.25, 3.95, .86, 1.05), (1.62, 3.95, .86, 1.05)]
            door(p, 1.45, f, ("d9694a", "e27a58", "c95a3f"), None, "d8ccb8", .8)
            staircase(p, f, deck, .3, -2.62)
            hang = bracket(p, 2.28, f, 2.62, .72)
            with placed(p, .25, hang-V((0, 0, .42))):  # A palette for a sign.
                shape = [(cos(a)*.36*(1-.18*(2.2 < a < 3.6)), sin(a)*.29) for a in angles(20)]
                cutout(p, shape, .02, "d99a58", "wood", .05, "a8622f")
                for i, a in enumerate((-.6, .1, .8, 1.5, 2.2, 4.9)):
                    p.use("gloss").ball((cos(a)*.24, -.04, sin(a)*.18), (.06, .025, .055), RAINBOW[i], 8)
                cutout(p, disc(-.16, -.1, .055, 8), -.036, BEAM_DARK)
            hewn(p, (2.5, f-.62, 0), (2.62, f-.1, 4.62), .06, .08, ("a8622f", "d6934e"), .3)
            hewn(p, (2.98, f-.62, 0), (2.98, f-.1, 4.62), .06, .08, ("a8622f", "d6934e"), .3)
            for i in range(12):
                t = (i+.7)/12.4
                p.use("wood").rod((2.5+.12*t, f-.64+.52*t, 4.62*t), (2.98, f-.64+.52*t, 4.62*t), .024, "c98546", 6)
            p.use("steel").lathe((2.8, f-.5, 3.62), [(.12, 0), (.14, .24), (.15, .25), (.13, .25)], "b9b4c4", 10)
            p.use("gloss").lathe((2.8, f-.5, 3.82), [(.13, 0), (.13, .02), (.01, .025)], BLUE[0], 10)
            cutout(p, [(2.7, 3.86), (2.88, 3.86), (2.86, 3.6), (2.82, 3.7), (2.78, 3.42), (2.74, 3.66)], f-.645, BLUE[0], "gloss")
            railing(p, -2.35, x0-.12, f+.1, deck)
            pot(p, .62, f-.4, .9, ("ffc23a", "ffdc6a"))
        elif idx == 1:
            low = [(s*1.55, 1.62, .86, 1.1) for s in (-1, 1)]
            high = [(s*1.4, 3.95, .86, 1.05) for s in (-1, 1)]
            scroll(p, -1.4, f, 3.95, .86, 1.05)
        elif idx == 2:
            low = [(x, 1.62, .86, 1.1) for x in (-2.1, 0, 2.1)]
            high = [(x, 3.95, .86, 1.05) for x in (-2.35, -.1)]
            railing(p, .95+.12, W-.15, f+.1, deck)
            for x in (1.07, W-.1):
                brush(p, x, f+.1, deck, .85, pick(RAINBOW))
        else:
            # The mural that greets the valley: twin cherries in very good spirits.
            low = [(s*1.95, 1.62, .8, 1.05) for s in (-1, 1)]
            railing(p, -D+.15, D-.15, f+.1, deck)
            cutout(p, disc(0, 1.42, .92, 18, .03), f-.03, "f6e6bd", "plaster")
            for i, a in enumerate(angles(12)):
                cutout(p, [(cos(a+k)*r, 1.42+sin(a+k)*r) for k, r in ((-.09, .97), (.09, .97), (0, 1.2+.06*(i % 2)))], f-.03, "f4c866", "plaster")
            for s in (-1, 1):
                p.use("plaster").path([(s*.3, f-.04, 1.4), (s*.22, f-.04, 1.75), (.05, f-.04, 2.1)], .03, "5d8f35", 4)
                cutout(p, disc(s*.32, 1.14, .33, 14), f-.036, ("e32543", "c81d3a")[s > 0], "plaster")
                cutout(p, disc(s*.32-.12, 1.28, .07, 8), f-.042, "ff8a92", "plaster")
                for k in (-.1, .1):
                    cutout(p, disc(s*.32+k, 1.17, .034, 7), f-.045, "2b1a2e", "plaster")
                cutout(p, [(s*.32+cos(a)*.11, 1.09+sin(a)*.08) for a in np.linspace(pi, 2*pi, 7)], f-.045, "fff3d8", "plaster")
            cutout(p, [(.05, 2.1), (.35, 2.22), (.62, 2.08), (.34, 1.96)], f-.036, "6aa83c", "plaster")
        for q in low:
            window(p, q[0], f, *q[1:], box=False, **look)
        for q in high:
            window(p, q[0], f, *q[1:], **look)
        art = lambda p: [painting(p, x, 1.75, i+idx) for i, x in enumerate((-.45, .45))]
        w = width-(.12 if idx % 2 == 0 else .42)
        lining(p, w, f-.04, 0, deck, low, art if idx else None)
        if idx != 3:
            shift = (0, middle, 0, -middle)[idx+1]
            with placed(p, 0, (shift, 0, 0)):
                lining(p, (half if idx % 2 == 0 else w)-.05, f-.04, deck, eave, [(q[0]-shift, *q[1:]) for q in high])
    # Gables stand at both ends of the upper floor.
    for turn, at, name in ((pi/2, (0, 0, 0), "D_GiebelE"), (-pi/2, (x0, 0, 0), "D_GiebelW")):
        p.section(name)
        with placed(p, turn, at):
            f = -W if turn > 0 else 0
            if turn < 0:
                wall(p, D-.02, f, deck-.05, eave+.02, *white, 81, .34, .012)
                lining(p, D-.42, f-.04, deck, eave)
                for s in (-1, 1):
                    hewn(p, (s*(D-.03), f, deck), (s*(D-.03), f, eave), .19, .19, WHITEWASH)
                with placed(p, 0, (-.9, 0, deck-.1)):
                    door(p, 0, f, ("d9694a", "e27a58", "c95a3f"), ("ffc23a", "fff3d8", "ffdc6a"), "d8ccb8")
                window(p, 1.3, f, 4.05, .8, .95, **look)
            hewn(p, (-D-.05, f-.02, eave), (D+.05, f-.02, eave), .16, .18, WHITEWASH)
            gable(p, roof, D, f, eave, *white, 85)
            oculus(p, 0, f, 6.35, .4, ("d9694a", "ee8f6c"))
            for s in (-1, 1):
                hewn(p, (s*1.25, f-.02, eave), (s*.12, f-.02, peak-.5), .13, .13, WHITEWASH)
    p.section("Roof")
    with placed(p, pi/2):
        # Every new glaze was tried out up here first.
        tiled(p, roof, 9, 13, .06, TILES, lambda s, down, y: rng.random() < .13 and pick(("4c9aa8", "f4c866", "8fb84a", "ef8a8f", "6fa8bd", "2f8577")))
        for y, s in ((roof.y0-.02, -1), (roof.y1+.02, 1)):
            verge(p, roof, y, s, ("cdbb98", "fbf1dc"))
        # North light for the studio, set into the street side.
        pane = lambda a, b, lift: roof.on(-1, .75+a*2.1, -2.55+b*2.3, lift)
        n = 4
        p.use("glass").add([pane(i/n, j/n, .24) for i in range(n+1) for j in range(n+1)], [(i*(n+1)+j, (i+1)*(n+1)+j, (i+1)*(n+1)+j+1, i*(n+1)+j+1)[::-1] for i in range(n) for j in range(n)],
                           [tuple(mix("8fd0e0", "2f6f96", .15+.7*(i/n)+wobble(.12))) for i in range(n+1) for j in range(n+1)], False, 0)
        up = pane(0, 0, 1)-pane(0, 0, 0)
        for k in range(5):
            hewn(p, pane(-.02, k/4, .24), pane(1.02, k/4, .24), .09 if k % 4 else .15, .12, WHITEWASH, .3)
        for k in range(4):
            hewn(p, pane(k/3, -.02, .26), pane(k/3, 1.02, .26), .08 if k % 3 else .16, .12, WHITEWASH, .3, up)
    p.section("D_Ofenrohr")
    pipe = [(.35, 1.2, 6.2), (.35, 1.2, 7.5), (.52, 1.12, 7.75), (.52, 1.12, 8.35)]
    p.use("steel").path(pipe, .15, "6d6a7c", 10)
    for q in pipe[1:]:
        p.use("steel").lathe(V(q)-V((0, 0, .05)), [(.16, 0), (.19, .02), (.19, .08), (.16, .1)], "8d8796", 10)
    p.lathe((.52, 1.12, 8.42), [(.29, 0), (.2, .1), (.03, .2)], "8d8796", 10)
    p.rod((.52, 1.12, 8.3), (.52, 1.12, 8.45), .05, IRON, 5)
    p.section("D_4")
    for i in range(10):
        plank(p, (-W+.15+(i+.5)*(W+x0-.12)/10, 0, deck+.02), ((W+x0-.12)/10-.012, 2*D-.2, .07), mix("d9a066", "b87843", rng.random()))
    # Beds along the outer edge: sunflowers keep watch over the market.
    plank(p, (-W+.48, .55, deck+.2), (.44, 3.3, .32), "a8622f", 0, .02)
    for i in range(6):
        sunflower(p, -W+.48+wobble(.08), -.8+i*.54, deck+.34, 1.15+rng.random()*.55, -pi/2+wobble(.5))
    for i in range(30):
        leafy(p, (-W+.48+wobble(.2), .55+wobble(1.6), deck+.38), .24, pick(LEAVES))
    with placed(p, 0, (-1.35, 2.2, deck+.05)):
        pot(p, 0, 0, 1.25, ("ef8a8f", "fff3d8", "e32543"))
    with placed(p, 0, (-1.3, -2.25, deck+.05)):
        pot(p, 0, 0, 1.1, ("ffc23a", "ffb03a"))
    p.section("D_Staffelei")
    with placed(p, -.75, (-1.85, -.55, deck+.05)):
        easel(p)
    finish(p, eave, peak, .1)


def painting(p, x, z, i):
    """Hung crooked, facing into the room."""
    w, h = (.62, .5) if i % 2 else (.46, .64)
    turn = wobble(.09)
    with placed(p, (0, turn, 0), (x, 0, z)):
        plank(p, (0, -.03, 0), (w+.1, .06, h+.1), ("d99a35", "c9633a")[i % 2], 0, .02, "gold")
        cutout(p, [(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)], -.065, ("9ed0dc", "f6e6bd", "ef8a8f")[i % 3], "cloth")
        cutout(p, [(-w/2, -h/2), (w/2, -h/2), (w/2, -h*.1), (0, h*.12), (-w/2, -.05)], -.07, ("8fb84a", "2f8577", "f4c866")[i % 3], "cloth")
        cutout(p, disc(w*.14, h*.12, .1, 9), -.075, ("e32543", "f08a3c", "fff3d8")[i % 3], "cloth")


# --- the tailor's house ----------------------------------------------------

ROSE = ("f3ab98", "e58f7e")
CORNER = "ecdcb8"
LILY = ("7c9a6b", "9cb886", "fff3d8")


def thimble(p, c, r, h):
    """The turret's roof: hammered tin with rows of dimples."""
    n, m, dents = 72, 26, 18
    points, tones = [], []
    for j in range(m+1):
        t = j/m
        k = r*(1.06-.24*t) if t < .72 else r*.887*(1-((t-.72)/.28)**2.3)**.5
        for i in range(n):
            a = 2*pi*i/n
            row = t*9
            dent = max(0, cos(a*dents/2+(int(row) % 2)*pi/2)**2-.35)*max(0, sin(pi*(row % 1)))*(.1 < t < .97)
            q = max(.02, k-.085*r*dent)
            points.append((c[0]+q*cos(a), c[1]+q*sin(a), c[2]+h*(t if t < .72 else .72+.28*(t-.72)/.28)))
            tones.append(tuple(mix(mix("9a97ab", "e6e2ea", .35+.65*t), "5c5670", dent*.85)))
    faces = [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(m) for i in range(n)]
    p.use("steel").add(points, faces, tones, True, 0)
    p.use("gold").ring(c, r*1.07, .07, "e0a53a", 28, None, 7)
    p.ring((c[0], c[1], c[2]+.2), r*1.05, .035, "e0a53a", 28, None, 6)


def needle(p, c, h):
    """The spire, with the thread still in its eye."""
    x, y, z = c
    p.use("steel").lathe(c, [(.075, 0), (.07, h*.62), (.055, h*.66)], "d9d6e2", 8)
    p.use("steel").path([(x+sin(a)*.1, y, z+h*.8-cos(a)*h*.15) for a in np.linspace(0, 2*pi, 13)], .035, "d9d6e2", 6)
    p.lathe((x, y, z+h*.94), [(.05, 0), (.01, h*.08)], "d9d6e2", 8)
    n = 16
    tail = [V((x+.02+t*.95, y-.04-.12*sin(t*5), z+h*.8-.22*sin(t*8)*(1-t*.3)-t*.45)) for t in np.linspace(0, 1, n)]
    p.use("cloth", lambda q: min(1, (q[0]-x)/.8) if q[0] > x else 0).path(tail, .028, "e32543", 5)


def spool(p, x, y, z0, z1):
    """The chimney: a reel of thread nobody will ever use up."""
    h = z1-z0
    p.use("wood").lathe((x, y, z0-1), [(.3, 0), (.3, 1)], "b87843", 14)
    p.use("wood").lathe((x, y, z0), [(.36, 0), (.54, .05), (.54, .14), (.33, .24)], "d6934e", 18)
    n = 13
    wound = []
    for i in range(n):
        for k in (0, .5):
            wound.append(((.36 if k else .42)+.05*sin(pi*(i+.5)/n), .2+(h-.42)*(i+k)/n))
    p.use("cloth").lathe((x, y, z0), wound, "2f8577", 18)
    p.use("wood").lathe((x, y, z1-.24), [(.33, 0), (.54, .1), (.54, .19), (.4, .24), (.2, .24), (.19, .1), (.01, .1)], "d6934e", 18)
    p.use("cloth", lambda q: .6*min(1, max(0, z0+.5-q[2]))).path([(x-.42, y-.15, z0+.75), (x-.52, y-.2, z0+.35), (x-.66, y-.28, z0-.05), (x-.95, y-.2, z0-.22), (x-1.2, y-.36, z0-.4)], .025, "2f8577", 5)


def tape(p, c, r, z0, z1, turns, a0):
    """The measuring tape round the turret: he had to know."""
    n = round(turns*22)
    q = []
    for i in range(n+1):
        a, z = a0+turns*2*pi*i/n, z0+(z1-z0)*i/n
        q += [(c[0]+cos(a)*r, c[1]+sin(a)*r, z-.13), (c[0]+cos(a)*r, c[1]+sin(a)*r, z+.13)]
    p.use("cloth").add(q, [(i*2, i*2+2, i*2+3, i*2+1) for i in range(n)], "f7e08e", True, 0)
    for i in range(1, n*2):
        a, z = a0+turns*pi*i/n, z0+(z1-z0)*i/(2*n)
        long = .15 if i % 5 == 0 else .08
        with placed(p, a+pi/2, (c[0], c[1], z)):
            cutout(p, [(-.014, .125-long), (.014, .125-long), (.014, .125), (-.014, .125)], -r-.012, "3a2440", "cloth")


def turret(p, x, y, r, top):
    """Round, slim, and dressed for the occasion."""
    c = (x, y)
    n, m = 28, 15
    q, tones = [], []
    for j in range(m+1):
        z = top*j/m
        for i in range(n):
            a = 2*pi*i/n
            k = r*(1.05-.05*min(1, z/1.2))+.012*sin(a*5+z*2)
            q.append((x+k*cos(a), y+k*sin(a), z))
            tones.append(tuple(mix(ROSE[1], "f9c9b6", z/top+wobble(.07))))
    p.use("plaster").add(q, [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(m) for i in range(n)], tones, True, 0)
    for j in range(3):
        for i in range(18):
            with placed(p, (i+.5*(j % 2))*2*pi/18, (x, y, 0)):
                if j < 2 or i % 3:
                    cobble(p, 0, -r*1.02, .15+j*.27, .37, .28, .12, pick(("d8ccb8", "cbb394", "e3d3b4")))
    for z, k in ((2.7, .07), (top-.08, .11)):
        p.use("stone").lathe((x, y, z), [(r, -.1), (r+k, -.05), (r+k+.03, .06), (r, .1)], CORNER, 28)
    for a, z in ((0, 1.65), (-pi/2, 1.65), (0, 4.55), (-pi/2, 4.55), (-pi/4, 4.55)):
        with placed(p, a, (x, y, 0)):
            window(p, 0, -r+.05, z, .5, 1.0, box=False, shutters=False, frame=("b98f5a", CORNER))
    tape(p, c, r+.035, 2.95, 5.75, 1.25, -pi*.95)
    thimble(p, (x, y, top), r*1.05, 1.75)
    needle(p, (x, y, top+1.7), 1.35)


def stepped(p, f, roof):
    """A crow-stepped gable, each step under its own slab."""
    steps = 6
    wide = [W+.02-i*(W-.42)/(steps-1) for i in range(steps)]
    tops = [roof.height(wide[i+1] if i < steps-1 else 0, 0)+(.3 if i < steps-1 else .62) for i in range(steps)]
    z = EAVE-.02
    for i, (w, top) in enumerate(zip(wide, tops)):
        tone = mix(ROSE[0], "fbd3c2", i/steps)
        p.use("plaster").box((0, f+.19, (z+top)/2), (2*w-.02, .3, top-z), [tuple(tone)]*8)
        wall(p, w-.01, f, z, top, tuple(mix(ROSE[0], "fbd3c2", (i+1)/steps)), tuple(tone), 90+i, .34, .012)
        inner = wide[i+1] if i < steps-1 else 0
        for s in ((-1, 1) if inner else (0,)):
            c = s*(w+inner)/2
            p.use("stone").box((c, f+.16, top+.045), (w-inner+.13 if inner else 2*w+.16, .52, .12), CORNER, (0, wobble(.015), wobble(.015)), .03)
        z = top
    p.use("gloss").ball((0, f+.16, tops[-1]+.24), .15, "e32543", 10)
    for k in range(3):  # A pincushion at the very top.
        a = k*2.1
        p.use("steel").rod((0, f+.16, tops[-1]+.3), (cos(a)*.16, f+.16-.1, tops[-1]+.5+.04*k), .012, "d9d6e2", 4)
        p.use("gloss").ball((cos(a)*.16, f+.06, tops[-1]+.5+.04*k), .035, ("fff3d8", "2f8577", "f4c866")[k], 6)


def button(p, x, y, z, r, color):
    """A window that never was: sewn on with four stitches."""
    with placed(p, (pi/2, 0, 0), (x, y, z)):
        p.use("enamel").lathe((0, 0, 0), [(r*.98, 0), (r, r*.12), (r*.9, r*.2), (r*.78, r*.13), (.01, r*.12)], color, 22)
        for a in angles(4):
            p.use("gloss").lathe((cos(a+pi/4)*r*.28, sin(a+pi/4)*r*.28, r*.12), [(r*.11, 0), (r*.11, .008), (.005, .009)], "5a2a3a", 8)
        for s in (-1, 1):
            p.use("cloth").path([(-r*.2, -s*r*.2, r*.13), (0, 0, r*.24), (r*.2, s*r*.2, r*.13)], r*.06, "e32543", 5)


def stitches(p, line, y, size=.13, color="e32543"):
    """A crack in the plaster, sewn up properly."""
    n = len(line)
    p.use("plaster").path([(x, y, z) for x, z in line], [.004]+[.022]*(n-2)+[.004], "7a4a44", 4)
    for (a, b), (c, d) in zip(line, line[1:]):
        for t in (.25, .75):
            x, z = a+(c-a)*t, b+(d-b)*t
            across = V((d-b, 0, a-c)).normalized()*size
            m = V((x, y-.03, z))
            p.use("cloth").path([m-across+V((0, .02, wobble(.03))), m, m+across+V((0, .02, wobble(.03)))], .017, color, 5)


def dressform(p, x, y, z, s=1.):
    """Today's fitting: cherry red with white dots."""
    p.use("wood").rod((x, y, z), (x, y, z+.5*s), .025*s, BEAM_LIT, 6)
    p.use("cloth").lathe((x, y, z+.28*s), [(.36*s, 0), (.33*s, .06*s), (.2*s, .32*s), (.13*s, .48*s), (.19*s, .68*s), (.17*s, .8*s), (.07*s, .86*s)], "e32543", 14)
    p.lathe((x, y, z+1.12*s), [(.06*s, 0), (.055*s, .08*s)], "f2dcb2", 8)
    p.use("wood").ball((x, y, z+1.24*s), .05*s, "c98546", 7)
    p.use("cloth").ring((x, y, z+.77*s), .135*s, .022*s, "fff3d8", 14, None, 5)
    for j in range(3):
        for i in range(9):
            a = (i+.5*(j % 2))*2*pi/9
            r = (.335, .265, .2)[j]*s
            p.ball((x+cos(a)*r, y+sin(a)*r, z+(.35, .47, .6)[j]*s), .022*s, "fff3d8", 5)


def bay(p, x, f):
    """The fitting room hangs over the street."""
    z0, z1, out, a, b = 3.12, 4.78, .82, .98, .6
    plan = lambda k, z, y=0.: [(x-a*k, f+.02, z), (x-b*k, f-out*k-y, z), (x+b*k, f-out*k-y, z), (x+a*k, f+.02, z)]
    loft(p.use("plaster"), [plan(.25, z0-.62), plan(.7, z0-.38), plan(1.02, z0-.1), plan(1.02, z0)], lambda i, j: mix(CORNER, "d8c09a", .2*i+wobble(.1)), mix(CORNER, CORNER, 0))
    loft(p.use("plaster"), [plan(1, z0), plan(1, z0+.42)], lambda i, j: mix(ROSE[0], "f9c9b6", .5+wobble(.2)), mix(ROSE[0], ROSE[0], 0))
    p.use("glow").box((x, f-.03, (z0+z1)/2+.2), (1.7, .04, z1-z0-.4), "f0bd78")
    posts = plan(1, 0)
    for q in posts:
        hewn(p, (q[0], q[1]-.02, z0+.4), (q[0], q[1]-.02, z1), .1, .1, WHITEWASH, .3)
    for h in (z0+.44, z1-.03, z1-.42):
        for u, v in zip(posts, posts[1:]):
            hewn(p, (u[0], u[1]-.02, h), (v[0], v[1]-.02, h), .07 if h != z1-.42 else .04, .09, WHITEWASH, .2)
    hewn(p, (x, f-out-.02, z1-.42), (x, f-out-.02, z1), .04, .05, WHITEWASH, .2)
    dressform(p, x, f-.42, z0+.12, 1.12)
    courses = 5
    for i in range(courses):  # A tiled hood.
        k0, k1 = 1.24*(1-i/courses*.93), 1.24*(1-(i+1)/courses*.93)
        low, high = z1+i*.17, z1+(i+1)*.17+.04
        loft(p.use("tile"), [plan(k0, low), plan(k0*.99, low+.06), plan(k1, high)], lambda r, j: mix(TILES[(i+j) % 7], "ffcf9a", .12*r+wobble(.08)))
    p.use("gold").ball((x, f-.1, z1+.95), .08, "e0a53a", 8)


def scissors(p, c, s, turn):
    """The sign: open, sharp, and as long as a leg."""
    with placed(p, turn, c):
        for k in (-1, 1):
            with placed(p, (0, k*.27, 0)):
                y = k*.025
                cutout(p, [(-.075*s, .02), (.075*s, .02), (.07*s, -.35*s), (0, -.82*s)], y+.02, "d9d6e2", "steel", .04, "8d8796")
                p.use("enamel").path([(0, y, .0), (-k*.05*s, y, .16*s)], .045*s, "e32543", 7)
                p.use("enamel").ring((-k*.1*s, y, .34*s), .155*s, .045*s, "e32543", 16, (pi/2, 0, 0), 7)
        p.use("gold").ball((0, -.05, 0), (.06*s, .05, .06*s), "e0a53a", 8)


def clothes(p, a, b, sag, kinds):
    """The washing line. a, b: ends in the plane of the wall."""
    a, b = V(a), V(b)
    line = lambda t: a+(b-a)*t-V((0, 0, sag*4*t*(1-t)))
    p.use("cloth").path([line(i/14) for i in range(15)], .012, "f6e7c4", 4)
    shapes = {"hemd": [(-.16, 0), (-.34, -.12), (-.27, -.24), (-.17, -.17), (-.18, -.56), (.18, -.56), (.17, -.17), (.27, -.24), (.34, -.12), (.16, 0), (.05, -.06), (-.05, -.06)],
              "hose": [(-.18, 0), (-.2, -.62), (-.05, -.62), (0, -.22), (.05, -.62), (.2, -.62), (.18, 0)],
              "socke": [(-.06, 0), (-.06, -.24), (-.02, -.34), (.13, -.34), (.13, -.24), (.06, -.2), (.06, 0)],
              "kleid": [(-.1, 0), (-.13, -.22), (-.3, -.66), (.3, -.66), (.13, -.22), (.1, 0)],
              "decke": [(-.42, 0), (-.43, -.58), (-.2, -.62), (0, -.59), (.22, -.62), (.43, -.58), (.42, 0)]}
    for i, (kind, color) in enumerate(kinds):
        c = line((i+.5)/len(kinds))
        loose = lambda q: .12+.8*min(1, max(0, (c.z-q[2])/.6))
        cutout(p, [(c.x+x, c.z+z) for x, z in shapes[kind]], c.y, color, "cloth", 0, None, loose)
        if kind in ("kleid", "decke"):
            for k in range(5):
                x, z = ((k % 3)-1)*.13, -.3-.14*(k//3)
                cutout(p, disc(c.x+x+(k//3)*.065, c.z+z, .032, 6), c.y-.008, "fff3d8", "cloth", 0, None, loose)
        for s in (-1, 1):
            p.use("wood").box((c.x+s*shapes[kind][-1][0]*.8, c.y-.01, c.z), (.025, .035, .09), "e3b577")


def bolts(p, x, y, z, i):
    """A roll of cloth lying on the shelf, and one standing for every third."""
    color = CLOTHS[i % len(CLOTHS)]
    if i % 3 == 2:
        p.use("cloth").rod((x, y, z), (x+wobble(.03), y+.05, z+.42), .075, color, 9)
        return
    for k in range(2):
        p.use("cloth").rod((x-.01, y+.14, z+.08+k*.15), (x-.01, y-.16, z+.08+k*.15), .078, CLOTHS[(i+k*2) % len(CLOTHS)], 9)


def quilt(p, roof, down, y, n=4, size=.42):
    """Where the hail came through: a patch of the best remnants, sewn to the tiles."""
    spot = lambda i, j: roof.on(-1, down+i*size+.05*sin(j*2.), y+j*size+.06*sin(i*1.7), .17+.025*sin(i*2+j))
    for i in range(n):
        for j in range(n):
            q = [spot(i+a/2, j+b/2) for a in range(3) for b in range(3)]
            p.use("cloth").add(q, [(a*3+b, a*3+b+1, a*3+b+4, a*3+b+3) for a in range(2) for b in range(2)], CLOTHS[(i*2+j*3+i*j) % 6], True, 0)
    for k in range(4*n):
        i, j = ((k+.5)/2 % n, (k//(2*n))*n) if k < 4*n else (0, 0)
        for u, v, du, dv in ((i, j, 0, .3), (j, i, .3, 0)):
            p.use("cloth").path([spot(u-du, v-dv)+V((0, 0, .02)), spot(u, v)+V((0, 0, .06)), spot(u+du, v+dv)+V((0, 0, .02))], .024, "fff3d8", 4)


def hausrosa():
    reseed(63)
    p = Clay("Hausrosa")
    peak = 7.55
    roof = Roof(W, -D+.3, D-.3, EAVE, peak, .36, .16)
    look = dict(paint=LILY, frame=("b98f5a", CORNER), blooms=("fff3d8", "ff9fb0", "e32543"))
    for idx, width, f in facades(p, W, D):
        wall(p, width-.02, f, 0, 2.75, ROSE[0], ROSE[1], 50+idx, .34, .02)
        wall(p, width-.02, f, 2.7, EAVE+.04, "f9c9b6", ROSE[0], 54+idx, .34, .02)
        footing(p, width, f+.02, (.6, 2.6) if idx == 0 else (0, 0), 2, ("d8ccb8", "cbb394", "e3d3b4"))
        for z, h in ((2.74, .16), (EAVE-.02, .18)):
            p.use("stone").box((0, f-.03, z), (2*width+.14, .2, h), CORNER, None, .04)
        quoins(p, width, f-.02, .55, 2.64, CORNER)
        quoins(p, width, f-.02, 2.84, EAVE-.13, CORNER)
        low, high = [], []
        if idx == 0:
            high = [(2.05, 3.98, .86, 1.12)]
            low = [(-.35, 1.6, 1.25, 1.2)]
            door(p, 1.6, f, ("7c9a6b", "8aa878", "6c8a5c"), ("fff3d8", "ff9fb0", "ffd0d6"), "e3d3b4")
            bay(p, 0, f)
            for i, x in enumerate((-.85, -.62, -.38, -.1, .14)):  # Remnants on offer.
                hewn(p, (x, f-.2, .82), (x+wobble(.04), f-.12, 1.4+.12*(i % 2)), .02)
                p.use("cloth").rod((x, f-.24, .92), (x+wobble(.05), f-.14, 1.55+.14*(i % 2)), .085, CLOTHS[i], 10)
            hang = bracket(p, .66, f, 2.95, .92)
            p.use("steel").rod(hang, hang-V((0, 0, .16)), .014, IRON, 5)
            scissors(p, hang-V((0, 0, .62)), .82, .45)
            clothes(p, (-1.75, f-.42, 3.98), (-.95, f-.42, 3.95), .06, (("socke", "e32543"), ("socke", "fff3d8"), ("socke", "2f8577")))
            stitches(p, [(-1.25, 4.98), (-1.42, 4.72), (-1.2, 4.5), (-1.4, 4.24)], f-.02)
        elif idx == 2:
            high = [(x, 3.98, .86, 1.12) for x in (-2.1, 0, 2.1)]
            low = [(x, 1.6, .86, 1.12) for x in (-2.0, 2.0)]
            stitches(p, [(-.7, 2.6), (-.45, 2.2), (-.62, 1.8), (-.3, 1.45), (-.42, 1.05)], f-.02)
            for s in (-1, 1):
                hewn(p, (s*2.85, f, 3.05), (s*2.85, f-.5, 3.05), .07, .07)
            clothes(p, (-2.85, f-.46, 3.08), (2.85, f-.46, 3.08), .2,
                    (("hemd", "fff3d8"), ("hose", "4c78a8"), ("socke", "e32543"), ("kleid", "ef8a8f"), ("decke", "e32543"), ("hemd", "f4c866"), ("socke", "2f8577"), ("hose", "a8622f")))
        else:
            low = [(s*1.45, 1.6, .86, 1.12) for s in (-1, 1)]
            high = [(s*1.45, 3.98, .86, 1.12) for s in (-1, 1)]
            button(p, 0, f, 4.1, .3, ("2f8577", "f4c866")[idx == 1])
        for q in high:
            window(p, q[0], f, *q[1:], **look)
        for q in low:
            window(p, q[0], f, *q[1:], box=False, shutters=idx > 0, **look)
        if idx == 1:
            ivy(p, -width+.05, f, 120)
        lined(p, idx, width, f-.04, low, high,
              lambda p: [shelf(p, 0, z, 1.5, bolts, 6) for z in (.8, 1.55)] if idx else None,
              lambda p: [shelf(p, 0, 3.7, 1.3, bolts, 5)] if idx % 2 else None)
    for s in (-1, 1):
        p.section("D_GiebelS" if s == 1 else "D_GiebelN")
        with placed(p, 0 if s == 1 else pi):
            stepped(p, -D, roof)
            button(p, 0, -D, 6.5, .52, "fff3d8")
            for k in (-1, 1):
                window(p, k*1.25, -D, 5.95, .5, .7, False, False, frame=look["frame"])
    p.section("Roof")
    tiled(p, roof, 9, 14, .06, TILES+("d98070", "e29a86", "c96a5c"))
    quilt(p, roof, 1.0, .1)
    p.section("D_Kamin")
    spool(p, 1.55, .75, 6.62, 8.2)
    # Its own piece, so that it can topple in one go. Roof pieces collide as a hull, not as a box.
    p.section("D_GiebelTurm")
    turret(p, -2.68, -2.3, .97, 6.25)
    finish(p, EAVE, peak, .1)


# --- the market ------------------------------------------------------------

def cherry(p, x, y, z):
    p.use("gloss").ball((x, y, z), .075+wobble(.008), pick(("e32543", "c4163a", "f03a52")), 8, shade=.4)
    if rng.random() < .45:
        p.use("leaf").rod((x, y, z+.06), (x+wobble(.05), y+wobble(.04), z+.2), .009, "6f9a3c", 4)


def fruit(size, colors, stalk=False):
    def grow(p, x, y, z):
        r = size*(1+wobble(.1))
        p.use("gloss").ball((x, y, z), (r, r, r*.95), pick(colors), 8, (wobble(.4), wobble(.4), 0), shade=.35)
        if stalk:
            p.use("gloss").ball((x, y, z+r*.75), (r*.55, r*.55, r*.7), pick(colors), 7)
            p.use("wood").rod((x, y, z+r*1.2), (x+.02, y, z+r*1.7), .009, BEAM, 4)
    return grow


def mouse(p, c, turn, s=1.):
    """Sits in for the missing weight."""
    with placed(p, turn, c):
        body = join(.04*s, ell((0, .02*s, .085*s), (.075*s, .085*s, .09*s)), ell((0, -.045*s, .18*s), (.055*s, .065*s, .05*s)), ell((0, -.105*s, .17*s), (.02*s, .03*s, .018*s)))
        p.clay(body, lambda q, n: mix("c9a07a", "fff0dc", (q[:, 1] < -.04*s)*(q[:, 2] < .15*s)*.9), 420, .011*s, "fur")
        for k in (-1, 1):
            p.use("skin").ball((k*.05*s, -.02*s, .235*s), (.038*s, .012*s, .04*s), "e8a39a", 8)
            p.use("gloss").ball((k*.028*s, -.092*s, .195*s), .0115*s, "24162e", 6)
        p.use("gloss").ball((0, -.135*s, .172*s), .0095*s, "d9566e", 6)
        p.use("skin").path([(0, .09*s, .03*s), (.08*s, .13*s, .02*s), (.16*s, .08*s, .02*s), (.19*s, 0, .05*s)], [.012*s, .01*s, .007*s, .004*s], "e8a39a", 5)


def scales(p, x, y, z):
    """Cherries against mouse. The mouse is winning."""
    p.use("gold").lathe((x, y, z), [(.15, 0), (.15, .03), (.05, .06), (.025, .12), (.022, .62), (.04, .64), (.01, .7)], "e0a53a", 12)
    arm = [V((x+s*.34, y, z+.6-s*.09)) for s in (-1, 1)]
    p.path([arm[0], (x, y, z+.63), arm[1]], .018, "e0a53a", 6)
    for s, a in zip((-1, 1), arm):
        pan = a-V((0, 0, .32))
        for k in angles(3):
            p.use("steel").rod(a, pan+V((cos(k)*.16, sin(k)*.16, .03)), .005, "c57a34", 3)
        p.use("gold").lathe(pan, [(.02, -.03), (.12, -.015), (.18, .03), (.165, .03), (.02, -.01)], "f0b94a", 12)
        if s > 0:
            mouse(p, pan, .5, 1.1)
        else:
            for k in angles(4):
                cherry(p, pan.x+cos(k)*.07, y+sin(k)*.07, pan.z+.06)


def markt():
    reseed(21)
    p = Clay("Markt")
    X, Y = 1.537, .749
    for s in (-1, 1):
        for t in (-1, 1):
            p.section("S_"+("N" if t > 0 else "S")+("E" if s > 0 else "W"))
            hewn(p, (s*X, t*Y, 0), (s*(X+.01), t*Y, 2.36), .13, .13, ("a8622f", "d6934e"))
            hewn(p, (s*X, t*Y, 1.9), (s*(X-.5), t*Y, 2.3), .08, .08, ("a8622f", "d6934e"))
            p.use("stone").box((s*X, t*Y, .09), (.27, .25, .18), pick(STONES), (0, 0, wobble(.1)), .05)
            if t < 0:  # Ribbons round the front posts.
                for i in range(6):
                    p.use("cloth").ring((s*X, t*Y, 1.12+i*.17), .1, .018, ("e32543", "fff3d8")[i % 2], 8, (.35, 0, 0), 4)
    p.section("Roof")
    for t in (-1, 1):
        hewn(p, (-X-.22, t*Y, 2.36), (X+.22, t*Y, 2.36), .11, .13, ("a8622f", "d6934e"))
    for s in (-1, 1):
        hewn(p, (s*X, -Y-.1, 2.38), (s*X, Y+.1, 2.38), .1, .1, ("a8622f", "d6934e"))
        hewn(p, (s*X, 0, 2.38), (s*X, 0, 3.0), .1, .1, ("a8622f", "d6934e"))
        for t in (-1, 1):
            hewn(p, (s*X, 0, 2.94), (s*X, t*.98, 2.24), .06, .06, ("a8622f", "d6934e"))
        p.use("gold").ball((s*1.97, 0, 3.06), .085, "e0a53a", 10)
    hewn(p, (-1.95, 0, 3.05), (1.95, 0, 3.05), .09, .09, ("a8622f", "d6934e"))
    awning(p, -1.86, 1.86, (0, 3.12), (-1.13, 2.36), 13, ("e32543", "fff3d8"), .1, .2, .42, (.85, .5, .17, "2f8577"))
    awning(p, -1.86, 1.86, (0, 3.12), (1.13, 2.36), 13, ("e32543", "fff3d8"), .1, .2, .42)
    garland(p, (-X, -Y-.12, 2.2), (0, -Y-.16, 2.24), .13, ("f4c866", "2f8577", "fff3d8", "ef8a8f"), .13, .19)
    garland(p, (0, -Y-.16, 2.24), (X, -Y-.12, 2.2), .13, ("f4c866", "2f8577", "fff3d8", "ef8a8f"), .13, .19)
    p.section("Counter")
    top = .86
    for i in range(4):
        plank(p, (0, -.78+i*.4, top), (3.42+wobble(.08), .385, .07), pick(("c98546", "d99a58", "b87843")), wobble(.006), .015)
    for t in (-1, 1):
        hewn(p, (-1.62, t*.72, .74), (1.62, t*.72, .74), .11, .14, (BEAM, BEAM_LIT))
    n = 15
    for i in range(n):
        x = -1.6+3.2*(i+.5)/n
        plank(p, (x, -.76, .4), (3.2/n-.012, .05, .68), mix("c67c3c", "e3a35c", rng.random()), wobble(.012), .012)
    for x in (-1.1, 1.1):  # Carved hearts, and the sign between them.
        heart(p, x, -.788, .42, .15, BEAM_DARK)
    cutout(p, [(-.5, .14), (.5, .16), (.54, .66), (.2, .72), (0, .76), (-.2, .71), (-.53, .68)], -.79, "fff3d8", "wood", .05, "d6934e")
    for s in (-1, 1):
        cutout(p, disc(s*.13, .36, .125, 18), -.843, ("e32543", "c4163a")[s > 0], "gloss", .03)
        p.use("leaf").path([(s*.13, -.86, .46), (s*.08, -.86, .58), (.01, -.86, .66)], .013, "5d8f35", 4)
    cutout(p, [(.01, .66), (.14, .7), (.29, .62), (.13, .58)], -.85, "6aa83c", "leaf", .012)
    apple = fruit(.098, ("f2c14b", "e98a3a", "dc5a3c", "f4d06a"))
    pear = fruit(.095, ("b9c94f", "d6cf5e", "a6bb45"), True)
    berry = fruit(.062, ("e32543", "f0485c"))
    for i, (x, w, what, count) in enumerate(((-1.24, .74, cherry, 30), (-.45, .76, apple, 18), (1.26, .64, pear, 12))):
        with placed(p, (.24, 0, 0), (x, -.42, top+.13)):  # Tilted towards the customers.
            crate(p, 0, 0, 0, w, .62, .2)
            heap(p, 0, 0, .13, w-.16, .5, what, count)
    plank(p, (-.27, -.06, top+.1), (2.7, .1, .16), "a8622f")
    scales(p, .42, -.42, top+.035)
    # Jam at the back, a straw basket of strawberries beside it.
    plank(p, (0, .55, 1.36), (3.0, .3, .06), "b87843", wobble(.006), .015)
    for x in (-1.3, 0, 1.3):
        hewn(p, (x, .55, top), (x, .57, 1.34), .08, .08)
    for i in range(9):
        x = -1.3+i*.29+wobble(.03)
        k = .1+wobble(.012)
        p.use("gloss").lathe((x, .54, 1.39), [(k*.85, 0), (k, .03), (k, .17), (k*.75, .21)], ("a8142f", "e8a02c", "c4163a", "b5541e")[i % 4], 9)
        p.use("cloth").lathe((x, .54, 1.59), [(k*1.25, -.03), (k*.85, .02), (.02, .045)], CLOTHS[i*2 % 6], 9)
        cutout(p, [(x-.05, 1.44), (x+.05, 1.44), (x+.05, 1.53), (x-.05, 1.53)], .54-k-.004, "fff3d8", "cloth")
    p.use("straw").lathe((.95, .3, top+.035), [(.15, 0), (.23, .2), (.25, .2), (.2, .06)], "d9a857", 12)
    p.path([(.95+cos(a)*.23, .3, top+.22+sin(a)*.26) for a in np.linspace(0, pi, 8)], .018, "b9812f", 5)
    heap(p, .95, .3, top+.17, .3, .3, berry, 14)
    p.points = [V((q.x+.03*sin(q.z*1.3)*(q.z > 0), q.y, q.z+.025*sin(q.x*1.7+.5)*min(1, q.z))) for q in p.points]
    bake([p], reach=.7, rays=40, strength=.8, tint=(.34, .17, .3))
