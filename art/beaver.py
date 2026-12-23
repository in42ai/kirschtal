"""The carpenter couple of the Mühlbach and the dam they weave from other people's trees.

One model for both: game/beavers.gd shows the paper hat on him and the headscarf on her.
The body leans up from the hips, so head and paws hang on it. Feet and tail stay on the ground.
"""
from math import cos, pi, sin

import numpy as np

from clay import Clay, bake, both, block, curve, cut, ell, half, join, mirrored, mix, noise, tube
from forms import LEAF, PINE, V, angles
from kit import leafy, reseed
from woodland import NOSE, SIDES, coat, dab, eye, flow, flower, lids, spot, tufts

COAT, COAT_DEEP, COAT_LIT = "a35c2c", "6a3520", "d08a48"
OAT = "f5cb8d"
WEB, WEB_LIT = "4e3036", "86564a"
LEATHER, LEATHER_LIT = "6d3a26", "b06c3c"
TOOTH, TOOTH_DEEP = "ffe7ae", "f0a040"
CHERRY = "e32543"
CREAM = "fff4d6"
BARK, BARK_DEEP, GNAWED = "8a5a3a", "553224", "f5cf8d"

EYES = (.15, -.585, .8)


def stick(p, points, r, tris=150, h=.016, knots=2, seed=0):
    """A branch with bark, knots and two ends that somebody sharpened with his teeth."""
    way = curve(points, 7)
    n = len(way)
    size = np.linalg.norm(np.diff(way, axis=0), axis=1).sum()
    t = np.linspace(0, 1, n)
    end = min(.35, r*2.6/size)
    taper = np.clip(np.minimum(t, 1-t)/end, .22, 1)
    body = tube(np.column_stack([way, r*taper]), 0)
    if knots:
        rng = np.random.default_rng(seed)
        lumps = [ell(way[int(n*(.25+.5*(k+.5)/knots))]+rng.normal(size=3)*r*.45, r*.75) for k in range(knots)]
        body = join(r*.6, body, *lumps)

    def bark(q, _):
        near = np.minimum(np.linalg.norm(q-way[0], axis=1), np.linalg.norm(q-way[-1], axis=1))
        c = mix(BARK_DEEP, BARK, .6+.45*noise(q, 24, seed)+.3*noise(q, 60, seed+1))
        chips = .5+.5*np.sin(near*150+3*noise(q, 30, seed))
        return np.where((near < r*2.3)[:, None], mix("d99a55", GNAWED, chips), c)
    axis = way[-1]-way[0]
    p.clay(body, bark, tris, h, "wood", .05, .1, axis/np.linalg.norm(axis))


def _body():
    paint = coat(COAT_DEEP, COAT, "c98a52", .3, .85)
    p = Clay("Koerper", (0, .27, .28))
    trunk = join(.16, ell((0, .22, .35), (.36, .37, .335)), ell((0, -.1, .47), (.285, .33, .28)),
                 ell((-.22, .2, .23), (.17, .22, .19)), ell((.22, .2, .23), (.17, .22, .19)))
    trunk = cut(trunk.shift(lambda q: .009*noise(q, 17, 2)), half((0, 0, .03), (0, 0, 1)), .05)
    p.clay(trunk, paint, 1250, .02, "fur", .06, grain=flow((0, -.7, .9)))
    # Wet locks along the spine and an oat-coloured bib.
    crest = tufts(.05, *[[(x, y, z, .09), (x*1.15, y+.12, z+.035, .055), (x*1.3, y+.24, z+.01, .008)]
                         for x, y, z in ((-.12, -.02, .69), (.02, .03, .72), (.14, -.02, .68), (-.07, .2, .65), (.1, .22, .64))])
    p.clay(crest, lambda q, n: mix(COAT_DEEP, "8a4a28", .3+.5*n[:, 2]+.3*noise(q, 20, 3)), 420, .016, "fur", .08, grain=(0, 1, -.1))
    bib = tufts(.05, *[[(x, -.33, .52, .1), (x*1.3, -.41, .4, .07), (x*1.35, -.38, .27, .01)] for x in (-.11, 0, .11)])
    p.clay(bib, lambda q, n: mix("e6ac6a", OAT, .6+.4*noise(q, 22, 4)), 330, .017, "fur", .07, grain=(0, -.2, -1))
    _tools(p, trunk)
    return p


