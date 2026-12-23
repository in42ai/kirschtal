"""The hamster who runs the festival shop, and the sign that promises a new house.

He trusts no bank. Half of what he earns is in his apron, the other half in his left cheek.
game/merchant.gd moves him. He faces -y, as all figures do.
"""
from math import cos, pi, sin

import numpy as np
from mathutils import Euler

from clay import Clay, bake, block, both, cut, ell, half, join, mirrored, mix, noise, tube
from fair import token
from forms import V, Z, angles
from kit import cutout, disc, hewn, placed, plank, reseed
from woodland import SIDES, dab, eye, flow, lids, spot, tufts

GINGER, GINGER_DEEP, GINGER_LIT = "dd8a35", "a9541f", "f6bd6c"
OAT = "fff0d2"
PINK, PINK_DEEP = "f7a596", "d9606a"
LINEN, LINEN_DEEP = "fff6e2", "dcc6a0"
TEAL, TEAL_DEEP = "2f8577", "1d5a55"
CHERRY, CHERRY_DEEP = "e32543", "9d1230"
STRAW, STRAW_LIT, STRAW_DEEP = "f1cf77", "fff0b8", "c9963f"
GOLD = "ffb52e"
OAK, OAK_LIT = "a8622f", "d6934e"

EYE = (.142, -.262, 1.1)


def _trunk():
    return join(.17, ell((0, .035, .43), (.4, .355, .345)), ell((0, .0, .68), (.3, .255, .25)))


def _body():
    p = Clay("Koerper", (0, 0, .12))
    trunk = _trunk()
    p.clay(trunk, lambda q, n: mix(mix(GINGER_DEEP, GINGER, .6+.5*n[:, 2]+.2*noise(q, 14, 2)), OAT, spot(q, (0, -.36, .5), (.3, .2, .5), .4)),
           1000, .02, "fur", .05, grain=flow((0, -.6, .9)))
    # A waistcoat from his slimmer days. One button is holding out alone.
    gap = tube([(0, -.42, .36, .16), (0, -.4, .56, .035), (0, -.33, .7, .1), (0, -.28, .86, .2)], 5)
    coat = cut(both(trunk.shift(lambda q: .026+0*q[:, 0]), both(half((0, 0, .36), (0, 0, -1)), half((0, 0, .83), (0, 0, 1)), .02), .02), gap, .02)
    p.clay(coat, lambda q, n: mix(TEAL_DEEP, TEAL, .55+.6*n[:, 2]), 1300, .015, "cloth", .06)
    p.clay(cut(both(coat.shift(lambda q: .009+0*q[:, 0]), gap.shift(lambda q: .024+0*q[:, 0])), gap, .006), "f0b93f", 620, .01, "cloth", .04)
    p.use("gold").lathe((.005, -.375, .56), [(.034, 0), (.034, .012), (.02, .022)], GOLD, 10, (pi/2, 0, 0))
    for k in (-1, 1):
        p.use("cloth").path([(k*.075, -.374, .562), (k*.025, -.385, .56)], .006, LINEN, 4)
    # Apron: it hangs from the hips and is mostly pocket.
    skirt = both(trunk.shift(lambda q: .05+.012*np.sin(q[:, 0]*24)*np.clip((.42-q[:, 2])*4, 0, 1)), block((0, -.3, .27), (.6, .5, .3), .05), .012)
    p.clay(skirt, lambda q, n: mix(mix(LINEN_DEEP, LINEN, .5+.8*q[:, 2]+.4*n[:, 2]), CHERRY, (q[:, 2] < .16)*1.),
           900, .015, "cloth", .06)
    pouch = both(trunk.shift(lambda q: .085+.018*np.sin(q[:, 0]*19+1)*np.clip((.33-q[:, 2])*8, 0, 1)), block((0, -.36, .235), (.4, .3, .14), .05), .02)
    p.clay(pouch, lambda q, n: mix(LINEN_DEEP, LINEN, .6+.5*n[:, 2]), 420, .013, "cloth", .09)
    band = trunk.shift(lambda q: .034+0*q[:, 0]).on((0, .02, .42), [(cos(a), sin(a), 0) for a in angles(30)])
    p.clay(tube([(*q, .024) for q in [*band, band[0]]], 0), lambda q, n: mix(CHERRY_DEEP, CHERRY, .5+.6*n[:, 2]), 330, .014, "cloth", .05)
    slot = trunk.shift(lambda q: .058+0*q[:, 0])
    for x, z, lean in ((-.13, .315, .3), (-.045, .335, -.25), (.045, .33, .2), (.13, .313, -.5)):
        token(p, slot.on((x, 0, z), [(x*.8, -1, 0)])[0], .058, (-.08, lean, x*2.6), 12, False)
    # Bow tie, with the wrong end longer.
    knot = np.array([0, -.335, .755])
    for k, size in ((-1, 1.), (1, 1.18)):
        p.clay(tube([(*knot, .018), (*(knot+(k*.062, -.012, .012)), .046*size), (*(knot+(k*.125*size, .012, .006)), .055*size)], 5, ((0, 1, .15), .42)),
               lambda q, n: mix(CHERRY_DEEP, CHERRY, .55+.6*n[:, 2]), 170, .011, "cloth", .09)
    p.clay(ell(knot-(0, .02, 0), (.028, .024, .03)), CHERRY_DEEP, 60, .01, "cloth")
    p.clay(tufts(.03, [(0, .34, .42, .07), (.0, .43, .45, .045), (.02, .5, .5, .01)]), OAT, 130, .014, "fur", .06)
    return p


