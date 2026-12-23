"""Marsh plants and waterside trees. The lily pads meet the water at zero."""
from math import cos, pi, sin, tau
from random import Random

import numpy as np

from clay import Clay, bake, both, ell, join, mix, noise, tube
from forms import V, Z, angles, radial
from kit import pick, reseed, rng
from trees import SOIL, along, bark, blades, canopy, cloud, furrows, knothole, limb, sprigs, surface, thicket, unit


def weide():
    p = Clay("Weide")
    rng = Random(21)
    dice = np.random.default_rng(210)
    p.section("Trunk")
    trunk = [(0, 0, -1.05, .64), (0, 0, -.2, .62), (.04, .03, .3, .47), (.2, .13, .95, .39), (.24, .17, 1.5, .37), (.06, .08, 2.15, .36),
             (-.14, -.08, 2.8, .27), (-.27, -.14, 3.5, .18), (-.4, .04, 4.6, .08)]
    roots = [tube([(*(v*.2+Z*.8), .17), (*(v*.5+Z*.24), .18), (*(v*.8+radial(a+1.6*s)*.1+Z*.05), .12),
                   (*(v*(1.16 if a in (1.2, 4.45) else 1.06)+radial(a+1.6*s)*(.1 if a in (1.2, 4.45) else .24)-Z*.03), .08), (*(v*1.2+radial(a+1.6*s)*.2-Z*1.05), .08)], 5)
             for a, s in ((.25, 1), (1.2, -1), (2.2, 1), (3.1, 1), (4.45, -1), (5.4, 1)) for v in [radial(a)]]
    body = furrows(both(join(.18, tube(trunk, 7), *roots), SOIL), trunk, 6, .042, 2.3, 8)
    p.clay(body, bark(trunk, "4b3434", "927057", "8c9c45", .6, 6), 1600, .045, "wood", .1, .1, along(trunk, .45))
    # Hollow with age: a gap a child could post letters through.
    knothole(p, body, (.24, .16, 1.3), -1., .11, .24, "8a6650")
    knothole(p, body, (.15, .1, 1.95), 2.2, .09, .1, "7d5a48")

    light = canopy("2f5746", "6f9a40", "bccb50", (0, 0, 4.1), (3., 3., 2.), 3)
    crown = lambda q: .22*min(1, max(0, np.hypot(q[0], q[1])-.5)/2)
    # Everything below the rim swings, the last leaves over the water the most. Above 1 the wind
    # pushes further than it does anywhere else.
    def swing(q):
        fall = min(1, max(0, 4.6-q[2])/3.8)
        return crown(q)+2.6*fall**1.6*min(1, max(0, np.hypot(q[0], q[1])-.5)/.7)

    tops, clouds = [], []
    for i, a in enumerate(angles(9)):
        v = radial(a+rng.uniform(-.1, .1))
        top = v*(1.72, 1.42, 1.78, 1.5, 1.8, 1.46, 1.76, 1.52, 1.7)[i]+Z*((4.35, 4.75)[i % 2]+rng.uniform(-.12, .12))
        tops.append((v, top))
        clouds.append(cloud([(top, (.92, .92, .62)), (top-v*.6+Z*.2, (.7, .7, .5))], i, .06))
    head = V((-.05, .05, 5.3))
    clouds.append(cloud([(head, (1.25, 1.15, .68)), (head+V((.8, .5, -.2)), (.7, .7, .5)), (head+V((-.7, -.6, -.15)), (.7, .75, .5))], 11, .06))
    for i, field in enumerate(clouds):
        p.section(f"A_{1 if i < 4 else 2}_{i//2}" if i < 9 else "A_2_5")
        centre = head if i == 9 else tops[i][1]
        if i < 9:
            v, top = tops[i]
            p.use("wood", crown)
            root = V(np.interp(1.9+i*.12, [q[2] for q in trunk], [q[k] for q in trunk]) for k in range(2)).to_3d()+Z*(1.9+i*.12)
            limb(p, [(*(root-Z*.35), .06), (*root, .15), (*(root+v*.2+Z*.3), .2), (*(root+v*.5+Z*.75), .17), (*(root.lerp(top, .72)+Z*.3), .12), (*(top+v*.3), .05)], "7d5a48", 7)
        thicket(p, field, light, crown, 150, .08, .2, i)
        spots, normals = surface(field, centre, 105 if i < 9 else 130, i, clouds, keep=lambda q, n: n[:, 2] > -.1)
        sprigs(p, spots, normals, light, crown, .5, dice, 3, down=.7, rise=.45, slim=.27, form="kite")
        if i < 9:
            curtain(p, rng, dice, top, v, field, light, swing)
    bake([p], .9, 44, .8)