def _tools(p, trunk):
    """Everything a dam builder needs: rule, hammer and an emergency carrot."""
    o = np.array([0, .06, .42])
    up = np.array([0, .35, .94])
    ring = trunk.on(o, [(cos(a), *(up*sin(a))[1:]) for a in angles(34)])
    out = ring-o
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    lay = np.vstack([ring+out*.008, ring[:1]+out[:1]*.008])
    p.clay(tube([(*q, .03) for q in lay], 0), lambda q, n: mix(LEATHER, LEATHER_LIT, .45+.5*n[:, 2]), 420, .014, "leather", .08, grain=(1, 0, 0))
    p.use("gold").ring(ring[8]+out[8]*.04, .045, .011, "ffb93d", 12, None, 6)
    for s, a in ((1, .32), (-1, pi-.32)):
        d = np.array([cos(a), *(up*sin(a))[1:]])
        q = trunk.on(o, [d])[0]+d*.03
        yaw = (0, -s*.42, 0)
        p.clay(join(.02, block(q-(0, 0, .055), (.085, .19, .16), .03, yaw), block(q-(s*-.012, 0, -.03), (.1, .2, .06), .025, yaw)),
               lambda c, n: mix(LEATHER, LEATHER_LIT, .5+.5*n[:, 2]), 200, .013, "leather", .1)
        p.use("gold").ball(q+(s*.052, -.05, .008), .013, "ffb93d", 6)
        if s < 0:  # A folding rule, half unfolded.
            for j, (a0, a1) in enumerate((((.0, -.03, 0), (-.02, -.05, .23)), ((-.012, -.05, .23), (-.012, .1, .1)))):
                p.use("wood").beam(V(q)+V(a0), V(q)+V(a1), .034, "ffc93f", .012)
        else:
            p.use("wood").rod(q+(0, .03, -.02), q+(.045, .05, .19), .015, "e0a25c", 8)
            p.use("steel").box(q+(.047, .05, .205), (.05, .15, .055), "b9c4d6", (0, .22, .05), .012)
            p.use("skin").rod(q+(.0, -.04, -.02), q+(.02, -.05, .1), .03, "ff8a2a", 8, .036)
            for k in range(3):
                leafy(p, q+(.02+.008*k, -.05, .1), .09, "6aa83c")


def _head(body):
    p = Clay("Kopf", (0, -.24, .62), body)
    skull = join(.09, ell((0, -.33, .73), (.33, .3, .285)), ell((-.17, -.5, .6), (.16, .155, .145)), ell((.17, -.5, .6), (.16, .155, .145)),
                 ell((0, -.58, .66), (.13, .12, .11)))
    whisk = [tube([(s*.25, -.42, .61-.05*i, .075), (s*.34, -.34, .575-.075*i, .045), (s*(.4-.02*i), -.27, .58-.095*i, .007)], 4)
             for s, _ in SIDES for i in range(3)]
    shape = join(.045, skull, *whisk)
    smile = tube([(-.19, -.72, .575, .012), (-.12, -.74, .53, .026), (0, -.76, .525, .045), (.12, -.74, .53, .026), (.2, -.72, .585, .012)], 6)
    solid = cut(shape, smile, .02)

    def face(q, n):
        c = mix(COAT, COAT_DEEP, (q[:, 2]-.74)/.22+.35*noise(q, 14, 5))
        for s in (-1, 1):
            c = mix(c, COAT_LIT, spot(q, (s*.15, -.6, .8), (.15, .16, .15), .5))
            c = mix(c, OAT, spot(q, (s*.17, -.58, .565), (.21, .17, .125), .35))
        c = mix(c, OAT, spot(q, (0, -.66, .6), (.13, .14, .13), .4))
        return mix(c, "5a1f2c", 1-np.clip(smile(q)/.006, 0, 1))
    p.clay(solid, face, 2000, .0135, "fur", .06, grain=flow((0, -.75, .7)))
    p.clay(join(.035, ell((-.045, -.69, .725), (.062, .045, .05)), ell((.045, -.69, .725), (.062, .045, .05)), ell((0, -.7, .69), (.04, .035, .04))),
           lambda q, n: mix(NOSE, "6b4a55", n[:, 2]*1.4-.5), 260, .011, "gloss", 0, .1)
    # The tools of the trade. One corner is missing: that oak was a lamp post.
    for s, size, low in ((-1, 1, .415), (1, .94, .43)):
        tooth = block((s*.042, -.688, (low+.575)/2), (.078*size, .042, .575-low), .016, (-.1, s*.05, 0))
        if s > 0:
            tooth = cut(tooth, ell((.09, -.69, .42), (.034, .08, .03)), .006)
        p.clay(tooth, lambda q, n: mix(TOOTH, TOOTH_DEEP, (q[:, 2]-.46)/.1), 130, .009, "gloss", .02, 0)
    for s, _ in SIDES:
        for i in range(3):
            a = V((s*(.13+.03*i), -.632, .62-.034*i))
            dab(p, shape, (0, -.4, .6), (s*(.42+.16*i), -.72, .08-.1*i), .011, COAT_DEEP, "fur", 6, .004)
            p.use("enamel").path([a, a+V((s*.13, -.035, .02-.035*i)), a+V((s*.25, .02, .0-.07*i))], [.006, .005, .002], "fff3dc", 3)
        c = np.array((s*.24, -.24, .945))
        hollow = ell(c+(s*.004, -.05, 0), (.052, .05, .052))
        p.clay(cut(ell(c, (.092, .055, .092)), hollow, .015), lambda q, n, h=hollow: mix(COAT_DEEP, "e59a7f", np.clip(.6-h(q)*50, 0, 1)), 190, .012, "fur", .05)
        brow = shape.on((0, -.33, .73), [(s*.12, -.55, .43+.05*(s < 0)), (s*.3, -.52, .5), (s*.46, -.42, .4)])
        p.clay(tube([(*brow[0], .018), (*brow[1], .03), (*brow[2], .01)], 5), COAT_DEEP, 110, .012, "fur", .04)
    look = Clay("Blick", (0, *EYES[1:]), p)
    for s, _ in SIDES:
        eye(p, look, s, (s*EYES[0], *EYES[1:]), .088, (.12, -1, .02), ("3a1a10", "9a5426"), .86, .6)
    lids(p, EYES, .088, .62, "8f4d28")
    return p, shape