def _head(body):
    p = Clay("Kopf", (0, -.02, .8), body)
    skull = join(.1, ell((0, -.03, 1.05), (.325, .29, .27)), ell((0, -.27, .985), (.13, .115, .095)))
    # The cheek on the viewer's right is the savings bank.
    empty, full = ell((-.215, -.185, .93), (.165, .165, .15)), ell((.25, -.185, .925), (.205, .19, .175))
    shape = join(.07, skull, empty, full)
    shape = join(.03, shape, *[tube([(s*.29, -.05, .98-.05*i, .07), (s*.375, .02, .96-.075*i, .045), (s*.43, .085, .965-.1*i, .008)], 4) for s, _ in SIDES for i in range(2)])
    # Tokens press through from inside.
    for way, turn, r in (((.62, -.75, .16), .4, .07), ((.86, -.42, -.2), 1.3, .066), ((.3, -.9, -.32), 2.2, .06)):
        q = full.on((.25, -.185, .925), [way])[0]
        facing = V(way).to_track_quat('Z', 'Y').to_matrix() @ Euler((.5, 0, turn)).to_matrix()
        shape = join(.02, shape, ell(q-.012*np.array(way), (r, r, .024), facing.to_euler()))
    # A grin that needs both corners, laid on the muzzle.
    row = shape.on((0, -.16, .95), [(x, -1, z) for x, z in ((-.62, .06), (-.46, -.1), (-.24, -.21), (0, -.245), (.24, -.21), (.46, -.1), (.62, .06))])
    grin = tube([(*q, r) for q, r in zip(row, (.008, .018, .03, .036, .03, .018, .008))], 4)
    solid = cut(shape, grin, .01)

    def face(q, n):
        c = mix(GINGER, GINGER_DEEP, (q[:, 2]-1.14)/.2+.3*noise(q, 15, 5))
        c = mix(c, GINGER_DEEP, spot(q, (0, -.12, 1.32), (.06, .3, .12), .6)*.8)  # The stripe between the ears.
        for s in (-1, 1):
            c = mix(c, GINGER_LIT, spot(q, (s*.15, -.3, 1.17), (.13, .12, .1), .5))
            c = mix(c, OAT, spot(q, (s*.21, -.25, .9), (.24, .24, .15), .3))
            c = mix(c, "8a4420", spot(q, (s*.36, -.02, 1.03), (.09, .14, .07), .6)*.8)
        c = mix(c, OAT, spot(q, (0, -.34, .95), (.15, .15, .12), .35))
        return mix(c, "6b1a2c", 1-np.clip(grin(q)/.007, 0, 1))
    p.clay(solid, face, 3300, .0125, "fur", .05, grain=flow((0, -.6, 1.)))
    for s, _ in SIDES:
        dab(p, shape, (0, -.1, 1.), (s*.68, -.74, .02), (.042, .03), "f7ae93", "skin", 14, wobble=0)
        p.clay(tube([(s*.08, -.3, 1.238, .008), (s*.14, -.272, 1.268, .016), (s*.215, -.215, 1.235, .007)], 4), "8a4420", 80, .009, "fur", 0, 0)
        for i in range(3):
            a = (i-1)*.3
            p.use("straw").path([(s*.09, -.375, .975-i*.014), (s*.25, -.41, .965+a*.1), (s*.37, -.38, .935+a*.26)], [.0045, .0035, .001], "fff6e2", 3)
    p.clay(join(.014, ell((-.016, -.385, 1.012), (.027, .022, .02)), ell((.016, -.385, 1.012), (.027, .022, .02)), ell((0, -.388, .997), (.015, .018, .02))),
           PINK_DEEP, 120, .008, "gloss", 0, .1)
    middle = row[3]
    p.clay(ell(middle+(0, .02, -.018), (.05, .03, .022)), PINK, 60, .01, "gloss", 0, .1)
    for k in (-1, 1):
        p.clay(ell(middle+(k*.0185-.012, -.002, .022), (.018, .012, .03), (.1, 0, k*.04)), "fffaf0", 70, .008, "gloss", 0, .1)
    # The last one did not fit in.
    token(p, row[5]+(-.012, -.024, .002), .05, (.3, .4, .5), 14, False)

    look = Clay("Blick", (0, EYE[1], EYE[2]), p)
    for s, _ in SIDES:
        eye(p, look, s, (s*EYE[0], *EYE[1:]), .094, (.26, -1, .04), ("20101a", "8a4a24"), .92, .52)
    lid = lids(p, EYE, .094, 1.2, GINGER, "fur", 0)
    for s, _ in SIDES:  # Lashes along the edge. Shut, they draw a contented curve.
        rim = [(s*EYE[0]+cos(a)*.107, EYE[1]-sin(a)*.107*cos(1.2), EYE[2]+sin(a)*.107*sin(1.2)) for a in np.linspace(.25, pi-.25, 9)]
        lid.use("cloth").path(rim, [.003, .006, .008, .009, .009, .009, .008, .006, .003], "5a2a18", 5)
    _ears(p)
    _boater(p)
    return p


