"""Five fruit guns from the workshop of a mad orchard farmer, seen in the direction of +Y.

Each gun carries an upper barrel and an egg tube as moving nodes. Their pivots are the
exit points of the shots. In first person the owner looks at the back, the top and the
left side, so that is where the jokes sit.
"""
from math import cos, pi, sin

import numpy as np
from mathutils import Quaternion, Vector as V

from figure import blade
from forms import angles, transform
from clay import Clay, bake, block, both, curve, cut, ell, half, hoop, join, mix, noise, tube

AHEAD = (-pi/2, 0, 0)  # Turns a lathe from +Z to the muzzle.
BACK = (pi/2, 0, 0)
X = .352
MOUTH = np.array([X, 1.04, .025])
EGG = np.array([X, .998, -.207])
BRASS, BRASS_DARK, BRASS_LIT = "e8a03a", "a55c2a", "ffd270"
STEEL, STEEL_LIT = "8d9bbd", "e4effa"
CREAM = "fff2d2"
NAVY = "27315f"
TEAL = "2f8577"
WALNUT, WALNUT_LIT = "8a4527", "d0803f"
HIDE, HIDE_LIT = "7c3d22", "c27236"
HOLE = "2a1626"
STEM, LEAF, LIME = "8a7430", "5f9c36", "b4dc58"
STRAW = "f1c062"


def turned(p, at, rows, n=20, rot=AHEAD):
    """Lathe work in several materials. rows: slot, color, [(radius, along), ...] from back to front."""
    f = transform(at, rot)
    for slot, color, profile in rows:
        rings = [[f((r*cos(a), r*sin(a), z)) for a in angles(n)] for r, z in profile]
        p.use(slot).strips(rings, color, True, True, .1, f((0, 0, 1))-f((0, 0, 0)))


def band(p, at, r, wide, slot="gold", color=BRASS, n=20, high=.012, rot=AHEAD):
    """A rounded metal strap around a tube."""
    w = wide/2
    turned(p, at, [(slot, color, [(r-.004, -w), (r+high*.7, -w), (r+high, -w*.55), (r+high, w*.55), (r+high*.7, w), (r-.004, w)])], n, rot)


def bolt(p, at, normal, r=.012, color=BRASS_LIT):
    p.use("gold").ball(at, (r, r, r*.6), color, 6, V(normal).to_track_quat('Z', 'Y'))


def on_side(field, y, z, side=-1, x=X):
    """Point and normal on the left or right flank."""
    q = field.on((x, y, z), [(side, 0, 0)])[0]
    return q, field.normal(q[None])[0]


def stock(gun, wood=WALNUT, lit=WALNUT_LIT, wrap=HIDE_LIT):
    """Turned grip, brass butt, trigger and the fore-end that carries both tubes."""
    grain = lambda q, n: mix(wood, lit, .45+.35*n[:, 2]-.2*n[:, 0]+.18*noise(q, 24, 4))
    grip = tube([(X, .402, -.44, .05), (X, .414, -.4, .06), (X, .44, -.31, .054), (X, .49, -.18, .063), (X, .55, -.08, .08)], 5)
    gun.clay(grip, grain, 260, .013, "wood", .08)
    down = (V((X, .402, -.44))-V((X, .414, -.4))).to_track_quat('Z', 'Y')
    turned(gun, (X, .411, -.41), [("gold", BRASS, [(.062, -.012), (.069, 0), (.069, .02), (.058, .042), (.03, .053), (.001, .055)])], 16, down)
    fore = join(.05, block((X, .67, -.095), (.125, .36, .13), .045), ell((X, .84, -.1), (.055, .075, .045)))
    gun.clay(fore, grain, 420, .013, "wood", .1, grain=(0, 1, 0))
    gun.use("gold").path([(X, .55, -.2), (X, .59, -.268), (X, .66, -.262), (X, .68, -.17)], .009, BRASS, 6)
    for y in (.6, .74):
        q, n = on_side(fore, y, -.105)
        bolt(gun, q, n, .017)
    # Leather wrap where the thumb rests.
    for i in range(3):
        k = i/2
        c = V((X, .5+.034*k, -.165+.05*k))
        gun.clay(hoop(c, .067+.007*k, (.013, .021), (-.75, 0, 0)), wrap, 110, .012, "leather", .08)


