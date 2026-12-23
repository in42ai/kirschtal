"""The buried cherry treasury, festival tokens, the shop's little stage and what the guns shoot."""
from math import cos, pi, sin

import numpy as np
from mathutils import Euler, Vector as V

from figure import blade
from forms import angles, transform
from kit import hewn, reseed, wobble
from clay import Clay, bake, both, block, cut, ell, half, hoop, mix, noise

GOLD, GOLD_LIT, GOLD_DARK = "ffb52e", "ffd873", "b9682a"
RED, RED_DEEP = "e32543", "8f0f2b"
CREAM = "fff2d2"
OAK = ("9a5229", "d98c48")
MOSS = ("6b8636", "9fb54a")


def token(p, at, r, rot=None, n=14, cherry=True):
    """A thick festival token with a cherry on both sides."""
    f = transform(at, rot)
    ring = lambda k, y: [f((k*r*cos(a), y*r, k*r*sin(a))) for a in angles(n)]
    rim = [(.76, .13), (.8, .21), (.95, .21), (1, .13)] if n > 9 else [(.95, .18)]
    rows = [ring(*q) for q in rim]+[ring(k, -y) for k, y in rim[::-1]]
    p.use("gold").strips([[f((0, .13*r, 0))], *rows, [f((0, -.13*r, 0))]], GOLD, True, True, .1)
    if not cherry:
        return
    for y in (-1, 1) if n > 9 else (1,):
        for x, z in ((-.27, -.2), (.25, -.27)):
            p.use("enamel").ball(f((x*r, y*.13*r, z*r)), .235*r, RED, 7)
            p.use("gold").path([f((x*r, y*.2*r, (z+.2)*r)), f((.05*r, y*.19*r, .45*r))], .045*r, GOLD_DARK, 4)


def marke():
    p = Clay("Marke")
    token(p, (0, 0, 0), .095, n=18)


def funkel():
    """A star with six slender tips. It looks four-pointed from every side."""
    p = Clay("Stern")
    tips = [V(v) for v in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1.25), (0, 0, -1.25))]
    points, faces = [*tips], []
    waist = {}
    for a in range(6):
        for b in range(a+1, 6):
            if tips[a].dot(tips[b]) == 0:
                waist[a, b] = waist[b, a] = len(points)
                points.append((tips[a].normalized()+tips[b].normalized())*.19)
    for i in range(4):
        for ring in ((i, (i+1) % 4, 4), ((i+1) % 4, i, 5)):
            inner = [waist[ring[j], ring[(j+1) % 3]] for j in range(3)]
            faces += [(ring[j], inner[j], inner[j-1]) for j in range(3)]+[tuple(inner)]
    colors = [tuple(mix("ffb52e", "ffb52e", 0))]*6+[tuple(mix("fff6c8", "fff6c8", 0))]*12
    p.use("glow").add(points, faces, colors, False, 0)