def _hat(head):
    """Yesterday's Kirschtaler Bote, folded for work. The pencil lives behind the ear."""
    p = Clay("Papierhut", (0, -.24, .92), head)
    o, lean = V((.03, -.29, .965)), .16

    def at(x, y, z):
        return o+V((x*cos(lean)+z*sin(lean), y+.03*sin(x*9), z*cos(lean)-x*sin(lean)))
    n = 14
    paper = "f6ecd4"
    rim = [(.25*cos(a), .19*sin(a)) for a in angles(n)]
    # Boat shape: the brim follows the skull, the ridge runs from ear to ear.
    low = [at(x, y, .0) for x, y in rim]
    fold = [at(x*1.04, y*1.12, .1+.035*abs(x)/.25) for x, y in rim]
    crown = [at(x*.98, y*.98, .095+.03*abs(x)/.25) for x, y in rim]
    ridge = [at(x*.72, y*.03, .3-.62*abs(x)) for x, y in rim]
    p.use("cloth")
    p.strips([low, fold, crown, ridge], paper, False, shade=.14, grain=(1, 0, 0))
    for side in (-1, 1):
        for row in range(4):
            z = .024+row*.019
            wide = .15-.02*(row % 2)
            y = -side*(.192+.023*z/.1)
            for x0, x1 in ((-wide, -.02), (.015, wide)):
                pts = [at(x, y*(1-(x/.25)**2)**.5*1.03+0, z+d) for x in (x0, (x0+x1)/2, x1) for d in (0, .008)]
                quads = [(0, 1, 3, 2), (2, 3, 5, 4)]
                p.add(pts, quads if side < 0 else [q[::-1] for q in quads], "8f8378", shade=0)
    # Front page photograph: a tree.
    p.use("wood").rod((-.33, -.36, .93), (-.17, -.5, .985), .016, "ffbe2e", 6, smooth=False)
    p.rod((-.17, -.5, .985), (-.145, -.522, .994), .016, "f3cf97", 6, .004)
    p.use("gloss").ball((-.336, -.355, .928), .018, CHERRY, 6)
    return p


