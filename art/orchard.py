"""Orchard and alpine trees. Both crowns fit in a single mesh with the trunk."""

from math import cos, pi, sin, tau
from random import Random

import numpy as np

from clay import Clay, bake, both, ell, join, mix, tube
from forms import V, Z, angles, radial
from trees import SOIL, along, bark, blades, canopy, cloud, furrows, knothole, limb, sprigs, surface, thicket, unit

# Shaded and sunlit side.
CHERRIES = (("8f0c2a", "f0344a"), ("7a0b28", "d81f3c"), ("a8122e", "ff4d45"), ("5e0a24", "b51432"))


def cherry(p, at, r, color, turn=0., n=11, up=Z):
    """Round and heavy, a little wider than high, with a dimple for the stalk. up: where the stalk leaves."""
    p.use("gloss", p.wind)
    q = V(up).to_track_quat("Z", "Y")
    profile = ((-.97, 0, -1), (-.8, .55, -.82), (-.36, .95, -.36), (.18, 1.03, .16), (.64, .79, .66), (.86, .4, 1.1), (.66, 0, 1))
    rows, normals, tone = [], [], []
    for z, w, steep in profile:
        for a in angles(n if w else 1):
            # The seam of the fruit, as on a real cherry.
            seam = 1-.05*max(0, cos(a-turn))**6
            rows.append(V(at)+q @ ((radial(a)*w*seam+Z*z)*r))
            normals.append(tuple((q @ (radial(a)*(w if z < .8 else .25)+Z*steep)).normalized()))
            tone.append(.5+.38*z*(z < .8)+.22*cos(a-turn-2)*w-.45*(z > .8)-.2*(w == 0))
    rings = [[0]]+[[1+k*n+i for i in range(n)] for k in range(5)]+[[1+5*n]]
    faces = []
    for low, high in zip(rings, rings[1:]):
        for i in range(n):
            j = (i+1) % n
            faces.append(tuple(dict.fromkeys((low[i % len(low)], low[j % len(low)], high[j % len(high)], high[i % len(high)]))))
    dark, bright = color
    p.add(rows, faces, [tuple(c) for c in mix(dark, bright, np.array(tone))], True, 0, normals=normals)


def pair(p, knot, out, rng, weight, drop=1., size=1.):
    """Two cherries on curved stalks that share one spur."""
    across = out.cross(Z).normalized()
    level = V((out.x, out.y, 0))
    for s in (-1, 1):
        r = rng.uniform(.108, .132)*size
        fruit = knot+across*s*r*1.06+level*rng.uniform(.05, .12)-Z*rng.uniform(.28, .4)*drop
        top = fruit+Z*r*.7
        p.use("wood", weight)
        p.path([knot, knot.lerp(top, .35)+(across*s*.035+Z*.03)*drop, knot.lerp(top, .75)+across*s*.022, top],
               [.02, .011, .01, .013], "8aa345", 3)
        cherry(p, fruit, r, rng.choice(CHERRIES), rng.uniform(0, tau), up=(knot.lerp(top, .75)+across*s*.022-fruit).normalized())