def _ears(head):
    p = Clay("Ohren", (0, .0, 1.2), head)
    for s, _ in SIDES:
        c = np.array([s*.325, .0, 1.265])
        lean = (0, s*.75, s*-.25)
        shell = join(.04, ell(c, (.092, .045, .105), lean), ell((s*.262, .0, 1.195), (.05, .04, .05)))
        hollow = ell(c+(s*.005, -.043, .004), (.066, .034, .076), lean)
        shell = cut(shell, hollow, .015)
        if s < 0:  # Somebody once tried to steal from him.
            shell = cut(shell, ell(c+(s*.085, 0, .055), (.028, .1, .024)), .01)
        p.clay(shell, lambda q, n: mix(GINGER_DEEP, PINK, np.clip(.8-hollow(q)*60, 0, 1)), 340, .011, "fur", .05, grain=(s*.6, 0, .8))


def _boater(head):
    """Straw, flat as a coin. The red ring on top is how the lookout finds him between the roofs."""
    p = Clay("Hut", (.035, .0, 1.3), head)
    at, lean = V((.035, .0, 1.302)), Euler((.05, .13, 0)).to_matrix()
    f = lambda r, a, z: at+lean @ V((r*cos(a), r*sin(a)*1.02, z))
    n = 36
    rows = [(.16, -.02), (.27, -.006), (.285, .004), (.272, .014), (.268, .015), (.225, .014), (.205, .018), (.172, .018), (.166, .05),
            (.168, .098), (.16, .11), (.135, .11), (.13, .113), (.075, .114), (.07, .115), (.03, .115)]
    tone = [STRAW_DEEP, STRAW_DEEP, CHERRY, CHERRY, STRAW_LIT, STRAW, STRAW_LIT, STRAW, STRAW, STRAW_LIT, STRAW_LIT, STRAW_LIT, CHERRY, CHERRY, LINEN, LINEN]
    rings = [[f(r, a, z) for a in angles(n)] for r, z in rows]+[[f(0, 0, .115)]]
    paint = [tuple(mix(t, STRAW_DEEP, .18*((i+j) % 2)*(t not in (CHERRY, LINEN)))) for j, t in enumerate(tone) for i in range(n)]+[tuple(mix(LINEN, LINEN, 0))]
    p.use("straw").strips(rings, paint, True, shade=.05, grain=lean @ V((1, 0, 0)))
    p.use("cloth").strips([[f(r, a, z) for a in angles(n)] for r, z in ((.168, .018), (.181, .022), (.181, .07), (.168, .075))], CHERRY, True, True, .1)
    for i in (-1, 1):  # Bow on the side.
        q = f(.19, .35, .045)
        tip = f(.235, .35+i*.32, .05+i*.012)
        p.clay(tube([(*q, .012), (*((q+tip)/2), .03), (*tip, .024)], 4, ((.94, .34, 0), .5)), CHERRY, 90, .01, "cloth", .08)
    p.use("cloth").ball(f(.195, .35, .045), (.018, .018, .02), CHERRY_DEEP, 7)
    # Everything here is for sale. A card in the ribbon names the price: one cherry.
    a = -pi/2-.5
    out = lean @ V((cos(a), sin(a), 0))
    side = (lean @ V((.18, 0, 1))).cross(out).normalized()
    up = out.cross(side)
    foot = f(.187, a, .03)
    q = lambda x, z, d=0.: foot+side*x+up*z+out*d
    p.use("cloth").strips([[q(x, z, d) for x, z in ((-.05, 0), (.05, 0), (.05, .13), (-.05, .13))] for d in (.012, .004)], "fffaf0", False, shade=0)
    for x in (-.02, .022):
        p.use("gloss").ball(q(x, .05-x*.2, .014), .019, CHERRY, 8)
        p.use("cloth").path([q(x, .062, .014), q(.006, .108, .014)], .0045, "5a7d2c", 4)


