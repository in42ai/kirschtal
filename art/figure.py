"""The village picker, her gloves and everything she can wear.

avatar.gd moves every node here: knees, head, eyes, lids, braids and the ends of the
scarf. Schuerze, Zopf and Zoepfe stay white because the game tints them per player.
"""
from math import cos, pi, sin

import numpy as np
from mathutils import Euler, Quaternion, Vector as V

from forms import angles, rgb, transform
from clay import (Clay, bake, block, both, cut, ell, half, hoop, join, mix, noise, tube)

SKIN, SKIN_LIT, BLUSH = "e2945f", "f7bb86", "e4604c"
LINEN, LINEN_DEEP = "fff3da", "d9b88c"
DENIM, DENIM_LIT = "27366b", "4a62a8"
LEATHER, LEATHER_LIT = "8a4a22", "cf8038"
TOE = "e8a04a"
SOLE = "33212b"
RED, RED_DEEP = "ea2f3c", "a3122f"
STRAW, STRAW_DARK, STRAW_LIT = "efab42", "c97c26", "ffcf70"
GOLD = "ffb52e"
CREAM = "fff4dc"
LEAF = "5f9c36"
KNEE = .455
NECK = (0, .015, 1.15)


def towards(n):
    return V(n).to_track_quat('-Y', 'Z')


def trousers():
    waist = Clay("Hose")
    hips = join(.08, ell((0, .016, .69), (.245, .178, .13)), ell((-.14, .008, .64), (.125, .135, .11)), ell((.14, .008, .64), (.125, .135, .11)))
    waist.clay(hips, DENIM, 380, .018)
    for s, name in ((-1, "BeinL"), (1, "BeinR")):
        x = s*.155
        p = Clay(name, (x, 0, .662), waist)
        fold = lambda q, x=x: .007*np.sin(q[:, 2]*58+3*np.sin(np.arctan2(q[:, 1], q[:, 0]-x)*2))
        faded = lambda q, n: mix(DENIM, DENIM_LIT, .1+.55*np.clip(-n[:, 1], 0, 1)*np.exp(-((q[:, 2]-.48)/.07)**2)+.12*noise(q, 20, 2))
        p.clay(tube([(x-s*.016, .004, .64, .11), (x-s*.006, -.004, .54, .119), (x, 0, KNEE, .12)], 4).shift(fold), faded, 380, .014, edge=.09)
        # Thigh and shin share a round knee, so any bend stays closed.
        p = Clay("Stiefel"+name[-1], (x, 0, KNEE), p)
        p.clay(tube([(x, 0, KNEE, .12), (x+s*.004, .0, .42, .124), (x+s*.006, .0, .375, .124)], 4).shift(fold), faded, 330, .014, edge=.09)
        if s > 0:  # Patched with a scrap of the scarf.
            spot = tube([(x, 0, .5, .124), (x, 0, .4, .127)], 0)
            q = spot.on((x, 0, .435), [(-.05, -1, 0)])[0]
            patch = both(spot.shift(lambda m: .012+fold(m)), block(q, (.115, .12, .1), .02, (0, .16, 0)), .01)
            p.clay(patch, lambda m, n: mix(RED_DEEP, RED, .6+.4*n[:, 2]), 130, .011, edge=.09)
            for i, a in enumerate(angles(10)):
                o = patch.on(q+(0, .03, 0), [(cos(a)*1.0, -.75, sin(a)*.85)])[0]
                p.use("cloth").rod(o-(cos(a)*.006, 0, sin(a)*.006), o+(cos(a)*.012, 0, sin(a)*.012), .0036, CREAM, 4)
        cuff = hoop((x+s*.006, 0, .352), .112, (.034, .044)).shift(lambda q: .004*np.sin(np.arctan2(q[:, 1], q[:, 0]-x)*6))
        p.clay(cuff, "6f88c9", 240, .013)
        # Knitted sock between cuff and boot.
        for i in range(2):
            p.clay(hoop((x, .004, .302-i*.03), .098, (.024, .019)), RED if i else CREAM, 130, .011)
        # Boot: round toe, bent ankle, padded collar.
        boot = join(.07, tube([(x, .035, .12, .108), (x, .022, .245, .106)], 0), ell((x, .055, .1), (.118, .118, .1)),
                    ell((x+s*.012, -.13, .1), (.13, .185, .095)))
        boot = boot.shift(lambda q: .007*np.sin(q[:, 2]*80+q[:, 1]*42)*np.exp(-((q[:, 1]+.05)/.07)**2)*np.clip((q[:, 2]-.1)/.05, 0, 1))
        boot = cut(boot, half((0, 0, .046), (0, 0, 1)), .01)
        p.clay(boot, lambda q, n: mix(LEATHER, LEATHER_LIT, .42+.3*n[:, 2]+.22*noise(q, 17, 6)), 700, .013, "leather", .07)
        cap = both(boot.shift(lambda q: .011+0*q[:, 0]), half((x, -.2, .1), (0, 1, -.25)), .015)
        p.clay(cap, lambda q, n: mix(LEATHER_LIT, TOE, .55+.5*n[:, 2]), 260, .012, "leather", .05)
        p.clay(hoop((x, .022, .252), .1, (.03, .026)), "e0a15c", 200, .012, "leather")
        tread = join(.05, ell((x, .06, .03), (.13, .128, .07)), ell((x+s*.012, -.13, .03), (.146, .205, .07)))
        tread = both(tread, both(half((0, 0, .056), (0, 0, 1)), half((0, 0, .002), (0, 0, -1))), .012)
        tread = cut(tread, block((x, -.005, .0), (.4, .055, .036), .01), .01)
        p.clay(tread, SOLE, 300, .012, "leather", .05)
        top = boot.on((x, -.02, .1), [(0, -sin(t), cos(t)) for t in (.42, .66, .9, 1.12)])
        for i, q in enumerate(top):
            w = .06-.003*i
            p.use("cloth")
            p.path([q+(-w, .012, -.004), q+(-w*.3, -.008, .013), q+(w, .006, .004)], .0095, CREAM, 5)
            for t in (-1, 1):
                p.use("gold").ball(q+(t*w, .008, .0), .0125, GOLD, 6)
        p.use("cloth")
        k = top[0]+(0, -.012, .022)
        for t in (-1, 1):
            p.path([k, k+(t*.05, -.012, .028), k+(t*.082, -.012, -.004), k+(t*.022, -.016, -.006)], .009, CREAM, 5)


def torso():
    chest = join(.09, ell((0, .008, .82), (.245, .18, .2)), ell((0, .006, .985), (.225, .155, .13)),
                 ell((-.2, 0, 1.03), (.095, .09, .075)), ell((.2, 0, 1.03), (.095, .09, .075)))
    return chest.shift(lambda q: .006*np.sin(q[:, 2]*48+4*np.sin(np.arctan2(q[:, 1], q[:, 0])*2)))


def head_shape():
    skull = join(.1, ell((0, .0, 1.385), (.298, .272, .245)), ell((0, -.045, 1.262), (.235, .212, .148)),
                 ell((-.135, -.125, 1.268), (.105, .1, .082)), ell((.135, -.125, 1.268), (.105, .1, .082)))
    return skull, join(.035, skull, ell((0, -.292, 1.318), (.043, .05, .037)), ell((0, -.225, 1.165), (.075, .05, .035)))