def kirsche():
    rng = Random(95744)
    dice = np.random.default_rng(957)
    p = Clay("Kirsche")

    # Three quarters of a turn on the way up, an elbow at every old pruning cut.
    p.section("Trunk")
    trunk = [(0, 0, -1.05, .42), (0, 0, -.2, .4), (.03, 0, .2, .33), (.12, -.01, .6, .255), (.06, .03, 1.02, .235), (-.13, .08, 1.42, .25),
             (-.22, .11, 1.85, .245), (-.2, .09, 2.5, .17), (-.02, .06, 3.2, .115), (.26, .1, 3.95, .06)]
    roots = []
    for i, a in enumerate((.2, 1.35, 2.5, 3.55, 4.6, 5.5)):
        v, w = radial(a), radial(a+(.5 if i % 2 else -.45))
        far = (.71, .6, .78, .75, .6, .6)[i]
        roots.append(tube([(*(v*.14+Z*.62), .13), (*(v*.33+Z*.2), .135), (*(v*.55+w*.05+Z*.05), .115),
                           (*(v*(far-.03)+w*.1), .088), (*(v*far+w*.12-Z*1.05), .08)], 5))
    body = both(join(.13, tube(trunk, 7), *roots), SOIL)
    body = furrows(body, trunk, 5, .034, 3.4, 4)
    body = join(.07, body, ell((-.12, .2, .9), (.15, .15, .17)), ell((-.36, -.02, 1.3), (.1, .12, .13)))
    p.clay(body, bark(trunk, "54303a", "b0714a", "93a03e", .4, 2), 1400, .032, "wood", .1, .1, along(trunk, .55))
    # Old wounds with a thick lip where a limb was sawn off.
    knothole(p, body, (.07, .02, 1.), -1.25, .085, .12, "a5694a")
    knothole(p, body, (.1, 0, .66), 1.9, .06, .07, "8f5a44")

    # Crown: the odd limbs hang low and heavy, the even ones reach for the sun.
    centre, reach = (0, 0, 3.15), (2.6, 2.4, 2.)
    light = canopy("2c4d3e", "5e9234", "9dbb3c", centre, reach, 5)
    sway = lambda q: .3*min(1, max(0, (np.hypot(q[0], q[1])-.45)/2.2)+max(0, q[2]-3.6)*.2)
    heart = lambda z: V([np.interp(z, [q[2] for q in trunk], [q[k] for q in trunk]) for k in (0, 1)]+[z])
    limbs, clouds = [], []
    for j in range(8):
        a, s = j*2.39, 1 if j % 2 == 0 else -1
        v, side = radial(a), radial(a+tau/4)
        # No limb may reach beyond 2.8 m with its leaves, or towers no longer fit between the trees.
        far = (1.66, 1.5, 1.56, 1.6, 1.52, 1.56, 1.46, 1.5)[j]
        end = v*far+Z*(3.5+s*.52+rng.uniform(-.12, .12))
        fork = end-v*.2+side*(.68*(1 if j % 4 < 2 else -1))-Z*(.08+.12*s)
        root = V(trunk[4 if s < 0 else 5][:3])+Z*(-.12 if j < 4 else .1)
        knee = root+v*.66+Z*(.72+.2*s)+side*rng.uniform(-.16, .16)
        limbs.append((root, knee, end, fork, v))
        r = rng.uniform(.68, .78)
        balls = [(end-v*.06, (r, r, r*.8)), (fork, (r*.78, r*.78, r*.66)), (end-v*.72+Z*.26, (.6, .6, .46))]
        clouds.append(cloud(balls, j))
    top = V((.02, .03, 4.6))
    clouds.append(cloud([(top, (.86, .82, .62)), (top+V((-.42, .3, -.24)), (.62, .6, .46)),
                         (top+V((.5, -.24, -.2)), (.56, .58, .44))], 9))
    hearts = [np.array(l[2]*.8+l[3]*.2-l[4]*.12) for l in limbs]+[np.array(top)]

    for j in (0, 2, 4, 6, 1, 3, 5, 7, 8):
        p.section(f"A_{j % 2+1}_{j//4}" if j < 8 else "A_2_2")
        if j < 8:
            root, knee, end, fork, v = limbs[j]
            p.use("wood", sway)
            limb(p, [(*heart(root.z-.16), .04), (*(root+Z*.02), .11), (*(root.lerp(knee, .3)), .16), (*(root.lerp(knee, .6)-Z*.04), .135), (*knee, .105),
                     (*(knee.lerp(end, .5)-Z*.1), .078), (*(end-v*.1), .035)], "94553a", 6)
            limb(p, [(*root.lerp(knee, .85), .08), (*(knee.lerp(fork, .5)-Z*.12), .055), (*fork, .025)], "94553a", 5, pale=False)
        thicket(p, clouds[j], light, sway, 84, .06, .34, j)
        spots, normals = surface(clouds[j], hearts[j], 52, j, clouds, -.02, lambda q, n: n[:, 2] > -.93, 4)
        # The upper side is seen from further away, fewer corners will do.
        roof = normals[:, 2] > .45
        sprigs(p, spots[~roof], normals[~roof], light, sway, .4, dice, 3, .45, .6, .56)
        sprigs(p, spots[roof], normals[roof], light, sway, .42, dice, 3, .45, .5, .66, form="rhomb")
        # A layer below fills the gaps, lying flat and in half shade.
        spots, normals = surface(clouds[j].shift(lambda q: -.17), hearts[j], 27, j+20, clouds, .1, None, 3)
        sprigs(p, spots, normals, light, sway, .44, dice, 2, .2, .1, .62, form="rhomb", lift=-.06)

        # Fruit hangs where a picker finds it, under the rim and on the shoulders. Some lies on top, for the birds.
        spots, normals = surface(clouds[j], hearts[j], 90, j+40, clouds, -.12,
                                 lambda q, n: (n[:, 2] > -.5) & ((n*unit(q-np.array(centre))).sum(1) > .45), 0)
        order = dice.permutation(len(spots))
        above = normals[order, 2] > .6
        for i in (*order[~above][:2 if j < 8 else 1], *order[above][:1 if j < 8 else 3]):
            out = V(normals[i])
            flat = max(0, out.z)
            knot = V(spots[i])+out*(.16+.1*flat)+Z*.08
            pair(p, knot, out, rng, sway(knot)+.12, 1-.75*flat)

        # A few late blossoms for the bees.
        if j in (1, 4, 8):
            spots, normals = surface(clouds[j], hearts[j], 40, j+80, clouds, -.02, lambda q, n: n[:, 2] > .25, 0)
            middle = spots[dice.integers(len(spots))]
            for i in np.argsort(np.linalg.norm(spots-middle, axis=1))[:4]:
                bloom(p, V(spots[i])+V(normals[i])*.1, V(normals[i]), .12, sway(spots[i])+.1, rng)
    bake([p], .8, 44, .82)


