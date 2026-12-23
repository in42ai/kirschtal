"""The honey bear and the old trout nobody has ever landed."""

from math import cos, sin

import numpy as np

from clay import Clay, bake, cut, ell, half, join, mirrored, mix, noise, tube
from forms import V
from woodland import NOSE, coat, dab, eye, finish, flow, flower, lids, patch, spot, tufts


SIDES = ((-1, "L"), (1, "R"))
FUR, FUR_DEEP, FUR_LIT = "a35a2e", "6b3426", "cf8545"
OAT = "f6c98c"
HONEY = "ffab14"


def baer():
    """Broad, slow and full of honey."""
    paint = coat(FUR, "8f4a29", "c98650", .55, 1.5)
    body = Clay("Koerper", (0, .1, .93))
    trunk = join(.3, ell((0, .62, .93), (.52, .5, .5)), ell((0, .1, .88), (.54, .56, .5)), ell((0, -.36, 1.02), (.47, .4, .5)), ell((0, -.3, 1.33), (.27, .3, .22)))
    trunk = trunk.shift(lambda p: .013*noise(p, 9, 2)+.005*noise(p, 26, 3))
    body.clay(trunk, paint, 1900, .034, "fur", .06, grain=flow((0, -2, 1.6)))
    mane = tufts(.09, *[[(x, -.42, 1.38-abs(x)*.5, .19), (x*1.5, -.14, 1.47-abs(x)*.8, .11), (x*1.8+.03, .12, 1.45-abs(x)*.9, .012)] for x in (-.21, -.07, .08, .22)])
    body.clay(mane, lambda p, n: mix(paint(p, n), FUR_LIT, (p[:, 1]+.15)*.9+.2*noise(p, 12, 4)), 300, .03, "fur", .07)
    # A crescent of pale fur, stuck together with honey.
    for s, _ in SIDES:
        body.clay(tube([(0, -.78, .74, .055), (s*.17, -.78, .79, .085), (s*.29, -.69, .87, .07), (s*.35, -.6, .95, .015)], 6), OAT, 260, .025, "fur", .05)
    body.clay(join(.05, ell((.1, -.86, .77), (.08, .04, .05)), tube([(.09, -.87, .75, .035), (.09, -.88, .66, .024), (.09, -.875, .62, .032)], 4)), HONEY, 200, .015, "gloss", 0, .2)
    tail = Clay("Schwanz", (0, 1.06, 1.05))
    tail.clay(ell((0, 1.13, 1.08), (.13, .12, .13)).shift(lambda p: .014*noise(p, 30, 1)), FUR_LIT, 170, .02, "fur", .06)
    # One bee did not let go. She has fallen asleep on his back.
    bee = V((.2, .5, 1.43))
    body.use("fur")
    for i, (y, r) in enumerate(((-.05, .042), (-.012, .054), (.03, .052), (.068, .038))):
        body.ball(bee+V((0, y, .035)), (r, .032, r), "3b2620" if i % 2 else "ffc02e", 10)
    body.use("gloss").ball(bee+V((0, -.09, .035)), .034, "3b2620", 10)
    for s, _ in SIDES:
        body.use("enamel").ball(bee+V((s*.055, .03, .085)), (.05, .034, .007), "eaf4ff", 10, (0, s*-.5, s*.5))
        body.use("gloss").path([bee+V((s*.012, -.11, .055)), bee+V((s*.03, -.135, .085))], [.005, .008], "3b2620", 4)

    # --- head: wide as a door, soft as a cushion
    head = Clay("Kopf", (0, -.6, 1.16))
    skull = join(.17, ell((0, -.8, 1.24), (.46, .38, .4)), ell((-.26, -.93, 1.09), (.25, .25, .22)), ell((.26, -.93, 1.09), (.25, .25, .22)))
    whisk = [tube([(s*.38, -.86, 1.2-.1*i, .12), (s*.49, -.76, 1.16-.12*i, .075), (s*(.56-.03*i), -.65, 1.15-.14*i, .01)], 4) for s, _ in SIDES for i in range(3)]
    shape = join(.06, skull, *whisk)

    def face(p, n):
        c = mix("a9602f", FUR_DEEP, (p[:, 2]-1.35)/.4+.3*noise(p, 9, 6))
        c = mix(c, FUR_LIT, spot(p, (0, -1.2, 1.3), (.14, .3, .3), .8))
        for s in (-1, 1):
            c = mix(c, FUR_LIT, spot(p, (s*.36, -1.08, 1.08), (.25, .25, .2), .6))
        return c
    head.clay(shape, face, 1750, .024, "fur", .05, grain=flow((0, -1.4, 1.1)))
    snout = join(.09, ell((0, -1.2, 1.1), (.215, .2, .15)), ell((-.1, -1.3, 1.065), (.125, .11, .1)), ell((.1, -1.3, 1.065), (.125, .11, .1)))
    snout = cut(snout, half((0, -1.2, 1.005), (0, -.12, 1)), .03)
    head.clay(snout, lambda p, n: mix(OAT, "ffe3b4", .5+.6*n[:, 2]+.2*noise(p, 16, 2)), 620, .017, "fur", .05, grain=flow((0, -1.5, 1.2)))
    head.clay(join(.04, ell((-.045, -1.4, 1.2), (.072, .055, .055)), ell((.045, -1.4, 1.2), (.072, .055, .055)), ell((0, -1.41, 1.165), (.045, .045, .045))), NOSE, 240, .013, "gloss", 0, .1)
    head.use("skin").path([(0, -1.435, 1.14), (0, -1.43, 1.08), (0, -1.4, 1.03)], .01, FUR_DEEP, 5)
    look = Clay("Blick", (0, -1.105, 1.345), head)
    for s, side in SIDES:
        eye(head, look, s, (s*.182, -1.105, 1.345), .093, (.16, -1, -.06), ("4a2210", "b9682a"), .78, .5)
        dab(head, shape, (0, -.85, 1.15), (s*.72, -.72, .0), (.085, .06), "e88a5c", "skin", 16, .006, 0)
        brow = shape.on((0, -.8, 1.24), [(s*.16, -.6, .52-.05*(s > 0)), (s*.36, -.6, .62), (s*.56, -.5, .5)])
        head.clay(tube([(*brow[0], .024), (*brow[1], .042), (*brow[2], .014)], 5), FUR_DEEP, 130, .017, "fur", .03)
        ear = Clay("Ohr"+side, (s*.31, -.72, 1.53), head)
        c = np.array((s*.385, -.72, 1.63))
        hollow = ell(c+(s*.01, -.12, -.01), (.095, .1, .095))
        ear.clay(cut(ell(c, (.165, .1, .165)).shift(lambda p: .008*noise(p, 26, 5)), hollow, .04),
                 lambda p, n, h=hollow: mix(FUR_DEEP, "e39a7c", np.clip(.6-h(p)*32, 0, 1)), 420, .019, "fur", .05)
    # Lids at half mast.
    lids(head, (.182, -1.105, 1.345), .093, .33, "8a4727", tilt=.18)

    jaw = Clay("Kiefer", (0, -.98, 1.0), head)
    chin = join(.05, ell((0, -1.17, .96), (.16, .19, .085)), ell((0, -1.02, .97), (.2, .14, .1)))
    jaw.clay(chin, lambda p, n: mix(mix(OAT, "ffe3b4", -n[:, 1]), "7c2334", (n[:, 2]-.72)*6), 330, .017, "fur", .04)
    tongue = tube([(.02, -1.15, 1.025, .06), (.045, -1.31, 1.03, .062), (.075, -1.39, .985, .056), (.085, -1.4, .925, .04)], 6, ((0, .5, 1), .4))
    jaw.clay(tongue, "f0718a", 220, .014, "gloss", .06)
    # Honey, from the lip down to the chin.
    drip = patch(snout, join(.04, ell((-.13, -1.38, 1.06), (.1, .1, .05), (0, .3, 0)), ell((-.19, -1.32, 1.03), (.035, .1, .07)), ell((-.09, -1.39, 1.02), (.028, .08, .055))), .011)
    head.clay(drip, HONEY, 260, .013, "gloss", 0, .1)
    head.clay(tube([(-.195, -1.35, 1.02, .02), (-.2, -1.36, .95, .013), (-.2, -1.36, .9, .024)], 4), HONEY, 110, .011, "gloss", 0, .2)

    # --- the meadow he slept in still grows on his head
    sod = V((-.05, -.8, 1.63))
    head.clay(ell(sod, (.13, .12, .05)).shift(lambda p: .012*noise(p, 30, 8)), "6b4a2c", 120, .018, "cloth", .05)
    loose = lambda p: min(1, max(0, (p[2]-1.66)*3))
    for i in range(17):
        a, r = i*2.4, .1*(i/17)**.5
        foot = sod+V((r*cos(a), r*sin(a), .03))
        tip = foot+V((.1*cos(a)+.03*sin(i), .1*sin(a), .16+.07*sin(i*1.9)))
        head.use("leaf", loose)
        side = V((-sin(a), cos(a), 0))*.015
        mid = (foot+tip)/2+V((0, 0, .03))
        head.add([foot-side, foot+side, mid+side*.9, tip, mid-side*.9], [(0, 1, 2, 4), (4, 2, 3)], ["7dbb3f", "5f9a35", "a5cc4c"][i % 3], True, .4)
    for dx, dy, h, petal in ((.05, -.05, .2, "fffaf0"), (-.06, .02, .15, "ffd23c")):
        foot = sod+V((dx, dy, .02))
        head.use("leaf", loose).path([foot, foot+V((dx*.3, 0, h*.6)), foot+V((dx*.7, -.02, h))], .008, "5f9a35", 4)
        flower(head, foot+V((dx*.7, -.025, h)), (dx*2, -.8, .7), .058, petal, "ffb52e", loose, 7, "leaf")

    # --- legs: four tree trunks
    for pair, x, y in (("Vorder", -.33, -.36), ("Hinter", -.34, .6)):
        front = pair == "Vorder"
        leg = Clay(pair+"beinL", (x, y, .83))
        limb = join(.12, ell((x, y, .8), (.24, .29, .34) if front else (.25, .34, .34)), tube([(x, y, .62, .215), (x, y, .4, .195), (x, y, .23, .175)], 4))
        leg.clay(limb.shift(lambda p: .01*noise(p, 14, 7)), lambda p, n: mix(FUR_DEEP, paint(p, n*(1, 1, .3)), (p[:, 2]-.24)/.32+.3*noise(p, 13, 5)), 430, .027, "fur", .06, grain=(0, .1, -1))
        paw = Clay(pair+"pfoteL", (x, y, .235), leg)
        foot = join(.05, ell((x, y-.05, .125), (.2, .235, .125)), ell((x, y, .22), (.17, .17, .12)), *[ell((x+i*.095, y-.255+.03*abs(i), .085), (.062, .08, .078)) for i in (-1.5, -.5, .5, 1.5)])
        paw.clay(cut(foot, half((0, 0, .006), (0, 0, 1)), .015), lambda p, n: mix("4f2822", "7c4230", .3+.6*n[:, 2]), 330, .02, "fur", .06, .1)
        for i in (-1.5, -.5, .5, 1.5):
            toe = V((x+i*.098, y-.32+.03*abs(i), .09))
            paw.use("gloss").path([toe, toe+V((0, -.045, -.012)), toe+V((0, -.072, -.05))], [.021, .017, .003], "e9d3ae", 6)
        twin = mirrored(leg, pair+"beinR")
        mirrored(paw, pair+"pfoteR", twin)
    finish(.7)


