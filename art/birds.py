"""The flock above the valley: bullfinch, blue tit and hawfinch, all far too round to fly.

Wings reach out flat, game/birds.gd beats them. Each wing has a second joint at the wrist.
"""
from math import cos, pi, sin

import numpy as np

from clay import Clay, bake, both, ell, half, join, mirrored, mix, noise, tube
from forms import LEAF, V
from woodland import SIDES, eye, flow, flower, patch, spot, tufts

DARK = "2c2136"


def feather(p, a, b, w, color, tip=None, up=(0, 0, 1), curl=.0, n=6, slot="cloth", wind=0.):
    """One quill from a to b: pointed, slightly arched, darker along the shaft."""
    a, b, up = V(a), V(b), V(up).normalized()
    d = b-a
    side = d.cross(up).normalized()
    up = side.cross(d).normalized()
    rings, tone = [], []
    for i in range(n):
        t = i/(n-1)
        width = w*(sin(pi*min(1, .2+t*.8))**.6 if t < 1 else .12)
        m = a+d*t+up*(curl*sin(t*pi))
        rings.append([m-side*width-up*w*.12, m+up*w*.16, m+side*width-up*w*.12, m-up*w*.1])
        c = mix(color, tip or color, np.array([(t-.68)*9]))[0]
        tone += [tuple(c), tuple(c*.72), tuple(c), tuple(c*.8)]
    p.use(slot, wind).strips(rings, tone, True, shade=0, grain=tuple(d.normalized()))


def _beak(head, at, long, high, color, gape):
    """Two shells that never quite close."""
    at = np.array(at, float)
    upper = tube([(*(at+(0, .06, 0)), high), (*(at+(0, -long*.45, .006)), high*.72), (*(at+(0, -long, -high*.35)), high*.12)], 5, ((1, 0, 0), .86))
    upper = both(upper, half(at+(0, 0, -high*.12), (0, -.05, -1)), .008)
    low = tube([(*(at+(0, .06, -high*.3)), high*.8), (*(at+(0, -long*.4, -high*.42-gape*.5)), high*.55), (*(at+(0, -long*.8, -high*.45-gape)), high*.12)], 5, ((1, 0, 0), .86))
    low = both(low, half(at+(0, 0, -high*.2), (0, gape*2, 1)), .008)
    head.clay(low, lambda q, n: mix(color, DARK, .25+0*q[:, 0]), 130, .01, "gloss", .03, .05)
    head.clay(upper, lambda q, n: mix(color, "fff0c8", .5*n[:, 2]-.1), 200, .01, "gloss", .04, .05)
    for s, _ in SIDES:
        head.use("gloss").ball(at+(s*high*.42, -long*.12, high*.45), (.009, .014, .008), DARK, 6)


def _wing(coat, body):
    """Arm with three rows of quills, a hand with five fingers of feathers."""
    arm = Clay("FluegelL", (-.23, .02, .04), body)
    bone = tube([(-.16, .02, .04, .1), (-.34, -.035, .055, .088), (-.5, -.055, .05, .066), (-.6, -.03, .045, .05)], 5, ((0, 0, 1), .5))
    arm.clay(bone.shift(lambda q: .004*noise(q, 40, 2)), lambda q, n: mix(coat["wing"], coat["back"], (q[:, 0]+.5)/.22+.4*noise(q, 20, 3)), 330, .013, "fur", .06, grain=(-1, .4, 0))
    for i in range(5):  # Secondaries.
        x = -.25-.085*i
        feather(arm, (x, .02, .03), (x-.03-.012*i, .4-.012*i, .0), .062, coat["quill"], coat["tip"], curl=.02)
    for i in range(5):  # Coverts with the pale bar.
        x = -.23-.088*i
        feather(arm, (x, -.02, .068), (x-.028, .2-.008*i, .05), .06, coat["wing"], coat["bar"], curl=.018, n=5)
    for i in range(4):
        x = -.27-.09*i
        feather(arm, (x, -.05, .09-.006*i), (x-.03, .075, .083-.006*i), .06, coat["back"], coat["wing"], curl=.012, n=5)
    hand = Clay("HandL", (-.58, -.03, .045), arm)
    tips = [(-.72, .33, .0), (-.835, .27, .0), (-.94, .185, .005), (-1.0, .085, .01), (-1.0, -.02, .015)]
    for i, t in enumerate(tips):
        feather(hand, (-.55-.012*i, .02-.016*i, .035+.004*i), t, .055-.003*i, coat["quill"], coat["tip"], curl=.025)
    for i in range(4):
        feather(hand, (-.56-.012*i, -.02-.01*i, .058), (-.68-.045*i, .14-.05*i, .045), .05, coat["wing"], coat["bar"], curl=.014, n=5)
    hand.clay(tube([(-.55, -.035, .048, .05), (-.66, -.045, .045, .036), (-.75, -.035, .04, .014)], 4, ((0, 0, 1), .6)), coat["wing"], 110, .012, "fur", .05, grain=(-1, 0, 0))
    right = mirrored(arm, "FluegelR", body)
    mirrored(hand, "HandR", right)