def egg_tube(gun, name, trim, trim_slot="enamel"):
    """An eggshell tube with a straw-lined breech. A spare egg waits in the pouch."""
    turned(gun, EGG, [
        ("gold", BRASS, [(.001, -.44), (.03, -.438), (.034, -.424), (.03, -.412), (.07, -.408), (.102, -.392), (.116, -.37), (.116, -.352), (.106, -.348)]),
        ("enamel", CREAM, [(.106, -.35), (.109, -.32), (.109, -.19), (.106, -.165)]),
        (trim_slot, trim, [(.106, -.176), (.121, -.172), (.125, -.158), (.121, -.144), (.095, -.142)])])
    rng = np.random.default_rng(len(name))
    for i in range(15):  # Speckles, as on the shell inside.
        a, y = rng.uniform(1.7, 4.6), rng.uniform(-.335, -.195)
        r = rng.uniform(.006, .013)
        n = V((cos(a), 0, sin(a)))
        gun.use("enamel").ball(V(EGG)+n*.109+V((0, y, 0)), (r, r*1.2, .003), (WALNUT_LIT, HIDE)[i % 2], 6, n.to_track_quat('Z', 'Y'), shade=0)
    lower = Clay(name+"Ei", EGG, gun)
    turned(lower, EGG, [
        ("steel", STEEL_LIT, [(.099, -.31), (.101, -.2), (.1, -.095)]),
        ("gold", BRASS, [(.099, -.1), (.112, -.094), (.112, -.078), (.103, -.07), (.106, -.05), (.12, -.022), (.133, -.01), (.137, 0), (.131, .008), (.118, .006), (.11, -.006)]),
        ("steel", HOLE, [(.11, -.006), (.1, -.035), (.094, -.09), (.001, -.095)])], 24)
    band(lower, V(EGG)+V((0, -.165, 0)), .1, .022, n=24)
    # The pouch hangs on the left, open towards the owner.
    c = np.array([X-.142, .69, -.2])
    pouch = cut(ell(c, (.058, .075, .072)), ell(c+(-.012, -.008, .052), (.044, .057, .062)), .012)
    gun.clay(pouch, lambda q, n: mix(HIDE, HIDE_LIT, .5+.45*n[:, 2]+.2*noise(q, 30, 2)), 260, .01, "leather", .08)
    gun.clay(ell(c+(-.012, -.006, .042), (.034, .034, .05), (.25, -.2, 0)), "ffe9c8", 130, .01, "gloss", 0, .1)
    for d in ((-.026, -.032, .06), (.006, -.032, .072), (-.038, -.012, .05)):
        gun.use("gloss").ball(c+d, (.006, .006, .006), WALNUT_LIT, 5, shade=0)
    for i, a in enumerate(angles(9)):
        s = c+np.array([-.012+.036*cos(a), -.008+.048*sin(a), .036])
        gun.use("straw").path([s, s+(.012*cos(a), .012*sin(a), .025), s+(.034*cos(a+.4*(-1)**i), .034*sin(a+.4*(-1)**i), .03+.012*(i % 3))], (.0035, .003, .001), STRAW, 4)


def muzzle(p, at, r, body, slot="enamel", back=-.31, bell=1.16, n=22, rim=BRASS):
    """A plain tube that flares into a brass lip, dark inside."""
    turned(p, at, [
        (slot, body, [(r*.93, back), (r*.95, back*.6), (r*.93, -.075)]),
        ("gold", rim, [(r*.92, -.08), (r*1.05, -.075), (r*1.05, -.06), (r*.97, -.052), (r*1.02, -.032), (r*bell, -.012),
                       (r*bell*1.02, 0), (r*bell*.97, .007), (r*.86, .003), (r*.8, -.01)]),
        ("steel", HOLE, [(r*.8, -.01), (r*.74, -.04), (r*.7, -.1), (.001, -.105)])], n)


def sleeve(gun, slot, color, trim=BRASS, r=.121):
    """Fixed collar in which the upper barrel recoils."""
    turned(gun, MOUTH, [
        (slot, color, [(r*.8, -.45), (r*.96, -.43), (r, -.4), (r, -.3)]),
        ("gold", trim, [(r*.98, -.302), (r*1.09, -.296), (r*1.12, -.28), (r*1.09, -.264), (r*.9, -.26), (r*.82, -.27)])], 24)


def twig(p, points, r=.009):
    q = curve([(*a, r) for a in points], 5)
    p.use("wood").path(q[:, :3], [r*(1.25 if i in (0, len(q)-1) else 1) for i in range(len(q))], STEM, 6)