def curtain(p, rng, dice, top, v, field, light, swing):
    """Hanging rods. A dark drape behind them closes the gaps, narrow leaves climb down in pairs."""
    side = radial(np.arctan2(v.y, v.x)+tau/4)
    # Drape: a folded sheet with a ragged hem.
    folds, rows = 9, 5
    long = rng.uniform(2.3, 2.9)
    points, faces, hue = [], [], []
    for r in range(rows):
        t = r/(rows-1)
        for k in range(folds):
            u = k/(folds-1)*2-1
            wave = (.09 if k % 2 else -.09)*(.4+t)
            hem = long*t*(1-.18*abs(u)-(.16 if k % 2 else 0)*(r == rows-1))
            points.append(top+side*u*.92*(1-.12*t)+v*((.62-.3*u*u)+wave+.12*sin(t*3))-Z*(.05+hem))
            hue.append(.46-.3*t)
    for r in range(rows-1):
        for k in range(folds-1):
            a = r*folds+k
            faces.append((a, a+folds, a+folds+1, a+1))
    # Straw has long fibres, the drape reads as many thin rods behind the leaves.
    p.use("straw", swing)
    p.add(points, faces, [tuple(c) for c in mix("2c5647", "4f7f3e", np.array(hue)*2)], True, 0, -Z)
    base, along_, normal, size, tone, weight = [], [], [], [], [], []
    for j in range(17):
        a = (j/16*2-1)*1.45
        out = (v*cos(a)+side*sin(a)).normalized()
        start = V(field.on(top, [out*1.+Z*rng.uniform(.0, .55)], 2.)[0])
        length = rng.uniform(1.9, 3.5) if j % 4 else rng.uniform(1.2, 1.8)
        length = min(length, start.z-.72)
        shift, phase, warm = rng.uniform(.06, .3), rng.uniform(0, tau), rng.uniform(-.14, .2)
        steps = int(length/.2)
        for k in range(steps):
            t = k/steps
            at = start+out*(shift*sin(min(1, t*2.5)*pi/2))+side*.07*sin(phase+t*5)-Z*length*t
            leg = out.cross(Z)*(1 if k % 2 else -1)
            base.append(at)
            along_.append(leg*.36+out*rng.uniform(.0, .35)-Z)
            normal.append(out+leg*.3+Z*.2)
            size.append(rng.uniform(.4, .52)*(1-.35*t))
            tone.append(.62+warm-.2*t+.12*(t > .8)+rng.uniform(-.06, .06))
            weight.append(swing(at))
    tone = np.array(tone)
    color = np.where((tone < .5)[:, None], mix("2f5746", "6f9a40", tone*2), mix("6f9a40", "bccb50", tone*2-1))
    size = np.array(size)
    blades(p, np.array(base), np.array(along_), unit(np.array(normal)), size, size*.27, color, weight, .06)