def _arms(body):
    p = Clay("ArmL", (-.285, -.03, .74), body)
    sleeve = join(.04, ell((-.27, -.02, .735), (.09, .1, .095)), tube([(-.29, -.04, .73, .088), (-.385, -.13, .64, .092), (-.4, -.25, .59, .074)], 5))
    p.clay(sleeve.shift(lambda q: .006*np.sin(q@np.array((30, 40, 22)))), lambda q, n: mix(LINEN_DEEP, LINEN, .65+.5*n[:, 2]), 420, .014, "cloth", .08)
    p.use("cloth").ring((-.372, -.112, .652), .094, .013, CHERRY, 18, V((-.6, -.62, -.5)).to_track_quat('Z', 'Y').to_matrix(), 5)  # Sleeve garter.
    p.use("cloth").ring((-.4, -.265, .586), .066, .015, LINEN, 16, V((-.05, -.93, -.33)).to_track_quat('Z', 'Y').to_matrix(), 5)
    palm = np.array([-.383, -.405, .582])
    paw = join(.03, tube([(-.4, -.24, .595, .055), (-.395, -.335, .584, .05)], 0), ell(palm, (.064, .072, .04)),
               *[tube([(*(palm+(x*.8, -.045, 0)), .026), (*(palm+(x, -.095+abs(x)*.35, .012)), .021)], 0) for x in (-.045, 0, .045)],
               tube([(*(palm+(.045, .01, .01)), .024), (*(palm+(.092, -.022, .03)), .02)], 0))
    p.clay(paw, lambda q, n: mix(mix(GINGER, OAT, (-q[:, 1]-.31)*14), PINK, np.clip(n[:, 2]*2-1.05, 0, 1)*(q[:, 1] < -.34)), 520, .011, "fur", .06, .1, grain=(0, -1, 0))
    twin = mirrored(p, "ArmR", body)
    # Things he plays with. Each has its own node, the game shows them when their turn comes.
    coin = Clay("Marke", (-.383, -.425, .69), body)
    token(coin, (-.383, -.425, .69), .075, None, 16)
    apple = Clay("Apfel", (.383, -.425, .683), twin)
    c = np.array([.383, -.425, .683])
    apple.clay(cut(ell(c, (.076, .076, .07)), ell(c+(0, 0, .088), (.028, .028, .034)), .02), lambda q, n: mix("a5172c", "ffcf4a", np.clip(.25+.6*n[:, 0]+.35*noise(q, 30, 3), 0, 1)*.9), 260, .011, "gloss", .02, .1)
    apple.use("wood").path([c+(0, 0, .05), c+(.006, 0, .085), c+(.018, 0, .108)], [.007, .006, .008], OAK, 5)
    apple.leaf(c+(.008, 0, .085), c+(.07, -.01, .108), .022, "7dbb3f")
    rag = Clay("Tuch", (-.383, -.425, .627), p)
    fold = tube([(-.45, -.385, .607, .03), (-.4, -.435, .642, .05), (-.33, -.445, .637, .045), (-.29, -.485, .592, .02)], 5, ((0, .3, 1), .45))
    rag.clay(fold.shift(lambda q: .01*np.sin(q@np.array((60, 45, 30)))), lambda q, n: mix("2f7fc4", "58b4ee", .5+.6*n[:, 2]), 300, .011, "cloth", .1, wind=.1)
    return p