def cherry():
    """Two glazed cherries are the pressure tanks, the gauge between them is always in the red."""
    gun = Clay("Kirsche", (X, .468, -.278))
    stock(gun, "74301f", "b8552f")
    egg_tube(gun, "Kirsche", "e32543")
    sleeve(gun, "enamel", "c81f3c")
    spine = join(.05, tube([(X, .435, -.075, .07), (X, .56, -.02, .085), (X, .72, .015, .085)], 5), ell((X, .53, -.09), (.085, .14, .06)))
    gun.clay(spine, lambda q, n: mix("74301f", "c8623a", .4+.4*n[:, 2]+.2*noise(q, 22, 6)), 420, .014, "wood", .08, grain=(0, 1, 0))
    tips = []
    for s in (-1, 1):
        c = np.array([X+s*.098, .52+.018*s, .058+.012*s])
        fruit = cut(ell(c, (.106, .106, .099)), ell(c+(-s*.012, .012, .117), (.042, .042, .034)), .035)
        fruit = cut(fruit, tube([(*(c+(-s*.02, -.115, .1)), .006), (*(c+(-s*.02, -.125, -.08)), .006)], 0), .03)
        gun.clay(fruit, lambda q, n, c=c: mix("8f0f2b", "f3263f", .55+.5*n[:, 2]-.25*n[:, 1]*(n[:, 2] < .4)), 620, .0105, "gloss", .02, .1)
        # Painted glints, the toy maker could not resist.
        for dx, dy, dz, r in ((-.05, -.068, .052, .017), (-.068, -.062, .024, .008)):
            q = fruit.on(c, [(dx, dy, dz)])[0]
            gun.use("gloss").ball(q, (r, r*.72, r*.2), "ffffff", 9, V(fruit.normal(q[None])[0]).to_track_quat('Z', 'Y'), shade=0)
        top = c+(-s*.012, .012, .086)
        tips.append((X+.008, .625, .212))
        twig(gun, [top, top+(-s*.004, .03, .055), top+(-s*.04, .07, .102), tips[-1]], .0078)
        strap = c+(0, .012, 0)
        band(gun, strap, .104, .02, high=.007, n=22)
        bolt(gun, strap+(0, 0, .112), (0, 0, 1), .011)
    gun.use("wood").ball(tips[0], .016, STEM, 7)
    t = np.array(tips[0])
    blade(gun, t, t+(.115, .02, .026), .037)
    blade(gun, t, t+(-.088, .035, .042), .03, "7db53c")
    # Pressure gauge.
    g = np.array([X, .345, -.052])
    tip = (pi/2-.32, 0, 0)
    turned(gun, g, [("gold", BRASS_DARK, [(.05, -.085), (.058, -.035)]),
                    ("gold", BRASS, [(.056, -.036), (.074, -.03), (.079, -.012), (.077, .006), (.068, .012), (.062, .004)]),
                    ("enamel", CREAM, [(.062, .004), (.001, .004)])], 24, tip)
    f = transform(g, tip)
    for i, c in enumerate(("6fae3f", "6fae3f", "ffb92e", "ffb92e", "e32543", "e32543", "e32543")):
        a, b = 3.6-i*.6, 3.6-(i+1)*.6+.07
        ring = [f((r*cos(t), r*sin(t), .0062)) for t in np.linspace(b, a, 4) for r in (.043, .056)]
        gun.use("enamel").add(ring, [(k*2, k*2+1, k*2+3, k*2+2) for k in range(3)], c, False, 0)
    gun.use("enamel").rod(f((.014, .012, .01)), f((-.036*cos(2.5), -.036*sin(2.5), .01)), .0055, "c4142f", 5, .002)
    gun.use("gold").ball(f((0, 0, .009)), .0105, BRASS, 8)
    # A copper line feeds the pressure from the left tank into the breech.
    pipe = curve([(X-.07, .37, -.09, 0), (X-.13, .4, -.12, 0), (X-.15, .5, -.11, 0), (X-.135, .6, -.07, 0), (X-.1, .66, -.01, 0)], 5)[:, :3]
    gun.use("gold").path(pipe, .011, "d9743c", 7)
    for k in (3, 16):
        gun.use("gold").ball(pipe[k], .018, BRASS, 7)
    barrel = Clay("KirscheLauf", MOUTH, gun)
    muzzle(barrel, MOUTH, .1, CREAM, back=-.33)
    for k in range(3):  # Candy cane.
        a0 = k*2*pi/3
        barrel.use("enamel").path([V(MOUTH)+V((.0945*cos(a0+t*4.4), -.29+.205*t, .0945*sin(a0+t*4.4))) for t in np.linspace(0, 1, 18)], .0175, "e32543", 5)
    return gun


def worm(gun, foot, up):
    """Lives in the apple and disapproves of the noise."""
    f, u = np.array(foot, float), np.array(up, float)
    row = [f-(0, -.05, .005), f, f+u*.4+(0, -.028, .0), f+u*.75+(-.004, -.03, 0), f+u+(-.012, -.034, 0)]
    skin = tube([(*q, r) for q, r in zip(row, (.022, .0235, .0235, .024, .028))], 6)
    along = u/np.linalg.norm(u)
    skin = skin.shift(lambda q: .0022*np.sin((q-f)@along*230))
    gun.clay(skin, lambda q, n: mix("d9707c", "ffb7a3", .5+.5*n[:, 2]-.2*n[:, 1]), 420, .0075, "skin", .05)
    h = row[-1]
    for s in (-1, 1):
        e = h+np.array([s*.0135, -.0195, .012])
        gun.use("gloss").ball(e, (.0125, .009, .015), "ffffff", 9, shade=0)
        gun.use("gloss").ball(e+(-s*.002, -.0075, -.002), (.0058, .004, .0078), "1c0f14", 7, shade=0)
        gun.use("skin").rod(e+(-s*.012, -.007, .0155), e+(s*.013, -.006, .0215), .0032, "8c2f42", 5)
    gun.use("skin").path([h+(-.009, -.028, -.0135), h+(0, -.0295, -.0095), h+(.009, -.028, -.0125)], .0026, "8c2f42", 4)