def birke():
    p = Clay("Birke")
    rng = Random(177)
    dice = np.random.default_rng(1770)
    p.section("Trunk")
    trunk = [(0, 0, -1.05, .23), (0, 0, -.2, .22), (.0, 0, .3, .165), (.1, -.02, 1.3, .14), (.21, .06, 2.5, .128), (.2, .24, 3.9, .105),
             (.04, .33, 5.1, .075), (-.2, .39, 6.6, .03)]
    roots = [tube([(*(radial(a)*.05+Z*.42), .08), (*(radial(a)*.18+Z*.1), .07), (*(radial(a+.3)*.27-Z*.05), .045), (*(radial(a+.3)*.31-Z*1.05), .04)], 4)
             for a in (.5, 2.1, 3.4, 4.9)]
    body = both(join(.07, tube(trunk, 7), *roots), SOIL)
    centre = lambda z: V(np.interp(z, [q[2] for q in trunk], [q[k] for q in trunk]) for k in range(4))

    def paint(q, n):
        white = mix("e9d9cb", "fffaf0", .55+.5*noise(q*(1, 1, 3.4), 3.2, 4)+.2*n[:, 0])
        band = np.clip((noise(q*(1, 1, 7), 2.6, 9)-.62)*3, 0, .55)
        foot = np.clip((.62-q[:, 2]+.2*noise(q, 6, 2))*2.2, 0, 1)
        moss = np.clip((n[:, 1]+.6*noise(q, 5, 5)-.3)*1.6, 0, .75)*(q[:, 2] < 1.1)
        return mix(mix(mix(white, "c79c86", band), "4a383d", foot*.85), "8a9a48", moss*foot)
    p.clay(body, paint, 520, .03, "wood", .05, .06, wind=0)
    p.use("wood")
    # Eyes where the tree has shed its lower branches: a lens under a heavy brow.
    for z, a in ((.8, 1.9), (.98, 4.5), (1.36, .5), (1.52, 3.2), (1.86, 5.4), (2.05, 2.3), (2.4, 4.2), (2.62, .8),
                 (3.05, 2.9), (3.5, 5.), (4.1, 1.)):
        big = rng.uniform(.75, 1.2)
        # Laid onto the trunk itself, a little proud of its flat facets.
        lay = lambda rows: [V(q) for q in body.on(V((*centre(z).xy, z)), [radial(a+x*big)+Z*(y*big/.14) for x, y in rows], .6)]
        for low, high, reach in ((-.03, .036, .5), (.056, .08, .85)):
            brow = -.05 if low > 0 else 0
            rim = lambda h, xs: [(x*reach, h*(1-x*x)+brow*x*x) for x in xs]
            rows = lay(rim(high, (-1, -.5, 0, .5, 1))+rim(low, (.5, 0, -.5)))
            rows = [q+V((q.x-centre(z).x, q.y-centre(z).y, 0)).normalized()*.009 for q in rows]
            p.add(rows, [(0, 7, 1), (1, 7, 6), (1, 6, 2), (2, 6, 5), (2, 5, 3), (3, 5, 4)], "33262f", True, 0)
    # Short breathing lines all the way round.
    for k in range(16):
        z, a = .75+k*.17, k*2.39+rng.uniform(-.4, .4)
        wide, high = rng.uniform(.2, .42), rng.uniform(.006, .011)
        o = V((*centre(z).xy, z))
        rows = body.on(o, [radial(a+x)+Z*y for x, y in ((-wide, 0), (0, -high*7), (wide, 0), (0, high*7))], .6)
        p.add([V(q)+radial(a)*.007 for q in rows], [(0, 1, 2), (0, 2, 3)], "6b4a4a", True, 0)
    # Paper curls peel off sideways.
    for z, a in ((1.14, 2.), (1.62, 5.7), (2.3, .2), (.72, 5.4), (1.98, 3.7)):
        o = centre(z)
        r = float(np.interp(z, [q[2] for q in trunk], [q[3] for q in trunk]))
        h = rng.uniform(.06, .1)
        rows, hues = [], []
        for k in range(5):
            x = a+k*.3
            out = r+.004+.012*k*k*.5
            for s in (-1, 1):
                rows.append(V((*(o.xy+radial(x-.06*k*k*.4).xy*out), z+s*h*(1-.08*k)+.01*k)))
                hues.append(k/4)
        p.add(rows, [(2*k, 2*k+2, 2*k+3, 2*k+1) for k in range(4)],
              [tuple(c) for c in mix("fff6ea", "d99a72", np.array(hues))], True, 0)

    light = canopy("5a8147", "8fae3c", "d3d355", (0, .15, 4.8), (1.9, 1.9, 2.5), 7)
    sway = lambda q: .4*min(1, max(0, np.hypot(q[0]-.1, q[1]-.15)-.2)/1.5)+.1*max(0, q[2]-5)
    clouds, limbs = [], []
    for j in range(12):
        v = radial(j*2.39)
        r = (.42, .36, .39)[j % 3]*(1-.012*j)
        end = v*(1.2, .98, 1.32, 1.08)[j % 4]*(1-.04*j)+Z*(3.05+j*.29)
        root = centre(1.75+j*.36).to_3d()
        root.z = 1.75+j*.36
        limbs.append((v, root, end))
        clouds.append(cloud([(end, (r, r, r*.8)), (end+v*.34-Z*.5, (r*.72, r*.72, r*.85))], j, .05, 5, .15))
    tip = V((-.2, .36, 6.72))
    clouds.append(cloud([(tip, (.42, .42, .5)), (tip+V((.12, -.1, -.6)), (.5, .48, .4))], 20, .05, 5, .15))
    for j, field in enumerate(clouds):
        p.section(f"A_{1 if j < 6 else 2}_{j % 3}" if j < 12 else "A_2_3")
        middle = tip if j == 12 else limbs[j][2]
        if j < 12:
            v, root, end = limbs[j]
            p.use("wood", sway)
            limb(p, [(*root, .068), (*(root.lerp(end, .45)+Z*.12), .045), (*(end+Z*.1), .024), (*(end+v*.36-Z*.3), .01)],
                 "d8c3b0" if j % 3 else "a98577", 5)
        thicket(p, field, light, sway, 44, .05, .17, j)
        spots, normals = surface(field, middle, 25, j, clouds, -.05, spare=5)
        roof = normals[:, 2] > .3
        for part, form in ((~roof, "oval"), (roof, "rhomb")):
            sprigs(p, spots[part]+normals[part]*.05, normals[part], light, sway, .33, dice, 3, .75, .9, .66, .5, form)
        inner, facing = surface(field.shift(lambda q: -.1), middle, 9, j+30, clouds, .1, None, 3)
        sprigs(p, inner, facing, light, sway, .3, dice, 2, .3, .15, .72, form="rhomb", lift=-.05)
        # Loose strings of leaves hang from the lower half and never stand still.
        for spot, n in list(zip(spots, normals))[-24::6] if j < 12 else []:
            steps = rng.randint(3, 5)
            at = np.array([spot+n*(.05+.05*k)-np.array([0, 0, .16*k]) for k in range(steps)])
            turn = np.array([np.array(radial(k*2.6+spot[0]*9))*.75-np.array([0, 0, 1.]) for k in range(steps)])
            facing = np.tile(unit(n*(1, 1, 0)+np.array([0, 0, .4])), (steps, 1))
            size = np.full(steps, .23)
            blades(p, at, turn, facing, size, size*.72, light(at, facing, .1), [min(1, sway(q)+.12*(k+1)) for k, q in enumerate(at)], .4, form="rhomb")
    bake([p], .7, 44, .7)


