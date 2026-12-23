"""Orchard tools, gloves and the giant egg. Held things are seen in the direction of +Y."""
from math import cos, pi, sin

import numpy as np
from mathutils import Quaternion, Vector as V

from figure import blade, gloves
from forms import angles, transform
from launchers import BRASS, BRASS_DARK, BRASS_LIT, CREAM, HIDE, HIDE_LIT, LEAF, STEEL, STEEL_LIT, band, bolt, turned, weapons
from clay import Clay, bake, both, block, cut, ell, hoop, join, mix, noise, tube

GRIP = V((.352, .468, -.278))
FOOT = GRIP+V((-.061, -.12, -.231))
HEAD = GRIP+V((.063, .11, .267))
SHAFT = (HEAD-FOOT).normalized()
RED = "e32543"


def bowlingei():
    """A giant egg with a chicken's idea of a bowling ball: three finger holes and a number."""
    p = Clay("Schale")
    shell = ell((0, 0, 0), (.5, .5, .58)).shift(lambda q: -.035*np.clip(q[:, 2]/.58, 0, 1)**2*np.hypot(q[:, 0], q[:, 1])/.4)
    holes = [((-.125, .3), .058), ((.125, .3), .058), ((0, .1), .068)]
    spots = []
    for (x, z), r in holes:
        d = np.array([x, -.4, z])
        q = shell.on((0, 0, 0), [d])[0]
        n = shell.normal(q[None])[0]
        spots.append((q, n, r))
    egg = shell
    for q, n, r in spots:
        egg = cut(egg, tube([(*(q+n*.05), r), (*(q-n*.1), r*.9)], 0), .025)
    rng = np.random.default_rng(485)
    dots = [(v/np.linalg.norm(v), rng.uniform(.018, .062)) for v in rng.normal(size=(70, 3))]

    def paint(q, n):
        c = mix("f3d3a2", "fff4dc", .5+.4*n[:, 2]+.15*noise(q, 5, 2))
        u = q/np.linalg.norm(q, axis=1, keepdims=True)
        for i, (v, r) in enumerate(dots):
            d = np.arccos(np.clip(u@v, -1, 1))*.5*(1+.18*np.sin(np.arctan2(u@np.cross(v, (0, 0, 1)), u[:, 2]-v[2])*3+i))
            c = mix(c, ("b5662f", "8a4527", "d68f4a")[i % 3], np.clip((r-d)/.012, 0, 1)*.85)
        return mix(c, "3a1c28", np.clip((-shell(q)-.018)/.02, 0, 1))
    p.clay(egg, paint, 3400, .021, "gloss", .03, .1)
    for q, n, r in spots:
        p.use("gold").ring(q-n*.006, r+.012, .013, BRASS, 20, V(n).to_track_quat('Z', 'Y'), 6)
    # One fluffy feather still sticks to the back.
    f = shell.on((0, 0, 0), [(.25, .4, .18)])[0]
    p.use("cloth").path([f, f+(.03, .035, .1), f+(.0, .05, .2)], (.01, .008, .002), "fff8ea", 5)
    for s in (-1, 1):
        p.clay(tube([(*(f+(0, .01, .03)), .01), (*(f+(s*.05+.02, .04, .1)), .034), (*(f+(s*.03, .055, .2)), .006)], 5, ((0, 1, -.2), .3)), "fffaf0", 90, .014, "fur", .1)
    bake([p], reach=.2, floor=False)


def shaft(p, wood, lit):
    """A handle worn smooth by the glove."""
    a, b = np.array(FOOT), np.array(HEAD)
    at = lambda t: a+(b-a)*t
    pole = tube([(*at(-.02), .034), (*at(.06), .038), (*at(.3), .029), (*at(.6), .031), (*at(.9), .036), (*at(1.02), .034)], 6)
    axis = np.array(SHAFT)
    pole = pole.shift(lambda q: .0018*np.sin((q-a)@axis*70+2*np.sin(q[:, 0]*60)))
    p.clay(pole, lambda q, n: mix(wood, lit, .45+.3*n[:, 2]-.25*n[:, 0]+.25*noise(q, 26, 7)), 340, .0125, "wood", .08, grain=axis)
    along = SHAFT.to_track_quat('Z', 'Y')
    for i in range(4):
        p.clay(hoop(at(.05+.052*i), .037-.0015*i, (.009, .0165), along@Quaternion((1, 0, 0), .22)), lambda q, n: mix(HIDE, HIDE_LIT, .5+.5*n[:, 2]), 84, .0105, "leather", .06)
    turned(p, at(-.03), [("gold", BRASS, [(.001, -.03), (.026, -.026), (.04, -.008), (.042, .012), (.034, .022)])], 14, along)
    return at, along