def _feet():
    for s, side in SIDES[:1]:
        p = Clay("FussL", (s*.17, .03, .13))
        toes = [tube([(s*.18+i*.052, -.12, .045, .043), (s*.185+i*.066, -.21+abs(i)*.02, .035, .032)], 0) for i in (-1, 0, 1)]
        foot = join(.035, ell((s*.175, -.02, .07), (.115, .165, .075)), ell((s*.17, .03, .14), (.1, .1, .09)), *toes)
        p.clay(cut(foot, half((0, 0, .004), (0, 0, 1)), .008), lambda q, n: mix(GINGER, PINK, (-q[:, 1]-.1)*14), 480, .014, "fur", .06, .1, grain=(0, -1, 0))
        mirrored(p, "FussR")


def _crate():
    """He is a head too short for his own counter."""
    p = Clay("Kiste", (0, 0, 0))
    for k in (-1, 1):
        for i in range(2):
            plank(p, (0, k*.255-.012, .085+i*.16), (.66, .03, .13), ("c98a4a", "dba360")[(i+k) % 2], (.02, -.015)[i], .01)
        for i in range(2):
            p.use("wood").box((k*.315, 0, .085+i*.16), (.03, .47, .13), ("d6994f", "b97b3e")[i], None, .008)
        for j in (-1, 1):
            p.box((k*.28, j*.215, .16), (.05, .05, .3), OAK, None, .008)
    for i in range(3):
        p.box((0, -.18+i*.18, .32), (.68, .165, .035), ("e0aa66", "cf9450", "dba360")[i], (0, 0, (.012, -.015, .01)[i]), .01)
    for x in (-.045, .05):  # Stencilled cherries.
        cutout(p, disc(x, .13, .045, 12), -.286, CHERRY, "enamel")
        cutout(p, [(x-.006, .165), (x+.006, .165), (.012, .235), (.0, .235)], -.286, "5a7d2c", "enamel")


def haendler():
    reseed(510)
    body = _body()
    _head(body)
    _arms(body)
    _feet()
    _crate()
    seen = {p.name: [p.name] for p in Clay.parts}
    seen["Kopf"] = seen["Ohren"] = ["Kopf", "Ohren", "Hut"]
    seen["Koerper"] = ["Koerper", "Kopf"]
    bake([p for p in Clay.parts if p.name != "Blick"], .3, strength=.72, seen=seen)


# --- the building site ------------------------------------------------------