def bloom(p, at, out, r, weight, rng):
    turn = rng.uniform(0, tau)
    u = out.orthogonal().normalized()
    w = out.cross(u)
    d = np.array([u*cos(a+turn)+w*sin(a+turn)+out*.35 for a in angles(5)])
    n = np.tile(np.array(out), (5, 1))
    first = len(p.points)
    blades(p, np.tile(np.array(at), (5, 1)), d, n, np.full(5, r), np.full(5, r*.95),
           np.tile(mix("ffe3e6", "ffffff", np.array([rng.random()])), (5, 1)), np.full(5, weight), .05)
    # Pink throat.
    for i in range(first, len(p.points), 4):
        p.colors[4*i:4*i+3] = mix("e8668a", "e8668a", np.zeros(1))[0].tolist()


def bough(p, root, v, length, sag, width, color, tip, sway, teeth=8, lift=.16):
    """A drooping fir branch: a fan ridged like a roof, combed forward and toothed with needles at the rim."""
    side = V((-v.y, v.x, 0))
    spine = lambda t: root+v*(length*t)+Z*(lift*sin(t*2.6)*length-sag*t**1.7+.12*length*max(0, t-.75)*4)
    # Slim at the stem, widest past the middle, rounded off at the end.
    span = lambda t: width*(.2+1.55*t**.9)*(1-max(0, t-.62)**2*5.6)
    steps = 4
    points = [spine(i/steps) for i in range(steps+1)]
    tone, grain, faces = [.12+.5*i/steps for i in range(steps+1)], [v]*(steps+1), []
    for s in (-1, 1):
        out = (v*.75+side*s-Z*.35).normalized()
        notches, needles = [], []
        for i in range(teeth+1):
            t = .04+.93*i/teeth
            # Every third notch cuts deep: the fan splits into twigs, the twigs into needles.
            w = span(t)*(.5 if i % 4 == 0 and i < teeth else .84)
            notches.append(len(points))
            points.append(spine(t)+side*(s*w*.74)-Z*w*.36)
            tone.append(.16+.36*t+.08*(i % 2))
            grain.append(out)
            if i < teeth:
                w = span(t+.5/teeth)
                needles.append(len(points))
                points.append(spine(t+.5/teeth)+side*(s*w*.74)-Z*w*.4+out*(.24*width*(.6+.55*(i % 4 in (1, 2))+.35*t)))
                tone.append(.62+.5*t)
                grain.append(out)
        rows = [(notches[i], notches[i+1], needles[i]) for i in range(teeth)]
        # Sew the rim to the ridge.
        k = 0
        for i in range(teeth):
            if k < steps and (i+.5)/teeth > (k+.5)/steps:
                rows.append((k, k+1, notches[i]))
                k += 1
            rows.append((k, notches[i+1], notches[i]))
        while k < steps:
            rows.append((k, k+1, notches[-1]))
            k += 1
        for a, b, c in rows:
            up = (points[b]-points[a]).cross(points[c]-points[a]).z > 0
            faces.append((a, b, c) if up else (a, c, b))
    tone = np.array(tone)
    paint = mix(color, tip, (tone-.6)*1.5)*(.72+.42*np.clip(tone*1.6, 0, 1))[:, None]
    # Straw is the one surface with long fibres, they run out along the needles.
    p.use("straw", sway)
    p.add(points, faces, [tuple(c) for c in paint], True, 0, grain)