def apple():
    """Five barrels, one apple, one tenant."""
    gun = Clay("Minigun", (X, .468, -.278))
    stock(gun)
    egg_tube(gun, "Minigun", "7cb83a")
    sleeve(gun, "steel", STEEL)
    c = np.array([X, .54, .012])

    def ribs(q):
        d = q-c
        return .009*np.cos(np.arctan2(d[:, 1], d[:, 0])*5)*np.clip(-d[:, 2]/.1, -.25, 1)
    whole = cut(ell(c, (.178, .182, .163)), ell(c+(0, 0, .19), (.062, .062, .058)), .07).shift(ribs)
    bites = join(.012, ell(c+(-.128, -.142, .098), .068), ell(c+(-.05, -.165, .098), .056), ell(c+(-.168, -.075, .085), .052), ell(c+(-.118, -.166, .045), .042))
    fruit = cut(whole, bites, .006)

    def peel(q, n):
        d = q-c
        blush = np.clip(.15+1.7*n[:, 0]-.6*n[:, 1]+.35*noise(q, 14, 3), 0, 1)
        skin = mix(mix("5f9e22", "a9d53a", .55+.45*n[:, 2]), "ea3b2e", blush*.85)
        flesh = mix("ffe7ae", "fffbe4", .5+.5*n[:, 2])
        inside = np.clip(-(whole(q)+.0035)/.004, 0, 1)
        return skin+(flesh-skin)*inside[:, None]
    gun.clay(fruit, peel, 1900, .0095, "gloss", .02, .1)
    twig(gun, [c+(0, 0, .105), c+(.005, .005, .16), c+(.03, .018, .205)], .0115)
    blade(gun, c+(.008, .006, .165), c+(-.105, .045, .212), .042)
    worm(gun, c+(-.095, -.105, .07), (-.028, -.012, .092))
    for x, y, z, r in ((-.05, -.128, .06, .6), (-.142, -.06, .05, -.5)):
        gun.use("wood").ball(c+(x, y, z), (.0085, .006, .0155), "5b2a1c", 8, (.5, r, 0))
    # Brass cage, held by a wing bolt.
    hold = whole.on(c+(0, .07, 0), [(cos(a), 0, sin(a)) for a in angles(28)])
    gun.clay(tube([(*q, .015) for q in np.vstack([hold, hold[:1]])], 0, ((0, 1, 0), 1.0)), BRASS, 520, .011, "gold", .03)
    # Crank and drive wheel.
    w = np.array([X-.19, .6, -.05])
    side = (0, -pi/2, 0)
    turned(gun, w+(.05, 0, 0), [("steel", STEEL, [(.022, -.02), (.022, .06), (.001, .062)])], 10, side)
    turned(gun, w, [("gold", BRASS, [(.05, -.01), (.058, -.008), (.058, .008), (.05, .012), (.03, .008), (.012, .016), (.001, .018)])], 18, side)
    for a in angles(10):
        gun.use("gold").box(w+(0, .062*cos(a), .062*sin(a)), (.015, .014, .017), BRASS, (a, 0, 0))
    arm = w+(-.018, 0, 0)
    gun.use("steel").path([arm, arm+(-.006, -.055, .03)], .009, STEEL_LIT, 6)
    turned(gun, arm+(-.006, -.055, .03), [("wood", "d5463f", [(.001, -.004), (.013, 0), (.017, .02), (.012, .05), (.001, .056)])], 10, side)
    rotor = Clay("MinigunLauf", MOUTH, gun)
    for i, a in enumerate(angles(5)):
        at = V(MOUTH)+V((.078*cos(a), 0, .078*sin(a)))
        turned(rotor, at, [("steel", STEEL if i else "c9553d", [(.031, -.3), (.031, -.055)]),
                           ("gold", BRASS_LIT, [(.03, -.06), (.041, -.054), (.041, -.036), (.035, -.03), (.044, -.006), (.043, .004), (.03, .003)]),
                           ("steel", HOLE, [(.03, .003), (.026, -.03), (.001, -.032)])], 12)
    for y, r in ((-.21, .119), (-.095, .117)):
        band(rotor, V(MOUTH)+V((0, y, 0)), r-.012, .026, "enamel", "a3cf45", 26)
        turned(rotor, V(MOUTH)+V((0, y, 0)), [("gold", BRASS_DARK, [(.001, -.008), (.112, -.008), (.112, .008), (.001, .008)])], 20)
    turned(rotor, MOUTH, [("gold", BRASS, [(.03, -.3), (.03, -.04), (.036, -.03), (.03, -.01), (.001, .004)])], 12)
    for a in angles(14):  # The cog that the drive wheel pretends to turn.
        v = V((cos(a), 0, sin(a)))
        rotor.use("gold").beam(V(MOUTH)+V((0, -.258, 0))+v*.112, V(MOUTH)+V((0, -.258, 0))+v*.142, .021, BRASS, .026)
    turned(rotor, V(MOUTH)+V((0, -.258, 0)), [("gold", BRASS_DARK, [(.05, -.013), (.12, -.013), (.12, .013), (.05, .013)])], 28)
    return gun