def _hammer(p, at, turn, s):
    """Big enough to be seen from the lookout."""
    m = Euler(turn).to_matrix()
    f = lambda q: V(at)+m @ V(q)*s
    p.use("wood").path([f((0, 0, -.435)), f((0, 0, -.42)), f((0, 0, -.2)), f((.012, 0, .1)), f((0, 0, .3))], [.034*s, .05*s, .042*s, .036*s, .04*s], OAK_LIT, 8)
    p.use("steel").box(f((.02, 0, .3)), (.3*s, .16*s, .15*s), "8f97ab", m, .025*s)
    p.lathe(f((-.13, 0, .3)), [(.065*s, 0), (.065*s, .05*s), (.1*s, .075*s), (.1*s, .15*s), (.085*s, .165*s)], "c9d2e2", 12, m @ Euler((0, -pi/2, 0)).to_matrix(), False)
    p.strips([[f((x, y, .3+z)) for y, z in ((-h, -w), (h, -w), (h, w), (-h, w))] for x, h, w in ((.16, .07, .065), (.25, .075, .035), (.35, .08, .01))], "b4bdd0", False)


def bauschild():
    """Two boards on a post, a hammer that means business and a bucket somebody will trip over."""
    reseed(511)
    p = Clay("Bauschild")
    hewn(p, (.02, .06, -.25), (-.01, .09, 1.22), .13, .12, (OAK, OAK_LIT))
    hewn(p, (.0, .42, .0), (.0, .1, .95), .09, .08, (OAK, OAK_LIT))
    p.use("stone")
    for a, r in ((.4, .1), (1.9, .085), (3.4, .105), (4.8, .09)):
        p.ball((cos(a)*.13, .06+sin(a)*.13, .02), (r, r*.85, r*.62), "b9aec0" if r > .095 else "cdbfae", 7, (0, 0, a), smooth=False)
    # Boards with the red ends of a building site. They lean back, to be read from the lookout too.
    with placed(p, (-.66, 0, 0), (0, -.02, 1.17)):
        for z, w, tilt in ((.17, 1.24, .035), (-.165, 1.16, -.03)):
            plank(p, (0, 0, z), (w, .06, .32), "ffc531", tilt, .02)
            for k in (-1, 1):
                for j in range(2):
                    x = k*(w/2-.08-j*.17)
                    m = V((x*cos(tilt), -.034, z+x*sin(tilt)))
                    p.use("cloth").add([m+V(q) for q in ((-.095, 0, -.145), (-.015, 0, -.145), (.095, 0, .145), (.015, 0, .145))], [(0, 1, 2, 3)], CHERRY, False, 0)
                p.use("steel").ball((k*.06, -.035, z), .017, "6d7488", 6)
        _hammer(p, (-.02, -.13, -.03), (.05, .72, 0), 1.15)
    # New timber leans on it already.
    for x, lean, top, tone in ((-.44, .24, .9, "e3a35c"), (-.6, .2, .84, "f0bd78")):
        hewn(p, (x, -.3, .0), (x+lean, -.08, top), .13, .045, (tone, "ffdca0"), .5, up=(0, 1, 0))
    for i in range(3):
        hewn(p, (.18, .3+.02*i, .05+i*.07), (.98, .16+.05*i, .05+i*.07), .16, .06, ("d6934e", "ffd592"), .6, up=(0, 0, 1))
    # Bucket of mortar with the trowel stuck in it.
    c, r = V((.44, -.28, 0)), .17
    p.use("steel").lathe(c, [(r*.74, .0), (r*.78, .02), (r, .27), (r*1.07, .28), (r*1.07, .3), (r*.94, .3), (r*.92, .25)], "5f8fb8", 14)
    p.use("plaster").ball(c+Z*.24, (r*.93, r*.93, .05), "e9dcc6", 12)
    p.use("steel").path([c+V((cos(a)*r*1.09, -sin(a)*r*1.14, .285-.09*sin(a))) for a in np.linspace(0, pi, 9)], .009, "b4bdd0", 4)
    p.use("wood").rod(c+V((.03, .03, .33)), c+V((.075, .06, .47)), .02, CHERRY, 7, .024)
    p.use("steel").path([c+V((-.03, -.01, .24)), c+V((.03, .03, .33))], .01, "b4bdd0", 5)
    bake([p], .4, 40, .75)