def body():
    """Shirt, bandana and buttons, without the head."""
    p = Clay("Koerper")
    chest = torso()
    p.clay(chest, lambda q, n: mix(LINEN_DEEP, LINEN, .55+.45*n[:, 2]+(q[:, 2]-.85)*1.5), 620, .016)
    p.clay(tube([(0, .01, 1.02, .1), (0, -.005, 1.17, .098)], 0), SKIN, 140, .015, "skin")

    # Bandana with a front fold, knot and polka dots.
    wrap = hoop((0, -.005, 1.098), (.186, .168), (.074, .046), (.06, 0, 0))
    wrap = wrap.shift(lambda q: .01*np.sin(np.arctan2(q[:, 1], q[:, 0])*5+q[:, 2]*55))
    bib = both(chest.shift(lambda q: .03+0*q[:, 0]), both(both(half((0, 0, 1.09), (0, 0, 1)), half((0, -.02, 0), (0, 1, 0))),
               both(half((0, 0, .885), (.78, 0, -1)), half((0, 0, .885), (-.78, 0, -1)))), .02)
    scarf = join(.035, wrap, bib)
    p.clay(scarf, lambda q, n: mix(RED_DEEP, RED, .5+.55*n[:, 2]-.3*n[:, 1]), 900, .0125, edge=.05)
    for x, z in ((-.12, 1.045), (.0, 1.035), (.115, 1.05), (-.055, .985), (.06, .982), (.002, .93), (-.2, 1.09), (.2, 1.092)):
        q = scarf.on((0, 0, z), [(x, -.2, 0)])[0]
        p.use("cloth").ball(q, (.0155, .006, .0155), CREAM, 8, towards(scarf.normal(q[None])[0]), shade=0)
    p.clay(ell((.0, .205, 1.09), (.05, .042, .042)), RED, 110, .012)
    ends = Clay("Halstuch", (0, .215, 1.09), p)
    for s in (-1, 1):
        tail = tube([(s*.012, .215, 1.085, .02), (s*.07, .262, 1.03, .036), (s*(.105+.015*s), .272, .93-.02*s, .046)], 5, ((0, 1, .25), .3))
        ends.clay(tail, lambda q, n: mix(RED_DEEP, RED, .55+.5*n[:, 2]), 170, .011, edge=.08)
        for x, z in ((.075, 1.02), (.09, .965), (.12, .94)):
            q = tail.on((s*x, .262, z), [(0, 1, 0)])[0]
            ends.use("cloth").ball(q, (.012, .005, .012), CREAM, 7, shade=0)
    for s in (-1, 1):
        q = chest.shift(lambda k: .034+0*k[:, 0]).on((0, 0, .985), [(s*.125, -.2, 0)])[0]
        p.use("gold").ball(q, (.031, .014, .031), GOLD, 12, towards(chest.normal(q[None])[0]))
        p.use("gold").ball((s*.292, -.052, 1.03), .043, GOLD, 10)
    # A cherry badge on the bib pocket.
    for s in (-1, 1):
        q = chest.shift(lambda k: .052+0*k[:, 0]).on((0, 0, .832), [(s*.021, -.2, 0)])[0]
        p.use("gloss").ball(q, (.0185, .009, .0185), RED, 10)
        p.use("cloth").path([q+(0, -.004, .014), q+(-s*.008, -.006, .034), (0, q[1]-.004, .882)], .004, LEAF, 4)


def face():
    """Head and eyes. Blick holds both irises and slides, Lider drops over them from above."""
    p = Clay("Kopf", NECK, next(q for q in Clay.parts if q.name == "Koerper"))
    look = Clay("Blick", (0, -.25, 1.36), p)
    lids = Clay("Lider", (0, -.25, 1.462), p)
    skull, head = head_shape()
    front = lambda x, z: head.on((0, 0, z), [(x, -np.sqrt(max(.0001, .3**2-x*x)), 0)])[0]
    # A crescent with raised corners, a little higher on her left.
    mouth = cut(ell((.004, -.25, 1.248), (.08, .13, .064), (0, -.08, 0)), ell((.004, -.25, 1.352), (.108, .3, .094), (0, -.08, 0)), .014)

    def complexion(q, n):
        c = mix(SKIN, SKIN_LIT, .5+.32*n[:, 2]-.25*n[:, 1]+.06*noise(q, 8, 3))
        for s in (-1, 1):
            c = mix(c, BLUSH, .66*np.exp(-(((q[:, 0]-s*.182)/.06)**2+((q[:, 2]-1.268)/.042)**2))*(q[:, 1] < 0))
        return mix(c, BLUSH, .5*np.exp(-((q[:, 0]/.04)**2+((q[:, 2]-1.315)/.035)**2+((q[:, 1]+.33)/.035)**2)))
    smile = head.shift(lambda q: .012*np.exp(-(((np.abs(q[:, 0])-.125)/.04)**2+((q[:, 2]-1.292)/.03)**2))*(q[:, 1] < 0)
                       - .008*np.exp(-(((np.abs(q[:, 0])-.094)/.014)**2+((q[:, 2]-1.268)/.018)**2))*(q[:, 1] < 0))
    p.clay(cut(smile, mouth, .011), complexion, 2500, .0112, "skin", .02, .1)
    p.clay(both(head.shift(lambda q: -.028+0*q[:, 0]), ell((.006, -.22, 1.235), (.1, .14, .082)), .01), "7a1a2c", 150, .012, "skin", 0)
    row = both(mouth.shift(lambda q: .008+0*q[:, 0]), cut(ell((.004, -.25, 1.3), (.09, .3, .069), (0, -.08, 0)), tube([(.004, -.4, 1.219, .0085), (.004, -.1, 1.219, .0085)], 0), .008), .004)
    teeth = both(head.shift(lambda q: -.011+0*q[:, 0]), row, .005)  # The gap in front is hers.
    p.clay(teeth, "fffaf0", 260, .0052, "gloss", 0, 0)
    p.clay(both(head.shift(lambda q: -.011+0*q[:, 0]), both(mouth.shift(lambda q: .006+0*q[:, 0]), ell((.012, -.26, 1.178), (.05, .1, .03)), .006), .008), "f0717c", 120, .0075, "gloss", 0, 0)
    for s in (-1, 1):
        ear = cut(ell((s*.302, .012, 1.33), (.042, .05, .074), (0, s*.2, .1*s)), ell((s*.338, -.012, 1.335), (.026, .03, .045)), .015)
        p.clay(ear, lambda q, n: mix(SKIN_LIT, BLUSH, .35*np.clip((np.abs(q[:, 0])-.3)*20, 0, 1)), 200, .011, "skin", .05)
        at = front(s*.117, 1.362)
        n = head.normal(at[None])[0]*[1, 1, .35]
        n /= np.linalg.norm(n)
        rot = towards(n)
        m = np.array(rot.to_matrix())
        o = at-n*.008
        white = ell(o, (.061, .029, .073), rot)
        p.clay(white, "fffdf6", 210, .0085, "gloss", 0, 0)
        gaze = white.on(o, [n+np.array([.05, 0, -.03])])[0]
        z0 = gaze[2]
        look.clay(ell(gaze, (.0505, .0105, .0615), rot), lambda q, k, z0=z0: mix("eb9a3c", "43200f", .5+(q[:, 2]-z0)*12), 200, .0065, "gloss", 0, 0)
        look.clay(ell(gaze+n*.0055, (.0295, .0085, .0385), rot), "1c0f14", 110, .0055, "gloss", 0, 0)
        out = gaze+n*.0125
        look.use("gloss").ball(out+(-.0165, 0, .02), (.0155, .0055, .018), "ffffff", 10, rot, shade=0)
        look.use("gloss").ball(out+(.018, 0, -.022), (.008, .004, .009), "ffffff", 8, rot, shade=0)
        # The upper lid rests on the iris, the cheek pushes the lower one up.
        open_ = ell(o+m@np.array([0, 0, -.05]), (.115, .2, .09), rot)
        p.clay(cut(ell(o, (.0685, .037, .081), rot), open_, .006), lambda q, k: mix(SKIN, SKIN_LIT, .25+.5*k[:, 2]), 170, .0082, "skin", 0, 0)
        p.clay(both(ell(o, (.0665, .034, .0785), rot), ell(o+m@np.array([0, 0, -.127]), (.1, .2, .074), rot), .006), lambda q, k: mix(SKIN, SKIN_LIT, .5+.5*k[:, 2]), 130, .0082, "skin", 0, 0)
        across = np.linspace(-.064, .064, 9)[::s]
        rim = [white.shift(lambda q: .007+0*q[:, 0]).on(o, [m@np.array([x, -.02, -.05+.09*np.sqrt(1-(x/.115)**2)])])[0] for x in across]
        lash = [(*q, r) for q, r in zip(rim, (.004, .0075, .01, .0115, .0122, .0126, .0128, .0125, .011))]
        end = rim[-1]
        lash.append((*(end+m@np.array([s*.019, .002, .013])), .0028))
        p.clay(tube(lash, 3), "2c1518", 200, .0065, "cloth", 0, 0)
        p.clay(tube([(*(end+m@np.array([-s*.004, 0, -.002])), .007), (*(end+m@np.array([s*.018, .002, -.006])), .0025)], 0), "2c1518", 40, .0055, "cloth", 0, 0)
        # Closed: a round pillow that hides lash and all, with a content little arc.
        shell = both(head.shift(lambda q: .041+0*q[:, 0]), tube([(*(o+n*.1), .081), (*(o-n*.04), .081)], 0, (m[:, 2], 1.14)), .05)
        lids.clay(shell, lambda q, k: mix(SKIN, SKIN_LIT, .35+.45*k[:, 2]), 320, .0095, "skin", 0, 0)
        arc = [shell.on(o, [m@np.array([x, -.055, -.03+.03*(x/.06)**2])])[0] for x in np.linspace(-.062, .062, 8)[::s]]
        lids.clay(tube([(*q, r) for q, r in zip(arc, (.004, .008, .01, .011, .0115, .0115, .0105, .008))], 3), "2c1518", 130, .0065, "cloth", 0, 0)
        for x, z in ((.052, -.022), (.036, -.036)):
            q = shell.on(o, [m@np.array([s*x, -.055, z])])[0]
            lids.use("cloth").rod(q, q+m@np.array([s*.014, .0, -.014]), .005, "2c1518", 5, .0015)
        lift = .012 if s > 0 else 0  # One brow is always up to something.
        brow = [front(s*bx, bz)+(0, -.007, 0) for bx, bz in ((.06, 1.474+lift*.4), (.113, 1.499+lift), (.175, 1.478+lift*.8))]
        p.clay(tube([(*q, r) for q, r in zip(brow, (.0135, .0155, .0055))], 5), "5b2a1c", 110, .008, "fur", .02)
    # A plaster from the last climb.
    q = front(-.2, 1.225)
    k = head.normal(q[None])[0]
    r = towards(k)@Quaternion((0, 1, 0), .5)
    p.clay(both(head.shift(lambda m: .007+0*m[:, 0]), block(q, (.082, .06, .032), .013, r), .005), "f3c08a", 130, .0075, "cloth", .04, 0)
    p.clay(both(head.shift(lambda m: .0105+0*m[:, 0]), block(q, (.03, .06, .025), .007, r), .004), "ffe9cf", 60, .0075, "cloth", .03, 0)