def melon():
    """A whole melon, cut open for reloading. Three slices ride along as shells."""
    gun = Clay("Melone", (X, .468, -.278))
    stock(gun, "5a3423", "a8683c")
    egg_tube(gun, "Melone", "2f7d3c")
    c = np.array([X, .56, .0])
    whole = ell(c, (.17, .25, .163))
    face = np.array([0, -.94, .34])
    at = c+(0, -.155, 0)
    body = cut(whole, half(at, -face), .012)
    angle = lambda q: np.arctan2(q[:, 2]-c[2], q[:, 0]-c[0])

    def rind(q, n):
        a = angle(q)
        wave = np.cos(a*7+.55*np.sin(q[:, 1]*46+a)+.35*np.sin(q[:, 1]*103))
        light = mix("4fae3f", "9bd75c", .4+.5*n[:, 2])
        return mix(light, "1d5a31", np.clip(wave*2.6-.5, 0, 1)*.92)
    gun.clay(body, rind, 1700, .0095, "gloss", .03, .1)
    side = np.cross(face, (1, 0, 0))
    # Pale rim and red heart. Rays in the plane of the cut follow the rind.
    out = whole.on(at, [np.array([1, 0, 0])*cos(a)+side*sin(a) for a in angles(30)])-at
    for color, rows in (("eefbc4", ((.97, 0), (.95, .006), (.87, .008))), ("ff9d86", ((.87, .008), (.83, .009))),
                        ("f0313f", ((.83, .009), (.74, .006), (.5, .003), (.25, .005), (.001, .008)))):
        gun.use("gloss").strips([[V(at+o*k+face*h) for o in out] for k, h in rows], color, True, True, 0)
    for k, (r, m) in enumerate(((.058, 6), (.097, 9))):
        for a in angles(m):
            a += k*.3
            q = at+np.array([1, 0, 0])*r*cos(a)*1.03+side*r*sin(a)*.97
            gun.use("gloss").ball(q+face*.005, (.0072, .0125, .005), "2a1420", 7, V(face).to_track_quat('Z', 'Y')@Quaternion((0, 0, 1), a+pi/2))
    twig(gun, [c+(.0, .06, .15), c+(.004, .075, .19), c+(-.03, .065, .215), c+(-.045, .035, .2)], .0085)
    blade(gun, c+(.002, .07, .175), c+(.1, .1, .2), .036)
    # Strap with shells on the left.
    belt = whole.on(c+(0, .07, 0), [(cos(a), 0, sin(a)) for a in angles(28)])
    gun.clay(tube([(*q, .02) for q in np.vstack([belt, belt[:1]])], 0, ((0, 1, 0), 1.5)), lambda q, n: mix(HIDE, HIDE_LIT, .55+.4*n[:, 2]), 400, .012, "leather", .06)
    for i, z in enumerate((.062, .002, -.058)):
        q = whole.on(c+(0, .07, z), [(-1, 0, 0)])[0]+(-.026, 0, 0)
        turned(gun, q, [("gold", BRASS, [(.001, -.05), (.026, -.049), (.028, -.04), (.023, -.034), (.023, -.016)]),
                        ("enamel", ("e32543", "f04a4f", "e32543")[i], [(.0235, -.017), (.0235, .03), (.017, .042), (.001, .044)])], 12, (-pi/2+.08*(i-1), 0, 0))
        gun.clay(hoop(q, .0265, (.005, .011), AHEAD), HIDE, 60, .009, "leather", .03)
    # Hinge and thumb lever.
    turned(gun, MOUTH, [("steel", STEEL, [(.09, -.43), (.126, -.4), (.13, -.36), (.13, -.31), (.12, -.29), (.05, -.285)])], 24)
    band(gun, V(MOUTH)+V((0, -.345, 0)), .13, .03, n=24)
    upper = Clay("MeloneLauf", MOUTH, gun)
    for s in (-1, 1):
        at2 = V(MOUTH)+V((.079*s, 0, 0))
        muzzle(upper, at2, .072, "3b5f74", "steel", back=-.33, bell=1.12, n=20)
        band(upper, at2+V((0, -.225, 0)), .067, .024, n=20, high=.009)
    rib = block(MOUTH+(0, -.18, .046), (.05, .28, .03), .01)
    upper.clay(rib, "2f7d3c", 90, .012, "enamel", .05)
    grip = both(join(.02, *[tube([(X+s*.079, .8, .025, .088), (X+s*.079, .925, .025, .084)], 0) for s in (-1, 1)]),
                both(half((X, .915, 0), (0, 1, 0)), half((X, .815, 0), (0, -1, 0))), .015)
    upper.clay(grip.shift(lambda q: .003*np.sin(q[:, 1]*300)), lambda q, n: mix("1d5a31", "57a845", .45+.5*n[:, 2]), 640, .0105, "enamel", .1)
    upper.use("gloss").ball(V(MOUTH)+V((0, -.022, .094)), (.013, .016, .013), "e32543", 9)
    return gun