def _scarf(head, shape):
    """Cherry red with dots, knotted at the back, tips fluttering."""
    p = Clay("Kopftuch", (0, -.24, .92), head)
    cloth = shape.shift(lambda q: .022+.006*np.sin(q[:, 1]*42+q[:, 0]*14))
    edge = np.array([0, -.46, .92])
    cloth = both(cloth, half(edge, (0, -.78, -.62)), .012)
    for s, _ in SIDES:
        cloth = cut(cloth, ell((s*.25, -.25, .945), (.085, .075, .1)), .015)
    cloth = cut(cloth, shape.shift(lambda q: -.02+0*q[:, 0]), .005)

    def paint(q, n):
        hem = np.clip(1-((q-edge)@np.array([0, .78, .62]))/.02, 0, 1)
        return mix(mix("a8142f", CHERRY, .55+.5*n[:, 2]), CREAM, hem*.9)
    p.clay(cloth, paint, 700, .013, "cloth", .05)
    outer = shape.shift(lambda q: .022+0*q[:, 0])
    for i, (x, y, z) in enumerate(((0, -.2, 1), (.4, -.1, .9), (-.4, -.12, .9), (.2, .25, .9), (-.22, .28, .9), (.62, .32, .7), (-.62, .32, .7), (0, .6, .75),
                                   (.38, .62, .5), (-.38, .62, .5), (.12, .85, .35))):
        dab(p, outer, (0, -.33, .73), (x, y, z), .03, CREAM, "cloth", 8, .008, 0)
    knot = V((0, -.01, .72))
    p.clay(ell(knot, (.05, .04, .045)), CHERRY, 60, .013)
    for s, _ in SIDES:
        tip = tube([(s*.02, .01, .72, .02), (s*.09, .06, .68, .045), (s*.16, .08, .585, .05), (s*.18, .075, .51, .012)], 5, ((0, 1, .3), .28))
        p.clay(tip, lambda q, n: mix(CHERRY, "a8142f", (.68-q[:, 2])/.3), 120, .012, "cloth", .08,
               wind=lambda q: .5*min(1, max(0, (.71-q[2])/.2)))
    flower(p, (.19, -.5, .985), (.3, -.8, .5), .055, "fffaf0", "ffc23c", slot="cloth")
    return p


def _limbs(body):
    paw = Clay("PfoteL", (-.2, -.23, .4), body)
    arm = join(.06, ell((-.21, -.24, .39), (.105, .12, .13)), tube([(-.215, -.3, .3, .085), (-.215, -.36, .19, .068), (-.21, -.395, .1, .058)], 4))
    paw.clay(arm, lambda q, n: mix(WEB, coat(COAT_DEEP, COAT, "c98a52", .1, .5)(q, n), (q[:, 2]-.1)/.09), 330, .015, "fur", .06, grain=(0, -.3, -1))
    hand = join(.018, ell((-.21, -.415, .055), (.065, .07, .042)),
                *[tube([(-.21+i*.028, -.44, .06, .024), (-.21+i*.04, -.485, .05, .021), (-.21+i*.045, -.52, .025, .013)], 3) for i in (-1.5, -.5, .5, 1.5)])
    paw.clay(cut(hand, half((0, 0, .008), (0, 0, 1)), .008), lambda q, n: mix(WEB, WEB_LIT, .3+.6*n[:, 2]), 340, .011, "skin", .06, .1)
    mirrored(paw, "PfoteR", body)

    foot = Clay("FussL", (-.24, .22, .13))
    root = (-.245, .2, .1)
    toes = [(-.245+dx*1.25, -.12+.055*abs(i)-.02*(i == 0), .05) for i, dx in ((-2, -.13), (-1, -.068), (0, 0), (1, .068), (2, .13))]
    rays = [tube([(*root, .06), (root[0]+(t[0]-root[0])*.6, .03, .075, .04), (*t, .027)], 4) for t in toes]
    webbing = [tube([(*root, .05), ((a[0]+b[0])/2, .0, .045, .035), ((a[0]+b[0])/2, -.06, .035, .03)], 3, ((0, 0, 1), .45)) for a, b in zip(toes, toes[1:])]
    sole = cut(join(.03, ell((-.245, .2, .12), (.09, .12, .1)), *rays, *webbing), half((0, 0, .006), (0, 0, 1)), .01)
    foot.clay(sole, lambda q, n: mix(WEB, WEB_LIT, .25+.6*n[:, 2]+.3*noise(q, 24, 6)), 620, .0125, "skin", .1, .1)
    for t in toes:
        foot.use("gloss").path([V(t)+V((0, -.015, .012)), V(t)+V((0, -.055, -.018))], [.013, .003], "2a1a20", 5)
    mirrored(foot, "FussR")