def freckles():
    """Added after bake(), or they would cast tiny dark stars on her cheeks."""
    p = next(q for q in Clay.parts if q.name == "Kopf")
    head = head_shape()[1]
    for s in (-1, 1):
        for x, z in ((.145, 1.287), (.18, 1.3), (.21, 1.284)):
            q = head.on((0, 0, z), [(s*x, -np.sqrt(.09-x*x), 0)])[0]
            n = head.normal(q[None])[0]
            p.use("skin").ball(q+n*.003, (.0075, .0045, .0065), "c26a3e", 6, towards(n), shade=0)


def apron():
    """White here, dyed in the player's colour by the game."""
    p = Clay("Schuerze")
    chest = torso()
    skirt = join(.06, ell((0, .016, .745), (.292, .222, .16)), tube([(0, .016, .66, .276), (0, .016, .585, .304)], 0, ((0, 1, 0), .8)))
    skirt = skirt.shift(lambda q: .013*np.clip((.7-q[:, 2])/.16, 0, 1)*np.sin(np.arctan2(q[:, 1], q[:, 0])*9))
    skirt = both(skirt, both(half((0, 0, .535), (0, 0, -1)), half((0, 0, .865), (0, 0, 1))), .02)
    skirt = cut(skirt, ell((0, .016, .5), (.275, .215, .13)), .015)
    dye = lambda q, n: mix("d6d6d6", "ffffff", .6+.4*n[:, 2]+(q[:, 2]-.6)*1.4)
    p.clay(skirt, dye, 1000, .015, edge=.09)
    front = both(chest.shift(lambda q: .024+0*q[:, 0]), block((0, -.25, .92), (.345, .4, .235), .035), .014)
    back = both(chest.shift(lambda q: .022+0*q[:, 0]), block((0, .25, .87), (.3, .4, .17), .035), .014)
    p.clay(front, dye, 420, .013, edge=.09)
    p.clay(back, dye, 240, .014, edge=.09)
    pocket = both(chest.shift(lambda q: .038+0*q[:, 0]), block((0, -.25, .85), (.17, .4, .125), .025), .01)
    p.clay(pocket, "f4f4f4", 260, .01, edge=.09)
    band = [chest.shift(lambda q: .046+0*q[:, 0]).on((0, 0, .908), [(x, -.2, 0)])[0] for x in np.linspace(-.082, .082, 5)]
    p.clay(tube([(*q, .0115) for q in band], 3), "c9c9c9", 100, .009)
    ring = skirt.shift(lambda q: .004+0*q[:, 0]).on((0, .016, .79), [(cos(a), sin(a), 0) for a in angles(24)])
    p.clay(tube([(*q, .021) for q in np.vstack([ring, ring[:1]])], 0, ((0, 0, 1), 1.35)), "d2d2d2", 330, .012, edge=.06)
    for s in (-1, 1):
        lay = [((0, -.02, .975), (s*.13, -.2, 0)), ((0, 0, 1.0), (s*.145, -.1, .09)), ((0, 0, 1.0), (s*.15, .02, .12)),
               ((0, 0, 1.0), (s*.12, .12, .075)), ((0, 0, .95), (s*.05, .2, 0)), ((0, 0, .88), (-s*.06, .2, 0))]
        path = [chest.on(o, [d])[0]+np.array(d)/np.linalg.norm(d)*.014 for o, d in lay]
        p.clay(tube([(*q, .031) for q in path], 5, ((.0, .55, 1), .4)), "f0f0f0", 260, .012, edge=.06)
        # Side pockets with a hem.
        spot = skirt.on((0, .016, .69), [(s*.2, -.2, 0)])[0]
        rot = towards(skirt.normal(spot[None])[0]*[1, 1, .2])
        p.clay(both(skirt.shift(lambda q: .013+0*q[:, 0]), block(spot, (.125, .16, .115), .022, rot), .01), "f0f0f0", 180, .011, edge=.09)
    # Running stitch round the hem and the bib.
    p.use("cloth")
    hem = skirt.shift(lambda q: .002+0*q[:, 0]).on((0, .016, .575), [(cos(a), sin(a), 0) for a in angles(72)])
    for i in range(0, 72, 3):
        p.rod(hem[i], hem[(i+1) % 72], .0052, "a9a9a9", 4)
    for x0, z0, x1, z1 in ((-.142, .85, -.142, 1.0), (-.142, 1.0, .142, 1.0), (.142, 1.0, .142, .85)):
        n = 7
        row = [chest.shift(lambda q: .025+0*q[:, 0]).on((0, 0, z0+(z1-z0)*t), [(x0+(x1-x0)*t, -.2, 0)])[0] for t in np.linspace(0, 1, 2*n)]
        for a, b in zip(row[::2], row[1::2]):
            p.rod(a, b, .0048, "a9a9a9", 4)


def hair():
    """White here as well, dyed to one of four hair colours."""
    head = next(q for q in Clay.parts if q.name == "Kopf")
    p = Clay("Zopf", (0, .05, 1.4), head)
    strands = lambda q: .009*np.sin(np.arctan2(q[:, 0], q[:, 1]+.02)*17+2.5*np.sin(q[:, 2]*9))
    cap = ell((0, .052, 1.388), (.345, .315, .3)).shift(strands)
    cap = cut(cap, ell((0, -.36, 1.27), (.292, .33, .285)), .04)
    cap = cut(cap, half((0, 0, 1.13), (0, 0, 1)), .05)
    tone = lambda q, n: mix("b4b4b4", "ffffff", .62+.4*n[:, 2]+.4*np.sin(np.arctan2(q[:, 0], q[:, 1]+.02)*17+2.5*np.sin(q[:, 2]*9))*.5)
    p.clay(cap, tone, 1150, .015, "fur", .09)
    # Fringe: overlapping locks swept to one side.
    for i, row in enumerate([
            [(.11, -.2, 1.575, .045), (.0, -.282, 1.54, .056), (-.12, -.29, 1.49, .05), (-.215, -.232, 1.415, .014)],
            [(.13, -.19, 1.575, .04), (.055, -.28, 1.54, .05), (-.02, -.315, 1.505, .04), (-.082, -.31, 1.462, .01)],
            [(.1, -.2, 1.575, .04), (.165, -.25, 1.53, .05), (.225, -.225, 1.47, .044), (.262, -.165, 1.38, .012)],
            [(-.12, -.18, 1.565, .045), (-.225, -.19, 1.49, .052), (-.285, -.13, 1.39, .042), (-.292, -.115, 1.3, .012)],
            [(.18, -.15, 1.565, .045), (.265, -.13, 1.48, .05), (.302, -.09, 1.37, .036), (.3, -.1, 1.285, .01)]]):
        lock = tube(row, 6, ((0, 1, .35), .62)).shift(lambda q, k=i: .0045*np.sin(q[:, 2]*70+q[:, 0]*70+k))
        p.clay(lock, lambda q, n: mix("bdbdbd", "ffffff", .55+.5*n[:, 2]-.2*n[:, 1]), 230, .011, "fur", .1)
    # Braids: each lump tucks under the next. They swing from behind the ears.
    p = Clay("Zoepfe", (0, .05, 1.25), head)
    for s in (-1, 1):
        for i in range(6):
            t = i/5
            c = np.array([s*(.318+.028*sin(t*2.6)), .052-.115*t, 1.235-.072*i])
            w = 1.08-.3*t
            for k in (-1, 1):
                q = c+(s*.0+k*.026*w, -.008*k, -.018*(k == 1))
                lump = ell(q, (.049*w, .055*w, .05*w), (0, k*.62, 0)).shift(lambda m, k=k: .0035*np.sin((m[:, 0]*k+m[:, 2])*120))
                p.clay(lump, lambda m, n: mix("b0b0b0", "ffffff", .5+.55*n[:, 2]-.15*n[:, 1]), 84, .0125, "fur", .08)
        c = np.array([s*.322, -.072, .8])
        p.clay(tube([(*c, .034), (c[0]+s*.006, c[1]-.01, c[2]-.055, .04), (c[0]+s*.012, c[1]-.012, c[2]-.105, .008)], 4).shift(
            lambda m: .004*np.sin(np.arctan2(m[:, 1]+.08, m[:, 0]-s*.322)*7)), "e8e8e8", 120, .011, "fur", .08)
    ties = Clay("Schleifen", (0, .05, 1.25), p)
    for s in (-1, 1):
        ties.clay(hoop((s*.322, -.07, .824), .031, (.0185, .021)), RED, 110, .009)
        for k in (-1, 1):
            ties.clay(ell((s*.322+k*.043, -.11, .83), (.04, .016, .027), (0, k*.5, 0)), RED, 70, .009)
        ties.clay(ell((s*.322, -.114, .828), (.016, .014, .016)), RED_DEEP, 50, .008)