def lemon():
    """The nub of the lemon is the cascabel of a ship's cannon. The tap still drips."""
    gun = Clay("Zitrone", (X, .468, -.278))
    stock(gun, "69412c", "b87a45")
    egg_tube(gun, "Zitrone", TEAL)
    c = np.array([X, .56, .006])
    pores = lambda q: -.0032*np.clip(noise(q, 105, 4)-.25, 0, 1)
    fruit = join(.09, ell(c, (.166, .19, .158)), tube([(X, .39, .004, .058), (X, .345, .002, .036), (X, .322, .001, .03)], 0),
                 ell((X, .74, .01), (.07, .06, .07)))
    fruit = fruit.shift(lambda q: .005*np.sin(np.arctan2(q[:, 2]-c[2], q[:, 0]-c[0])*7+1)*np.clip((.47-q[:, 1])/.1, 0, 1)).shift(pores)
    gun.clay(fruit, lambda q, n: mix(mix("e79a12", "ffdf2e", .62+.45*n[:, 2]), "b9c93a", .55*np.clip((.375-q[:, 1])/.045, 0, 1)), 2000, .0098, "gloss", .06, .1)
    gun.use("wood").ball((X, .294, 0), (.017, .008, .017), STEM, 8)
    # Four straps meet in a ring, as on a barrel buoy.
    for y in (.475, .665):
        ring = fruit.on((X, y, c[2]), [(cos(a), 0, sin(a)) for a in angles(28)])
        gun.clay(tube([(*q, .0125) for q in np.vstack([ring, ring[:1]])], 0, ((0, 1, 0), 1.25)), BRASS, 430, .0105, "gold", .03)
        for a in (.8, 2.35, pi+.35):
            q = fruit.on((X, y, c[2]), [(cos(a), 0, sin(a))])[0]
            bolt(gun, q+np.array([cos(a), 0, sin(a)])*.012, (cos(a), 0, sin(a)), .012)
    for a in (.8, 2.35):
        v = np.array([cos(a), 0, sin(a)])
        row = [fruit.on((X, y, c[2]), [v])[0]+v*.004 for y in np.linspace(.475, .665, 7)]
        gun.use("gold").path(row, .0115, BRASS, 6)
    # Sight glass: how much juice is left.
    j = c+(0, .02, .185)
    turned(gun, j, [("gold", BRASS, [(.001, -.098), (.018, -.096), (.028, -.08), (.034, -.072), (.034, -.052), (.027, -.048)]),
                    ("glass", "ffd21c", [(.0275, -.05), (.029, -.02), (.029, .03), (.0275, .05)]),
                    ("gold", BRASS, [(.027, .048), (.034, .052), (.034, .072), (.028, .08), (.018, .096), (.001, .098)])], 14)
    for d, r in (((-.012, -.02, .024), .0075), ((.004, .004, .0275), .0055), ((-.016, .024, .021), .0045)):
        gun.use("gloss").ball(j+d, r, "fffbd0", 7, shade=0)
    for y in (-.062, .062):
        gun.use("gold").rod(j+(0, y, -.02), j+(0, y, -.05), .013, BRASS_DARK, 8)
    # Tap.
    t = fruit.on(c+(0, -.0, -.03), [(-1, -.25, 0)])[0]
    gun.use("gold").path([t+(.02, 0, 0), t+(-.045, -.01, 0), t+(-.07, -.013, -.012), t+(-.074, -.014, -.045)], (.017, .016, .017, .014), BRASS, 9)
    gun.use("gold").rod(t+(-.032, -.006, .01), t+(-.032, -.006, .042), .007, BRASS_DARK, 7)
    gun.use("enamel").path([t+(-.032, -.036, .045), t+(-.032, .024, .045)], (.011, .011), "e32543", 7)
    d = t+(-.074, -.014, -.07)
    gun.clay(join(.01, ell(d, (.0115, .0115, .013)), tube([(*d, .009), (*(d+(0, 0, .024)), .002)], 0)), "ffe23c", 90, .006, "gloss", 0, 0)
    sleeve(gun, "enamel", TEAL)
    barrel = Clay("ZitroneLauf", MOUTH, gun)
    turned(barrel, MOUTH, [
        ("enamel", TEAL, [(.117, -.31), (.112, -.2), (.105, -.1)]),
        ("gold", BRASS, [(.104, -.102), (.115, -.098), (.118, -.085), (.112, -.076)]),
        ("enamel", TEAL, [(.108, -.078), (.112, -.05), (.128, -.026)]),
        ("gold", BRASS_LIT, [(.127, -.028), (.141, -.022), (.147, -.006), (.143, .008), (.13, .011), (.115, .004), (.108, -.008)]),
        ("steel", HOLE, [(.108, -.008), (.098, -.04), (.092, -.11), (.001, -.115)])], 28)
    band(barrel, V(MOUTH)+V((0, -.235, 0)), .113, .03, n=28)
    band(barrel, V(MOUTH)+V((0, -.165, 0)), .109, .02, "enamel", CREAM, n=28, high=.009)
    # Slice of lemon as a sight.
    s = V(MOUTH)+V((0, -.09, .142))
    turned(barrel, s, [("gloss", "ffcf1e", [(.001, -.008), (.034, -.008), (.038, -.004), (.038, .004), (.034, .008), (.001, .008)])], 16, BACK)
    for y in (-1, 1):
        for a in angles(7):
            v = V((cos(a), 0, sin(a)))
            barrel.use("gloss").ball(s+v*.019+V((0, y*.008, 0)), (.0125, .003, .0062), "fff3a0", 6, (0, -a, 0), shade=0)
    return gun