def schilf():
    """Bulrushes. One of them carries a dragonfly that is only resting its wings."""
    reseed(515)
    p = Clay("Schilf")
    for i in range(20):
        v = radial(i*2.39)
        root = v*rng.uniform(.03, .30)
        high = rng.uniform(.5, 1.05)
        side = v.cross(Z)*rng.uniform(.018, .030)
        # Some blades snap over in the middle, as they do.
        kink = -.18 if i % 6 == 2 else .06
        rows = [root-Z*.3, root+v*.04+Z*high*.45, root+v*.13+Z*high*.85, root+v*(.27-kink)+Z*high*(.95+kink)]
        tone = pick(("7d9c38", "93b043", "658a36", "aebb52"))
        points = [rows[0]-side*.8, rows[0]+side*.8, rows[1]-side, rows[1]+side, rows[2]-side*.8, rows[2]+side*.8, rows[3]]
        p.use("leaf", lambda q: .5*max(0, q[2])**1.5).add(points, [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)], tone, False, .45)
    tips = []
    for i in range(5):
        root = radial(i*1.9+.4)*rng.uniform(.05, .2)
        tip = root*1.7+Z*rng.uniform(.75, 1.1)
        sway = lambda q: .32*max(0, q[2])**1.5
        p.use("leaf", sway).rod(root-Z*.3, tip, .011, "8a9a45", 5)
        d = (tip-root).normalized()
        p.use("fur", sway).path([tip-d*.01, tip+d*.03, tip+d*.19, tip+d*.22], [.016, .037, .035, .012], "8a4f2c", 8)
        p.use("straw", sway).rod(tip+d*.21, tip+d*.33, .008, "c99a5a", 4, .002)
        tips.append(tip+d*.33)
    at = max(tips, key=lambda q: q.z)
    p.use("gloss", lambda q: .32*at.z**1.5)
    p.path([at+V((0, .02, .01)), at+V((0, -.05, .025)), at+V((0, -.24, .06))], [.017, .015, .007], "2f8fc0", 6)
    p.ball(at+V((0, .045, .015)), (.026, .02, .02), "2f8577", 8)
    for s in (-1, 1):
        for back in (0, 1):
            a = at+V((0, -.01-back*.035, .026))
            tip = a+V((s*.19, .05-back*.11, .035))
            p.use("glass", lambda q: .32*at.z**1.5+.3*abs(q[0]-at.x)).add([a, a.lerp(tip, .6)+V((0, .028, 0)), tip, a.lerp(tip, .6)-V((0, .028, 0))],
                                                                         [(0, 1, 2, 3)], "bfeaf2", False, 0)
    bake([p], .3, 32, .5, floor=False)