def headwear(name):
    return Clay(name, (0, .02, 1.56), next(q for q in Clay.parts if q.name == "Kopf"))


def straw():
    p = headwear("Hut0")
    tip = -.13
    base = np.array([0, .025, 1.531])

    def place(r, a, z):
        # The brim dips at the sides and curls up in front.
        out = max(0, (r-.3)/.24)
        z = z+out*out*(.034*cos(2*a+.35)+.012*sin(5*a+1)-.012)
        x, y = r*cos(a), r*sin(a)*(1-.03*out)
        return V(base+(x, y*cos(tip)-z*sin(tip), y*sin(tip)+z*cos(tip)))
    rows = [(.545, -.004), (.54, .012)]
    rows += [(.54-.0235*i, .016+.0045*(i % 2)+.0016*i) for i in range(1, 10)]
    rows += [(.312, .04), (.3, .075), (.296, .115), (.291, .155), (.284, .195), (.268, .231), (.238, .257),
             (.196, .268), (.148, .262), (.1, .253), (.05, .249), (.001, .248)]
    under = [(.545, -.004), (.46, -.008), (.38, -.006), (.3, .0), (.28, .05)]
    n = 60
    rng = np.random.default_rng(8)

    def weave(rows, flip, plain):
        points, colors, faces = [], [], []
        for i in range(len(rows)-1):
            for j in range(n):
                a0, a1 = (j+.5*(i % 2))*2*pi/n, (j+1+.5*(i % 2))*2*pi/n
                quad = [place(rows[i][0], a0, rows[i][1]), place(rows[i][0], a1, rows[i][1]),
                        place(rows[i+1][0], a1, rows[i+1][1]), place(rows[i+1][0], a0, rows[i+1][1])]
                k = len(points)
                faces.append(tuple(range(k, k+4)) if not flip else tuple(range(k+3, k-1, -1)))
                points += quad
                tone = mix(STRAW_DARK if plain else STRAW, STRAW if plain else STRAW_LIT, rng.random()*.6+.4*((i+j) % 2))
                colors += [tuple(tone)]*2+[tuple(tone*.84)]*2
        p.use("straw").add(points, faces, colors, False, .1)
    weave(rows, False, False)
    weave(under, True, True)
    for i in range(26):  # Frayed ends round the edge.
        a = rng.uniform(0, 2*pi)
        q = place(.54, a, .002)
        p.use("straw").rod(q, q+V((cos(a+rng.uniform(-.5, .5))*.04, sin(a)*.04, rng.uniform(-.02, .02))), .004, STRAW_LIT, 4, .001)
    # Ribbon with a loose bow at the back.
    band = [[place(r, a, z) for a in angles(40)] for r, z in ((.306, .046), (.318, .052), (.312, .088), (.306, .122), (.295, .126))]
    p.use("cloth").strips(band, RED, True, True, .1)
    knot = np.array(place(.325, pi/2-.5, .086))
    for k in (-1, 1):
        p.clay(tube([(*knot, .014), (*(knot+(k*.06, .034, .026)), .046), (*(knot+(k*.108, .026, .004)), .022)], 5, ((0, 1, .2), .42)), RED, 130, .01, edge=.08)
        p.clay(tube([(*knot, .014), (*(knot+(k*.04, .062, -.036)), .03), (*(knot+(k*.066, .118, -.062)), .036)], 5, ((0, .35, 1), .28)), RED_DEEP, 110, .01, edge=.08)
    p.clay(ell(knot+(0, .012, 0), (.026, .022, .026)), RED_DEEP, 60, .009)
    # Cherries and a daisy tucked into the band.
    c = np.array(place(.35, -.72, .07))
    for d, r in (((.034, -.02, -.012), .052), ((-.05, -.034, .0), .048)):
        o = c+d
        p.clay(cut(ell(o, r), ell(o+(0, 0, r*1.18), r*.36), .02), lambda q, n: mix(RED_DEEP, "f5263a", .55+.5*n[:, 2]), 240, .009, "gloss", 0, .15)
        p.use("cloth").path([o+(0, 0, r*.8), o+(-d[0]*.4, .012, r+.045), c+(.0, .03, .135)], .0062, "5a7d2c", 5)
    top = c+(0, .03, .135)
    for d, w in (((.13, .012, .035), .043), ((-.105, .02, .06), .036)):
        blade(p, top, top+np.array(d), w)
    f = np.array(place(.335, -1.52, .078))
    for a in angles(9):
        p.use("cloth").ball(f+(cos(a)*.034, -.008, sin(a)*.034), (.021, .007, .0125), "ffffff", 6, (0, -a, 0), shade=.05)
    p.use("cloth").ball(f+(0, -.012, 0), (.0175, .011, .0175), "ffc02e", 8)


def around(q, c=(0, .04)):
    return np.arctan2(q[:, 1]-c[1], q[:, 0]-c[0])


def chef():
    """Risen like dough and leaning over, with the spoon always at hand."""
    p = headwear("Hut1")
    brim = both(ell((0, .015, 1.56), (.392, .378, .5)), both(half((0, .04, 1.635), (.05, .1, 1)), half((0, .04, 1.505), (0, .13, -1))), .03)
    pleats = lambda q: .011*np.cos(around(q)*15+q[:, 2]*3)*np.clip((1.84-q[:, 2])/.12, 0, 1)
    puff = join(.09, ell((.03, .03, 1.79), (.4, .385, .165)), ell((.17, .06, 1.88), (.255, .27, .13)), ell((-.12, .0, 1.885), (.22, .235, .1)),
                tube([(0, .02, 1.62, .35), (0, .03, 1.7, .355)], 0)).shift(pleats)
    puff = cut(puff, half((0, .04, 1.6), (0, 0, 1)), .02)
    p.clay(puff, lambda q, n: mix("e9d3bd", "fffdf6", .5+.45*n[:, 2]+.35*np.cos(around(q)*15+q[:, 2]*3)*(q[:, 2] < 1.8)), 1500, .02, edge=.05)
    p.clay(brim, lambda q, n: mix("ecdcc8", "fffaf0", .6+.4*n[:, 2]), 520, .016, edge=.07)
    for a in angles(30):
        o = brim.on((0, .015, 1.612-.1*.35*sin(a)), [(cos(a), sin(a), 0)])[0]
        p.use("cloth").rod(o+(sin(a)*.013, -cos(a)*.013, 0), o-(sin(a)*.013, -cos(a)*.013, 0), .0055, RED, 4)
    for s in (-1, 1):  # Embroidered cherries.
        o = brim.on((0, .015, 1.553), [(s*.032-.03, -.35, 0)])[0]
        p.use("cloth").ball(o, (.026, .011, .026), RED, 10)
        p.use("cloth").path([o+(0, -.006, .022), o+(-s*.012, -.006, .05), brim.on((0, .015, 1.618), [(-.02, -.35, 0)])[0]+(0, -.005, 0)], .0055, LEAF, 4)
    blade(p, brim.on((0, .015, 1.615), [(-.02, -.35, 0)])[0]+(0, -.006, 0), brim.on((0, .015, 1.607), [(.065, -.35, 0)])[0]+(0, -.012, 0), .018)
    a, b = np.array([.385, -.05, 1.47]), np.array([.485, .02, 1.93])
    p.use("wood").path([a, a*.5+b*.5+(.012, 0, 0), b], (.014, .015, .013), "c9813f", 8)
    bowl = cut(ell(b+(.018, .008, .065), (.052, .03, .078), (0, .25, 0)), ell(b+(.018, -.022, .068), (.038, .03, .058), (0, .25, 0)), .01)
    p.clay(bowl, lambda q, n: mix("a8622c", "e3a055", .5+.4*n[:, 2]), 230, .0095, "wood", .1)