def spade():
    p = Clay("Spaten", GRIP)
    at, along = shaft(p, "9a5a2c", "e6a556")
    c = np.array([.417, .59, .1])
    # Blade: bowed towards the thrower, stepped shoulders, a worn point and a nick.
    w = lambda z: np.interp(z, [-.02, .0, .03, .13, .2, .25, .285, .3], [.092, .126, .134, .132, .116, .084, .04, .004])
    rows = []
    for z in np.linspace(-.02, .3, 12):
        rows.append([(c[0]+u*w(z), c[1]+.036*u*u-.16*(z-.12)**2+.0, c[2]-.06+z) for u in np.linspace(-1, 1, 11)])
    rng = np.random.default_rng(3)

    def tone(q):
        z = q[2]-c[2]+.06
        dirt = np.clip((z-.17+.03*sin(q[0]*85)+.018*sin(q[0]*190+1))/.03, 0, 1)
        return mix(mix(STEEL, STEEL_LIT, .35+z*1.6+rng.uniform(0, .15)), "6e4326", dirt*.9)
    points = [V(q) for row in rows for q in row]
    front = [tuple(tone(q)) for q in points]
    n = 11
    faces = [(i*n+j, i*n+j+1, i*n+n+j+1, i*n+n+j) for i in range(len(rows)-1) for j in range(n-1)]
    p.use("steel").add(points, faces, front, True, 0, (0, 0, 1))
    p.use("steel").add([q+V((0, .009, 0)) for q in points], [tuple(reversed(f)) for f in faces], front, True, 0, (0, 0, 1))
    edge = [r[0] for r in rows]+[rows[-1][5]]+[r[-1] for r in rows[::-1]]
    p.use("steel").path([V(q)+V((0, .0045, 0)) for q in edge], .0072, STEEL_LIT, 6)
    for s in (-1, 1):  # Treads for the boot.
        a = V(rows[0][5])+V((s*.03, .0, .0))
        b = V(rows[0][0 if s < 0 else -1])
        p.use("steel").path([a, (a+b)/2+V((0, -.012, .004)), b], (.013, .015, .013), STEEL, 7)
    neck = tube([(*at(.9), .044), (*at(1.03), .043), (.4165, .582, .06, .036), (.417, .574, .13, .021), (.417, .577, .19, .007)], 5)
    p.clay(neck, lambda q, n: mix(STEEL, STEEL_LIT, .5+.4*n[:, 2]-.2*n[:, 1]), 300, .0115, "steel", .08)
    band(p, at(.9), .043, .026, n=16, high=.008, rot=along)
    bolt(p, np.array(at(.99))+(-.012, -.043, .006), (-.2, -1, .2), .012)
    # A daisy, tied on for luck.
    k = np.array(at(.82))
    p.clay(hoop(k, .036, (.0075, .011), along), "e7473f", 100, .008, "cloth", .03)
    d = k+(-.055, -.036, .062)
    p.use("leaf").path([k+(-.02, -.032, -.03), k+(-.036, -.04, .02), d], .0048, LEAF, 5)
    r = V((-.35, -.9, .3)).to_track_quat('Z', 'Y')
    f = transform(d, r)
    for a in angles(10):
        p.use("cloth").ball(f((.024*cos(a), .024*sin(a), .001)), (.0155, .0078, .0035), "ffffff", 6, r@Quaternion((0, 0, 1), a), shade=.05)
    p.use("cloth").ball(f((0, 0, .004)), (.0125, .0125, .008), "ffc02e", 8, r)
    blade(p, k+(-.03, -.036, .0), k+(-.095, -.04, .018), .015)
    bake([p], reach=.12, floor=False, strength=.7)