def _paddle():
    p = Clay("Schwanz", (0, .46, .17))
    way = [(0, .4, .2, .13), (0, .52, .15, .12), (0, .62, .115, .16), (0, .78, .085, .215), (0, .96, .08, .235), (0, 1.12, .095, .185), (0, 1.2, .11, .1)]
    flat = tube(way, 6, ((0, 0, 1), .22))
    neck = tube([(0, .36, .21, .15), (0, .5, .16, .11), (0, .6, .125, .07)], 4)

    def lozenge(q):
        a = np.sin((q[:, 1]*.9+q[:, 0])*36)*np.sin((q[:, 1]*.9-q[:, 0])*36)
        return a*np.clip((q[:, 1]-.62)/.06, 0, 1)
    shape = join(.05, flat, neck).shift(lambda q: .0075*lozenge(q))

    def paint(q, n):
        scale = mix("3a222b", "9a6853", .42+.75*lozenge(q)+.2*n[:, 2])
        fur = mix(COAT_DEEP, COAT, .4+.5*n[:, 2])
        return np.where((q[:, 1]+.03*noise(q, 40, 3) < .575)[:, None], fur, scale)
    p.clay(shape, paint, 1450, .013, "skin", .08, .12, grain=(0, 1, 0))
    # Somebody misjudged a falling birch.
    p.use("cloth").box((.08, .99, .143), (.2, .075, .014), "ffe0b5", (0, .1, .7), .005)
    p.box((.08, .99, .151), (.07, .07, .012), "f4c795", (0, .1, .7), .004)


def biber():
    reseed(61)
    body = _body()
    head, shape = _head(body)
    hat, scarf = _hat(head), _scarf(head, shape)
    twig = Clay("Ast", (0, -.63, .52), head)
    stick(twig, [(-.66, -.6, .47), (-.3, -.635, .54), (0, -.63, .52), (.3, -.62, .5), (.58, -.6, .54)], .042, 420, .013, 3, 4)
    stick(twig, [(.3, -.62, .5), (.42, -.6, .62), (.47, -.57, .74)], .019, 90, .011, 0, 6)
    for q in ((.46, -.58, .7), (.47, -.57, .74), (.43, -.59, .64), (.57, -.6, .55), (-.4, -.63, .55)):
        for _ in range(2):
            leafy(twig, q, .15, LEAF)
    _limbs(body)
    _paddle()
    own = {p.name: [p.name] for p in Clay.parts}
    own["Kopf"] = ["Kopf"]
    own["Papierhut"] = own["Kopftuch"] = None
    seen = {name: names or [name, "Kopf"] for name, names in own.items()}
    bake([p for p in Clay.parts if p.name != "Blick"], .4, strength=.72, seen=seen)


def damm():
    """Woven, not piled: every stick runs over one neighbour and under the next, mud in the gaps."""
    reseed(62)
    p = Clay("Geflecht")
    mud = join(.12, ell((0, 0, -.17), (.72, .7, .24)), ell((-.33, .2, -.03), (.28, .26, .17)), ell((.3, -.25, -.03), (.3, .24, .16)), ell((.1, .4, -.05), (.28, .2, .15)))
    p.clay(mud.shift(lambda q: .035*noise(q, 11, 4)), lambda q, n: mix("4a2f28", "7f573b", .3+.6*n[:, 2]+.35*noise(q, 16, 5)), 420, .034, "stone", .1)
    rng = np.random.default_rng(9)
    for i in range(21):
        a = i*2.399
        d, side = np.array([cos(a), sin(a), 0]), np.array([-sin(a), cos(a), 0])
        long, off = rng.uniform(.6, 1.), rng.uniform(-.5, .5)
        z = -.06+.019*i
        over = .1*(-1)**i
        way = [d*long*t+side*(off+rng.uniform(-.05, .05))+(0, 0, z+over*sin(t*2.6)-.24*t*t) for t in (-1, -.5, 0, .5, 1)]
        stick(p, way, rng.uniform(.032, .064), 120, .018, 1, i)
    # Two stakes hold the bundle in the current.
    for x, y, lean in ((-.34, .28, -.1), (.4, .12, .14)):
        stick(p, [(x, y, -.35), (x+lean*.5, y+.02, .15), (x+lean, y+.03, .62)], .06, 170, .018, 1, 40)
    for i in range(16):
        a = rng.uniform(0, 2*pi)
        leafy(p, (cos(a)*rng.uniform(.3, .85), sin(a)*rng.uniform(.3, .8), rng.uniform(.12, .36)), .2, (LEAF, PINE, "a5c04a")[i % 3])
    # Lost by an angler upstream.
    p.use("gloss").ball((.18, -.52, .4), (.085, .085, .085), CREAM, 14)
    p.strips([[V((.18+r*cos(a), -.52+r*sin(a), .4+z)) for a in angles(14)] for r, z in ((.0885, 0), (.08, .045), (.05, .076), (.01, .09))], CHERRY)
    p.use("wood").rod((.18, -.52, .48), (.2, -.53, .6), .011, "ffc93f", 6)
    p.use("cloth").path(curve([(.18, -.52, .32), (.1, -.62, .3), (-.05, -.6, .36), (-.2, -.7, .25), (-.32, -.62, .1)], 4), .005, "fff3dc", 3)
    bake(Clay.parts, .4)