def apple():
    """Knitted by an aunt who measured generously."""
    p = headwear("Hut2")
    form = cut(ell((0, .022, 1.585), (.405, .392, .275)), ell((.01, .045, 1.9), (.13, .12, .075)), .13)
    form = form.shift(lambda q: .012*np.cos(around(q)*5+.4)*np.clip((q[:, 2]-1.62)/.12, -.2, 1))
    stitch = lambda q: np.cos(around(q)*34)*.0045+.003*np.cos(q[:, 2]*150+3*np.abs(np.sin(around(q)*17)))
    wool = cut(form.shift(stitch), half((0, 0, 1.52), (0, .1, 1)), .02)

    def red(q, n):
        c = mix("a3122f", "ef3a40", .5+.45*n[:, 2]+38*stitch(q))
        sun = np.clip(1.15-np.hypot(q[:, 0]-.05, q[:, 1]-.05)/.17, 0, 1)*(q[:, 2] > 1.7)
        return mix(c, "f3b23c", .75*sun)
    p.clay(wool, red, 2300, .0145, "fur", .06, grain=lambda q: [(-sin(a), cos(a), 0) for a in np.arctan2([v[1]-.04 for v in q], [v[0] for v in q])])
    roll = hoop((0, .02, 1.527), (.388, .374), (.043, .047), (.1, 0, 0)).shift(lambda q: .005*np.cos(around(q)*40+q[:, 2]*70))
    p.clay(roll, lambda q, n: mix("4a7f2d", "a3cf52", .5+.45*n[:, 2]), 900, .0145, "fur", .06)
    p.clay(tube([(.01, .045, 1.8, .026), (.012, .05, 1.88, .022), (.045, .06, 1.955, .025), (.06, .062, 1.965, .03)], 5), lambda q, n: mix("5d3420", "a8703c", .5+.5*n[:, 2]), 170, .011, "fur", .08)
    a, b = np.array([.02, .05, 1.87]), np.array([-.23, -.05, 1.93])
    leaf = tube([(*a, .012), (*(a*.65+b*.35+(0, 0, .035)), .055), (*(a*.3+b*.7+(0, 0, .03)), .05), (*b, .006)], 6, ((.15, .3, 1), .28))
    p.clay(leaf, lambda q, n: mix("4a7f2d", "a3cf52", .4+.5*n[:, 2]), 240, .0105, "fur", .1)
    p.use("fur").path([a, a*.5+b*.5+(0, 0, .047), b*.9+a*.1+(0, 0, .014)], (.006, .006, .003), "d9ec92", 4)
    # Darned, with a button that does not match.
    o = form.on((0, .045, 1.63), [(-.2, -.3, 0)])[0]
    r = towards(form.normal(o[None])[0])
    m = np.array(r.to_matrix())
    p.clay(ell(o, (.034, .012, .034), r), "ffd34f", 90, .0085, "enamel", .05)
    for x, z in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        p.use("cloth").ball(o+m@np.array([x*.01, -.0125, z*.01]), (.0045, .003, .0045), "7a3a1c", 5, r, shade=0)


def rabbit():
    """One ear listens, the other has given up."""
    p = headwear("Hut3")
    FELT, FELT_LIT, PINK = "b98a68", "f3d6b0", "f2909a"
    fluff = lambda q: .006*noise(q, 42, 3)
    felt = lambda q, n: mix(FELT, FELT_LIT, .5+.42*n[:, 2]+.18*noise(q, 26, 5))
    cap = cut(ell((0, .02, 1.57), (.398, .384, .245)), half((0, 0, 1.485), (0, .1, 1)), .02)
    p.clay(cap.shift(fluff), felt, 900, .018, "fur", .05)
    p.clay(hoop((0, .02, 1.525), (.385, .372), (.036, .04), (.1, 0, 0)).shift(fluff), lambda q, n: mix("e2c39c", "fff4dc", .55+.45*n[:, 2]), 560, .016, "fur", .04)
    up = [(-.15, .07, 1.72, .05), (-.2, .07, 1.86, .078), (-.245, .06, 2.03, .076), (-.27, .05, 2.2, .012)]
    flop = [(.15, .07, 1.72, .05), (.2, .06, 1.86, .076), (.275, .03, 1.985, .072), (.385, -.02, 1.955, .07), (.45, -.04, 1.83, .066), (.462, -.04, 1.7, .012)]
    for row, axis, off in ((up, (.1, 1, 0), (0, -.024, 0)), (flop, (.05, 1, .12), (0, -.024, 0))):
        shape = tube(row, 6, (axis, .42))
        free = lambda q, z=row[1][2]: float(np.clip((abs(q[0])-.2)*1.6+max(0, q[2]-z)*.5, 0, .4))
        p.clay(shape.shift(fluff), felt, 520, .0145, "fur", .06, wind=free)
        inner = [(x+off[0], y+off[1], z+off[2], r*.62) for x, y, z, r in row[1:-1]]
        inner = [(*(np.array(row[0][:3])*.4+np.array(row[1][:3])*.6+off), .02)]+inner+[(*(np.array(row[-1][:3])*.6+np.array(row[-2][:3])*.4+off), .012)]
        p.clay(tube(inner, 6, (axis, .32)), lambda q, n: mix("d9707c", "ffb6b0", .5+.5*n[:, 2]), 230, .012, "cloth", .04, wind=free)
    # Face on the rim: button eyes, nose and two felt teeth.
    front = lambda x, z: cap.shift(lambda q: .012+0*q[:, 0]).on((0, .045, z), [(x, -.35, 0)])[0]
    for s in (-1, 1):
        o = front(s*.115, 1.655)
        r = towards(cap.normal(o[None])[0])
        p.clay(ell(o, (.031, .014, .031), r), "3a2430", 90, .0085, "enamel", .05)
        p.use("cloth").rod(o+(-.009, -.0165, -.006), o+(.009, -.0165, .008), .0035, CREAM, 4)
        p.use("cloth").rod(o+(-.009, -.0165, .008), o+(.009, -.0165, -.006), .0035, CREAM, 4)
        p.use("cloth").box(front(s*.017, 1.545)+(0, -.045, -.018), (.031, .013, .05), "fffaf0", (.1, 0, s*.05), .006)
    o = front(0, 1.606)
    p.clay(ell(o+(0, -.006, 0), (.034, .022, .024)), PINK, 100, .009, "fur", .05)
    for s in (-1, 1):
        for k in (-1, 1):
            a = front(s*.055, 1.6+k*.008)
            p.use("cloth").path([a, a+(s*.06, -.016, k*.012), a+(s*.115, .012, k*.028)], (.0035, .003, .0015), "8a5a40", 4)
    tail = join(.02, *[ell((x*.045, .42+y*.04, 1.6+z*.045), .05) for x, y, z in ((-1, 0, 0), (1, 0, .3), (0, 0, 1), (.4, .2, -1), (-.6, .3, -.8), (0, 1, 0))])
    p.clay(tail, lambda q, n: mix("e2c8a8", "fffaf0", .5+.5*n[:, 2]), 420, .0135, "fur", .08)
    # A carrot for later.
    a, b = np.array([.37, -.1, 1.61]), np.array([.445, -.16, 1.37])
    p.clay(tube([(*a, .036), (*(a*.5+b*.5), .028), (*b, .005)], 4).shift(lambda q: .003*np.sin(q[:, 2]*150)), lambda q, n: mix("d9601a", "ff9a3c", .5+.5*n[:, 2]), 150, .0105, "gloss", .05)
    for d in ((.02, -.03, .1), (-.03, .0, .11), (.045, .03, .085)):
        p.use("leaf", .1).path([a+(0, 0, .02), a+np.array(d)*.6+(0, 0, .02), a+d], (.008, .01, .003), LEAF, 5)