def schatz():
    """Grandfather's strongbox. Roots and moss held it down, a cherry keeps it shut."""
    reseed(44)
    base = Clay("Truhe")
    lid = Clay("Deckel", (0, .341, .544))
    w, d = .45, .325
    wood = lambda q, n: mix(*OAK, .4+.35*n[:, 2]+.25*noise(q*(.3, 1, 1), 30, 5))
    # Bulging boards over a dark core.
    core = cut(block((0, 0, .28), (.86, .62, .5), .03), block((0, 0, .5), (.78, .54, .3), .03), .01)
    base.clay(core, "4a2418", 300, .025, "wood")
    for i in range(3):
        z = .105+.148*i
        out = .012*(i == 1)
        for s in (-1, 1):
            hewn(base, (-w-out, s*(d+out), z), (w+out, s*(d+out), z+wobble(.006)), .145, .05, OAK, .6, up=(0, 1, 0))
            hewn(base, (s*(w+out), -d, z), (s*(w+out), d, z+wobble(.006)), .145, .05, OAK, .6, up=(1, 0, 0))
    # Barrel lid from nine staves. It closes at the pivot height.
    arch = lambda a, k: (0, -cos(a)*(d+.02)*k, .552+sin(a)*.235*k)
    steps = np.linspace(.12, pi-.12, 8)
    for a in steps:
        c, q = arch(a, 1), arch(a, 1.2)
        hewn(lid, (-w-.012, *c[1:]), (w+.012, *c[1:]), .128, .045, OAK, .5, up=tuple(np.array(q)-np.array(c)))
    # No daylight between the staves.
    lining = [[V((x, *arch(a, k)[1:])) for x, k in ((-w, .99), (w, .99), (w, 1.01), (-w, 1.01))] for a in np.linspace(.02, pi-.02, 9)]
    lid.use("wood").strips(lining, "5a2c1a", False, False, .1)
    for s in (-1, 1):
        side = both(ell((s*(w-.01), 0, .55), (.022, d+.005, .232)), half((0, 0, .548), (0, 0, -1)), .006)
        lid.clay(side, wood, 170, .016, "wood", .08, grain=(0, 1, 0))
        row = [arch(a, 1.1) for a in np.linspace(-.02, pi+.02, 13)]
        flat = [((s*.29-.042, y, z), (s*.29+.042, y, z), (s*.29+.036, y*1.05, .552+(z-.552)*1.07), (s*.29-.036, y*1.05, .552+(z-.552)*1.07)) for _, y, z in row]
        lid.use("gold").strips([[V(q) for q in r] for r in flat], GOLD, False, True, .1)
        for a in np.linspace(.25, pi-.25, 6):
            _, y, z = arch(a, 1.19)
            lid.ball((s*.29, y, z), .0165, GOLD_LIT, 6)
        for t in (-1, 1):
            base.use("gold").box((s*.29, t*(d+.036), .285), (.084, .022, .53), GOLD, (0, wobble(.02), 0), .008)
            for z in (.09, .285, .48):
                base.ball((s*.29, t*(d+.049), z), .0165, GOLD_LIT, 6)
            for z in (.05, .52):  # Corner shoes.
                base.box((s*(w+.012), t*(d+.012), z), (.075, .075, .085), GOLD, bevel=.014)
        # Rope handles.
        k = [(s*(w+.03), y, z) for y, z in ((-.13, .36), (-.12, .28), (-.06, .235), (.06, .235), (.12, .28), (.13, .36))]
        k = [(x+s*(.03 if 0 < i < 5 else 0), y, z) for i, (x, y, z) in enumerate(k)]
        base.use("straw").path(k, .018, "d9a95c", 7)
        for y in (-.13, .13):
            base.use("gold").ball((s*(w+.03), y, .37), .032, GOLD_DARK, 7)
    # Cherry padlock: one half stays with the box, the hasp flies up with the lid.
    lid.use("gold").box((0, -d-.052, .57), (.105, .018, .13), GOLD, (.04, 0, 0), .012)
    c = np.array([0, -d-.1, .425])
    base.use("steel").path([c+(-.043, 0, .04), c+(-.045, 0, .1), c+(0, 0, .135), c+(.045, 0, .1), c+(.043, 0, .04)], .0125, "c5d2e8", 7)
    lock = cut(ell(c, (.088, .06, .083)), ell(c+(0, 0, .098), (.03, .04, .028)), .02)
    base.clay(lock, lambda q, n: mix(RED_DEEP, "f5263a", .55+.5*n[:, 2]), 320, .0125, "enamel", .02, .1)
    base.use("gold").ball(c+(0, -.056, 0), (.028, .01, .028), GOLD, 10)
    base.use("leather").ball(c+(0, -.064, .005), (.0085, .006, .0085), "2a1626", 7)
    base.use("leather").box(c+(0, -.063, -.011), (.008, .008, .02), "2a1626")
    blade(base, c+(.02, -.02, .08), c+(.13, -.045, .1), .032)
    # The hoard: heaped tokens, a jar of cherries, a ladle too good for soup.
    heap = both(ell((0, 0, .44), (.41, .28, .165)), half((0, 0, .44), (0, 0, -1)), .01).shift(lambda q: .012*noise(q, 32, 8))
    base.clay(heap, lambda q, n: mix(GOLD_DARK, GOLD, .5+.5*n[:, 2]), 420, .024, "gold", .1)
    rng = np.random.default_rng(12)
    for i in range(26):
        t, k = rng.uniform(0, 2*pi), .85*np.sqrt(rng.random())
        x, y = .4*k*cos(t), .27*k*sin(t)
        at = heap.on((x, y, .4), [(0, 0, 1)])[0]
        token(base, at+(0, 0, .008), .062, Euler((pi/2+rng.uniform(-.7, .7), rng.uniform(-.6, .6), rng.uniform(0, 6))).to_matrix(), 9, i % 4 == 0)
    j = np.array([-.19, .03, .575])
    turn = (.25, -.35, 0)
    base.use("glass").lathe(j, [(.05, -.075), (.066, -.06), (.066, .035), (.05, .06)], "c4142f", 12, turn)
    base.use("gold").lathe(transform(j, turn)((0, 0, .058)), [(.055, 0), (.055, .024), (.045, .03)], GOLD_LIT, 12, turn)
    a, b = np.array([.15, .0, .52]), np.array([.27, -.12, .74])
    base.use("steel").path([a, (a+b)/2+(0, 0, .012), b], (.012, .01, .012), "e4effa", 6)
    base.use("steel").ball(b+(.012, -.014, .03), (.04, .034, .048), "e4effa", 9, (.3, .4, 0))
    # Years under the meadow.
    for x, y, r in ((-.43, -.33, .085), (.44, .3, .1), (.46, -.2, .06)):
        base.clay(ell((x, y, .03), (r, r, .045)).shift(lambda q: .01*noise(q, 60, 3)), lambda q, n: mix(*MOSS, .4+.6*n[:, 2]), 90, .018, "fur", .1)
    base.use("wood").path([(.5, .1, .0), (.49, -.05, .13), (.515, -.2, .2), (.47, -.36, .3), (.35, -.39, .36), (.2, -.375, .33)], (.02, .018, .016, .014, .01, .004), "8a5a3a", 6)
    base.use("wood").path([(.515, -.2, .2), (.5, -.29, .13), (.52, -.33, .04)], (.012, .009, .005), "8a5a3a", 5)
    for x, y, z, r in ((-.44, -.355, .1, .036), (-.395, -.37, .075, .025)):
        base.use("skin").path([(x, y, z-.05), (x, y-.008, z)], .4*r, CREAM, 6)
        base.use("gloss").ball((x, y-.008, z), (r, r, .7*r), "d9402f", 8)
        base.use("cloth").ball((x-.3*r, y-.75*r, z+.35*r), .17*r, CREAM, 5)
    bake([base, lid], reach=.3, seen={"Deckel": ["Deckel"]})