def pad(p, at, r, turn, tone):
    """A leaf with a notch and a curled, reddish rim."""
    n = 18
    rings = []
    for k, (q, z) in enumerate(((.0, .010), (.5, .012), (.88, .010), (1., .034))):
        rings.append([V(at)+radial(turn+.22+(2*pi-.44)*i/n)*r*q*(1+.03*sin(i*2.1))+Z*(z+.006*sin(i*1.3)*q) for i in range(n+1)])
    points = [c for ring in rings for c in ring]
    vein = [.10*((i % 3) == 0) for _ in rings for i in range(n+1)]
    base = mix(tone, "8cc050", np.array(vein)*2)
    base[-(n+1):] = mix(tone, "b5654a", .55)
    faces = [(k*(n+1)+i, k*(n+1)+i+1, (k+1)*(n+1)+i+1, (k+1)*(n+1)+i) for k in range(3) for i in range(n)]
    p.use("leaf").add(points, [f[::-1] for f in faces], [tuple(c) for c in base], True, 0)


def seerose():
    """Pads, one open blossom, one bud. The frog is a node of its own, he lives on few of them."""
    reseed(88)
    p = Clay("Seerose")
    pad(p, (0, 0, 0), .33, .4, "3f8a4a")
    pad(p, (-.36, .19, -.002), .19, 2.3, "5a9c48")
    pad(p, (.38, -.16, -.004), .22, -1.8, "4b9246")
    pad(p, (.1, .42, -.003), .13, 1.2, "6fac4c")
    heart = V((-.05, .10, .03))
    for ring, (count, length, lift, tone) in enumerate(((9, .17, .05, "f79ab8"), (8, .145, .095, "ffc3d2"), (6, .10, .13, "fff2ec"))):
        for a in angles(count):
            v = radial(a+ring*.35)
            w = v.cross(Z)*length*.26
            mid, tip = heart+v*length*.55+Z*lift*.42, heart+v*length+Z*lift
            shades = [tuple(mix(tone, "e0608c", t)) for t in (.5, .1, 0, .1, .25)]
            for flip in (False, True):
                f = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
                p.use("leaf").add([heart+v*.01, mid+w, tip, mid-w, mid-Z*.012], [q[::-1] for q in f] if flip else f, shades, True, 0)
    p.use("straw").ball(heart+Z*.05, (.034, .034, .036), "ffb52e", 8)
    p.use("leaf").path([(.24, .2, -.12), (.25, .2, .05), (.24, .19, .09)], [.012, .012, .012], "7a8f3a", 5)
    p.lathe((.24, .19, .085), [(.012, 0), (.038, .03), (.03, .07), (0, .105)], "ee86a8", 7)
    frog = Clay("Frosch", (.04, -.12, .015))
    x, y, z = frog.origin
    body = join(.03, ell((x, y+.03, z+.055), (.062, .075, .045), (.35, 0, 0)), ell((x, y-.035, z+.085), (.055, .048, .036)),
                *[ell((x+s*.031, y-.03, z+.118), .020) for s in (-1, 1)],
                *[ell((x+s*.066, y+.055, z+.032), (.026, .055, .030), (0, 0, s*.35)) for s in (-1, 1)])
    frog.clay(body, lambda q, n: mix(mix("5fae36", "8fd04a", n[:, 2]), "f4eeb0", (-.35*n[:, 2]-n[:, 1]*.7-(q[:, 2]-z-.075)*16)*1.4*(np.abs(q[:, 0]-x) < .05)), 620, .0085, "gloss", shade=.1)
    for s in (-1, 1):
        frog.use("skin").path([(x+s*.045, y-.02, z+.06), (x+s*.058, y-.055, z+.03), (x+s*.052, y-.075, z+.004)], [.014, .011, .012], "6fbb3c", 6)
        for k in (-1, 0, 1):
            frog.ball((x+s*.052+k*.013, y-.092, z+.003), (.006, .011, .004), "8fd04a", 6)
            frog.ball((x+s*.095+k*.014, y+.012, z+.004), (.006, .012, .004), "6fbb3c", 6)
        frog.use("gloss").ball((x+s*.034, y-.044, z+.121), .0165, "ffd34a", 12)
        frog.ball((x+s*.036, y-.0585, z+.122), (.0095, .004, .0072), "1b1226", 8)
        frog.use("glow").ball((x+s*.036+.003, y-.0625, z+.1255), .0024, "ffffff", 6)
    grin = [(x+t*.046, y-.083+.022*t*t, z+.074+.010*t*t) for t in np.linspace(-1, 1, 7)]
    frog.use("skin").path(grin, .0022, "2f5a24", 4)
    bake([p, frog], .2, 32, .6, floor=False, seen={"Seerose": ["Seerose"]})