def mallet():
    p = Clay("Hammer", GRIP)
    at, along = shaft(p, "7b3f24", "c9763a")
    c = np.array([.4165, .59, .046])
    lean = (0, -.06, 0)
    head = tube([(c[0]-.19, c[1], c[2]-.011, .104), (c[0], c[1], c[2], .117), (c[0]+.19, c[1], c[2]+.011, .104)], 6)
    head = both(head, block(c, (.4, .5, .5), .02, lean), .022)
    chips = [((-.2, -.07, .07), .045), ((.2, -.06, .085), .04), ((-.2, .02, -.095), .04)]
    for d, r in chips:
        head = cut(head, ell(c+d, r), .015)
    ends = lambda q: np.clip((np.abs(q[:, 0]-c[0])-.178)/.01, 0, 1)
    def wood(q, n):
        bark = mix("a75a2b", "f0b063", .42+.4*n[:, 2]+.22*noise(q*(.25, 1, 1), 34, 9))
        return mix(bark, "ffd592", ends(q)*.9)
    p.clay(head, wood, 1500, .0115, "wood", .08, grain=(1, 0, 0))
    for s in (-1, 1):  # Growth rings.
        for i, r in enumerate((.022, .04, .058, .076)):
            m = head.on(c, [(s, cos(a)*r/.19*(1+.1*sin(a*2+i)), sin(a)*r/.19) for a in angles(18)])
            p.use("wood").path([V(q)+V((s*.0005, 0, 0)) for q in np.vstack([m, m[:1]])], .0028, "b06c35", 3)
        band(p, c+(s*.128, 0, s*.008), .1135, .034, n=26, high=.01, rot=(0, pi/2-.06, 0))
        for a in (2.6, 3.5, 4.4, 5.3):
            v = V((0, cos(a), -sin(a)))
            bolt(p, V(c)+V((s*.128, 0, s*.008))+v*.1245, v, .0085)
    # Branded cherry on the side that faces the owner.
    o = c+(0, -.112, .0)
    turned(p, o, [("gold", BRASS_DARK, [(.052, -.014), (.056, .004)]), ("gold", BRASS_LIT, [(.055, .003), (.05, .01), (.045, .004)]),
                  ("enamel", CREAM, [(.045, .004), (.001, .005)])], 20, (pi/2, 0, 0))
    for s in (-1, 1):
        q = o+(s*.017, -.007, -.013)
        p.use("gloss").ball(q, (.0165, .008, .0165), RED, 10)
        p.use("gloss").ball(q+(-.005, -.0065, .006), (.004, .002, .004), "ffffff", 6, shade=0)
        p.use("leaf").path([q+(0, -.002, .013), q+(-s*.008, -.003, .03), o+(.003, -.008, .034)], .0032, LEAF, 5)
    p.use("leaf").ball(o+(.016, -.008, .034), (.014, .004, .007), "7db53c", 7, (0, -.35, 0))
    # Bent nail and a checked rag round the neck.
    top = c+(.045, -.02, .114)
    p.use("steel").path([top+(0, 0, -.02), top+(.002, 0, .024), top+(.016, -.004, .042)], .0062, STEEL, 6)
    p.use("steel").ball(top+(.02, -.005, .045), (.0125, .0125, .004), STEEL_LIT, 8, (0, .95, 0))
    k = np.array(at(.8))
    rag = lambda q, n: mix("a3122f", "ef3346", .5+.5*n[:, 2]-.3*n[:, 1])
    p.clay(hoop(k, .038, (.013, .021), along).shift(lambda q: .003*np.sin(q[:, 2]*190+q[:, 0]*90)), rag, 200, .0095, "cloth", .04)
    for d in ((-.075, -.03, -.075), (-.03, -.045, -.095)):
        p.clay(tube([(*(k+(-.028, -.026, 0)), .013), (*(k+np.array(d)*.6+(-.01, -.012, .01)), .021), (*(k+d), .024)], 5, ((.4, 1, .1), .3)), rag, 150, .0095, "cloth", .05)
    for d in ((-.05, -.052, -.028), (-.062, -.047, -.062), (-.028, -.062, -.05), (-.035, -.066, -.085), (.0, -.05, .004), (.035, -.03, .006)):
        p.use("cloth").ball(k+d, (.007, .005, .007), CREAM, 6, shade=0)
    p.clay(ell(k+(-.03, -.03, .0), (.019, .017, .019)), RED, 70, .009, "cloth", .04)
    bake([p], reach=.12, floor=False, strength=.7)


def pit(name="Kern", center=(.359, .515, -.085), origin=GRIP):
    """The giant cherry pit. Someone started to sprout."""
    c = np.array(center)
    p = Clay(name, origin)
    stone = join(.05, ell(c, (.152, .15, .176)), tube([(*(c+(0, 0, .14)), .05), (*(c+(.004, 0, .196)), .008)], 0))
    ridge = lambda q: np.exp(-((q[:, 0]-c[0])/.013)**2)
    angle = lambda q: np.arctan2(q[:, 1]-c[1], q[:, 0]-c[0])
    ripple = lambda q: noise(q, 30, 11)+.7*np.sin(angle(q)*9+4*np.sin((q[:, 2]-c[2])*17))
    stone = stone.shift(lambda q: .02*ridge(q)+.0052*ripple(q))
    p.clay(stone, lambda q, n: mix(mix("8a4a28", "e8aa66", .45+.25*n[:, 2]+.26*ripple(q)), "ffd596", .75*ridge(q)), 2500, .0115, "wood", .14)
    split = stone.on(c, [(cos(t)*.02, -sin(t), cos(t)) for t in np.linspace(.12, .85, 9)])
    p.use("leather").path(split, [.002, .006, .0075, .0085, .008, .0075, .006, .004, .001], "3c1a1c", 5)
    t = c+(.002, -.02, .178)
    p.use("leaf").path([t-(0, 0, .03), t+(-.004, 0, .035), t+(.01, -.004, .075)], (.012, .009, .007), "9ccf4a", 7)
    top = t+(.01, -.004, .075)
    blade(p, top, top+(.105, -.02, .05), .036, "7dc241")
    blade(p, top, top+(-.09, -.03, .062), .033, "8fd04a")
    # Shreds of cherry still cling to it.
    for d, r in (((-.8, -.6, -.3), .034), ((-.45, -.8, .35), .021), ((.7, -.6, -.5), .03), ((.2, -.9, -.55), .018)):
        q = stone.on(c, [d])[0]
        n = V(stone.normal(q[None])[0]).to_track_quat('Z', 'Y')
        p.clay(ell(q, (r*1.25, r, .012), n).shift(lambda m: .004*noise(m, 90, 5)), lambda m, n: mix("a3122f", "ef3346", .5+.5*n[:, 2]), 90, .009, "gloss", .02)
    bake([p], reach=.15, floor=False, strength=.75)