def podest():
    """The fitting room's stage: planks on a drum, with a skirt of festival bunting."""
    reseed(19)
    p = Clay("Podest")
    n = 40
    disc = lambda r, z: [V((r*cos(a), r*sin(a), z)) for a in angles(n)]
    p.use("wood").strips([disc(.86, -.2), disc(.84, -.03)], "7a3f26", True, True, .3)
    for i in range(8):
        x = -.735+.21*i
        half_ = np.sqrt(max(.01, .86**2-(abs(x)+.1)**2))
        hewn(p, (x, -half_-.03, -.022), (x, half_+.03, -.022), .206, .04, ("b0703c", "eab06c"), .25, up=(0, 0, 1))
        for s in (-1, 1):
            p.use("steel").ball((x, s*(half_-.03), .001), (.011, .011, .004), "8d9bbd", 6)
    p.clay(hoop((0, 0, -.022), .87, (.028, .034)), lambda q, m: mix(GOLD_DARK, GOLD, .6+.5*m[:, 2]), 900, .025, "gold")
    for i, a in enumerate(angles(16)):
        a0, a1 = a+.02, a+2*pi/16-.02
        m = (a0+a1)/2
        ring = lambda t, r, z: V((r*cos(t), r*sin(t), z))
        p.use("cloth").add([ring(a0, .885, -.055), ring(m, .905, -.05), ring(a1, .885, -.055), ring(m, .925, -.2)], [(0, 3, 1), (1, 3, 2)], (RED, CREAM)[i % 2], False, .1)
        p.use("glow").ball(ring(a, .91, -.05), .021, "ffe9a0", 8)
    bake([p], reach=.2, floor=False)


def kerne():
    """What the guns shoot, flying towards +Y. The light behind each one is its trail."""
    def trail(p, r, long, color, tip):
        rows = [(r*.55, .01), (r, -.02), (r*.8, -long*.35), (r*.4, -long*.7), (.0015, -long)]
        rings = [[V((k*cos(a), y, k*sin(a))) for a in angles(7)][::-1] for k, y in rows]
        colors = [tuple(mix(color, tip, i/4)) for i in range(5) for _ in range(7)]
        p.use("glow").strips(rings[::-1], colors[::-1], True, True, 0)
    p = Clay("Kirsche")
    p.use("gloss").ball((0, .02, 0), (.04, .044, .04), "ff4a3a", 10, shade=0)
    p.use("glow").ball((-.012, .045, .02), .013, "fff1c0", 6, shade=0)
    trail(p, .032, .21, "ff9938", "ffd25a")
    p = Clay("Minigun")
    p.use("gloss").lathe((0, -.03, 0), [(.004, 0), (.026, .02), (.031, .045), (.018, .085), (.002, .11)], "7a3a1c", 8, (-pi/2, 0, 0), shade=0)
    trail(p, .029, .2, "a8e63a", "e6ff8a")
    p = Clay("Melone")
    p.use("gloss").lathe((0, -.03, 0), [(.004, 0), (.026, .015), (.032, .04), (.02, .08), (.002, .1)], "2a1420", 8, (-pi/2, 0, 0), shade=0)
    trail(p, .034, .19, "ff4659", "ff9d86")
    p = Clay("Zitrone")
    p.use("gloss").lathe((0, -.06, 0), [(.008, 0), (.022, .015), (.048, .05), (.053, .085), (.044, .125), (.018, .155), (.004, .17)], "ffe02e", 12, (-pi/2, 0, 0), shade=0)
    trail(p, .05, .36, "fff053", "fffbd0")
    p = Clay("Erdbeere")
    p.use("gloss").lathe((0, -.045, 0), [(.01, 0), (.05, .012), (.056, .04), (.038, .085), (.004, .12)], "ff2f63", 12, (-pi/2, 0, 0), shade=0)
    for i, a in enumerate(angles(9)):
        r, y = ((.056, 0.), (.049, .022), (.057, -.018))[i % 3]
        p.use("glow").ball((r*cos(a), y, r*sin(a)), .0065, "ffe07a", 5, shade=0)
    for a in angles(5):
        v = V((cos(a), 0, sin(a)))
        p.use("leaf").leaf(V((0, -.035, 0)), v*.066+V((0, -.05, 0)), .018, "8fd04a")
    trail(p, .04, .2, "ff569e", "ffc0da")