# --- the trout ---------------------------------------------------------------

def fin(part, root, tip, thick, paint, ripple=.006, n=9):
    """A sail on rays. root and tip are curves of the same length, paint gets how far out and along."""
    roots, tips = np.array(root, float), np.array(tip, float)
    side = np.cross(tips[len(tips)//2]-roots[len(roots)//2], roots[-1]-roots[0])
    side /= np.linalg.norm(side)
    m = len(roots)
    points, tone = [], []
    for face in (1, -1):
        for j in range(n):
            t = j/(n-1)
            for i in range(m):
                ray = 1 if i % 2 == 0 else -.35
                off = side*(face*(thick*(1-t)**.8*(1+.5*ray)+.0015)+ripple*t*sin(i*1.9))
                bulge = 1-.1*(i % 2)*max(0, t-.6)/.4
                points.append(V(roots[i]+(tips[i]-roots[i])*t*bulge+off))
                tone.append(tuple(paint(t, i/(m-1), i % 2 == 0)))
    faces = []
    for k in (0, 1):
        for j in range(n-1):
            for i in range(m-1):
                a = k*n*m+j*m+i
                quad = (a, a+1, a+m+1, a+m)
                faces.append(quad if k else quad[::-1])
    edge = [i for i in range(m)]+[j*m+m-1 for j in range(1, n)]+[(n-1)*m+i for i in range(m-2, -1, -1)]+[j*m for j in range(n-2, 0, -1)]
    faces += [(a, b, b+n*m, a+n*m) for a, b in zip(edge, edge[1:]+edge[:1])]
    # Turn everything outwards, whichever way the curves ran.
    q = [points[i] for i in faces[0]]
    if (q[1]-q[0]).cross(q[2]-q[0]).dot(V(side)) < 0:
        faces = [f[::-1] for f in faces]
    part.use("gloss").add(points, faces, tone, True, 0, grain=tuple(tips[m//2]-roots[m//2]))


def fisch():
    """Broad back, underbite, a scar and somebody's lure for an earring."""
    back, green, gold, coral = "2c6b6a", "5fa678", "ffc24d", "ff6f3c"
    body = Clay("Koerper", (0, 0, 0))
    hull = join(.12, ell((0, -.12, .0), (.178, .36, .215)), ell((0, -.3, .005), (.155, .21, .175)),
                tube([(0, .02, .0, .15), (0, .16, .005, .105), (0, .3, .01, .06)], 4, ((1, 0, 0), .8)))
    jaw = tube([(0, -.3, -.07, .1), (0, -.45, -.075, .066), (0, -.545, -.035, .038)], 4, ((0, 0, 1), .75))
    shape = join(.05, hull, jaw)
    gape = tube([(-.14, -.375, -.055, .008), (-.09, -.475, -.03, .017), (0, -.56, -.01, .024), (.09, -.475, -.03, .017), (.14, -.375, -.05, .008)], 6)
    solid = cut(shape, gape, .014)
    for s in (-1, 1):  # Gill covers.
        rim = [(s*.2, -.235+.045*cos(a), .115*sin(a)) for a in np.linspace(-1.25, 1.25, 9)]
        groove = tube([(*q, .0075) for q in shape.on((0, -.22, 0), np.array(rim)+(0, .22, 0))], 0)
        solid = cut(solid, groove, .012)

    def scales(q, n):
        z = q[:, 2]+.018*noise(q, 17, 3)
        c = mix(coral, gold, (z+.12)/.07)
        c = mix(c, green, (z-.015)/.06)
        c = mix(c, back, (z-.085)/.06)
        c = mix(c, "fff0cf", (-.16-z)/.03)
        c = mix(c, "ffb35c", spot(q, (0, -.5, -.04), (.2, .1, .06), .6)*.7)
        return mix(c, "7c1f33", 1-np.clip(gape(q)/.007, 0, 1))
    body.clay(solid, scales, 2300, .011, "gloss", .06, .06, grain=(0, 1, 0))
    rng = np.random.default_rng(4)
    for s, _ in SIDES:
        # Cherry spots with a pale ring, worm marks along the back.
        for i in range(9):
            y, a = -.14+.052*i, (.12, -.32, .34)[i % 3]+rng.uniform(-.06, .06)
            r = (.021-.0011*i)*rng.uniform(.85, 1.2)
            way = (s*cos(a), rng.uniform(-.05, .05), sin(a))
            dab(body, shape, (0, y, 0), way, r*1.7, "ffe9b0", "gloss", 9, .0025, .08, i)
            dab(body, shape, (0, y, 0), way, r, "e32543", "gloss", 8, .005, .08, i)
        for i in range(7):
            y = -.24+.075*i
            dab(body, shape, (0, y, 0), (s*.42, .1*sin(i*2), .85), (.026-.0015*i, .012), "b9d47e", "gloss", 8, .003, .25, i*2)
        dab(body, shape, (0, -.38, 0), (s*1, .0, -.3), (.034, .026), "ff8a66", "gloss", 9, .003, .05)
        c = (s*.112, -.4, .068)
        look = (.72, -1, .1)
        eye(body, body, s, c, .071, look, ("7a3a08", "ffc02e"), .74, .5, "fff6dc")
        brow = tube([(s*.075, -.475, .135, .014), (s*.132, -.43, .146, .024), (s*.165, -.355, .12, .012)], 5)
        body.clay(brow, back, 90, .009, "gloss", .04)
    # Thin lips and a few teeth he shows to anglers.
    lip = shape.on((0, -.36, -.03), [(sin(a), -cos(a), -.085+.03*cos(a)) for a in np.linspace(-1.15, 1.15, 13)])
    body.clay(tube([(*q, .0135) for q in lip], 0), "ffd9a0", 170, .009, "gloss", .04)
    for a, h in ((-.62, .03), (-.38, .038), (.3, .034), (.56, .04)):
        q = V(shape.on((0, -.36, -.03), [(sin(a), -cos(a), -.06)])[0])
        body.use("gloss").rod(q+V((0, .012, -.01)), q+V((0, .0, h)), .011, "fffbe8", 6, .002)
    # Mended after the pike affair of last summer.
    scar = shape.on((0, .0, .0), [(1, t, .55+.4*t) for t in np.linspace(-.25, .5, 6)])
    body.clay(tube([(*q, .006) for q in scar], 0), "ffd7c2", 60, .0075, "gloss", 0, 0)
    for i in (1, 2, 3, 4):
        d = V((0, .4, -.8)).normalized()*.02
        body.use("gloss").rod(V(scar[i])-d+V((.004, 0, 0)), V(scar[i])+d+V((.006, 0, .002)), .003, "ffd7c2", 4)
    # The lure: a feathered fly, still trailing a metre of excellent line.
    hook = V((-.115, -.47, -.085))
    body.use("steel").path([hook+V((.03, .01, .03)), hook, hook+V((-.008, -.005, -.05)), hook+V((.0, .02, -.075)), hook+V((.004, .045, -.055))], .005, "e6eef6", 5)
    body.use("gold").ball(hook+V((-.006, -.004, -.03)), (.014, .014, .02), "ffc23c", 8)
    for i, tone in enumerate(("e32543", "fff4d6", "2f8577", "e32543")):
        body.use("leaf").leaf(hook+V((-.004, 0, -.01)), hook+V((-.03-.012*i, .05+.012*i, .02-.02*i)), .01, tone)
    body.use("enamel").path([hook+V((0, 0, .0)), hook+V((-.05, .1, -.03)), hook+V((-.03, .22, -.06)), hook+V((-.07, .34, -.04)), hook+V((-.05, .43, -.07))], .0022, "fffdf4", 3)

    def blaze(root, middle, edge="fff6dd"):
        def paint(t, u, ray):
            c = mix(root, middle, np.array([t*1.5]))[0]*(1 if ray else .84)
            c = mix(c, edge, np.array([(u < .1)*.95]))[0]
            return mix(c, "4b2338", np.array([(.1 <= u < .24)*.8*min(1, t*3)]))[0]
        return paint
    flap = Clay("FlosseL", (-.135, -.2, -.075))
    q = np.linspace(0, 1, 9)
    fin(flap, [(-.12, -.21+.075*u, -.08-.02*u) for u in q], [(-.37+.17*u*u, -.12+.24*u**.8, -.16-.03*u) for u in q], .0065, blaze(coral, "ff9a3c"))
    mirrored(flap, "FlosseR")
    for s, _ in SIDES:
        fin(body, [(s*(.07-.01*u), .0+.05*u, -.15+.02*u) for u in q], [(s*(.16-.09*u), .1+.09*u, -.235+.035*u) for u in q], .008, blaze(coral, "ff9a3c"))

    crest = Clay("Kamm", (0, -.13, .175))
    fin(crest, [(0, -.24+.26*u, .165-.03*u-.02*(1-u)**6) for u in np.linspace(0, 1, 11)],
        [(0, -.16+.36*u, .345-.145*u**1.3-.04*(1-u)**5) for u in np.linspace(0, 1, 11)], .007, blaze(back, "57a07c", "ffc24d"))
    stalk = Clay("Schwanz", (0, .215, 0))
    root = join(.05, tube([(0, .17, .005, .1), (0, .3, .01, .062), (0, .41, .012, .056)], 4, ((1, 0, 0), .72)), ell((0, .42, .012), (.026, .05, .075)))
    stalk.clay(root, scales, 420, .012, "gloss", .06, .06, grain=(0, 1, 0))
    fin(stalk, [(0, .2+.05*u, .09-.02*u) for u in q], [(0, .29+.06*u, .15-.03*u) for u in q], .008, blaze("e8873c", coral))
    fan = Clay("Schwanzflosse", (0, .42, .012), stalk)
    u = np.linspace(-1, 1, 15)
    fin(fan, [(0, .4+.015*abs(k), .012+.062*k) for k in u], [(0, .6+.1*abs(k)**1.5, .012+.235*k) for k in u], .008,
        lambda t, k, ray: mix(mix(green, coral, np.array([t*2]))[0]*(1 if ray else .82), "fff6dd", np.array([(min(k, 1-k) < .06)*.9+(t > .93)*.5]))[0], .01)
    bake(Clay.parts, .25, strength=.6, floor=False, seen={p.name: [p.name] for p in Clay.parts})
