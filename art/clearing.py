"""Things people left in the orchard, and who has moved in since.

All of them stand on the ground at z = 0 and fill the boxes in EXTENTS of game/valley.gd.
"""
from math import cos, pi, sin

import numpy as np
from mathutils import Euler, Matrix

from clay import Clay, bake, curve, cut, ell, half, hoop, join, mix, noise, tube
from forms import LEAF, PINE, V, Z, angles, radial
from kit import hewn, leafy, plank, reseed
from woodland import SIDES, cap, flower

CHERRY, CHERRY_DEEP = "e32543", "a50d2c"
CREAM = "fff4d6"
IVORY, IVORY_DEEP = "fff0d2", "e8c795"
WOOD, WOOD_LIT, WOOD_DEEP = "a8622f", "d8954d", "6a3a22"
NAVY, TEAL = "24408c", "2f8577"
GOLD, IRON = "ffb93d", "3b3345"
MOSS, MOSS_LIT = "5f8a35", "9cc04c"


def _ladybird(p, at, out, ahead, size=.03):
    """Seven spots and in no hurry."""
    at, out = V(at), V(out).normalized()
    side = V(ahead).cross(out).normalized()
    ahead = out.cross(side)
    turn = lambda x, y, z: at+(side*x+ahead*y+out*z)*size
    p.use("gloss").ball(turn(0, .85, .25), size*.5, "241a26", 8)
    p.ball(turn(0, 0, .3), (size, size*1.15, size*.8), "f0303a", 12, Matrix((side, ahead, out)).transposed())
    p.path([turn(0, -1.1, .55), turn(0, 0, 1.12), turn(0, .8, .8)], size*.07, "241a26", 4)
    for x, y, z in ((.5, .45, .88), (-.5, .45, .88), (.62, -.3, .82), (-.62, -.3, .82), (.35, -.75, .75), (-.35, -.75, .75)):
        p.ball(turn(x, y, z), size*.19, "241a26", 6)
    for s in (-1, 1):
        p.ball(turn(s*.28, 1.15, .45), size*.13, "ffffff", 6)
        p.path([turn(s*.2, 1.2, .5), turn(s*.42, 1.6, .8)], size*.05, "241a26", 3)


def _grass(p, at, r, count, high, seed):
    """A tuft of blades round the foot of something."""
    rng = np.random.default_rng(seed)
    for i in range(count):
        a = rng.uniform(0, 2*pi)
        foot = V(at)+radial(a)*r*rng.uniform(.7, 1.1)
        tip = foot+radial(a+rng.uniform(-.5, .5))*high*.5+Z*high*rng.uniform(.6, 1.1)
        side = radial(a+pi/2)*.016
        mid = (foot+tip)/2+Z*high*.16
        p.use("leaf", lambda q, z=foot.z: min(1, max(0, (q[2]-z)*2.2)))
        p.add([foot-side, foot+side, mid+side*.9, tip, mid-side*.9], [(0, 1, 2, 4), (4, 2, 3)], (LEAF, "8dbb45", PINE)[i % 3], True, .35)


# --- fly agarics -----------------------------------------------------------