def riesenkern():
    """The same pit, turning around its middle once it rolls."""
    pit("Riesenkern", (0, 0, 0), (0, 0, 0))


def ruf():
    """The bell a player rings to call the others: a striped festival pole, a brass hook, a loud bell."""
    p = Clay("Ruf")
    lean = lambda z: V((.05*sin(z*1.3), .03*sin(z*2.1), z))
    rows = 30
    for k in range(4):
        # Each stripe has its own corners, so its edge stays crisp.
        stripe = [lean(.02+3.6*i/rows)+V((cos(a), sin(a), 0))*(.075-.018*i/rows)
                  for i in range(rows+1) for a in [(k+j/3)*pi/2+i*.42 for j in range(4)]]
        p.use("enamel").add(stripe, [(4*i+j, 4*i+j+1, 4*i+j+5, 4*i+j+4) for i in range(rows) for j in range(3)], (RED, CREAM)[k % 2], True, .1)
    for i, a in enumerate(angles(7)):
        q = V((cos(a), sin(a), 0))*(.17+.03*(i % 2))
        p.clay(ell(np.array(q+V((0, 0, .03))), (.12, .1, .085+.02*(i % 3))), lambda m, k: mix("7f7794", "cfc3cf", .5+.4*k[:, 2]), 90, .025, "stone", .1)
    p.use("gold").lathe(lean(3.55), [(.02, 0), (.1, .02), (.115, .07), (.075, .12), (.05, .17), (.105, .24), (.12, .31), (.08, .38), (.004, .41)], BRASS, 16)
    top = lean(3.62)
    hook = [top, top+V((0, -.22, .3)), top+V((0, -.55, .33)), top+V((0, -.74, .13)), top+V((0, -.72, .0))]
    p.path(hook, (.045, .05, .045, .036, .03), BRASS_LIT, 8)
    p.path([top+V((0, -.05, -.45)), top+V((0, -.27, -.18)), top+V((0, -.5, .28))], (.025, .035, .02), BRASS, 7)
    p.use("cloth", lambda q: max(0., (q-top).length-.1)*.9)
    for x, long, tone in ((-.05, .95, RED), (.05, .75, "2f8577")):
        side = [top+V((x+.09*sin(t*5+x*30), .1+.24*t, .02-long*t)) for t in np.linspace(0, 1, 9)]
        p.add(side+[q+V((.13, .02, .01)) for q in side], [(i, i+1, i+10, i+9) for i in range(8)], tone, True, .1)
    hang = top+V((0, -.72, .02))
    bell = Clay("Glocke", hang)
    bell.use("gold").lathe(hang+V((0, 0, -.62)), [(.33, .03), (.4, 0), (.43, .035), (.38, .1), (.29, .2), (.255, .34), (.23, .45), (.14, .53), (.045, .555), (.04, .6), (.003, .62)], BRASS, 28)
    bell.lathe(hang+V((0, 0, -.62)), [(.33, .03), (.27, .12), (.22, .3), (.18, .43), (.003, .47)][::-1], BRASS_DARK, 24)
    bell.ring(hang+V((0, 0, -.45)), .305, .014, BRASS_LIT, 28)
    bell.ring(hang+V((0, 0, -.19)), .245, .012, BRASS_LIT, 28)
    bell.use("steel").ball(hang+V((0, 0, -.66)), (.085, .085, .09), STEEL, 12)
    for i, a in enumerate(angles(6)):
        q = V((cos(a), sin(a), 0))
        bell.use("enamel").ball(hang+q*.3+V((0, 0, -.35)), (.036, .036, .036), RED, 8)
    halo = Clay("Ring")
    out = lambda r, z: [V((r*cos(a), r*sin(a), z)) for a in angles(48)]
    halo.use("glow").strips([out(.86, .1), out(.93, .16), out(1, .1)], "a8f4e0", True, True, 0)
    bake([p, bell], reach=.3)


def ernte():
    gloves()
    weapons()
    spade()
    mallet()
    pit()