def _bird(coat, face, beak, extra, crest=()):
    body = Clay("Koerper", (0, 0, 0))
    ball = join(.13, ell((0, -.02, -.02), (.29, .37, .27)), ell((0, -.17, .06), (.24, .24, .23)), tube([(0, .2, .0, .17), (0, .36, .03, .09), (0, .44, .045, .05)], 4))
    ball = ball.shift(lambda q: .007*noise(q, 19, 4))

    def plumage(q, n):
        z = q[:, 2]-.12*q[:, 1]+.05*noise(q, 16, 1)
        c = mix(coat["breast"], coat["back"], (z-.045)/.045)
        c = mix(c, coat["belly"], spot(q, (0, .12, -.24), (.2, .26, .14), .5))
        return mix(c, coat["rump"], (q[:, 1]-.23)/.04+.6*noise(q, 22, 5))
    body.clay(ball, plumage, 900, .016, "fur", .06, grain=flow((0, -.6, .1)))
    fluff = tufts(.03, *[[(x, -.14, -.19, .08), (x*1.05, .02, -.245, .06), (x*1.1, .17, -.245, .008)] for x in (-.13, 0, .13)])
    body.clay(fluff, coat["breast"], 230, .015, "fur", .07, grain=(0, 1, 0))
    for s, _ in SIDES:  # Feet tucked in for the flight.
        body.use("skin").path([(s*.09, .08, -.24), (s*.095, .13, -.29), (s*.1, .2, -.3)], [.024, .018, .016], coat["feet"], 6)
        for k in (-1, 0, 1):
            body.path([(s*.1, .18, -.3), (s*.1+k*.025, .235, -.31), (s*.1+k*.032, .27, -.335)], [.015, .013, .004], coat["feet"], 5)

    _wing(coat, body)

    head = Clay("Kopf", (0, -.2, .12), body)
    skull = join(.06, ell((0, -.28, .19), (.24, .225, .22)), ell((-.1, -.35, .12), (.13, .12, .11)), ell((.1, -.35, .12), (.13, .12, .11)))
    skull = join(.045, skull, *[tube(row, 5) for row in crest])
    skull = skull.shift(lambda q: .004*noise(q, 30, 6))
    head.clay(skull, face, 1150, .0125, "fur", .05, grain=flow((0, -.55, .15)))
    long, high, tone, gape = beak
    _beak(head, (0, -.475, .13), long, high, tone, gape)

    tail = Clay("Schwanz", (0, .38, .045), body)
    for i in (-3, 3, -2, 2, -1, 1, 0):
        a = i*.13
        feather(tail, (sin(a)*.05, .34, .045+.006*(3-abs(i))), (sin(a)*.42, .34+.42*cos(a)-.03*(i == 0), .03+.004*(3-abs(i))), .06,
                coat["quill"], coat["tip"] if abs(i) > 1 else coat["quill"], curl=.012)
    extra(head, skull)


def _eyes(head, r, iris, wide, way=(.42, -1, .02), at=(.128, -.42, .215), lid=None):
    for s, _ in SIDES:
        c = (s*at[0], *at[1:])
        eye(head, head, s, c, r, way, iris, wide, wide*.68)
        if lid:
            color, low = lid
            head.clay(both(ell(c, r*1.13), half(np.array(c)+(0, 0, low*r), (s*.15, .1, -1)), .008), color, 90, r*.13, "fur", .03, .05)


def _finish():
    shade = {p.name: [p.name] for p in Clay.parts}
    for s in "LR":
        shade["Fluegel"+s] = shade["Hand"+s] = ["Fluegel"+s, "Hand"+s]
    bake(Clay.parts, .22, strength=.6, floor=False, seen=shade)


def dompfaff():
    """Bullfinch: mail pilot, retired, still wears the goggles."""
    coat = dict(back="7f8fb4", breast="f2553f", belly="ffd2b0", rump="fff3e0", wing="43466e", bar="fff0dc", quill="2d2743", tip="4b4a78", feet="8a4a3c")

    def face(q, n):
        c = mix("f2553f", "7f8fb4", (q[:, 1]+.2)/.05+.3*noise(q, 20, 2))
        cap = np.maximum((q[:, 2]-.2)/.02, (.43+q[:, 1])/-.02)
        return mix(c, "2a2138", cap+.4*noise(q, 24, 7))

    def goggles(head, skull):
        _eyes(head, .074, ("4a2210", "b8702c"), .84, lid=("463a5c", .5))
        o = np.array((0, -.26, .2))
        way = skull.on(o, [(cos(a), .15*sin(a)-.12, .62+.38*sin(a)) for a in np.linspace(-1.9, pi+1.9, 26)])
        head.clay(tube([(*q, .02) for q in way], 0), "7a4326", 260, .011, "leather", .08)
        for s, _ in SIDES:
            m, out = (V(v) for v in (skull.on(o, [(s*.36, -.62, .78)])[0], skull.normal(skull.on(o, [(s*.36, -.62, .78)]))[0]))
            turn = out.to_track_quat('Z', 'Y')
            head.use("gold").lathe(m, [(.062, -.02), (.07, .0), (.066, .035), (.05, .038), (.048, .028)], "ffb93d", 14, turn)
            head.use("glass").lathe(m, [(.05, .03), (.03, .04), (.0, .043)], "8fd0e0", 14, turn)
    _bird(coat, face, (.1, .095, "5a4a5e", .012), goggles)
    _finish()