def _toadstool(p, x, y, size, lean, color, seed):
    a = seed*1.9
    top = V((x+lean[0], y+lean[1], .36*size))
    stalk = tube([(x, y, -.03, .085*size), (x+lean[0]*.1, y+lean[1]*.1, .05*size, .08*size), (x+lean[0]*.6, y+lean[1]*.6, .22*size, .05*size), (*top, .05*size)], 5)
    p.clay(stalk.shift(lambda q: .004*np.sin(np.arctan2(q[:, 1]-y, q[:, 0]-x)*9)), lambda q, n: mix(IVORY_DEEP, IVORY, .5+q[:, 2]*2.2+.3*noise(q, 30, seed)), 140, .017, "skin", .08)
    # The torn skirt.
    ring = V((x+lean[0]*.75, y+lean[1]*.75, .27*size))
    n = 14
    rows = [[ring+radial(t)*r*size+Z*(z*size*(1+.5*(j % 2)*(z < 0))) for j, t in enumerate(angles(n))] for r, z in ((.045, .02), (.09, -.012), (.125, -.045), (.085, -.01), (.045, -.0))]
    p.use("skin").strips(rows, IVORY, True, shade=.2)
    r = .26*size
    tilt = (lean[1]*-1.1, lean[0]*1.1, 0)
    dome = cut(ell(top, (r, r, r*.95), tilt), half(top+V((0, 0, -.01)), (lean[0]*-.8, lean[1]*-.8, 1)), .035*size)
    dome = cut(dome, ell(top-Z*r*.02, (r*.84, r*.84, r*.2), tilt), .02)
    dark = mix(color, "5a0a24", np.array([.55]))[0]
    under = lambda q, n: np.where((n[:, 2] < -.6)[:, None], mix("d9b68a", IVORY, .5+.5*np.sin(np.arctan2(q[:, 1]-top.y, q[:, 0]-top.x)*22)),
                                  mix(dark, color, .5+.75*n[:, 2]))
    p.clay(dome, under, round(330*size**.6), .014, "gloss", .02, .1)
    # Warts: bigger on the crown, thinning out towards the brim.
    rng = np.random.default_rng(seed)
    for i in range(10):
        t = i*2.4+a
        h = [1.5, 1.05, .72, .42][min(3, i//3)]*rng.uniform(.85, 1.1)
        way = (cos(t), sin(t), h) if i else (.1, .1, 1)
        q = dome.on(top, [way])[0]
        out = dome.normal(q[None])[0]
        s = size*rng.uniform(.026, .042)
        p.use("cloth").ball(q, (s, s*rng.uniform(.8, 1.1), s*.42), "fff8e8", 6, V(out).to_track_quat('Z', 'Y'), smooth=False)
    return dome, top


def pilze():
    """A family of three and a lodger who brought his own house."""
    reseed(71)
    p = Clay("Fliegenpilze")
    mound = cut(ell((0, .0, -.05), (.36, .33, .12)).shift(lambda q: .014*noise(q, 16, 2)), half((0, 0, -.04), (0, 0, 1)), .01)
    p.clay(mound, lambda q, n: mix(MOSS, MOSS_LIT, .4+.4*n[:, 2]+.4*noise(q, 18, 3)), 170, .025, "leaf", .1)
    big, top = _toadstool(p, .08, .05, 1, (.03, .02), "ee2430", 1)
    _toadstool(p, -.19, -.05, .64, (-.05, -.03), "f5552a", 2)
    _toadstool(p, .22, -.2, .42, (.03, -.04), "e3203a", 3)
    # The snail waits for the rain to stop. It has not rained since Tuesday.
    foot = tube([(-.13, -.2, .055, .012), (-.07, -.23, .06, .028), (.0, -.255, .065, .032), (.045, -.27, .085, .03), (.06, -.278, .125, .027)], 5)
    p.clay(join(.02, foot, ell((.062, -.284, .14), (.032, .034, .032))), lambda q, n: mix("c98f5a", "f8d9a4", .4+.6*n[:, 2]), 230, .009, "gloss", .06)
    for s in (-1, 1):
        a = V((.062+s*.014, -.29, .165))
        b = a+V((s*.022, -.02, .055))
        p.use("skin").path([a, (a+b)/2+V((0, -.004, .004)), b], [.007, .005, .005], "e3b67c", 5)
        p.use("gloss").ball(b, .013, "fffdf4", 8)
        p.ball(b+V((0, -.0085, .001)), .0075, "20131c", 6)
    c = V((-.035, -.232, .128))
    p.clay(ell(c, (.092, .046, .09)), lambda q, n: mix("b8602e", "ffc070", .45+.5*n[:, 2]), 170, .011, "gloss", .05)
    for s in (-1, 1):  # The swirl is iced on, both sides.
        way = []
        for i in range(20):
            a, k = i/19*4.4*pi+.6, .86-.8*i/19
            way.append(c+V((cos(a)*.092*k, s*.049*(1-k*k)**.5, sin(a)*.09*k)))
        p.use("gloss").path(way, [.0085]*14+[.008, .0075, .007, .006, .005, .004], "7c3524", 5)
    q = big.on(top, [(-.3, -.6, .55)])[0]
    _ladybird(p, q, big.normal(q[None])[0], (.8, .2, .3), .021)
    _grass(p, (0, 0, .0), .29, 14, .16, 4)
    flower(p, (-.24, .17, .13), (-.4, -.3, .9), .05, "fffaf0", GOLD, .25, 7, "leaf")
    p.use("leaf", .12).path([(-.22, .16, 0), (-.24, .17, .125)], .008, LEAF, 4)
    bake([p], .3)


# --- the pumpkin --------------------------------------------------------------

def kuerbis():
    """Prize candidate. The jury has not noticed the tenant yet."""
    reseed(72)
    p = Clay("Hokkaido")
    c = np.array([0, 0, .315])

    def ribs(q):
        a = np.arctan2(q[:, 1], q[:, 0])
        flat = np.hypot(q[:, 0], q[:, 1])
        return (.032*np.sqrt(np.cos(a*5+.3*np.sin(a))**2+.03)-.028)*np.clip(flat/.16, 0, 1)-.075*np.exp(-(flat/.11)**2)*(q[:, 2] > .3)
    solid = join(.1, ell(c, (.435, .42, .315)), ell(c+(.04, .02, .03), (.4, .4, .3))).shift(ribs)
    solid = cut(solid, half((0, 0, .002), (0, 0, 1)), .03)
    door = np.array([-.13, -.42, .25])
    solid = cut(solid, ell(door, (.088, .15, .1)).shift(lambda q: .008*np.sin(np.arctan2(q[:, 2]-door[2], q[:, 0]-door[0])*9)), .012)
    hole = lambda q: np.linalg.norm((q-door)/(.1, .17, .112), axis=1)

    def rind(q, n):
        a = np.arctan2(q[:, 1], q[:, 0])
        rib = np.abs(np.cos(a*5+.3*np.sin(a)))
        c = mix("d94a12", "ff9a26", .1+.75*rib+.25*n[:, 2]+.12*noise(q, 13, 1))
        c = mix(c, "8fae3a", (q[:, 2]-.56)/.07*.6+.2*noise(q, 20, 2)-.1)
        c = mix(c, "ffd98a", np.clip((1.13-hole(q))*12, 0, 1))
        return mix(c, "5a2418", np.clip((.9-hole(q))*7, 0, 1))
    p.clay(solid, rind, 1900, .015, "gloss", .015, .16)
    # A mouse is at home.
    m = door+(0, .075, -.012)
    p.clay(join(.02, ell(m, (.064, .06, .06)), ell(m+(0, -.055, -.014), (.028, .035, .024))), lambda q, n: mix("9a7f78", "d8c0b0", .5+.5*n[:, 2]-3*(q[:, 1]-m[1])), 220, .0095, "fur", .05)
    for s in (-1, 1):
        ear = m+(s*.05, .005, .052)
        p.clay(ell(ear, (.034, .013, .034)), lambda q, n, e=ear: mix("9a7f78", "f0a090", np.clip(1.5-np.linalg.norm(q-e, axis=1)*48, 0, 1)*(n[:, 1] < 0)), 70, .008, "fur")
        way = V((s*.3, -1, .15)).normalized()
        e = V(m+(s*.025, -.044, .016))
        p.use("gloss").ball(e, .0165, "1c1218", 10)
        cap(p, e, .0175, way+V((-.35, 0, .35)), .4, ("ffffff", "ffffff"), 7, 1)
        for k in (0, 1):
            p.use("enamel").path([V(m+(s*.018, -.082, -.016)), V(m+(s*.075, -.085, -.02+.022*k))], [.0026, .001], "fffaf0", 3)
        p.use("skin").ball(V(m+(s*.03, -.045, -.066)), (.013, .02, .011), "f0a090", 6)
    p.use("gloss").ball(V(m+(0, -.09, -.008)), .0105, "ef7f86", 8)
    # Stalk, tendrils and leaves.
    stalk = tube([(0, 0, .5, .085), (.0, .005, .6, .055), (.03, .02, .69, .045), (.1, .03, .75, .052)], 6)
    p.clay(stalk.shift(lambda q: .009*np.sin(np.arctan2(q[:, 1], q[:, 0]-.02)*5+q[:, 2]*16)), lambda q, n: mix("5c7a2c", "b0b45a", .4+.5*n[:, 2]+.3*noise(q, 24, 3)), 190, .014, "wood", .12)
    for a, r, s in ((.5, .33, .27), (1.7, .31, .23), (3.6, .3, .2)):
        o = V((cos(a)*r*.3, sin(a)*r*.3, .585))
        tip = V((cos(a)*r*1.45, sin(a)*r*1.45, .47))
        side = radial(a+pi/2)*s*.62
        mid = o.lerp(tip, .5)+Z*.1
        rim = [o, o.lerp(mid, .5)+side*.9-Z*.01, mid+side*.95-Z*.05, mid+side*.45-Z*.005, tip-side*-.42-Z*.05, tip, tip-side*.42-Z*.05, mid-side*.45-Z*.005, mid-side*.95-Z*.05, o.lerp(mid, .5)-side*.9-Z*.01]
        p.use("leaf", lambda q, o=o: .45*min(1, max(0, (q-o).length-.05)*2))
        p.add([mid, *rim], [(0, i+1, (i+1) % 10+1) for i in range(10)], [tuple(mix("4f8a35", "a8cc52", np.array([t]))[0]) for t in (0, .1, .5, .8, .4, .9, .9, .9, .4, .8, .5)], True, .1)
    coil = [(-.06-.02*i+.028*cos(i*1.05), -.1-.021*i, .585-.004*i*i*.35+.03*sin(i*1.05)) for i in range(19)]
    p.use("leaf").path(coil, [.011]*15+[.009, .007, .005, .002], "7da23a", 5)
    way = V((.62, -.45, .62))
    q = solid.on(c, [way])[0]
    _ladybird(p, q, solid.normal(q[None])[0], (-.3, .1, 1), .038)
    bake([p], .32)


# --- the picket fence --------------------------------------------------------

def zaun():
    """Whitewashed by the children, every slat by a different one."""
    reseed(73)
    p = Clay("Lattenzaun")
    rng = np.random.default_rng(8)
    for z, tilt in ((.27, .012), (.76, -.01)):
        hewn(p, (-1.37, .035, z-tilt), (1.37, .035, z+tilt), .1, .07, (WOOD_DEEP, WOOD), 1.)
    tones = ("fff9ea", "fbeed3", "fff6e2", "f8e6c8", "fffaf0")
    for i in range(9):
        x = (i-4)*.31+rng.uniform(-.018, .018)
        w, h, lean = .19+rng.uniform(-.02, .025), 1.03+.07*cos(i*4.5)+rng.uniform(-.03, .02), rng.uniform(-.035, .035)
        if i == 6:  # Knocked off its nail, held by one.
            lean, h = .2, .98
        broken = i == 2
        if broken:
            h = .72
        n = 6
        turn = lambda u, z: (x+u*cos(lean)+(z-.27)*sin(lean), (z-.27)*cos(lean)-u*sin(lean)+.27)
        if broken:
            top = [(w/2, h-.06), (w/4, h+.07), (w*.1, h-.03), (-w*.12, h+.12), (-w*.28, h+.02), (-w/2, h+.05)]
        elif i % 3 == 1:
            top = [(w/2*cos(a), h-.09+.1*sin(a)) for a in np.linspace(0, pi, n)]
        else:
            top = [(w/2, h-.13), (w*.3, h-.055), (w*.06, h), (-w*.06, h), (-w*.3, h-.055), (-w/2, h-.13)]
        outline = [turn(-w/2*.98, .03), turn(w/2, .03)]+[turn(*q) for q in top]
        c = sum((V((a, 0, b)) for a, b in outline), V((0, 0, 0)))/len(outline)
        ring = lambda y, k: [V((c.x+(a-c.x)*k, y, c.z+(b-c.z)*(1-(1-k)*.35))) for a, b in outline]
        paint = mix(tones[i % 5], "ffffff", np.array([rng.uniform(0, .25)]))[0]
        bare = mix(WOOD, WOOD_LIT, np.array([rng.uniform(.3, .9)]))[0]
        rings = [ring(.0, 1), ring(-.042, 1), ring(-.055, .88)]
        # Paint has worn off at the foot, where the grass rubs.
        shade = [tuple(mix(bare, paint, np.array([(q.z-.1-.05*sin(i*3+q.x*40))/.12*(1 if not (broken and q.z > .68) else 0)]))[0]) for r in rings for q in r]
        p.use("wood").strips(rings, shade, False, shade=0, grain=(sin(lean), 0, cos(lean)))
        for z in (.27, .76):
            if z > h or i == 6 and z > .5:
                continue
            q = turn(0, z)
            p.use("steel").ball((q[0], -.06, q[1]), (.017, .009, .017), "6b6478", 6)
    # First aid for the broken one: string and a splint.
    x = -2*.31
    hewn(p, (x+.05, -.075, .4), (x-.0, -.072, .97), .06, .03, ("b07a45", "e0ab6a"), .6)
    for z in (.47, .515, .56, .66):
        loop = [V((x+.01+u*.125, -.045+v*.075, z+.015*sin(k*2+z*50))) for k, (u, v) in enumerate(((-1, -.6), (-.6, -1), (.6, -1), (1, -.6), (1, .6), (.6, 1), (-.6, 1), (-1, .6), (-1, -.6)))]
        p.use("straw").path(loop, .012, "f0d9a8", 5)
    p.path([(x+.02, -.125, .56), (x+.06, -.15, .5), (x+.05, -.14, .42)], [.011, .01, .006], "f0d9a8", 5)
    # A small teal wellington dries on a slat. Its owner went home hopping.
    o = V((1.24, -.02, 1.04))
    boot = join(.03, tube([(o.x, o.y, o.z-.12, .083), (o.x+.005, o.y, o.z+.06, .076), (o.x+.01, o.y, o.z+.12, .072)], 3), tube([(o.x+.01, o.y, o.z+.13, .07), (o.x-.13, o.y-.03, o.z+.135, .062)], 3))
    p.clay(cut(boot, half((0, 0, o.z-.13), (0, 0, 1)), .01), lambda q, n: mix("1f5d57", "3ba38f", .5+.5*n[:, 2]), 230, .015, "gloss", .05)
    p.clay(tube([(o.x+.035, o.y, o.z+.2, .052), (o.x-.15, o.y-.032, o.z+.2, .056)], 0, ((0, 0, 1), .4)), CREAM, 70, .013, "gloss", .04)
    p.use("gloss").ring((o.x, o.y, o.z-.115), .083, .013, CREAM, 14, None, 5)
    # Sweet peas climb the other end, one ladybird patrols the rail.
    vine = curve([(-1.3, -.09, 0), (-1.22, -.11, .28), (-1.34, -.08, .52), (-1.17, -.11, .74), (-1.27, -.09, .98)], 5)
    p.use("leaf").path([V(q) for q in vine], .011, PINE, 5)
    for i in range(3, len(vine), 1):
        leafy(p, vine[i], .13, (LEAF, "86b84a", PINE)[i % 3])
        if i % 3 == 0:
            q = V(vine[i])+V((.05*(-1)**i, -.07, .02))
            flower(p, q, (.3*(-1)**i, -1, .25), .06, ("ff8fae", "b48cf0", "fff2f6")[i//3 % 3], "fff0a8", .25, 5, "leaf")
    _ladybird(p, (.17, -.02, .822), (0, -.2, 1), (1, 0, 0), .026)
    for x in (-.9, -.25, .4, 1.0):
        _grass(p, (x, -.02, 0), .11, 6, .24, int(x*100)+200)
    bake([p], .28)


# --- the powder keg ------------------------------------------------------------

def _keg(z):
    """Radius of the keg."""
    return .372+.073*sin(pi*min(1, max(0, z/1.02)))**.9


def _on(a, z, out=0.):
    r = _keg(z)+out
    return V((r*sin(a), -r*cos(a), z))


def _scrawl(p, turn, z, rows, r, color):
    """Finger paint: strokes in label coordinates, wrapped round the keg."""
    for row in rows:
        p.use("gloss").path([_on(turn+x/.44, z+y, .031) for x, y in curve(row, 2)] if len(row) > 2 else
                            [_on(turn+x/.44, z+y, .031) for x, y in row], r, color, 4)


def pulverfass():
    """Cherry powder. The children painted the warning, so everybody wants to touch it."""
    reseed(74)
    p = Clay("Kirschpulver")
    rng = np.random.default_rng(3)
    n = 14
    for i in range(n):
        a0, a1 = i*2*pi/n+.012, (i+1)*2*pi/n-.012
        am = (a0+a1)/2
        lift = rng.uniform(0, .008)
        tone = mix("b3122f", "f2304a", np.array([rng.uniform(.2, .95)]))[0]
        rings, paint = [], []
        top = 1.045+rng.uniform(-.018, .012)
        for z in (0, .105, .35, .65, .945, top):
            rings.append([_on(a0, z, lift), _on(am, z, lift+.007), _on(a1, z, lift), _on(a1, z, -.05), _on(a0, z, -.05)])
            c = mix(tone, "d8954d", np.array([.85*(z in (0, top))]))[0]
            paint += [tuple(c), tuple(np.minimum(c*1.12, 1)), tuple(c), tuple(c*.5), tuple(c*.5)]
        p.use("gloss" if i % 2 else "enamel").strips(rings, paint, False, shade=0)
    for z, h in ((.105, .075), (.31, .05), (.77, .05), (.945, .075)):
        prof = [(_keg(z-h/2)+.004, -h/2), (_keg(z-h/2)+.022, -h/2+.008), (_keg(z+h/2)+.022, h/2-.008), (_keg(z+h/2)+.004, h/2)]
        p.use("steel").lathe((0, 0, z), prof, "3a4f96", 18)
        for a in angles(5):
            p.use("gold").ball(_on(a+z*3, z, .024), .017, GOLD, 5)
    p.use("wood").lathe((0, 0, 0), [(_keg(z)-.02, z) for z in (.01, .25, .5, .75, .98)], "4a0f1e", 14, shade=0)
    p.use("wood").lathe((0, 0, .985), [(.35, 0), (.35, .02), (0, .024)], WOOD, 14, smooth=False)
    for i in (-1, 0, 1):
        plank(p, (i*.2, 0, 1.012), (.19, .56-.12*abs(i), .02), ("b8733a", "c98546", "a8622f")[i+1], 0, .006)
    # Powder everywhere: a heap that leaked from a knot hole, a dusting on the lid.
    heap = cut(join(.05, ell((.2, -.4, -.01), (.17, .14, .11)), ell((.3, -.36, -.01), (.12, .11, .07))).shift(lambda q: .012*noise(q, 28, 2)), half((0, 0, .0), (0, 0, 1)), .01)
    p.clay(heap, lambda q, n: mix("9c1030", "ff5a78", .35+.5*n[:, 2]+.3*noise(q, 60, 4)), 170, .017, "stone", .05)
    p.clay(tube([(.1845, -.385, .245, .024), (.187, -.415, .2, .02), (.19, -.425, .1, .02), (.2, -.42, .05, .035)], 5), "f0405f", 90, .012, "stone")
    p.use("wood").ball(_on(.447, .255, .012), (.034, .03, .034), "2a1218", 10)
    p.clay(cut(ell((-.13, .08, 1.02), (.15, .12, .045)).shift(lambda q: .008*noise(q, 34, 5)), half((0, 0, 1.02), (0, 0, 1)), .008), lambda q, n: mix("c21a3c", "ff5a78", .5+.4*noise(q, 60, 4)), 90, .014, "stone")
    # Bung, and a fuse that is clearly too short.
    p.use("gold").lathe((.02, 0, 1.03), [(.1, 0), (.105, .02), (.08, .045), (.07, .075), (.05, .08)], GOLD, 16)
    rope = curve([(.02, 0, 1.08), (.0, -.03, 1.17), (.06, -.07, 1.24), (.15, -.03, 1.23), (.2, .02, 1.235), (.244, .025, 1.285)], 5)
    p.clay(tube([(*q, .024) for q in rope], 0).shift(lambda q: .005*np.sin(q[:, 2]*150+q[:, 0]*120)), lambda q, n: mix("8a6a48", "f0dcae", .5+.5*np.sin(q[:, 2]*150+q[:, 0]*120)), 140, .0095, "straw", .1)
    p.use("cloth").ball((.244, .025, 1.292), (.02, .02, .022), "3a2a30", 8)
    for i, a in enumerate(angles(6)):
        p.use("glow").path([(.244, .025, 1.3), V((.244, .025, 1.305))+radial(a)*.022+Z*(.022+.012*(i % 2))], [.007, .002], "ff9a2a", 4)
    # The warnings. Front: an angry cherry about to burst. Back: what happens next.
    for turn, tilt in ((-.05, .07), (pi+.08, -.06)):
        w, h, z = .3, .37, .53
        m, k = 6, 5
        points = []
        for j in range(k):
            for i in range(m):
                u, v = (i/(m-1)-.5)*w, (j/(k-1)-.5)*h
                u, v = u*cos(tilt)-v*sin(tilt)+.006*sin(j*7+i), v*cos(tilt)+u*sin(tilt)+.006*sin(i*5+j)
                corner = .035*(i == m-1 and j == k-1)
                points.append(_on(turn+u*1.04/.44, z+v, .022+corner))
        faces = [(j*m+i, j*m+i+1, (j+1)*m+i+1, (j+1)*m+i) for j in range(k-1) for i in range(m-1)]
        p.use("cloth").add(points, faces, [tuple(mix("e9d2a4", "fff6e0", np.array([.5+.5*sin(i*2.3)]))[0]) for i in range(m*k)], True, .05)
        for u, v in ((-w*.44, h*.42), (w*.42, -h*.44), (-w*.45, -h*.43)):
            p.use("steel").ball(_on(turn+u/.44, z+v, .028), .012, "8d8796", 6)
    c = V(_on(-.05, .565, .02))
    p.use("gloss").ball(c, (.092, .02, .085), CHERRY, 16, (0, 0, -.05))
    _scrawl(p, -.05, .565, [[(0, .07), (.012, .11), (.05, .135)]], .009, "3f7a2c")
    _scrawl(p, -.05, .565, [[(.05, .135), (.075, .15)], [(.05, .135), (.075, .125)], [(.05, .135), (.05, .162)]], .007, "ff9a1a")
    p.use("gloss")
    for s, _ in SIDES:
        q = _on(-.05+s*.036/.44, .575, .042)
        p.ball(q, (.023, .009, .023), "ffffff", 8, (0, 0, -.05))
        p.ball(q+V((-s*.005, -.008, -.003)), (.01, .006, .01), "1c1218", 6)
        p.path([_on(-.05+s*.063/.44, .612, .047), _on(-.05+s*.016/.44, .596, .05)], .006, "1c1218", 4)
    p.path([_on(-.05+x/.44, .53+y, .047) for x, y in ((-.045, -.008), (-.028, .008), (-.014, -.008), (0, .008), (.014, -.008), (.028, .008), (.045, -.008))], .0055, "fff4d6", 4)
    # BUMM!
    ink = NAVY
    for k, (x, rows) in enumerate(((-.115, [[(0, 0), (0, .07)], [(0, .07), (.034, .062), (.03, .042), (0, .037)], [(0, .037), (.04, .03), (.036, .006), (0, 0)]]),
                                   (-.056, [[(0, .068), (.002, .012), (.02, 0), (.036, .014), (.037, .07)]]),
                                   (.0, [[(0, 0), (.004, .07)], [(.004, .07), (.022, .03)], [(.022, .03), (.04, .072)], [(.04, .072), (.044, .002)]]),
                                   (.062, [[(0, 0), (.004, .076)], [(.004, .076), (.02, .036)], [(.02, .036), (.036, .07)], [(.036, .07), (.042, -.004)]]),
                                   (.122, [[(0, .022), (.004, .078)], [(0, 0), (.001, .003)]]))):
        for turn, z, size, tint in ((-.05, .362, 1, ink), (pi+.08, .6, 1.02, CHERRY)):
            _scrawl(p, turn, z+.006*(-1)**k, [[((x+a)*size, b*size) for a, b in row] for row in rows], .0085, tint)
    burst = [(.1*(1 if i % 2 else .52)*cos(i*pi/8), .078*(1 if i % 2 else .5)*sin(i*pi/8)) for i in range(16)]
    for scale, tint, out in ((1, "ff8a1a", .028), (.6, "ffe14a", .036)):
        rim = [_on(pi+.08+x*scale/.44, .475+y*scale, out) for x, y in burst]
        p.use("gloss").add([_on(pi+.08, .475, out+.006), *rim], [(0, i+1, (i+1) % 16+1) for i in range(16)], tint, False, 0)
    bake([p], .28)


# --- the nesting box ------------------------------------------------------------

def vogelhaus():
    """Let to a wren. The cat has been, and left her signature on the pole."""
    reseed(75)
    p = Clay("Meisenkasten")
    pole = tube([(.02, .01, -.2, .07), (-.012, 0, .4, .062), (.012, .0, .9, .057), (0, 0, 1.42, .055)], 6)
    p.clay(pole.shift(lambda q: .005*noise(q, 14, 3)), lambda q, n: mix(WOOD_DEEP, WOOD, .5+.4*noise(q*(1, 1, .3), 26, 2)), 330, .016, "wood", .05, .1)
    for x, z in ((-.046, .86), (-.018, .885), (.012, .88), (.04, .85), (-.03, .58), (.0, .595), (.03, .58)):
        way = [V((x*.8+.006*k, 0, z+.04-.038*k)) for k in range(4)]
        way = [V((q.x, V(pole.on((0, 0, q.z), [(q.x, -.06, 0)])[0]).y-.001, q.z)) for q in way]
        p.use("wood", 0).path(way, [.002, .0055, .005, .001], "ffe0ab", 4)
    # A tin collar against cats. She found it amusing.
    p.use("steel").lathe((0, 0, 1.06), [(.165, 0), (.17, .008), (.062, .12), (.056, .12)], "b8c6d8", 18, (.12, .1, 0))
    # The cottage: boards, a round door, a stoop.
    for i in range(5):
        x = (i-2)*.098
        high = 1.915-abs(i-2)*.083
        for y, side in ((-.2, 1), (.2, -1)):
            plank(p, (x, y, (1.44+high)/2), (.094, .036*side, high-1.44), ("2f8577", "358f80", "2a7a6c", "3a9685", "2f8577")[i], .008*sin(i*5), .008)
    for s in (-1, 1):
        for j in range(3):
            p.use("wood").box((s*.238, 0, 1.495+j*.108), (.034, .4, .1), ("2a7a6c", "358f80", "2f8577")[j], (0, 0, 0), .008)
    p.use("wood").box((0, -.03, 1.415), (.52, .54, .05), WOOD_LIT, (0, 0, .02), .014)
    # Shingles of split larch, moss on the weather side.
    rng = np.random.default_rng(5)
    for s in (-1, 1):
        for row in range(4):
            for k in range(5):
                u = .36-row*.085+rng.uniform(-.01, .01)
                y = (k-2)*.118+.03*(row % 2)-.015
                old = rng.random() < (.45 if s < 0 else .12)
                tone = mix(("c4562f", "d9653a", "b3452a")[k % 3], MOSS_LIT if old else "ffc79a", np.array([.6 if old else rng.uniform(0, .2)]))[0]
                mid = V((s*(u-.05), y, 1.985-(u-.05)*.86+.016))
                p.use("wood").box(mid, (.135, .112, .026), [tuple(tone)]*16, (rng.uniform(-.04, .04), s*(.71+.05), rng.uniform(-.05, .05)), .006)
    hewn(p, (0, -.31, 2.0), (0, .31, 1.99), .07, .05, (WOOD_DEEP, WOOD_LIT), .6)
    for s in (-1, 1):  # Bargeboards.
        hewn(p, (0, -.262, 1.955), (s*.36, -.262, 1.645), .035, .062, ("f3e2c0", CREAM), .4)
    door = V((0, -.222, 1.685))
    p.use("wood").ring(door, .098, .022, "ffd08a", 18, (pi/2, 0, 0), 7)
    p.use("wood").rod(door+V((0, .0, 0)), door+V((0, .012, 0)), .09, "2a1520", 16)
    p.rod((0, -.2, 1.53), (0, -.36, 1.53), .017, WOOD_LIT, 8)
    # The wren, all indignation.
    w = np.array([.0, -.225, 1.672])
    p.clay(join(.02, ell(w, (.075, .07, .07)), ell(w+(0, .03, -.03), (.08, .06, .055))), lambda q, n: mix("8a4a2a", "f0cf9c", np.clip((w[2]-.012-q[:, 2])/.02-.6*(q[:, 1]-w[1])/.03, 0, 1)), 330, .0095, "fur", .04)
    for s, _ in SIDES:
        e = V(w+(s*.034, -.05, .016))
        p.use("gloss").ball(e, .0195, "1c1014", 10)
        cap(p, e, .0205, (s*.3-.25, -1, .5), .42, ("ffffff", "ffffff"), 8, 1)
        p.use("fur").path([V(w+(s*.012, -.068, .036)), V(w+(s*.036, -.062, .044)), V(w+(s*.062, -.035, .034))], [.006, .009, .004], "fbe6c0", 5)
    p.use("gloss").rod(V(w+(0, -.06, .002)), V(w+(.0, -.125, .01)), .017, "7a5038", 7, .002)
    p.rod(V(w+(0, -.06, -.008)), V(w+(.0, -.105, -.018)), .012, "e8a050", 6, .002)
    # Name plate, a worm for later, honeysuckle at the foot.
    plank(p, (.0, -.245, 1.475), (.2, .02, .055), CREAM, -.04, .005)
    p.use("gloss").path([(x*.8, -.258, 1.475+z) for x, z in ((-.09, -.012), (-.075, .014), (-.06, -.01), (-.045, .014), (-.03, -.012), (-.01, .008), (.01, -.01), (.03, .01), (.05, -.008), (.07, .006), (.09, -.006))], .004, NAVY, 4)
    p.use("skin").path(curve([(.16, -.29, 1.445), (.2, -.31, 1.455), (.215, -.325, 1.4), (.2, -.33, 1.35), (.225, -.325, 1.31)], 3), .012, "f08a86", 5)
    for i in range(17):
        a, z = i*.85, .05+i*.028
        leafy(p, (cos(a)*.07, sin(a)*.07, z), .15, (LEAF, PINE, "86b84a")[i % 3])
    _grass(p, (0, 0, 0), .1, 10, .2, 9)
    for a, z in ((-1.9, .3), (-1.1, .43), (.4, .2)):
        flower(p, (cos(a)*.13, sin(a)*.13, z), (cos(a), sin(a), .4), .05, "ffb3bb", "fff0a8", .25, 5, "leaf")
    bake([p], .28)


# --- the lantern ------------------------------------------------------------------

def laterne():
    """Glas gets a glowing paint at night from game/weather.gd, so only the panes belong to it."""
    reseed(76)
    p = Clay("Messing")
    x0 = .509
    p.clay(cut(ell((0, 0, 0), (.2, .19, .13)).shift(lambda q: .018*noise(q, 15, 6)), half((0, 0, -.06), (0, 0, 1)), .02), lambda q, n: mix("8d7c6d", "d8c3a0", .3+.6*n[:, 2]+.3*noise(q, 14, 2)), 150, .03, "stone", .08)
    hewn(p, (0, 0, -.19), (.02, 0, 2.62), .15, .15, (WOOD_DEEP, WOOD), 1.3)
    hewn(p, (-.16, 0, 2.56), (.7, 0, 2.6), .11, .12, (WOOD_DEEP, WOOD), .8)
    hewn(p, (.02, 0, 2.12), (.37, 0, 2.53), .08, .09, (WOOD_DEEP, WOOD_LIT), .6)
    # Carved acorn on the post, brass shoe on the arm.
    p.use("gold").lathe((.02, 0, 2.62), [(.105, 0), (.11, .03), (.07, .05), (.085, .09), (.06, .15), (.012, .19)], GOLD, 14)
    p.use("gold").box((.68, 0, 2.6), (.05, .135, .125), GOLD, (0, -.05, 0), .012)
    for i, tone in ((0, "e32543"), (1, "f2304a")):  # Two carved cherries under the brace.
        q = V((.13+.07*i, -.075, 2.19-.1*i))
        p.use("gloss").ball(q, .052, tone, 12, (.2, 0, 0))
        p.use("leaf").path([q+Z*.04, q+V((.0, 0, .12)), V((.24, -.05, 2.38))], .008, PINE, 4)
    leafy(p, (.24, -.06, 2.37), .15, LEAF)
    # Chain, roof, cage.
    for i in range(3):
        p.use("steel").ring((x0, 0, 2.5-.045*i), .024, .008, IRON, 10, (pi/2, 0, pi/2*(i % 2)), 5)
    p.use("gloss").lathe((x0, 0, 2.235), [(.262, -.012), (.27, .0), (.2, .055), (.1, .1), (.075, .13), (.08, .145), (.045, .165)], CHERRY, 12, None, False, .3)
    p.use("gold").ring((x0, 0, 2.226), .262, .013, GOLD, 12, None, 5)
    p.lathe((x0, 0, 2.395), [(.045, 0), (.05, .012), (.02, .03)], GOLD, 10)
    for a in angles(6):
        base, top = V((x0, 0, 1.83))+radial(a)*.168, V((x0, 0, 2.23))+radial(a)*.2
        p.use("steel").rod(base, top, .014, IRON, 5)
    p.use("steel").ring((x0, 0, 2.04), .188, .009, IRON, 6, None, 4)
    p.use("gold").lathe((x0, 0, 1.75), [(.03, -.05), (.05, -.03), (.12, .0), (.2, .055), (.205, .085), (.17, .09)], GOLD, 12, None, False)
    p.ball((x0, 0, 1.685), .034, GOLD, 8)
    # A moth has booked the best seat.
    m = V((x0-.09, -.19, 2.09))
    p.use("fur").ball(m, (.014, .014, .036), "8a6a5a", 8)
    for s in (-1, 1):
        for dz, k in ((.02, 1), (-.02, .7)):
            wing = [m, m+V((s*.045*k, -.022, .055*k+dz)), m+V((s*.082*k, -.03, .03*k+dz)), m+V((s*.06*k, -.022, -.02*k+dz))]
            p.add(wing, [(0, 1, 2, 3)], [tuple(mix("e8d0b0", "a8785c", np.array([t]))[0]) for t in (.9, .2, 1, .3)], True, 0)
    # Wanted: anybody with a spoon.
    q = [V((u, -.088, 1.36+v)) for v in (-.15, -.05, .05, .15) for u in (-.11, -.035, .04, .115)]
    for k, (dy, dz) in ((3, (-.045, .02)), (2, (-.012, .0)), (0, (-.02, 0))):
        q[k] += V((0, dy, dz))
    p.use("cloth", lambda c: .16*min(1, max(0, (1.33-c[2])*7))).add(q, [(j*4+i, j*4+i+1, j*4+i+5, j*4+i+4) for j in range(3) for i in range(3)], "f8e6bf", True, .08)
    p.use("steel").ball((0, -.095, 1.49), .012, "8d8796", 6)
    hood = V((.0, -.092, 1.38))
    p.use("cloth").ball(hood, (.052, .007, .062), "7a35b0", 12)
    p.ball(hood+V((0, -.004, -.012)), (.036, .007, .036), "301b45", 10)
    for s in (-1, 1):
        p.use("cloth").leaf(hood+V((s*.035, 0, .0)), hood+V((s*.09, 0, .035)), .016, "7a35b0")
        p.use("gloss").ball(hood+V((s*.015, -.009, -.006)), (.011, .005, .012), "ffe25a", 7)
        p.ball(hood+V((s*.013, -.013, -.007)), (.004, .003, .007), "190b24", 5)
    p.use("gloss").path([(-.07, -.096, 1.268), (.07, -.096, 1.272)], .007, "7c1f33", 4)
    p.path([(-.05, -.099, 1.244), (.045, -.099, 1.242)], .004, "a08a72", 4)
    _grass(p, (0, 0, 0), .17, 12, .2, 14)

    glass = Clay("Glas")
    glass.use("glass").lathe((x0, 0, 1.838), [(.158, 0), (.172, .2), (.187, .395)], "ffd98a", 6, None, False, .1)
    bake([p], .28)


# --- on the picnic lawn ---------------------------------------------------------------

def mast():
    """Maypole in cherry and cream with a wreath. The cord of game/valley.gd hangs from the eye at 3.12 m."""
    reseed(77)
    p = Clay("Festmast")
    n, rows = 12, 26
    radius = lambda z: .058-.008*z/3.2+.004*sin(z*9)
    rings = [[(.012*sin(z*1.7)+radius(z)*cos(a+z*4.2), .01*sin(z*2.3)+radius(z)*sin(a+z*4.2), z) for a in angles(n)] for z in np.linspace(.3, 3.12, rows)]
    for j in range(rows-1):  # The rings twist, so the stripe winds up the pole.
        for i in range(n):
            quad = [rings[j][i], rings[j][(i+1) % n], rings[j+1][(i+1) % n], rings[j+1][i]]
            tone = CHERRY if i < 5 else CREAM
            p.use("enamel").add(quad, [(0, 1, 2, 3)], tone, True, 0)
    p.use("wood").lathe((0, 0, -.1), [(.085, 0), (.09, .1), (.1, .14), (.095, .24), (.07, .3), (.078, .34), (.062, .4), (.055, .42)], WOOD_LIT, 14)
    p.use("gold").ring((0, 0, .32), .066, .012, GOLD, 14, None, 6)
    # Turned capital, then a carved and gilded pair of cherries.
    p.use("wood").lathe((0, 0, 3.08), [(.055, 0), (.09, .025), (.06, .05), (.1, .09), (.105, .12), (.05, .15), (.03, .18)], WOOD_LIT, 16)
    p.use("gold").ring((0, 0, 3.185), .1, .014, GOLD, 16, None, 6)
    for s, r in ((-1, .085), (1, .075)):
        c = V((s*.075, 0, 3.3+.03*(s > 0)))
        p.use("gloss").lathe(c, [(max(.001, k*r), z*r) for k, z in ((0, -.93), (.45, -.84), (.82, -.5), (1, -.02), (.95, .4), (.7, .74), (.35, .86), (0, .72))], CHERRY if s < 0 else "f2304a", 16, (.0, s*.25, 0), shade=.35)
        p.use("gold").path([c+Z*r*.7, c+V((-s*.02, 0, .15)), V((0, 0, 3.55))], [.011, .01, .013], GOLD, 6)
    for a, w in ((.45, .2), (2.75, .17)):
        p.use("gold").leaf((0, 0, 3.54), (cos(a)*w, .02, 3.54+sin(a)*w*.8), .05, GOLD)
    # The wreath hangs askew, with ribbons.
    o, tilt = V((0, 0, 2.86)), (.16, -.1, 0)
    f = Euler(tilt).to_matrix()
    p.clay(hoop(o, .185, .034, tilt).shift(lambda q: .01*noise(q, 40, 1)), lambda q, n: mix(PINE, LEAF, .5+.5*n[:, 2]), 230, .017, "leaf", .1)
    for i, a in enumerate(angles(22)):
        q = o+f @ V((cos(a)*.19, sin(a)*.19, .02*(-1)**i))
        leafy(p, q, .12, (LEAF, PINE, "86b84a")[i % 3])
        if i % 2 == 0:
            out = f @ V((cos(a), sin(a), .35*(-1)**(i//2)))
            flower(p, q+out*.035, out, .06, ("fffaf0", "ff8fae", "ffd23c", "7f9cf5")[i//2 % 4], GOLD if i//2 % 4 != 2 else "a8622f", .12, 6, "leaf")
    for a in angles(4):
        q = o+f @ (radial(a+.4)*.18)
        p.use("straw").path([q, V((0, 0, 3.1))+radial(a+.4)*.04], .006, "f0d9a8", 4)
    for i, a in enumerate((-2.2, -1.5, -.7, 1.2, 2.3)):
        q = o+f @ (radial(a)*.2)
        tone, d, long = (CHERRY, CREAM, "ffd23c", CHERRY, TEAL)[i], radial(a+pi/2)*.027, .62+.12*(i % 3)
        way = [q+radial(a)*(.03+.02*sin(k*1.7+i))-Z*long*k/6+d*.6*sin(k*1.1+i) for k in range(7)]
        points = [c for k, m in enumerate(way) for c in (m-d, m+d)]
        points[-2] += Z*.05
        p.use("cloth", lambda c, z=q.z, long=long: .9*min(1, max(0, (z-c[2])/long))**1.3)
        p.add(points, [(k*2, k*2+1, k*2+3, k*2+2) for k in range(6)], tone, True, .1)
    p.use("gold").ring((.075, 0, 3.12), .026, .008, GOLD, 10, (pi/2, 0, 0), 5)
    bake([p], .25)


def wimpel():
    """Half a garland from the eye of the mast at the origin along +x to a bow in the middle of the lawn."""
    reseed(78)
    p = Clay("Girlande")
    length, sag = 4.94, .42
    cord = lambda x: V((x, .012*sin(x*5), -sag*(1-(1-x/length)**2)))
    p.use("straw").path([cord(length*i/22) for i in range(23)], .013, "e0b878", 6)
    rng = np.random.default_rng(6)
    tones = (CHERRY, CREAM, "ffc53d", CHERRY, CREAM, TEAL)
    count = 11
    for i in range(count):
        x = .36+i*.405
        a, b = cord(x-.155), cord(x+.155)
        long = .4+rng.uniform(-.03, .03)
        tip = (a+b)/2-Z*long+V((rng.uniform(-.02, .02), rng.uniform(-.02, .02), 0))
        m, points, paint = 5, [], []
        base = mix(tones[i % 6], "ffffff", np.array([rng.uniform(0, .06)]))[0]
        for j in range(m+1):  # From the hem down to the tip.
            t = j/m
            for k in range(5):
                u = k/4
                q = a.lerp(b, u).lerp(tip, t)+V((0, .02*sin(u*pi*2+i)*t+.012*sin(t*5+i), 0))
                points.append(q)
                edge = k in (0, 4) or j == 0
                paint.append(tuple(mix(base, "6a1030", np.array([.0 if not edge else .22]))[0]))
        faces = [(j*5+k, (j+1)*5+k, (j+1)*5+k+1, j*5+k+1) for j in range(m) for k in range(4)]
        top = a.z
        p.use("cloth", lambda q, top=top: .75*min(1, max(0, (top-.03-q[2])/.36))**1.2).add(points, faces, paint, True, .06)
        for k in range(4):
            c, d = a.lerp(b, k/4), a.lerp(b, (k+1)/4)
            p.use("cloth").path([c+Z*.004, d+Z*.004], .017, tones[i % 6], 5)
        if i % 3 == 1:  # Mended by hand: a patch with big stitches.
            q = a.lerp(b, .55)-Z*.13+V((0, -.012, 0))
            p.use("cloth", .12).add([q+V((u, 0, v)) for u, v in ((-.035, -.03), (.035, -.035), (.03, .032), (-.032, .035))], [(0, 1, 2, 3)], ("8fb0ea", "fff4d6")[i % 2], False, 0)
        # Flowers and greenery tied in between.
        o = cord(x+.2025)
        for _ in range(3):
            leafy(p, o, .13, (LEAF, "86b84a", PINE)[rng.integers(3)])
        flower(p, o+V((0, -.03, -.005)), (rng.uniform(-.4, .4), -1, .2), .062, ("fffaf0", "ff8fae", "ffd23c")[i % 3], GOLD if i % 3 < 2 else "a8622f", .06, 7, "leaf")
        flower(p, o+V((0, .03, .0)), (rng.uniform(-.4, .4), 1, .2), .062, ("ffd23c", "fffaf0", "7f9cf5")[i % 3], "a8622f" if i % 3 == 0 else GOLD, .06, 7, "leaf")
    # The bow that joins both halves.
    o = cord(length)
    p.use("cloth").ball(o, (.035, .04, .04), CHERRY, 10)
    for s in (-1, 1):
        loop = tube([(o.x, o.y, o.z, .018), (o.x+s*.09, o.y-.01, o.z+.07, .05), (o.x+s*.16, o.y, o.z+.03, .055), (o.x+s*.08, o.y+.01, o.z-.02, .03), (o.x, o.y, o.z, .016)], 5, ((0, 1, 0), .45))
        p.clay(loop, lambda q, n: mix(CHERRY_DEEP, "f2304a", .55+.5*n[:, 2]), 120, .015, "cloth", .06)
        way = [o+V((s*(.02+.035*k), -.01, -.05*k)) for k in range(5)]
        points = [c for k, m in enumerate(way) for c in (m-V((.03, 0, 0)), m+V((.03, 0, 0)))]
        p.use("cloth", lambda c: .8*min(1, max(0, (o.z-.03-c[2])/.3))).add(points, [(k*2, k*2+2, k*2+3, k*2+1) for k in range(4)], CHERRY, True, .1)


# --- in the caves and under the turf ----------------------------------------------------

def stuetze():
    """A pit prop in three pieces: game/caves.gd stretches Stamm and lifts Kopf to the roof."""
    reseed(79)
    foot = Clay("Fuss")
    for a in (.4, 2.3, 4.4):  # Wedges and packed stones.
        d = radial(a)
        foot.use("wood").box(d*.17+Z*.055, (.13, .1, .13), WOOD_LIT, (0, .5, a), .02)
    stones = join(.02, *[ell(radial(a)*.25+Z*.03, (.1, .08, .07), (0, 0, a)) for a in (0, 1.4, 3.1, 5.2)])
    foot.clay(stones.shift(lambda q: .012*noise(q, 25, 1)), lambda q, n: mix("7d6d66", "c9b08c", .4+.5*n[:, 2]), 230, .022, "stone", .1)
    foot.use("steel").ring((0, 0, .2), .165, .02, IRON, 14, None, 5)
    # One metre of trunk.
    stem = Clay("Stamm")
    trunk = tube([(.012, 0, -.02, .165), (-.01, .008, .3, .15), (.012, -.006, .65, .148), (0, 0, 1.02, .152)], 6)
    trunk = trunk.shift(lambda q: .008*np.sin(np.arctan2(q[:, 1], q[:, 0])*7+2*np.sin(q[:, 2]*4))+.005*noise(q*(1, 1, .3), 20, 2))
    stem.clay(trunk, lambda q, n: mix("5d3d2a", "b87843", .5+.4*np.sin(np.arctan2(q[:, 1], q[:, 0])*7+2*np.sin(q[:, 2]*4))+.25*noise(q*(1, 1, .25), 26, 3)), 460, .022, "wood", .08, .06)
    # Cap beam, braces, and everything a miner hangs up.
    head = Clay("Kopf")
    hewn(head, (-.74, 0, -.12), (.74, .02, -.105), .24, .4, ("5d3420", "a5683a"), 1.2)
    for s in (-1, 1):
        hewn(head, (s*.06, 0, -.82), (s*.62, 0, -.22), .15, .17, ("6a3a22", "b87843"), .8)
        head.use("steel").box((s*.12, -.0, -.75), (.05, .24, .07), IRON, (0, s*.7, 0), .01)
    head.use("steel").lathe((0, 0, -.36), [(.155, -.05), (.172, -.04), (.172, .04), (.155, .05)], IRON, 16)
    for x in (-.5, -.2, .24, .55):
        head.use("steel").ball((x, -.205, -.1+.04*sin(x*9)), (.024, .012, .024), "8d8796", 7)
    # Chalk tally: days without a collapse.
    for k in range(4):
        head.use("cloth").rod((-.36+.03*k, -.206, -.17), (-.355+.03*k, -.206, -.06), .006, "fffaf0", 4)
    head.rod((-.38, -.21, -.09), (-.24, -.21, -.145), .006, "fffaf0", 4)
    lamp = V((.42, -.27, -.5))
    head.use("steel").path([(.42, -.1, -.2), (.42, -.24, -.2), (.42, -.27, -.26), lamp+Z*.14], .011, IRON, 5)
    head.use("gold").lathe(lamp, [(.05, -.13), (.078, -.12), (.078, -.09), (.06, -.085)], GOLD, 12)
    head.use("glow").lathe(lamp, [(.055, -.085), (.066, -.02), (.05, .05)], "ffc65a", 10, None, True, 0)
    head.use("gold").lathe(lamp, [(.066, .045), (.07, .055), (.03, .1), (.012, .14)], GOLD, 12)
    for a in angles(4):
        head.use("steel").rod(lamp+radial(a+.4)*.068-Z*.09, lamp+radial(a+.4)*.06+Z*.05, .006, IRON, 4)
    # Somebody forgot his cap on a nail.
    q = V((-.42, -.25, -.3))
    head.use("cloth").ball(q, (.095, .045, .07), CHERRY, 12, (0, .2, 0))
    head.ball(q+V((0, -.03, -.05)), (.1, .06, .014), CHERRY_DEEP, 12, (.2, .2, 0))
    seen = {q.name: [q.name] for q in Clay.parts}
    bake(Clay.parts, .3, floor=False, seen=seen)


def schatzmarke():
    """Gold cross on freshly turned earth. Somebody dug in a hurry and lost three coins."""
    reseed(80)
    p = Clay("Kreuz")
    earth = cut(ell((0, 0, -.06), (.46, .43, .13)).shift(lambda q: .022*noise(q, 17, 2)+.008*noise(q, 42, 3)), half((0, 0, -.07), (0, 0, 1)), .01)
    p.clay(earth, lambda q, n: mix("5f3a26", "a06a40", .35+.45*n[:, 2]+.35*noise(q, 22, 4)), 330, .026, "stone", .12)
    for a, z, tone in ((.74, .085, (("e08a12", "ffc53d"))), (-.86, .105, ("d97f10", "ffd455"))):
        d = radial(a)*.43
        hewn(p, -d+Z*(z-.02), d+Z*z, .1, .05, tone, 1.4, up=(0, 0, 1))
        for t in (-.8, .8):
            p.use("steel").ball(d*t+Z*(z-.01+.01*t+.026), (.017, .017, .009), "8d8796", 6)
    p.use("straw")
    for k in range(3):
        p.ring((0, 0, .088), .07+.003*k, .0125, "f3dcae", 12, (.0, pi/2, .06+.75*k), 5)
    for x, y, rot in ((.27, -.04, (.2, .15, 0)), (.31, .06, (.7, .3, .4)), (-.2, -.27, (-.15, .2, 1))):
        q = V((x, y, V(earth.on((x*.5, y*.5, -.05), [(x*.5, y*.5, .1)])[0]).z+.012))
        p.use("gold").lathe(q, [(.052, -.008), (.057, 0), (.052, .009), (.04, .006), (0, .007)], "ffc23c", 14, rot)
    for a, r, s in ((2.7, .4, .045), (1.7, .37, .035), (4.0, .39, .04), (5.6, .42, .03)):
        p.use("stone").ball(radial(a)*r+Z*.03, (s, s*.8, s*.6), ("b59d80", "8d7c6d")[int(a) % 2], 7, (0, 0, a), smooth=False)
    # The shovel they left behind.
    p.use("wood").rod((-.13, .24, .02), (-.27, .29, .5), .016, WOOD_LIT, 7)
    p.beam((-.33, .28, .5), (-.21, .305, .51), .034, WOOD)
    p.use("steel").rod((-.115, .235, -.02), (-.148, .247, .1), .034, "8d8796", 7, .02)
    _grass(p, (0, 0, .0), .42, 11, .13, 21)
    bake([p], .22)