def tanne():
    p = Clay("Tanne")
    rng = Random(6212)
    p.section("Trunk")
    trunk = [(0, 0, -1.05, .28), (0, 0, -.2, .27), (.01, 0, .3, .21), (.05, -.02, 1.2, .175), (.03, .02, 2.4, .14),
             (.1, -.05, 3.8, .1), (.04, -.07, 5.1, .065), (.19, -.13, 6.4, .03)]
    roots = [tube([(*(radial(a)*.06+Z*.5), .1), (*(radial(a)*.25+Z*.12), .08), (*(radial(a+.2)*.42-Z*.05), .05), (*(radial(a+.2)*.5-Z*1.05), .04)], 4)
             for a in (.3, 1.7, 2.8, 4.1, 5.3)]
    p.clay(furrows(both(join(.09, tube(trunk, 5), *roots), SOIL), trunk, 4, .016, 1.5),
           bark(trunk, "54302c", "8c5638", "7f8f45"), 420, .034, "wood", .1, .1, along(trunk, .2))
    middle = lambda z: V([np.interp(z, [q[2] for q in trunk], [q[k] for q in trunk]) for k in (0, 1)]+[z])
    sway = lambda q: .32*min(1, max(0, (np.hypot(q[0], q[1])-.25)/1.3))+.3*max(0, (q[2]-4.6)/2.4)**1.5
    for i in range(7):
        p.section(f"A_{1 if i < 3 else 2}_{i}")
        z = 1.5+.76*i
        R = (1.5, 1.42, 1.22, 1.1, .88, .7, .46)[i]
        o = middle(z)
        tone = ("285c4a", "2c644b", "2f6a4a", "36744b", "3e7e4b", "498a4b", "5a994c")[i]
        # A closed dark heart holds the layer together from afar.
        count = 9-i//2
        rim = [o+radial(a+i)*R*rng.uniform(.36, .46)-Z*rng.uniform(.0, .12) for a in angles(count)]
        waist = [o+radial(a+i)*R*.17+Z*.52 for a in angles(count)]
        p.use("straw", sway)
        p.strips([[o+Z*.1], rim, waist, [middle(min(z+.95, 6.3))]], "1f4440", True, shade=.4)
        for ring, number, far, up in ((0, 8-i//2, 1., 0.), (1, 6-i//3, .7, .34)):
            for j, a in enumerate(angles(number)):
                a += i*1.1+ring*.5+rng.uniform(-.2, .2)
                size = R*far*rng.uniform(.84, 1.1)
                v = radial(a)
                bough(p, middle(z+.36+up)+v*.03, v, size, size*rng.uniform(.48, .72)+.12, size*.36,
                      tone, "adc862" if rng.random() < .4 else "7bab59", sway, 11 if i < 3 else 8 if i < 5 else 5)
        # Cones sit in pairs on the upper boughs, a few have already been nibbled.
        if i in (2, 4, 5):
            for a in (i*1.1+.9, i*1.1+3.4):
                at = middle(z+.2)+radial(a)*R*.72
                for s in (-.075, .075):
                    q = at+radial(a+1.57)*s
                    p.use("wood", sway(q)+.08)
                    p.lathe(q, [(.012, .0), (.045, -.06), (.058, -.15), (.036, -.25), (.008, -.3)][::-1], "b8743d", 6)
    # The top has never made up its mind.
    p.use("leaf", sway)
    hook = [(*middle(6.), .062), (.27, -.17, 6.42, .054), (.42, -.24, 6.76, .042), (.7, -.34, 6.96, .028), (.98, -.44, 6.8, .008)]
    p.path([q[:3] for q in hook], [q[3] for q in hook], "7fa84f", 5)
    for at, a, size in ((hook[1], 2.6, .3), (hook[1], 5.4, .28), (hook[1], 1., .28), (hook[2], 3.9, .27), (hook[2], .8, .26), (hook[3], 1.4, .24), (hook[3], 4., .24), (hook[4], 5.8, .17)):
        bough(p, V(at[:3]), radial(a), size, size*.5, size*.4, "4d8a4b", "a3bf55", sway, 4)
    bake([p], .7, 44, .75)


def obstgarten():
    """What pickers leave behind. game/structure.gd gives every cherry tree its own choice."""
    rng = Random(33)
    twine, wood = "d9b277", "c08a52"

    # A ladder against the limb at 51 degrees. Its feet reach below the grass for slopes.
    p = Clay("Leiter")
    p.use("wood")
    v, w = radial(.88), radial(.88+tau/4)
    foot, head = v*1.62-Z*.25, v*.86+Z*2.62
    rail = lambda s, t: foot.lerp(head, t)+w*s*(.27-.1*t)
    for s in (-1, 1):
        p.path([rail(s, -.24), rail(s, .5)+w*.015, rail(s, 1.02)], [.036, .034, .029], wood, 6)
    for i in range(10):
        t = -.06+i*.105
        # One rung has been replaced, one hangs by a nail.
        slip = -.12 if i == 7 else 0
        p.rod(rail(-1.12, t), rail(1.12, t)+Z*slip, .024, "f0cf94" if i == 5 else "a8713f", 6)
    p.use("cloth")
    p.ring(rail(1, .93), .042, .016, "e32543", 8, (0, .3, 0), 4)

    o = radial(1.95)*.78
    p = Clay("Korb", o)
    p.use("straw")
    ribs = lambda z, r: [o+radial(a)*r*(1.03 if k % 2 else .97)+Z*z for k, a in enumerate(angles(16))]
    p.strips([ribs(-.12, .16), ribs(.06, .23), ribs(.13, .245), ribs(.2, .265), ribs(.3, .28)], "c9964f", True, shade=.4)
    for z, r in ((.08, .24), (.19, .267), (.3, .285)):
        p.ring(o+Z*z, r, .02, "e0b36a", 14, None, 4)
    p.path([o+radial(.4)*.28*cos(t)+Z*(.3+.34*sin(t)) for t in (0, .5, 1.1, 1.57, 2.04, 2.64, 3.14)], .018, "b98243", 5)
    for i in range(11):
        a, r = i*2.4, .055*np.sqrt(i)
        cherry(p, o+radial(a)*r+Z*(.36-r*.35), .075, CHERRIES[i % 4], a, 8)
    cherry(p, o+radial(2.7)*.42+Z*.05, .07, CHERRIES[0], 0, 8)

    # The swing hangs from the heavy limb at 325 degrees and sways as one piece.
    p = Clay("Schaukel")
    v, w = radial(5*2.39), radial(5*2.39+tau/4)
    o = V((-.13, .08, 0))
    hang = lambda q: .9*min(1, max(0, (2.35-q[2])/1.75))
    for r, z in ((.94, 2.2), (1.4, 2.62)):
        p.use("straw", hang)
        p.path([o+v*r+Z*z, o+v*(r+.01)+Z*1.4, o+v*r+Z*.52], .016, twine, 5)
        for k in range(2):
            p.ring(o+v*r+Z*(z-.1+.05*k), .085, .02, twine, 8, (pi/2, 0, 5*2.39+pi/2), 4)
        p.ball(o+v*r+Z*.48, .032, twine, 6)
    p.use("wood", hang)
    p.box(o+v*1.17+Z*.54, (.66, .25, .045), "c8323f", (0, .05, 5*2.39), .012)

    # Three hungry beaks between the limbs.
    p = Clay("Nest")
    o = V((-.13, .08, 0))+radial(2.39)*.6+Z*1.98
    p.use("straw")
    for k in range(3):
        p.ring(o+Z*.045*k, .13+.022*k, .042, ("8a6238", "a87c48", "bd935a")[k], 11, (.1*k, .08, k), 5)
    for k in range(9):
        a = k*2.4
        p.rod(o+radial(a)*.13+Z*rng.uniform(.0, .1), o+radial(a+1.)*.24+Z*rng.uniform(.02, .16), .008, "a87c48", 3)
    for k, (a, h) in enumerate(((2.3, .17), (4.4, .13), (.3, .2))):
        c = o+radial(a)*.065+Z*h
        d = (radial(2.39+(k-1)*.5)+Z*.55).normalized()
        p.use("fur")
        p.ball(c, (.055, .055, .062), ("8d7a78", "7d6c70", "9a8578")[k], 8)
        p.use("skin")
        side = d.cross(Z).normalized()
        up = side.cross(d)
        for s in (-1, 1):
            p.add([c+d*.04+side*.036, c+d*.04-side*.036, c+d*.115+up*s*.036, c+d*.03+up*s*.03],
                  [(0, 2, 3), (2, 1, 3), (1, 2, 0)], "ffb93d", shade=0)
        p.use("gloss")
        for s in (-1, 1):
            p.ball(c+d*.03+side*s*.042+up*.03, .012, "231726", 6)

    # A forked pole takes the weight of the limb at 239 degrees.
    p = Clay("Stuetze")
    v = radial(7*2.39)
    p.use("wood")
    foot, neck = v*1.86-Z*.25, v*1.32+Z*2.2
    p.path([foot.lerp(neck, -.25), foot, foot.lerp(neck, .45)+radial(1.)*.05, neck], [.066, .062, .054, .05], "a9774b", 7)
    for s in (-1, 1):
        w = radial(7*2.39+tau/4)*s
        p.path([neck-Z*.06, neck+w*.1+Z*.15, neck+w*.15+Z*.36], [.045, .036, .026], "a9774b", 6)
    p.use("cloth")
    p.ring(neck+Z*.0, .055, .026, "2f8577", 9, None, 5)
    p.box(neck+v*.075-Z*.12, (.018, .075, .22), "2f8577", (0, -.12, 7*2.39))
    for part in Clay.parts:
        bake([part], .35, 32, .7)