def crown():
    """Velvet, ermine and nine ripe cherries. Heavier than it looks, hence the tilt."""
    p = headwear("Krone")
    lean = (.06, -.07, 0)
    f = lambda q: np.array(transform((0, .012, 1.56), lean)(q))
    turn = Euler(lean).to_quaternion()
    fur = hoop(f((0, 0, -.015)), (.385, .378), (.044, .052), turn).shift(lambda q: .008*noise(q, 40, 2))
    p.clay(fur, lambda q, n: mix("dccdc4", "fffaf2", .5+.5*n[:, 2]), 560, .0165, "fur", .05)
    for i, a in enumerate(angles(13)):
        o = fur.on(f((0, 0, -.015+.014*(-1)**i)), [turn@V((cos(a), sin(a), 0))])[0]
        k = V(fur.normal(o[None])[0]).to_track_quat('Z', 'Y')
        p.use("fur").ball(o, (.009, .017, .006), "3a2430", 6, k, shade=0)
    velvet = ell(f((0, 0, .115)), (.352, .345, .18), turn).shift(lambda q: .016*np.cos(around(q)*8)*np.clip((q[:, 2]-1.6)/.1, 0, 1))
    p.clay(velvet, lambda q, n: mix("8f0f2b", "e32543", .45+.4*n[:, 2]+.25*np.cos(around(q)*8)), 700, .018, "cloth", .06)
    band = [[f((r*cos(a), r*.98*sin(a), z)) for a in angles(48)] for r, z in ((.36, .02), (.382, .025), (.38, .04), (.375, .05), (.382, .1), (.39, .108), (.39, .124), (.365, .126))]
    p.use("gold").strips([[V(q) for q in row] for row in band], GOLD, True, True, .1)
    for i, a in enumerate(angles(9)):
        a += -pi/2
        v = lambda r, z, t=0: f((r*cos(a+t), r*.98*sin(a+t), z))
        big = i % 3 == 0
        top = .27 if big else .225
        prong = tube([(*v(.376, .1), .082), (*v(.38, .15), .05), (*v(.39, .5*top+.09), .026), (*v(.398, top), .013)], 4, ((cos(a), sin(a), 0), .24))
        p.clay(prong, GOLD, 90, .0115, "gold", .06)
        c = np.array(v(.402, top+.036))
        p.clay(cut(ell(c, .035 if big else .029), ell(c+(0, 0, .04), .013), .012), lambda q, n: mix(RED_DEEP, "f5263a", .55+.5*n[:, 2]), 90, .0095, "gloss", 0, .1)
        p.use("wood").path([c+(0, 0, .02), c+(.006, 0, .05), c+(.024, .0, .075)], .0045, "6b7a2c", 4)
        if big:
            blade(p, c+(.02, 0, .072), c+(.085, .01, .085), .02)
        gem = v(.384, .076, pi/9)
        q = V((cos(a+pi/9), sin(a+pi/9), 0)).to_track_quat('Z', 'Y')
        p.use("glass").ball(gem, (.021, .021, .013), ("2f8577", "ffd34f", "3f7fd0")[i % 3], 6, q, smooth=False)
        p.use("gold").ring(gem, .022, .005, "c9802c", 10, q, 4)


def fox():
    """A sly hood that has fallen asleep on the job. The brush hangs down behind."""
    p = headwear("Fuchs")
    RUST, RUST_LIT, WHITE = "c4461a", "ff8a3a", "fff3dd"
    tuft = lambda q: .0065*noise(q*(1, 1, .6), 46, 4)
    skull = join(.09, ell((0, .045, 1.56), (.385, .362, .27)), tube([(0, -.24, 1.62, .1), (0, -.35, 1.6, .066), (0, -.435, 1.598, .034)], 4))
    for s in (-1, 1):  # Cheek fluff down to the braids.
        skull = join(.06, skull, tube([(s*.33, -.02, 1.55, .075), (s*.375, -.04, 1.44, .062), (s*.4, -.075, 1.335, .008)], 5, ((1, .3, 0), .6)))
    hood = cut(skull, join(.04, ell((0, -.2, 1.38), (.3, .3, .145)), ell((0, .03, 1.33), (.335, .33, .2))), .025)

    def coat(q, n):
        c = mix(RUST, RUST_LIT, .45+.42*n[:, 2]+.2*noise(q, 24, 6))
        side = np.clip((np.abs(q[:, 0])-.315)/.03, 0, 1)*np.clip((1.52-q[:, 2])/.05, 0, 1)
        muzzle = np.clip((-.27-q[:, 1])/.04, 0, 1)*np.clip((1.606-q[:, 2]+.5*np.clip(np.abs(q[:, 0])-.03, 0, .1))/.02, 0, 1)
        brow = np.exp(-(((np.abs(q[:, 0])-.115)/.035)**2+((q[:, 2]-1.735)/.018)**2))*(q[:, 1] < 0)
        return mix(c, WHITE, np.clip(side+muzzle+brow, 0, 1))
    p.clay(hood.shift(tuft), coat, 1900, .0165, "fur", .06, grain=(0, 1, -.4))
    p.clay(ell((0, -.458, 1.612), (.034, .026, .026)), "2a1626", 100, .009, "gloss", .02, .1)
    front = lambda x, z: skull.on((0, .045, z), [(x, -.35, 0)])[0]
    for s in (-1, 1):
        arc = [front(s*(.115+.045*t), 1.664-.017*(1-t*t))+(0, -.006, 0) for t in np.linspace(-1, 1, 7)]
        p.use("cloth").path(arc, (.004, .0075, .009, .0095, .009, .008, .005), "3a1a22", 5)
        for t in (.55, 1):
            o = front(s*(.115+.045*t), 1.664-.017*(1-t*t))+(0, -.008, 0)
            p.use("cloth").rod(o, o+(s*.019, -.004, -.013), .0045, "3a1a22", 4, .001)
        ear = tube([(s*.2, .03, 1.75, .105), (s*.25, .04, 1.875, .075), (s*.3, .05, 1.99, .035), (s*.32, .05, 2.03, .006)], 5, ((0, 1, 0), .42))
        if s < 0:  # A fight over a chicken.
            ear = cut(ear, ell((-.365, .04, 1.91), .04), .008)
        p.clay(ear.shift(tuft), lambda q, n: mix(mix(RUST, RUST_LIT, .5+.4*n[:, 2]), "4a1c22", np.clip((q[:, 2]-1.925)/.03, 0, 1)), 330, .0145, "fur", .06)
        p.clay(tube([(s*.212, -.012, 1.79, .05), (s*.25, .004, 1.875, .042), (s*.286, .028, 1.945, .008)], 5, ((0, 1, 0), .32)), WHITE, 130, .0125, "fur", .04)
    p.use("gold").ring((.32, .03, 1.905), .023, .0055, GOLD, 12, (.3, .3, 0), 5)
    swing = lambda q: float(np.clip((1.38-q[2])*.75, 0, .4))
    brush = tube([(0, .33, 1.5, .045), (.05, .42, 1.4, .07), (.12, .455, 1.23, .115), (.12, .45, 1.04, .12), (.03, .44, .88, .075), (-.05, .46, .78, .008)], 6)
    brush = brush.shift(lambda q: .013*noise(q*(1, 1, .5), 38, 8))
    p.clay(brush, lambda q, n: mix(mix(RUST, RUST_LIT, .5+.35*n[:, 2]+.2*noise(q, 24, 6)), WHITE, np.clip((1.0+.025*np.sin(np.arctan2(q[:, 1]-.45, q[:, 0]-.1)*6)-q[:, 2])/.02, 0, 1)), 850, .0185, "fur", .08, wind=swing)