def blaumeise():
    """Blue tit: tiny, startled, always first at the picnic. The daisy is a present."""
    coat = dict(back="7da05a", breast="ffd23f", belly="fff0b0", rump="8fb868", wing="3f86c9", bar="fffaf0", quill="2b5da6", tip="7fc0ee", feet="5b6a92")

    def face(q, n):
        c = mix("fffaf0", "7da05a", (q[:, 1]+.16)/.04)
        return mix(c, "2a3a6e", spot(q, (0, -.45, .02), (.075, .12, .06), .3))

    def daisy(head, skull):
        _eyes(head, .074, ("2a1712", "6b3a1c"), .92)
        band = ((0, -.6, .2, .02), (.13, -.5, .205, .036), (.3, -.3, .2, .032), (.27, -.12, .16, .03), (.15, -.02, .13, .03))
        mask = join(.01, *[tube([(s*x, y, z, r) for x, y, z, r in band], 5) for s, _ in SIDES])
        head.clay(patch(skull, mask, .013, .005), "2a3a6e", 620, .0095, "fur", .02, grain=flow((0, -.55, .15)))
        cap = half((0, -.45, .3), (0, -.32, -1))
        head.clay(patch(skull, cap, .008, .004), lambda q, n: mix("1f5fa8", "3f96dc", .4+.7*n[:, 2]), 620, .012, "fur", .05, grain=flow((0, -.55, .15)))
        stem = [(.13, -.55, .105), (0, -.555, .118), (-.1, -.56, .09), (-.16, -.55, .05)]
        head.use("leaf").path(stem, .009, "5f9a35", 5)
        flower(head, (.15, -.555, .11), (.5, -.8, .35), .062, "fffaf0", "ffc23c", slot="cloth", n=8)
        head.leaf(stem[2], (-.13, -.56, .17), .022, LEAF)
    crest = [[(x, -.3, .37, .06), (x*1.4, -.22, .45, .034), (x*1.7, -.14, .5+.02*(x == 0), .006)] for x in (-.05, 0, .055)]
    _bird(coat, face, (.085, .052, "4a4766", .014), daisy, crest)
    _finish()


def kernbeisser():
    """Hawfinch: cracks cherry stones for a living and has just found the orchard."""
    coat = dict(back="8a5230", breast="e2a878", belly="fff0dc", rump="d08a4c", wing="6a3a2c", bar="fff6e6", quill="2f2a55", tip="5a62a8", feet="d98a70")

    def face(q, n):
        c = mix("dc8a3c", "a9a4ae", (q[:, 1]+.17)/.05+.3*noise(q, 20, 2))
        mask = np.maximum(spot(q, (0, -.5, .13), (.125, .1, .12), .25), spot(q, (0, -.42, .02), (.08, .12, .07), .25))
        return mix(c, DARK, mask)

    def loot(head, skull):
        _eyes(head, .072, ("7a2f12", "f08a3c"), .84, lid=("c4702c", .42))
        for s, _ in SIDES:
            row = skull.on((0, -.28, .19), [(s*.12, -.7, .42), (s*.4, -.7, .55), (s*.66, -.5, .5)])
            head.clay(tube([(*row[0], .022), (*row[1], .027), (*row[2], .008)], 4), "7a3f1f", 80, .011, "fur", .04)
        c = V((.02, -.66, .0))
        profile = [(0, -.93), (.45, -.84), (.82, -.5), (1, -.02), (.95, .4), (.7, .74), (.35, .86), (0, .72)]
        head.use("gloss").lathe(c, [(r*.088+.0001, z*.088) for r, z in profile], "e32543", 14, (.1, .15, 0), shade=.4)
        head.use("leaf").path([c+V((0, 0, .06)), (0, -.62, .1), (-.05, -.6, .125), (-.12, -.6, .15)], [.007, .008, .008, .013], "5c7f32", 5)
        head.leaf((-.08, -.6, .135), (-.2, -.63, .07), .045, LEAF)
    _bird(coat, face, (.17, .118, "8fa2c4", .02), loot)
    _finish()


def feder():
    """What a hit leaves in the air. The flock tints it."""
    p = Clay("Feder")
    feather(p, (0, .16, 0), (0, -.17, 0), .055, "ffffff", curl=.05, n=7)
    p.use("wood").rod((0, .15, .0), (0, .23, -.012), .006, "fff6e0", 4)