def gingham(q, c):
    d = q-c
    a = np.floor(np.arctan2(d[:, 1], d[:, 0])*16/(2*pi)) % 2
    r = np.floor(np.hypot(d[:, 0], d[:, 1])*58-d[:, 2]*20) % 2
    return mix("fffaf0", "e32543", .5*(a+r))


def berry():
    """Grandmother's jam jar feeds a piping nozzle. Sticky on purpose."""
    gun = Clay("Erdbeere", (X, .468, -.278))
    stock(gun, "8a5230", "e0a05c")
    egg_tube(gun, "Erdbeere", "ff7ba0")
    c = np.array([X, .565, -.01])
    fruit = join(.12, ell(c+(0, -.045, 0), (.178, .13, .168)), ell(c+(0, .1, .015), (.112, .1, .108)))
    spots = []
    for i in range(6):
        y = -.115+.052*i
        for a in angles(13):
            a += (i % 2)*pi/13
            d = (cos(a), 0, sin(a))
            if i == 0:
                d = (cos(a), -.12, sin(a))
            spots.append(fruit.on(c+(0, y, 0), [d])[0])
    spots = np.array(spots)
    near = lambda q: np.min([np.linalg.norm(q-s, axis=1) for s in spots], 0)
    dimpled = fruit.shift(lambda q: -.0065*np.exp(-(near(q)/.0125)**2))
    gun.clay(dimpled, lambda q, n: mix(mix("b30f35", "ff3a56", .55+.45*n[:, 2]), "ffd9b0", .75*np.clip((-.13-(q[:, 1]-c[1]))/.03, 0, 1)), 1750, .0098, "gloss", .03, .1)
    for q in spots:
        n = fruit.normal(q[None])[0]
        if n[0] > .75 or n[2] < -.55:
            continue
        gun.use("gloss").ball(q-n*.003, (.0052, .0052, .0095), "ffd65c", 5, V(n).to_track_quat('Z', 'Y')@V((1, 0, 0)).rotation_difference(V((0, 0, 1))), shade=0)
    # Sepals curl back towards the owner like a ruff.
    hub = c+(0, -.168, 0)
    for i, a in enumerate(angles(9)):
        v = np.array([cos(a+.15), 0, sin(a+.15)])
        k = 1+.18*(-1)**i
        row = [hub+v*.01, hub+v*.075+(0, -.012, 0), hub+v*.135*k+(0, .006, 0), hub+v*.172*k+(0, -.035, 0)]
        sepal = tube([(*q, r) for q, r in zip(row, (.034, .038, .029, .004))], 5, ((0, 1, 0), .26))
        gun.clay(sepal, lambda q, n: mix("3d7f2c", "9ccf4a", .5-.45*n[:, 1]+.12*noise(q, 60, 3)), 130, .0095, "leaf", .1)
    twig(gun, [hub+(0, .0, 0), hub+(.004, -.04, .012), hub+(-.012, -.07, .045)], .0135)
    # Jam jar.
    j = c+(0, .055, .165)
    turned(gun, j, [("glass", "c80f33", [(.001, -.055), (.05, -.055), (.062, -.045), (.064, -.02), (.064, .018), (.055, .032)]),
                    ("glass", "ffd9dc", [(.0555, .031), (.047, .04), (.047, .05)])], 20, (0, 0, 0))
    lid = c+(0, .055, .222)
    cap = join(.012, ell(lid, (.058, .058, .02)), hoop(lid+(0, 0, -.022), .061, (.011, .008)).shift(
        lambda q: .006*np.sin(np.arctan2(q[:, 1]-lid[1], q[:, 0]-lid[0])*11)))
    gun.clay(cap, lambda q, n: gingham(q, lid), 560, .0068, "cloth", .05, .05)
    gun.use("straw").ring(lid+(0, 0, -.013), .057, .0048, STRAW, 20, k=5)
    for s in (-1, 1):
        k = lid+(-.036, -.047, -.013)
        gun.use("straw").path([k, k+(s*.018-.004, -.012, .012), k+(s*.026-.004, -.012, -.004), k], .0035, STRAW, 4)
    label = [j+np.array([.0655*sin(a), -.0655*cos(a), z]) for z in (-.036, .014) for a in np.linspace(-1.25, .35, 9)]
    gun.use("enamel").add([V(q) for q in label], [(i, i+1, i+10, i+9) for i in range(8)], CREAM, True, 0)
    m = j+np.array([.066*sin(-.45), -.066*cos(-.45), -.012])
    r = V((sin(-.45), -cos(-.45), 0)).to_track_quat('Z', 'Y')
    f = transform(m, r)
    gun.use("gloss").ball(f((0, 0, 0)), (.0165, .015, .003), "e32543", 9, r, shade=0)
    gun.use("gloss").ball(f((0, -.009, 0)), (.0095, .011, .003), "e32543", 8, r, shade=0)
    gun.use("leaf").ball(f((0, .013, .001)), (.013, .005, .003), LEAF, 6, r, shade=0)
    for x, z, h in ((-.03, .03, .05), (.022, .032, .032)):  # Drips.
        q = j+(x, -np.sqrt(.064**2-x*x), z)
        gun.use("gloss").path([q, q+(0, -.002, -h*.6), q+(0, -.002, -h)], (.007, .0058, .0095), "e0143c", 6)
    gun.use("gold").path([j+(.0, .06, -.02), j+(0, .1, -.02), j+(0, .125, -.06)], .016, BRASS, 8)
    sleeve(gun, "enamel", "ffb3c4")
    barrel = Clay("ErdbeereLauf", MOUTH, gun)
    turned(barrel, MOUTH, [("enamel", "a9dcc3", [(.108, -.32), (.108, -.17)]),
                           ("gold", BRASS, [(.107, -.172), (.12, -.166), (.12, -.146), (.108, -.14)])], 24)
    # Star shaped piping nozzle.
    n = 48
    rows = [(.106, -.145, 0), (.104, -.09, .25), (.098, -.03, .8), (.098, .0, 1), (.09, .004, 1), (.082, -.02, 1)]
    rings = [[V(MOUTH)+V((r*(1+.15*k*cos(a*8))*cos(a), y, r*(1+.15*k*cos(a*8))*sin(a))) for a in angles(n)[::-1]] for r, y, k in rows]
    barrel.use("steel").strips(rings[:4], STEEL_LIT, True, True, .1)
    barrel.use("steel").strips(rings[3:6], "b8c6dc", True, True, .1)
    barrel.use("gloss").strips([rings[5], [V(MOUTH)+V((0, -.05, 0))]], "b30f35", True, True, 0)
    drip = MOUTH+(-.02, .0, -.092)
    barrel.clay(join(.015, ell(drip+(0, -.004, .012), (.034, .014, .016)), tube([(*(drip+(-.008, .002, .0)), .0095), (*(drip+(-.008, .002, -.045)), .0125)], 0),
                     tube([(*(drip+(.014, .002, .0)), .008), (*(drip+(.014, .002, -.022)), .0095)], 0)), "e0143c", 240, .0075, "gloss", 0, .1)
    return gun