def knight():
    """Armour from the kitchen: pot lids, a cake tin and a spoon for a sword."""
    p = Clay("Umhang")
    chest = torso()
    tin = lambda q, n: mix("7c8cb0", "eef6ff", .42+.4*n[:, 2]-.22*n[:, 1]+.1*noise(q, 16, 3))
    hem = lambda q: .02*np.abs(np.sin(np.arctan2(q[:, 1], q[:, 0])*7))
    skirt = join(.05, ell((0, .016, .75), (.285, .215, .16)), tube([(0, .016, .66, .272), (0, .016, .53, .302)], 0, ((0, 1, 0), .8)))
    skirt = skirt.shift(lambda q: .013*np.clip((.72-q[:, 2])/.16, 0, 1)*np.sin(np.arctan2(q[:, 1], q[:, 0])*7))
    skirt = both(skirt, both(half((0, 0, .515), (0, 0, -1)).shift(hem), half((0, 0, .86), (0, 0, 1))), .015)
    skirt = cut(skirt, ell((0, .016, .48), (.275, .215, .16)), .012)
    panel = lambda q: np.clip(np.sin(np.arctan2(q[:, 1], q[:, 0])*7-pi/2)*4+.5, 0, 1)
    p.clay(skirt, lambda q, n: mix(mix("1d2650", "3f55a0", .5+.4*n[:, 2]), mix(RED_DEEP, RED, .6), panel(q)), 800, .015, "cloth", .08)
    for k in range(14):  # Piping between the panels.
        a = (k+.5)*pi/7
        line = [skirt.on((0, .016, z), [(cos(a), sin(a), 0)])[0] for z in (.8, .72, .64, .56)]
        p.use("gold").path(line, .0065, GOLD, 4)
    plate = both(chest.shift(lambda q: .046+.012*np.exp(-(q[:, 0]/.05)**2)), both(both(half((0, 0, .795), (0, 0, -1)), half((0, 0, 1.03), (0, -.35, 1))), block((0, 0, .9), (.43, .6, .4), .05)), .022)
    p.clay(plate, tin, 640, .0145, "steel", .09)
    crest = lambda x, z, d=0: plate.shift(lambda q: d+0*q[:, 0]).on((0, 0, z), [(x, -.25, 0)])[0]
    for s in (-1, 1):  # Enamel cherries.
        o = crest(s*.105, .885)
        p.clay(ell(o, (.031, .017, .031)), RED, 110, .0085, "enamel", 0, .1)
        p.use("gold").path([o+(0, -.012, .025), o+(s*.006, -.004, .055), crest(s*.085, .97)+(0, -.006, 0)], .0065, GOLD, 5)
        p.use("enamel").ball(crest(s*.115, .968), (.026, .009, .012), "4f9a3a", 7, (0, s*.35, 0))
        for z in (.83, .99):
            p.use("gold").ball(crest(s*.165, z), .0125, GOLD, 7)
        # Pot lids. The knobs are still on.
        rot = (0, s*.52, 0)
        f = transform((s*.292, .0, 1.085), rot)
        p.use("steel").lathe((s*.292, .0, 1.085), [(.13, -.012), (.146, -.008), (.15, .002), (.142, .01), (.13, .013), (.118, .034), (.085, .056), (.04, .068), (.012, .07)], "c9d6ea", 22, rot, shade=.1)
        p.use("gold").ring((s*.292, .0, 1.085), .146, .0095, GOLD, 24, rot, 5)
        p.use("wood").lathe(f((0, 0, .066)), [(.012, 0), (.013, .014), (.027, .024), (.028, .038), (.016, .047)], "c4452f", 10, rot)
    belt = skirt.shift(lambda q: .006+0*q[:, 0]).on((0, .016, .785), [(cos(a), sin(a), 0) for a in angles(26)])
    p.clay(tube([(*q, .024) for q in np.vstack([belt, belt[:1]])], 0, ((0, 0, 1), 1.3)), lambda q, n: mix("6b3420", "b56a34", .5+.5*n[:, 2]), 380, .0135, "leather", .06)
    o = belt[np.argmin(belt[:, 1])]+(0, -.024, 0)
    frame = cut(block(o, (.105, .022, .086), .014), block(o, (.062, .06, .044), .008), .006)
    p.clay(frame, GOLD, 170, .009, "gold", .04)
    p.use("gold").rod(o+(-.036, -.008, 0), o+(.034, -.012, 0), .0065, GOLD, 6)
    a, b = np.array([-.29, .04, .92]), np.array([-.4, .19, .44])
    p.use("wood").path([a, a*.5+b*.5, b], (.018, .0145, .015), "b56f35", 8)
    p.clay(ell(b+(-.012, .018, -.062), (.05, .034, .078), (-.25, .2, 0)), lambda q, n: mix("9a5a2a", "e0a05a", .5+.4*n[:, 2]), 150, .012, "wood", .06)
    p.use("gold").rod(a+(-.05, -.02, -.055), a+(.035, .01, -.02), .0125, GOLD, 7)

    cape = Clay("UmhangTuch", (0, .15, 1.07), p)
    rows, cols = 12, 21

    def sheet(u, t, d=0.):
        """u from -1 to 1 across, t from collar to hem."""
        w = .235+.22*t**.8
        calm = 1-.95*np.exp(-(u/.42)**4-((t-.42)/.2)**4)  # Flat behind the emblem.
        fold = calm*((.012+.03*t)*cos(u*pi*4.2+.6)+.012*t*cos(u*11+2))
        bend = .16*(1-u*u)
        y = .13+bend+.1*t+.06*t*t+fold+d
        return V((w*u, y-.05*abs(u)**3, 1.085-.78*t+.018*sin(u*9)*t))
    loose = lambda q: float(np.clip((1.0-q[2])*.62, 0, .42))
    for d, face_, back in ((.014, lambda u, t: mix(RED_DEEP, RED, .62+.4*cos(u*pi*4.2+.6)), False), (0., lambda u, t: mix("c9802c", "ffcf5e", .6+.3*cos(u*pi*4.2+.6)), True)):
        points, colors = [], []
        for i in range(rows):
            for j in range(cols):
                u, t = 2*j/(cols-1)-1, i/(rows-1)
                points.append(sheet(u, t, d))
                border = not back and (t > .9 or abs(u) > .93)
                colors.append(tuple(np.array(rgb(GOLD))*.95 if border else np.clip(face_(u, t), 0, 1)))
        faces = [(i*cols+j, i*cols+cols+j, i*cols+cols+j+1, i*cols+j+1) for i in range(rows-1) for j in range(cols-1)]
        cape.use("cloth", loose).add(points, [tuple(reversed(f)) for f in faces] if back else faces, colors, True, .12)
    rim = [sheet(-1, t, .007) for t in np.linspace(0, 1, 13)]+[sheet(u, 1, .007) for u in np.linspace(-1, 1, 21)[1:]]+[sheet(1, t, .007) for t in np.linspace(1, 0, 13)[1:]]
    cape.path(rim, .0105, GOLD, 5)
    # The emblem: a dumpling in its bowl, sewn on by someone in a hurry.
    spot = lambda x, z: sheet(x, z, .026)
    for k, (r, c) in enumerate(((.105, CREAM), (.088, "24315b"))):
        disc = [[spot(r*t/.33*cos(a), .42+r*t/.78*sin(a))+V((0, .006+.005*k, 0)) for a in angles(24)] for t in (.33, .66, 1)]
        cape.strips([[spot(0, .42)+V((0, .006+.005*k, 0))]]+disc, c, True, True, 0)
    o = np.array(spot(0, .42))
    cape.ball(o+(0, .016, .022), (.043, .012, .036), "fff4dc", 10)
    cape.ball(o+(0, .02, -.016), (.06, .014, .027), RED, 10)
    cape.ball(o+(0, .024, .058), (.012, .008, .012), RED, 7)
    # Darn near the hem.
    for t in np.linspace(-.05, .05, 4):
        q = np.array(spot(.55+t*2, .74))
        cape.rod(q+(0, 0, -.03), q+(.004, .002, .03), .0045, CREAM, 4)
    for s in (-1, 1):  # Collar clasps in front.
        p.clay(tube([(s*.16, .19, 1.075, .03), (s*.235, .09, 1.09, .028), (s*.215, -.09, 1.06, .024), (s*.165, -.175, 1.035, .02)], 5, ((0, 0, 1), .6)), lambda q, n: mix(RED_DEEP, RED, .6+.4*n[:, 2]), 170, .012, "cloth", .06)
        p.use("gold").ball((s*.165, -.19, 1.035), (.026, .014, .026), GOLD, 10)


def bee():
    """Home-made and very round. Safety first: there is a cork on the sting."""
    p = Clay("Biene")
    BLACK = "33222e"
    plush = join(.08, ell((0, .012, .83), (.335, .285, .275)), ell((0, .01, .97), (.262, .205, .12)))
    fuzz = lambda q: .008*noise(q, 44, 5)
    pinch = lambda q: .011*np.cos((q[:, 2]-.835)*2*pi/.152)
    plush = cut(plush.shift(pinch).shift(fuzz), half((0, 0, .585), (0, 0, 1)), .05)

    def stripes(q, n):
        wave = np.cos((q[:, 2]-.835+.006*noise(q, 30, 2))*2*pi/.152)
        return mix(mix(BLACK, "54394a", .4+.5*n[:, 2]), mix("e8991c", "ffd23c", .5+.5*n[:, 2]), np.clip(wave*3.5+.5, 0, 1))
    p.clay(plush, stripes, 2700, .0145, "fur", .03, .1)
    # Belly patch, sewn on.
    belly = both(plush.shift(lambda q: .012-fuzz(q)), tube([(0, -.6, .815, .108), (0, .0, .815, .108)], 0, ((0, 0, 1), 1.12)), .012)
    p.clay(belly, lambda q, n: mix("f0d3a0", "fff6dc", .55+.5*n[:, 2]), 300, .0135, "fur", .06)
    for a in angles(16):
        o = belly.on((0, -.05, .815), [(cos(a)*.4, -1, sin(a)*.44)])[0]
        p.use("cloth").rod(o, o+(cos(a)*.024, .006, sin(a)*.026), .005, "8a4a22", 4)
    heart = belly.on((0, 0, .835), [(0, -1, 0)])[0]
    p.clay(join(.004, ell(heart+(-.024, 0, .012), (.034, .016, .032)), ell(heart+(.024, 0, .012), (.034, .016, .032)), tube([(*(heart+(0, 0, .002)), .03), (*(heart+(0, 0, -.05)), .005)], 0, ((0, 1, 0), .6))), RED, 170, .0085, "cloth", .05)
    ruff = hoop((0, .015, 1.045), (.225, .185), (.05, .042)).shift(lambda q: .013*noise(q, 40, 7))
    p.clay(ruff, lambda q, n: mix("e6c088", "fff4d4", .5+.5*n[:, 2]), 560, .016, "fur", .05)
    sting = tube([(0, .25, .73, .06), (0, .33, .7, .036), (0, .41, .69, .01)], 4)
    p.clay(sting, BLACK, 110, .013, "leather", .04)
    p.clay(tube([(0, .375, .695, .032), (0, .435, .69, .037)], 0), lambda q, n: mix("b07a45", "e6b97e", .5+.5*noise(q, 80, 3)), 90, .0115, "wood", .08)

    wings = Clay("BieneFluegel", (0, .255, .96), p)
    for s in (-1, 1):
        for up, tip, w in ((1, (s*.42, .4, 1.3), .125), (-1, (s*.36, .385, .82), .085)):
            a, b = np.array([s*.035, .27, .96+.02*up]), np.array(tip)
            row = [(*a, .02), (*(a*.6+b*.4), w*.8), (*(a*.25+b*.75), w), (*b, w*.55)]
            wing = tube(row, 6, ((-.25*s, 1, 0), .11))
            wings.clay(wing, lambda q, k, a=a, b=b: mix("8fd6ec", "ecfdff", .35+1.1*np.linalg.norm(q-a, axis=1)/np.linalg.norm(b-a)-.2), 300, .0125, "glass", 0, 0)
            d = (b-a)/np.linalg.norm(b-a)
            across = np.cross(d, (-.25*s, 1, 0))
            across /= np.linalg.norm(across)
            for k in (-.55, 0, .55):
                line = [wing.on(a+(b-a)*t+across*k*w*sin(t*pi)*.9, [(-.25*s, 1, 0)])[0]+(0, .001, 0) for t in (.1, .35, .6, .85, 1.0)]
                wings.use("leather").path(line, (.0065, .006, .005, .004, .002), "4a90a8", 4)
            wings.use("leather").path([a, a+d*.04], .012, BLACK, 6)


def blade(p, a, b, w, color=LEAF):
    """A leaf with a fold and a slight droop."""
    a, b = V(a), V(b)
    d = b-a
    s = d.cross(V((0, 0, 1))).normalized()*w
    up = s.cross(d).normalized()*w
    rows = [(0, .08), (.3, .9), (.55, 1), (.8, .6), (1, .03)]
    points = []
    for t, k in rows:
        m = a+d*t+up*(.35*sin(t*pi)-.3*t*t)
        points += [m+s*k+up*.32*k, m, m-s*k+up*.32*k]
    faces = []
    for i in range(len(rows)-1):
        for j in (0, 1):
            q = (i*3+j, i*3+j+1, i*3+j+4, i*3+j+3)
            faces.append(q)
    p.use("leaf")
    n = len(points)
    shades = [tuple(mix(color, "b9dc5c", .5 if i % 3 == 1 else .1)) for i in range(n)]
    p.add(points, faces, shades, True, .05)
    p.add([q-up*.03 for q in points], [tuple(reversed(f)) for f in faces], shades, True, .05)


def hand(s):
    """Seen in the direction of +Y. The grip matches the tools in ernte.glb."""
    p = Clay("HandL" if s < 0 else "HandR", (s*.269, 0, -.116))
    shoulder, elbow, wrist = np.array([s*.269, 0, -.116]), np.array([s*.42, .15, -.335]), np.array([s*.372, .352, -.308])
    mid = shoulder*.42+elbow*.58
    puff = join(.05, ell(shoulder, (.112, .118, .115)), tube([(*shoulder, .108), (*(shoulder*.6+elbow*.4), .122), (*mid, .1)], 5))
    axis = (elbow-shoulder)/np.linalg.norm(elbow-shoulder)
    puff = puff.shift(lambda q: .007*np.sin((q-shoulder)@axis*62+3*np.sin(q[:, 1]*20)))
    p.clay(puff, lambda q, n: mix(LINEN_DEEP, LINEN, .55+.5*n[:, 2]), 420, .013, edge=.08)
    along = V(axis).to_track_quat('Z', 'Y')
    p.clay(hoop(mid+axis*.012, .088, (.03, .033), along), "ffe3b4", 210, .012)
    p.use("cloth").ring(mid+axis*.012, .117, .0065, RED, 22, along, 5)
    arm = tube([(*mid, .078), (*elbow, .076), (*(elbow*.45+wrist*.55), .07), (*wrist, .06)], 6)
    p.clay(arm, lambda q, n: mix(SKIN, SKIN_LIT, .4+.5*n[:, 2]), 320, .012, "skin", .03)
    # Gauntlet: flared cuff, stitched welt, real fingers.
    d = (wrist-elbow)/np.linalg.norm(wrist-elbow)
    turn = V(d).to_track_quat('Z', 'Y')
    a = wrist-d*.085
    cuff = cut(tube([(*a, .1), (*(wrist-d*.02), .078), (*(wrist+d*.05), .07)], 5), tube([(*(a-d*.1), .093), (*(a+d*.012), .083)], 0), .012)
    p.clay(cuff, lambda q, n: mix(LEATHER, LEATHER_LIT, .45+.45*n[:, 2]), 330, .011, "leather", .08)
    p.clay(hoop(a+d*.004, .094, .0125, turn), "f0b765", 170, .009, "leather")
    palm = join(.03, ell((s*.363, .442, -.283), (.068, .075, .074)), ell(wrist+d*.06, (.066, .066, .062)))
    p.clay(palm, lambda q, n: mix(LEATHER_LIT, TOE, .3+.6*n[:, 2]), 300, .011, "leather", .05)
    for j in range(4):
        z = -.222-.0385*j
        k = 1-.045*abs(j-1)
        row = [(s*.412, .452, z, .0265*k), (s*.42, .505, z, .0275*k), (s*.378, .546, z-.002, .0275*k), (s*.322, .53, z-.004, .0255*k), (s*.303, .497, z-.004, .022*k)]
        p.clay(tube(row, 5), lambda q, n: mix(LEATHER_LIT, "f3b25e", .35+.6*n[:, 2]-.0*q[:, 0]), 170, .0095, "leather", .06)
    thumb = tube([(s*.318, .4, -.262, .034), (s*.296, .452, -.226, .0325), (s*.318, .512, -.204, .029), (s*.352, .54, -.2, .021)], 5)
    p.clay(thumb, lambda q, n: mix(LEATHER_LIT, "f3b25e", .4+.6*n[:, 2]), 200, .0095, "leather", .06)
    seam = palm.on((s*.363, .442, -.283), [(s*.8, cos(t)*.4-.1, .6+sin(t)*.35) for t in angles(12)])
    for q, r in zip(seam[::2], seam[1::2]):
        p.use("leather").rod(q, r, .0042, CREAM, 4)


def spieler():
    trousers()
    body()
    face()
    apron()
    hair()
    straw()
    figure = Clay.parts[:]
    head, legs = ["Kopf", "Blick", "Zopf"], ["Hose", "BeinL", "BeinR", "StiefelL", "StiefelR"]
    seen = {n: head+["Hut0"] for n in ("Kopf", "Zopf")}
    seen |= {n: [n] for n in ("Hut0", "Lider", "Halstuch", "Schleifen")}
    seen |= {n: legs+["Schuerze"] for n in legs}
    seen |= {"Koerper": ["Koerper", "Schuerze", "Kopf"], "Schuerze": ["Koerper", "Schuerze"], "Zoepfe": ["Zoepfe", "Koerper"], "Blick": []}
    bake([p for p in figure if p.name not in ("Blick",)], seen=seen, reach=.3)
    freckles()
    for build in (chef, apple, rabbit, crown, fox, knight, bee):
        first = len(Clay.parts)
        build()
        parts = Clay.parts[first:]
        bake(parts, reach=.22, floor=False, seen={p.name: [p.name] for p in parts})


def gloves():
    first = len(Clay.parts)
    hand(-1)
    hand(1)
    bake(Clay.parts[first:], reach=.25, floor=False, seen={"HandL": ["HandL"], "HandR": ["HandR"]})