def spark():
    """Juice and light, shared by every barrel. The game colours it."""
    p = Clay("Funke")
    burst = tube([(0, -.01, 0, .03), (0, .09, 0, .085), (0, .24, 0, .045), (0, .36, 0, .004)], 5)
    for i, a in enumerate(angles(7)):
        long = 1 if i % 2 else .74
        v = np.array([cos(a), 0, sin(a)])
        burst = join(.03, burst, tube([(*(v*.03+(0, .06, 0)), .042), (*(v*.13*long+(0, .13, 0)), .03), (*(v*.25*long+(0, .2, 0)), .003)], 4))
    p.clay(burst, lambda q, n: mix("fff8dc", "ff9d2e", np.linalg.norm(q-(0, .09, 0), axis=1)/.2), 420, .016, "glow", 0, 0)
    for i, a in enumerate(angles(6)):
        v = np.array([cos(a+.4), 0, sin(a+.4)])
        o = v*(.2+.05*(i % 2))+(0, .2+.07*(i % 3), 0)
        p.use("glow").ball(o, .016+.006*(i % 2), "ffd25a", 6)


def weapons():
    for build in (cherry, apple, melon, lemon, berry):
        first = len(Clay.parts)
        build()
        parts = Clay.parts[first:]
        bake(parts, reach=.14, floor=False, strength=.72, seen={p.name: [parts[0].name] if p is parts[0] else [p.name] for p in parts})
    spark()
