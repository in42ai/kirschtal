"""The specialists: a miner, a logger, two jam jellies, an aeronaut and the giant himself.

All share plum cloth, mustard scarves and amber eyes with Löffelfuß from thieves.py.
Limbs keep the pivots game/thieves.gd swings them by. Everything that lags behind
hangs below Koerper, because the four top nodes double as debris.
"""
from math import atan, cos, pi, sin

import numpy as np
from mathutils import Euler, Matrix, Vector as V

from forms import (Z, angles, curl, ease, rgb, OAK, HONEY, BRASS)
from clay import (Clay, bake, block, both, curve, cut, ell, half, hoop, join, mirrored, mix, noise, tube)
from thieves import (brow, fade, fingers, fixed, lashes, muscles, walker, CREAM, GOLD, HOOD, JAM, JAM_DEEP, LEATHER, LEATHER_LIT, SCARF, SCARF_DEEP,
                     SKIN, SKIN_LIT, SOLE, STEEL, TUNIC, TUNIC_DEEP)

UP = np.array([0, 0, 1.])
STALK, LEAF_LIT, LEAF_DEEP = "6b4423", "9cc84a", "4f8a2f"


# --- shared pieces ----------------------------------------------------------

def lit(low, top, base=.4, up=.4, seed=2, grain=.12, scale=13):
    """Warm where the sky reaches, deep below, never flat."""
    return lambda q, n: mix(low, top, base+up*n[:, 2]+grain*noise(q, scale, seed))


def aim(n, up=UP):
    """Rotation whose local -Y looks along n while local Z stays upright."""
    y = -np.array(n, float)/np.linalg.norm(n)
    x = np.cross(y, up)
    x /= np.linalg.norm(x)
    return Matrix(np.stack([x, y, np.cross(x, y)], 1).tolist()).to_quaternion()


def eye(p, c, r, look, open_, slope, skin, pupil=(.33, .5), iris=("ff8a12", "ffe25a"), h=.011, under=.8, cover="skin"):
    """Amber ball, slit pupil, two glints. open_: height of the heavy lid, slope: how angry."""
    c, look = np.array(c, float), np.array(look, float)
    look /= np.linalg.norm(look)
    rx, ry, rz = r
    ball = ell(c, r)
    side = "r" if c[0] > 0 else "l"
    p.bend().clay(ball, lambda q, n: mix(*iris, .5+(c[2]-q[:, 2])*.62/rz), 200, h, "glow", 0, 0)
    at = ball.on(c, [look])[0]
    turn = aim(ball.normal(at[None])[0])
    axes = np.array(turn.to_matrix())
    frame = (tuple(axes[:, 1]), ry*2/(rx+rz))
    p.bend(("pupil", at, 1), ("gaze", c, 1), frame=frame)
    p.clay(ell(at+axes[:, 1]*ry*.09, (rx*pupil[0], ry*.24, rz*pupil[1]), turn), "190b24", 80, h*.7, "gloss", 0, 0)
    for x, z, s in ((-.1, .2, .16), (.1, -.2, .08)):
        q = at+axes@np.array([x*rx, -ry*.12, z*rz])
        p.bend(("pupil", q, 1), ("gaze", c, .5), frame=frame)
        p.use("gloss").ball(q, (rx*s, ry*.12, rz*s*1.1), "ffffff", 8, turn, shade=0)
    shell = ell(c, (rx*1.16, ry*1.36, rz*1.15))
    lid = cut(shell, half(c+(0, 0, open_*rz), (-slope, -.12, 1)), h)
    p.bend((f"lid_{side}", c, 1), frame=frame)
    p.clay(lid, lit(*skin, .3, .6), 190, h, cover, .05)
    lashes(p, shell, c+(0, 0, open_*rz), slope, rx/.1)
    p.lids[f"lid_{side}"] = atan(slope)
    p.bend(("under", c, 1), frame=frame)
    lid = cut(ell(c, (rx*1.12, ry*1.24, rz*1.1)), half(c+(0, 0, -under*rz), (-slope*.3, .1, -1)), h)
    p.clay(lid, lit(*skin, .2, .5), 110, h, cover, .05)
    p.bend()


def cherry(p, c, r, lean=(.2, -.1), tone=(JAM_DEEP, "ff2f45"), stem=True, n=14):
    """Glossy, dimpled, with a leaf that knows it is pretty."""
    c = V(c)
    p.use("gloss")
    rings = [[c+V((0, 0, -r*.93))]]
    for t in np.linspace(-pi/2, pi/2, n//2+2)[1:-1]:
        z = sin(t)*.94-.2*max(0, sin(t))**6
        rings.append([c+V((cos(a)*cos(t)*r, sin(a)*cos(t)*r*(1-.04*cos(a)), z*r)) for a in angles(n)])
    rings.append([c+V((0, 0, r*.68))])
    points = [q for ring in rings for q in ring]
    first = len(p.points)
    p.strips(rings, tone[1], shade=0)
    p.colors[first*4:] = [v for q in points for v in (*mix(*tone, np.array(.62+.42*(q-c).z/r-.3*(q-c).y/r)), 1)]
    p.ball(c+V((-.4, -.72, .5))*r, (.17*r, .07*r, .13*r), "ffd9dc", 8, (.5, .5, 0), shade=0)
    if stem:
        top = c+V((lean[0], lean[1], 1.75))*r
        p.use("wood").path([c+V((0, 0, .66))*r, c+V((lean[0]*.2, lean[1]*.2, 1.15))*r, top], [.05*r, .045*r, .085*r], STALK, 5)
        foliage(p, c+V((lean[0]*.25, lean[1]*.25, 1.2))*r, V((-.95, -.35, .3))*r, r*.36)


def foliage(p, a, d, w, tone=(LEAF_DEEP, LEAF_LIT), wind=0.):
    """One folded leaf from a along d, thin but closed so any material can draw it."""
    a, d = V(a), V(d)
    side = d.cross(Z if abs(d.normalized().z) < .9 else V((0, 1, 0))).normalized()*w
    fold = side.cross(d).normalized()*w*.35
    m, e = a+d*.45, a+d*.8
    q = [a, m+side+fold, m, m-side+fold, e+side*.55+fold*.4, e, e-side*.55+fold*.4, a+d-fold*.6]
    top = [(0, 1, 2), (0, 2, 3), (1, 4, 5, 2), (2, 5, 6, 3), (4, 7, 5), (5, 7, 6)]
    dark, light = (tuple(mix(*tone, t)) for t in (.1, .95))
    paint = [dark, light, dark, light, light, dark, light, light]
    p.use("leaf", wind).add(q+[v-fold*.12 for v in q], top+[tuple(i+8 for i in reversed(f)) for f in top],
                            paint+[tuple(.8*v for v in c) for c in paint], False, 0, d.normalized())


def quilt(p, field, rays, paint, lift=.004, slot="cloth", closed=True, wind=0.):
    """Cloth laid on a field in rows of crisp squares. rays[row] = (origins, directions)."""
    grid = [field.on(o, d) for o, d in rays]
    points, colors, normals, faces = [], [], [], []
    for i in range(len(grid)-1):
        m = len(grid[i])
        for j in range(m if closed else m-1):
            k = (j+1) % m
            quad = np.array([grid[i][j], grid[i][k], grid[i+1][k], grid[i+1][j]])
            n = field.normal(quad)
            out = np.cross(quad[1]-quad[0], quad[2]-quad[0])@n[0] > 0
            faces.append(tuple(range(len(points), len(points)+4))[::1 if out else -1])
            points += [V(q) for q in quad+n*lift]
            normals += [tuple(v) for v in n]
            colors += [tuple(paint(i, j))]*4
    p.use(slot, wind).add(points, faces, colors, True, .12, normals=normals)
    return grid


def around(origin, n, z0, z1, rows):
    """Rays for quilt(): level rings around a vertical axis."""
    ring = [(cos(a), sin(a), 0) for a in angles(n)]
    return [((origin[0], origin[1], z), ring) for z in np.linspace(z0, z1, rows+1)]


def check(a, b, c, i, j):
    """Woven squares of two colours and their blend."""
    return rgb((a, b, c)[(i % 2)+(j % 2)])


def stitches(p, row, color=CREAM, r=.0065, every=1):
    for a, b in list(zip(row[::2], row[1::2]))[::every]:
        p.rod(a, b, r, color, 4)


def scarf(p, c, radius, thick, tail, tilt=.1):
    """Mustard muffler. tail: rows of x,y,z,width that flutter in the wind."""
    wrap = hoop(c, radius, thick, (tilt, 0, 0))
    wrap = wrap.shift(lambda q: thick[0]*(.1*np.sin(np.arctan2(q[:, 1]-c[1], q[:, 0])*5+q[:, 2]*3.1/thick[1])
                                          +.05*np.sin(q[:, 2]*5.7/thick[1]+np.arctan2(q[:, 1]-c[1], q[:, 0])*2)))
    p.clay(wrap, fade(SCARF, SCARF_DEEP, c[2]-thick[1], c[2]+thick[1]*.8), 480, thick[0]*.15, edge=.03)
    p.bend(*curl("scarf", [q[:3] for q in tail], 1., .2+radius[0]*.4))
    root = np.array(tail[0][:3])
    long = np.linalg.norm(np.array(tail[-1][:3])-root)
    give = lambda q: .75*min(1, np.linalg.norm(np.array(q)-root)/long)**1.5
    p.clay(tube(tail, 5, ((-.2, 1, .5), .28)).shift(lambda q: .006*np.sin(q[:, 0]*70)),
           fade(SCARF, SCARF_DEEP, tail[-1][2], tail[0][2]), 170, .013, edge=.08, wind=give)
    p.bend().clay(ell(tail[0][:3], (tail[0][3]*1.5,)*3), SCARF, 60, .013)


def teeth(p, seats, h=.008, joints=()):
    """seats: root, tip, width, colour."""
    for i, (a, b, wide, color) in enumerate(seats):
        a, b = np.array(a, float), np.array(b, float)
        way = [(*a, wide), (*(a+(b-a)*.5), wide*.84), (*b, wide*.22)]
        p.bend(*fixed(joints, a))
        p.clay(tube(way, 4, ((0, 1, 0), .62)), color, 56, h, "gold" if color == GOLD else "gloss", .02)
    p.bend()


# --- Grabowski the mole ------------------------------------------------------

PELT, PELT_LIT = "3b2148", "7f5a9c"
PAW, PAW_LIT, PAW_DEEP = "f08d92", "ffc9b4", "b34a72"
BONE, HORN = "fff1d2", "c9a27a"


def mole_shape():
    trunk = join(.16, ell((0, .07, .52), (.43, .4, .37)), ell((0, .02, .87), (.425, .385, .35)))
    return trunk.shift(lambda q: .012*np.sin(q[:, 2]*24+3*np.sin(np.arctan2(q[:, 1], q[:, 0])*3))*(q[:, 1] > -.2))


def mole_leg():
    side, x = -1, -.19
    p = Clay("BeinL", (x, 0, .412))
    walker(p, (x, .02, .27), (x, .02, .13), (x, -.14, .06), .8)
    p.clay(tube([(x*.9, .02, .4, .15), (x, .02, .22, .125), (x, .01, .13, .1)], 4), lit(PELT, PELT_LIT, .2), 150, .016, "fur")
    foot = join(.05, ell((x, -.02, .075), (.13, .17, .078)), ell((x, .09, .07), (.09, .09, .07)))
    toes = [(x+side*.09*t, -.15-.035*cos(t*1.3), .062) for t in (-1, 0, 1)]
    foot = both(join(.035, foot, *[ell(q, (.052, .075, .052)) for q in toes]), half((0, 0, .003), (0, 0, -1)), .01)
    p.clay(foot, lambda q, n: mix(PAW_DEEP, PAW_LIT, .4+.35*n[:, 2]+(q[:, 2]-.06)*3), 330, .012, "skin", .1)
    for a in toes:
        a = np.array(a)
        p.clay(tube([(*(a+(0, -.05, .02)), .027), (*(a+(0, -.105, .02)), .021), (*(a+(0, -.15, -.022)), .008)], 4), BONE, 60, .009, "gloss", 0)
    mirrored(p, "BeinR")


def shovel_paw(p, s):
    """A spade with a wrist. Palm outwards the way moles carry them."""
    elbow = ("elbow", (s*.46, -.09, .67), lambda q: ease((-.05-q[1])/.12))
    p.bend(elbow)
    p.clay(tube([(s*.33, .0, .74, .15), (s*.47, -.1, .665, .135), (s*.545, -.225, .645, .11)], 5), lit(PELT, PELT_LIT, .25), 210, .015, "fur")
    p.bend(("hand", (s*.55, -.24, .645), 1), elbow)
    p.clay(hoop((s*.553, -.245, .645), .1, .034, (pi/2+.1, 0, s*.45)), SCARF_DEEP, 130, .012, "leather")
    c = np.array([s*.585, -.36, .66])
    turn = (.12, s*-.1, s*.42)
    palm = ell(c, (.185, .085, .175), turn)
    axes = np.array(Euler(turn).to_matrix())
    seat = lambda x, y, z: c+axes@np.array([x, y, z])
    fan = [(a, .9+.16*cos(a*1.1)) for a in (-1.25, -.62, 0, .62, 1.25)]
    knuckle = [seat(sin(a)*.17*k, -.02, cos(a)*.16*k) for a, k in fan]
    pads = [tube([(*seat(sin(a)*.08, 0, cos(a)*.08), .062), (*q, .053)], 0) for (a, _), q in zip(fan, knuckle)]
    pad = ell(seat(0, -.06, -.015), (.1, .04, .085), turn)
    def flesh(q, n):
        local = (q-c)@axes
        warm = np.exp(-((local[:, 0]/.1)**2+((local[:, 2]+.01)/.09)**2))*(local[:, 1] < 0)
        return mix(mix(PAW_DEEP, PAW, .55+.45*n[:, 2]), PAW_LIT, warm*.8+.15*noise(q, 14, 3))
    p.clay(join(.03, palm, pad, *pads), flesh, 720, .012, "skin", .1)
    for i, ((a, k), q) in enumerate(zip(fan, knuckle)):
        out = axes@np.array([sin(a), 0, cos(a)])
        fore = axes@np.array([0, -1, 0])
        long = .215 if abs(a) < 1 else .16
        gold = s > 0 and i == 3
        broken = s < 0 and i == 1
        way = [(*(q+out*.01), .042), (*(q+out*long*.5+fore*.035), .035)]
        if not broken:
            way.append((*(q+out*long+fore*.012+fore*.06), .008))
        horn = lambda v, n, q=q, out=out, long=long: mix(HORN, BONE, .25+((v-q)@out)/long*1.1)
        p.clay(tube(way, 5, (tuple(fore), .62)), GOLD if gold else horn, 100, .009, "gold" if gold else "gloss", .03)


def mole_nose(parent):
    p = Clay("Nase", (0, -.34, .85), parent)
    snout = join(.05, tube([(0, -.22, .84, .225), (0, -.4, .81, .15), (0, -.54, .835, .095), (0, -.65, .885, .06)], 5),
                 ell((-.095, -.38, .765), (.105, .1, .08)), ell((.095, -.38, .765), (.105, .1, .08)))
    p.bend(("nose", (0, -.36, .82), lambda q: ease((-.36-q[1])/.22)))
    p.clay(snout, lambda q, n: mix(mix(PELT, PELT_LIT, .5+.4*n[:, 2]), "f2b7a8", (-q[:, 1]-.4)*4.5+.1*noise(q, 20, 1)), 460, .013, "fur", .05)
    nose = join(.035, ell((0, -.69, .925), (.074, .066, .062)), ell((-.045, -.67, .893), (.047, .048, .04)), ell((.045, -.67, .893), (.047, .048, .04)))
    for s in (-1, 1):
        nose = cut(nose, ell((s*.068, -.71, .886), (.026, .03, .019), (0, s*.5, 0)), .01)
    p.clay(nose, lambda q, n: mix("d13f6d", "ff9db0", .45+.5*n[:, 2]), 330, .01, "gloss", .06)
    p.bend()  # Two shovels of teeth, one chipped on a pipe.
    for s, long in ((-1, .115), (1, .085)):
        p.clay(both(block((s*.04, -.485, .7), (.066, .035, long*1.5), .014, (.12, s*-.05, 0)), half((0, 0, .7-long), (s*.25, 0, -1)), .008),
               "fff4d9", 90, .008, "gloss", .02)
    p.use("cloth")
    for s in (-1, 1):
        for j in (-1, 0, 1):
            a = np.array([s*.15, -.45, .785+j*.03])
            p.bend((f"mouth_{'r' if s > 0 else 'l'}", a, 1))
            p.path([a, a+(s*.17, -.03, .02+j*.05), a+(s*.31, .02, -.015+j*.1)], [.008, .0065, .003], BONE, 4)


def maulwurf():
    mole_leg()
    p = Clay("Koerper")
    trunk = mole_shape()

    def coat(q, n):
        belly = np.exp(-((q[:, 0]/.27)**2+((q[:, 2]-.5)/.27)**2))*(q[:, 1] < 0)
        return mix(mix(PELT, PELT_LIT, .28+.4*n[:, 2]+.16*noise(q, 15, 3)), "c79ac0", belly*.85)
    p.clay(trunk, coat, 1300, .017, "fur", .06)
    p.bend(("load", (0, .42, .33), lambda q: ease((q[1]-.4)/.1)))
    p.clay(tube([(0, .42, .33, .06), (.03, .54, .3, .042), (.08, .62, .36, .018)], 5), PAW, 80, .012, "skin")
    p.bend()

    # Leather harness with too many pockets.
    ring = trunk.on((0, .07, .43), [(cos(a), sin(a), .02*sin(a*2)) for a in angles(24)])
    p.clay(tube([(*q, .036) for q in np.vstack([ring, ring[:1]])], 0, ((0, 0, 1), 1.5)), LEATHER, 240, .014, "leather", .1)
    y = ring[:, 1].min()-.025
    p.clay(cut(block((0, y, .43), (.17, .045, .15), .02), block((0, y, .43), (.09, .2, .07), .01), .008), GOLD, 160, .009, "gold")
    for s in (-1, 1):
        lay = [trunk.on((0, .05, z), [(s*x, yy, 0)])[0] for x, yy, z in ((.13, -.3, .45), (.17, -.3, .58), (.26, -.26, .7))]
        p.clay(tube([(*(q+(0, -.008, 0)), .029) for q in lay], 5, ((0, 1, 0), .5)), LEATHER_LIT, 100, .012, "leather", .1)
        q = lay[1]
        p.use("gold").ball(q+(0, -.02, 0), (.026, .014, .026), GOLD, 8)
    pouch = trunk.on((0, .07, .42), [(.8, -.6, 0)])[0]
    p.clay(join(.03, block(pouch+(.02, -.015, -.03), (.15, .12, .17), .035, (0, 0, -.9)), ell(pouch+(.02, -.015, .055), (.085, .065, .04), (0, 0, -.9))),
           lit(LEATHER, LEATHER_LIT), 150, .013, "leather", .08)
    scarf(p, (0, .01, .7), (.4, .375), (.066, .052),
          [(.3, .3, .69, .045), (.42, .44, .62, .065), (.5, .54, .5, .075), (.6, .62, .42, .05)], .06)

    # Face: bottle-bottom goggles make small eyes enormous.
    band = trunk.on((0, .02, .985), [(cos(a), sin(a), 0) for a in angles(24)])
    p.clay(tube([(*q, .03) for q in np.vstack([band, band[:1]])], 0, ((0, 0, 1), 1.5)), LEATHER, 210, .014, "leather", .1)
    for s, big in ((-1, 1.08), (1, .96)):
        c = np.array([s*.172, -.35, .99])
        look = np.array([s*.24, -1, .04])
        turn = aim(look)
        hat = look/np.linalg.norm(look)
        p.clay(hoop(c+hat*.035, .15*big, (.027, .05), turn @ Euler((pi/2, 0, 0)).to_quaternion()), lit("b06a22", "ffcf6a", .45, .5), 380, .011, "gold", .08)
        eye(p, c+hat*.018, (.139*big, .07, .139*big), hat+(-s*.32, 0, .06), .3, s*.42, ("5a3a70", "9a72b8"), (.27, .36), under=.62)
        for a in angles(6):
            q = c+np.array(turn.to_matrix())@np.array([cos(a)*.15*big, -.084, sin(a)*.15*big])
            p.use("steel").ball(q, .013, "fff0c0", 6)

    # Helmet: hammered tin, a hole, and the tenant who lives behind it.
    rot = (.13, -.07, 0)
    o = np.array([0, .035, 1.09])
    dome = join(.05, ell(o+(0, .01, .0), (.425, .405, .315), rot), ell(o+(0, 0, .02), (.07, .42, .33), rot))
    dome = both(dome, half(o, (-.07, -.34, -1)), .012)
    hole = o+(-.255, -.19, .2)
    dents = lambda q: -.02*np.exp(-(((q-(.2, -.2, 1.3))/.09)**2).sum(1))-.017*np.exp(-(((q-(-.1, .3, 1.32))/.1)**2).sum(1))+.003*noise(q, 32, 5)
    p.clay(cut(dome.shift(dents), ell(hole, (.075,)*3), .014), lambda q, n: mix("b9730f", "ffc63c", .4+.5*n[:, 2]+.12*noise(q, 11, 4)), 760, .016, "enamel", .1)
    p.clay(ell(hole-(-.03, -.025, .03), (.085,)*3), "2a1420", 60, .016)
    lean = lambda x, y: -.07*x-.34*(y-.035)
    skirt = dome.on(o+(0, 0, .03), [(cos(a), sin(a), lean(cos(a), sin(a)+.035)) for a in angles(30)])
    out = (skirt-o)*(1, 1, 0)
    brim = skirt+out*(.12+.1*np.clip(-out[:, 1:2]/.4, 0, 1)**3)+np.outer(np.sin(np.arange(30)*1.9), UP)*.006
    brim = join(.03, tube([(*q, .034) for q in np.vstack([brim, brim[:1]])], 0, ((0, .3, 1), .6)),
                tube([(*q, .042) for q in np.vstack([skirt, skirt[:1]])], 0, ((0, .3, 1), .55)))
    p.clay(brim, lit("9c5a12", "ffd873", .4, .5), 520, .013, "gold", .06)
    worm = tube([(*(hole+(.05, .05, -.05)), .036), (*(hole+(-.05, -.05, .03)), .037), (*(hole+(-.1, -.075, .11)), .037), (*(hole+(-.075, -.12, .185)), .036), (*(hole+(-.05, -.16, .19)), .03)], 6)
    p.bend(*curl("ear_l", [hole+q for q in ((.0, .0, 0), (-.08, -.06, .07), (-.09, -.1, .15), (-.05, -.16, .22))]))
    p.clay(worm.shift(lambda q: .003*np.sin(q[:, 2]*150)), lit("c44a63", "ff9f97", .45, .5), 210, .009, "gloss", .04)
    for s in (-1, 1):
        q = hole+(-.066+s*.026, -.168, .222)
        p.use("gloss").ball(q, (.02, .017, .024), "ffffff", 8, shade=0)
        p.ball(q+(.002, -.014, .003), (.009, .006, .012), "190b24", 6, shade=0)
    p.bend()
    # A stolen birthday candle, stuck on with its own wax.
    c = np.array([.05, -.27, 1.375])
    p.clay(join(.03, ell(c+(0, 0, -.03), (.1, .085, .045)), tube([(*(c+(-.05, -.05, -.02)), .026), (*(c+(-.06, -.085, -.12)), .022)], 0),
                tube([(*(c+(.055, -.045, -.02)), .022), (*(c+(.065, -.075, -.08)), .019)], 0)), "fff3dc", 190, .011, "gloss", .04)
    p.use("gloss").lathe(c, [(.05, -.03), (.05, .13), (.03, .15)], CREAM, 10)
    for i in range(3):
        p.use("gloss").ring(c+(0, 0, .0+i*.048), .049, .011, JAM if i % 2 else "d2529a", 10, (.35, 0, 0), 5)
    glow = lambda q: .5*max(0, (q[2]-c[2]-.16)/.14)
    p.use("glow", glow).lathe(c+(0, 0, .145), [(.012, 0), (.046, .045), (.036, .1), (.004, .19)], "ff8a1c", 9, shade=0)
    p.use("glow", glow).ball(c+(0, -.022, .195), (.024, .03, .045), "fff2a0", 8, shade=0)

    # On his back: a pick bent out of a stolen fork.
    a, b = np.array([-.33, .43, .4]), np.array([.36, .47, 1.12])
    p.use("wood").rod(a, b, .036, OAK, 8, .03)
    d = (b-a)/np.linalg.norm(b-a)
    side = np.cross(d, (0, 1, 0))
    p.clay(tube([(*(b-side*.05), .05), (*(b+side*.05), .05)], 0), STEEL, 80, .012, "steel")
    for t in (-1, 0, 1):
        p.clay(tube([(*(b+side*.05), .024), (*(b+side*.17+d*t*.055-d*.01), .022), (*(b+side*.32+d*t*.06-d*.09), .008)], 5), STEEL, 90, .01, "steel")
    p.clay(tube([(*(b-side*.05), .045), (*(b-side*.18-d*.03), .035), (*(b-side*.31-d*.12), .008)], 5, ((0, 1, 0), .6)), STEEL, 90, .012, "steel")

    left = Clay("PfoteL", (-.36, 0, .72), p)
    shovel_paw(left, -1)
    shovel_paw(Clay("Werkzeug", (.389, -.05, .661)), 1)
    mole_nose(p)
    bake(Clay.parts, seen={"Koerper": ["Koerper"], "PfoteL": ["PfoteL"], "Werkzeug": ["Werkzeug"], "Nase": ["Nase", "Koerper"]})


# --- Astrid Axt the logger -----------------------------------------------------

BEARD, BEARD_LIT, BEARD_DEEP = "e0661a", "ffae4a", "8d3110"
PLAID, PLAID_DARK, PLAID_LIT = "8e3fc4", "46197a", "ff8f2e"
SHEEP, SHEEP_DEEP = "fff0cf", "cfa67c"


def curls(field, size, amount, seed=3):
    """Sheepskin: small bumps in every direction."""
    return field.shift(lambda q: amount*noise(q, 5.2/size, seed))


def logger_leg():
    side, x = -1, -.185
    p = Clay("BeinL", (x, 0, .488))
    walker(p, (x, 0, .36), (x, .02, .2), (x+side*.015, -.17, .09))
    p.clay(tube([(x, .01, .5, .15), (x+side*.008, .0, .36, .145), (x, .015, .27, .125)], 4)
           .shift(lambda q: .008*np.sin(q[:, 2]*70+q[:, 0]*20)), fade("4a56a0", "232a5c", .26, .5), 170, .015, edge=.09)
    p.use("cloth").box((x-.02, -.142, .38), (.1, .024, .1), "ffbe2e", (.08, 0, .2), .01)
    boot = join(.06, ell((x, .05, .12), (.128, .13, .12)), ell((x+side*.015, -.12, .105), (.13, .165, .1)),
                tube([(x, .03, .15, .112), (x, .02, .25, .118)], 0))
    boot = cut(boot, half((0, 0, .045), (0, 0, 1)), .012)
    p.clay(boot.shift(lambda q: .006*np.sin(q[:, 2]*85+q[:, 1]*25)*np.clip((q[:, 2]-.14)/.05, 0, 1)), lit("5b2c1c", "b56a35", .35, .4), 260, .013, "leather", .08)
    cap = both(boot.shift(lambda q: .012+0*q[:, 0]), half((x, -.19, .1), (0, 1, -.2)), .012)
    p.clay(cap, lit("7d8fa6", STEEL, .4, .6), 130, .013, "steel", .05)
    p.clay(curls(hoop((x, .02, .265), .118, (.044, .036)), .05, .01), lit(SHEEP_DEEP, SHEEP, .5, .45), 170, .015, "fur", .08)
    sole = both(join(.05, ell((x, .055, .03), (.14, .142, .06)), ell((x+side*.015, -.125, .03), (.146, .185, .06))),
                both(half((0, 0, .056), (0, 0, 1)), half((0, 0, .002), (0, 0, -1))), .01)
    p.clay(cut(sole, block((x, .0, .0), (.4, .06, .04), .01), .01), SOLE, 130, .013, "leather")
    for i in range(3):
        z = .16+i*.034
        q = boot.on((x, -.03, z), [(0, -1, .55)])[0]
        p.use("cloth").rod(q+(-.05, 0, 0), q+(.05, 0, .012), .009, SCARF, 5)
    mirrored(p, "BeinR")


def sleeve(p, s, points):
    arm = tube(points, 5).shift(lambda q: .008*np.sin(q[:, 0]*50+q[:, 2]*40))
    p.clay(arm, lambda q, n: mix(mix(PLAID_DARK, PLAID, .45+.45*n[:, 2]), PLAID_DARK,
                                 .85*(np.sin((q[:, 1]*.8+q[:, 2]*.75)*48) > .35)), 300, .013)


def beard(parent):
    p = Clay("Bart", (0, -.27, 1.17), parent)
    hinge = ("jaw", (0, -.05, 1.22), lambda q: ease((1.15-q[2])/.12))
    p.bend(*curl("tongue", [(0, -.45, .95), (0, -.47, .8), (0, -.48, .55)], .5, .5), hinge)
    locks = []
    for x, y, top, z, r in ((0, -.45, 1.12, .55, .15), (-.13, -.43, 1.13, .62, .13), (.13, -.43, 1.13, .6, .13),
                            (-.25, -.36, 1.18, .74, .115), (.25, -.36, 1.18, .72, .115), (-.33, -.24, 1.25, .88, .085), (.33, -.24, 1.25, .86, .085)):
        bend = .06*(1 if x > 0 else -1)
        locks.append(tube([(x*.8, y+.12, top, r*.95), (x*1.08, y+.0, (top+z)/2+.05, r), (x*.92, y-.015, z+.09, r*.62), (x*.8+bend, y-.05, z, r*.13)], 6))
    whole = join(.045, ell((0, -.33, 1.1), (.31, .16, .15)), *locks)
    whole = whole.shift(lambda q: .012*np.sin(np.arctan2(q[:, 0], .55+q[:, 1]*0)*46+3*np.sin(q[:, 2]*13)))
    p.clay(whole, lambda q, n: mix(mix(BEARD_DEEP, BEARD, (q[:, 2]-.5)*1.8+.35*n[:, 2]+.35), BEARD_LIT,
                                   np.clip(.35+.6*np.sin(q[:, 0]*52+4*np.sin(q[:, 2]*11)), 0, 1)*.55), 900, .014, "fur", .1)
    # Braided end with a stolen ribbon, shavings and a leaf that got caught.
    p.clay(hoop((-.012, -.463, .655), .075, .026, (.1, .05, 0)), SCARF, 100, .011)
    for x, y, z, a in ((-.2, -.51, .84, .4), (.16, -.565, .9, -.8), (.05, -.6, .78, 1.3)):
        p.use("wood").path([V((x, y, z))+V((cos(t+a)*.03, -abs(sin(t))*.012, sin(t+a)*.03)) for t in np.linspace(0, 4.4, 8)], .009, HONEY, 4)
    foliage(p, (.24, -.46, .82), (.09, -.09, .07), .038)
    # Moustache with handlebars.
    for s in (-1, 1):
        side = "r" if s > 0 else "l"
        p.bend((f"mouth_{side}", (s*.26, -.3, 1.17), lambda q, s=s: ease((s*q[0]-.22)/.1)), (f"mouth_{side}", (s*.04, -.2, 1.19), lambda q, s=s: ease((s*q[0]-.02)/.14)))
        tash = tube([(s*.015, -.475, 1.195, .06), (s*.13, -.49, 1.17, .078), (s*.27, -.45, 1.165, .055), (s*.37, -.42, 1.25, .032), (s*.35, -.425, 1.32, .014)], 7)
        p.clay(tash.shift(lambda q: .007*np.sin(q[:, 2]*70+q[:, 0]*30*np.sign(q[:, 0]))), lit(BEARD, "ffc268", .3, .6), 200, .012, "fur", .1)
    p.bend()
    for s, long in ((-1, .135), (1, .115)):  # Could fell a birch without the axe.
        p.clay(block((s*.041, -.522, 1.125-long/2), (.074, .036, long), .014, (.12, s*.05, 0)), "fff4d9", 70, .009, "gloss", .02)


def holzfaeller():
    logger_leg()
    p = Clay("Koerper")
    trunk = join(.12, ell((0, .02, .72), (.42, .33, .3)), ell((0, .02, .93), (.4, .31, .22)), ell((-.33, 0, .98), (.14, .14, .13)), ell((.33, 0, .98), (.14, .14, .13)))
    trunk = trunk.shift(lambda q: .008*np.sin(q[:, 2]*40+4*np.sin(np.arctan2(q[:, 1], q[:, 0])*2)))
    p.clay(both(trunk, half((0, 0, .5), (0, 0, -1))), PLAID_DARK, 140, .03)
    tone = lambda i, j: mix(PLAID_DARK, PLAID, np.array((.0, .5, 1.)[(i % 2)+(j % 2)]))*(1 if (i % 4) and (j % 6) else .75)
    quilt(p, trunk.shift(lambda q: .006+0*q[:, 0]), around((0, .02), 32, .62, 1.08, 8), lambda i, j: rgb(PLAID_LIT) if i in (1, 5) and j % 2 else tone(i, j))
    # Trousers up to the ribs, held by two stolen dressing-gown cords.
    pants = both(trunk.shift(lambda q: .022+.006*np.sin(np.arctan2(q[:, 1], q[:, 0])*11)), half((0, 0, .665), (0, 0, 1)), .015)
    p.clay(join(.04, pants, ell((0, .02, .5), (.36, .31, .13))), fade("4a56a0", "232a5c", .42, .7), 280, .017, edge=.09)
    ring = trunk.shift(lambda q: .03+0*q[:, 0]).on((0, .02, .645), [(cos(a), sin(a), 0) for a in angles(26)])
    p.clay(tube([(*q, .03) for q in np.vstack([ring, ring[:1]])], 0, ((0, 0, 1), 1.4)), LEATHER, 230, .013, "leather", .1)
    y = ring[:, 1].min()-.02
    p.clay(cut(block((0, y, .645), (.2, .045, .15), .03), block((0, y, .645), (.12, .2, .08), .02), .008), GOLD, 170, .009, "gold")
    for s in (-1, 1):
        lay = [trunk.on((0, .02, z), [(s*x, yy, 0)])[0] for x, yy, z in ((.15, -.3, .66), (.19, -.3, .8), (.24, -.27, .95), (.24, -.1, 1.07))]
        p.clay(tube([(*(q+(0, -.012, 0)), .034) for q in lay], 5, ((0, 1, .3), .5)), SCARF, 130, .013, edge=.08)
    # A whetstone, and the tape measure nobody has ever seen him use.
    q = trunk.on((0, .02, .6), [(-.35, -.2, 0)])[0]
    p.clay(block(q+(-.03, -.03, -.03), (.1, .08, .19), .02, (.1, .2, -.9)), lit("77809c", "c3cbdb"), 90, .013, "stone")
    p.use("gold").lathe(q+(.17, -.115, -.03), [(.0, 0), (.062, .003), (.062, .045), (.0, .05)], GOLD, 14, (pi/2, 0, -.5))

    # Head: broad, low brow, bulbous nose.
    skull = join(.07, ell((0, .02, 1.32), (.355, .32, .27)), ell((0, -.24, 1.41), (.23, .11, .075)), ell((-.17, -.24, 1.24), (.11, .1, .09)), ell((.17, -.24, 1.24), (.11, .1, .09)))
    p.clay(skull, lit(SKIN, SKIN_LIT, .25, .45), 320, .015, "skin", .04)
    p.clay(join(.03, ell((0, -.42, 1.275), (.1, .105, .088)), ell((-.065, -.385, 1.25), (.055, .06, .05)), ell((.065, -.385, 1.25), (.055, .06, .05))),
           lambda q, n: mix("7b3b8e", "e07fae", .35+.45*n[:, 2]+(-.4-q[:, 1])*4), 260, .011, "skin", .05)
    for s, big in ((-1, .94), (1, 1.1)):
        eye(p, (s*.148, -.3, 1.375), (.088*big, .06, .09*big), (s*-.12, -1, -.05), .12, s*.38, ("2c1740", "7a4aa8"))
        bush = tube([(s*.035, -.4, 1.43, .045), (s*.15, -.41, 1.475+.02*big, .056), (s*.27, -.35, 1.5, .04), (s*.35, -.3, 1.545, .012)], 6)
        brow(p, s, (s*.17, 0, 1.48)).clay(bush.shift(lambda q: .008*np.sin(q[:, 0]*90+q[:, 2]*40)), lit(BEARD, BEARD_LIT, .35, .5), 170, .011, "fur", .1)
        p.bend(*curl("ear_r" if s > 0 else "ear_l", [(s*.34, .02, 1.3), (s*.46, .04, 1.33), (s*.62, .1, 1.42)], reach=.3))
        ear = cut(tube([(s*.33, .02, 1.3, .08), (s*.46, .04, 1.33, .088), (s*.62, .1, 1.42, .012)], 6, ((0, 1, .1), .42)),
                  tube([(s*.39, -.05, 1.3, .04), (s*.47, -.035, 1.335, .054), (s*.58, .05, 1.4, .02)], 5, ((0, 1, .1), .5)), .02)
        p.clay(ear, lit(SKIN_LIT, "c868b4", .3, .4), 190, .012, "skin", .04)

    p.bend()
    # Trapper hat: plum felt, sheepskin, and a family that lost its tree.
    crown = join(.06, ell((0, .05, 1.56), (.34, .33, .23)), ell((.02, .06, 1.72), (.26, .25, .1)))
    p.clay(both(crown.shift(lambda q: .012*np.sin(np.arctan2(q[:, 1], q[:, 0])*7)), half((0, 0, 1.5), (0, 0, -1)), .02), fade(HOOD, TUNIC_DEEP, 1.45, 1.8), 280, .018)
    roll = hoop((0, .04, 1.545), (.36, .345), (.075, .088), (.1, .03, 0))
    p.clay(curls(roll, .055, .016), lit(SHEEP_DEEP, SHEEP, .5, .45), 420, .016, "fur", .1)
    p.clay(curls(both(ell((0, -.33, 1.63), (.2, .07, .13), (.2, 0, 0)), half((0, 0, 1.5), (0, 0, -1)), .02), .055, .012), lit(SHEEP_DEEP, SHEEP, .55, .45), 220, .015, "fur", .1)
    p.use("gold").ball((0, -.41, 1.63), (.05, .02, .05), GOLD, 10)
    for s in (-1, 1):  # Ear flaps stick out like propellers.
        flap = tube([(s*.33, .03, 1.5, .09), (s*.47, .03, 1.49, .1), (s*.6, .06, 1.43+.05*s, .07)], 5, ((0, .3, 1), .45))
        p.bend(("load", (s*.34, .03, 1.5), lambda q, s=s: ease((s*q[0]-.33)/.15)))
        p.clay(curls(flap, .05, .011), lit(SHEEP_DEEP, SHEEP, .5, .45), 190, .015, "fur", .1)
        p.use("cloth").path([(s*.62, .05, 1.42+.05*s), (s*.67, .02, 1.33), (s*.65, .0, 1.24)], .012, SCARF, 5)
        p.ball((s*.65, .0, 1.22), .035, SCARF, 8)
    p.bend()
    rng = np.random.default_rng(4)
    nest = np.array([.05, .06, 1.8])
    p.clay(cut(ell(nest, (.21, .2, .1)), ell(nest+(0, 0, .09), (.145, .14, .09)), .02), lit("5a3820", "a87842"), 200, .016, "straw", .1)
    for i in range(34):
        a, r, t = rng.uniform(0, 6.28), rng.uniform(.13, .2), rng.uniform(-.5, .5)
        c = nest+(cos(a)*r, sin(a)*r, rng.uniform(-.05, .07))
        d = np.array([-sin(a+t), cos(a+t), rng.uniform(-.25, .35)])*rng.uniform(.08, .13)
        p.use("straw").rod(c-d, c+d, .009, ("8a5a2e", "d9a457", "f0c67c")[i % 3], 4, .005)
    p.use("gloss").ball(nest+(-.075, .04, .05), (.05, .05, .065), "a8dcd8", 10)
    bird(p, nest+(.04, -.02, .02))

    tail = Clay("Schweif", (0, .36, 1.5), p)  # Beaver tail. Nobody has dared to ask.
    plate = tube([(0, .34, 1.52, .07), (.01, .46, 1.38, .1), (.015, .53, 1.16, .135), (.02, .56, .98, .1), (.02, .57, .91, .04)], 6, ((0, 1, .35), .3))
    grid = lambda q: np.maximum(np.sin(q[:, 0]*52+q[:, 2]*40), np.sin(q[:, 0]*52-q[:, 2]*40))
    tail.clay(plate.shift(lambda q: .005*grid(q)), lambda q, n: mix("4a2a26", "a8683f", .3+.3*n[:, 2]+.28*grid(q)), 380, .013, "leather", .1)

    # Left mitten, thumb hooked in the braces.
    p.bend(("shoulder", (-.33, 0, .98), .3))
    sleeve(p, -1, [(-.32, 0, .98, .13), (-.5, -.04, .86, .115), (-.56, -.16, .76, .1), (-.52, -.25, .74, .09)])
    p.clay(curls(hoop((-.505, -.265, .742), .1, .034, (pi/2-.1, 0, -.35)), .05, .008), lit(SHEEP_DEEP, SHEEP, .5, .45), 170, .013, "fur", .1)
    p.clay(fingers((-.47, -.36, .755), [[(-.05, -.02, .05, .046), (-.02, -.09, .055, .046), (.045, -.09, .045, .04)],
                                           [(-.05, -.02, -.01, .047), (-.02, -.095, -.005, .047), (.05, -.095, -.005, .041)],
                                           [(-.045, -.02, -.065, .044), (-.02, -.085, -.06, .044), (.04, -.085, -.055, .038)],
                                           [(.04, .01, .06, .044), (.07, -.03, .11, .04), (.075, -.05, .15, .032)]]),
           lit(SKIN, SKIN_LIT, .3, .5), 300, .012, "skin", .05)
    p.bend()
    axe()
    beard(p)
    bake(Clay.parts, seen={"Koerper": ["Koerper"], "Werkzeug": ["Werkzeug"], "Bart": ["Bart", "Koerper"], "Schweif": ["Schweif", "Koerper"]})


def bird(parent, c):
    """The evicted tenant. Has opinions."""
    p = Clay("Vogel", tuple(c), parent)
    c = np.array(c)
    ball = join(.04, ell(c+(0, 0, .09), (.1, .105, .1)), ell(c+(0, -.02, .19), (.082, .08, .075)))
    p.clay(ball, lambda q, n: mix(mix("2f7fc4", "7fd0ff", .5+.5*n[:, 2]), "fff3a8", np.clip((-(q[:, 1]-c[1])-.035)*22, 0, 1)*(q[:, 2] < c[2]+.2)), 300, .011, "fur", .04)
    p.use("gloss").rod(c+(0, -.085, .19), c+(0, -.15, .18), .022, "ff9f1f", 6, .003)
    for s in (-1, 1):
        p.ball(c+(s*.04, -.075, .215), (.021, .015, .024), "ffffff", 8, shade=0)
        p.ball(c+(s*.036, -.088, .215), (.01, .007, .014), "190b24", 6, shade=0)
        p.use("cloth").rod(c+(s*.012, -.095, .232), c+(s*.068, -.08, .258), .008, "173a63", 4)
        p.bend((f"ear_{'r' if s > 0 else 'l'}", c+(s*.085, -.02, .13), 1))
        p.use("fur").leaf(c+(s*.085, -.02, .13), c+(s*.13, .09, .08), .035, "1f5f9e")
    p.bend()
    for t in (-.25, 0, .3):
        p.use("fur").rod(c+(0, 0, .255), c+(t*.1, .04, .32-.03*abs(t)), .011, "7fd0ff", 4, .003)
    p.leaf(c+(0, .08, .1), c+(.02, .21, .15), .03, "1f5f9e")


def axe():
    p = Clay("Werkzeug", (.36, 0, .945))
    elbow = ("elbow", (.52, -.06, .85), lambda q: ease((-.02-q[1])/.12))
    p.bend(elbow)
    sleeve(p, 1, [(.32, 0, .98, .13), (.49, -.04, .87, .115), (.55, -.15, .78, .1), (.55, -.24, .755, .09)])
    p.bend(("hand", (.55, -.25, .753), 1), elbow)
    p.clay(curls(hoop((.55, -.25, .752), .1, .034, (pi/2, 0, 0)), .05, .008), lit(SHEEP_DEEP, SHEEP, .5, .45), 170, .013, "fur", .1)
    x, y = .55, -.35
    p.clay(fingers((x, y+.02, .755), [[(.055, -.02, .055, .045), (.05, -.1, .058, .043), (-.015, -.12, .058, .038)],
                                         [(.06, -.02, -.005, .046), (.055, -.105, -.005, .044), (-.018, -.128, -.005, .04)],
                                         [(.055, -.02, -.065, .044), (.05, -.098, -.065, .042), (-.015, -.115, -.065, .037)],
                                         [(-.058, 0, .04, .044), (-.066, -.075, .075, .04), (-.025, -.12, .108, .033)]]),
           lit(SKIN, SKIN_LIT, .3, .5), 300, .012, "skin", .05)
    shaft = tube([(x-.01, y+.02, .3, .062), (x, y+.012, .38, .044), (x+.008, y, .65, .042), (x-.004, y-.012, 1.0, .042), (x, y, 1.38, .046), (x, y, 1.47, .05)], 5)
    p.clay(shaft, lambda q, n: mix("9c5a2a", "eeb066", .45+.35*n[:, 2]+.35*np.sin(q[:, 0]*60+q[:, 2]*7)), 260, .012, "wood", .1)
    for i in range(4):
        p.use("leather").ring((x+.006, y, .53+i*.036), .046, .013, LEATHER if i % 2 else LEATHER_LIT, 10, (.2, 0, 0), 5)
    # A head forged for trees far bigger than any in this valley.
    turn = Euler((.0, .0, .5)).to_matrix()
    o = np.array([x, y, 1.27])
    m = np.array(turn)
    at = lambda a, b, c: o+m@np.array([a, b, c])
    edge = both(ell(at(0, .02, 0), (.13, .53, .56), Euler((0, 0, .5))), half(at(0, -.06, 0), m@np.array([0, 1., 0])), .01)
    for s in (-1, 1):
        edge = cut(edge, ell(at(0, -.02, s*.46), (.3, .4, .31), Euler((0, 0, .5))), .03)
    wedge = Euler((0, 0, .5))
    head = join(.03, both(edge, join(0, tube([(*at(0, -.02, 0), .1), (*at(0, -.3, 0), .05), (*at(0, -.53, 0), .012)], 0, (tuple(m@np.array([0, 0, 1.])), 9.))), .012),
                block(at(0, .04, 0), (.15, .32, .2), .03, wedge))
    head = cut(head, ell(at(0, -.52, .15), (.06, .035, .03), wedge), .01)
    bite = lambda q: ((q-o)@m)[:, 1]
    p.clay(head, lambda q, n: mix(mix("454a72", "8b97b8", .45+.5*n[:, 2]), "f4fbff", np.clip((-bite(q)-.38)*18, 0, 1)), 420, .012, "steel", .1)
    p.clay(block(at(0, .225, 0), (.17, .07, .22), .025, wedge), lit("454a72", "8b97b8", .5, .5), 80, .013, "steel")
    p.use("wood").rod((x, y, 1.45), (x+.01, y, 1.49), .05, HONEY, 8, .042)
    # Painted cherry with a cross: another one down.
    side = at(.082, .04, .0)
    for i in range(4):
        q = side+m@np.array([0, -.075+i*.045, .0])
        p.use("cloth").rod(q+(0, 0, -.05), q+(0, 0, .05), .009, SCARF, 4)
    q = side+m@np.array([.004, 0, 0])
    p.rod(q+m@np.array([0, -.1, -.05]), q+m@np.array([0, .085, .05]), .009, SCARF, 4)


# --- Schlabber the jam jelly and its droplets -----------------------------------

BLACKCURRANT = ("38094f", "931a86", "ff6cc4")   # core, body, thin edge
RASPBERRY = ("7a0a3c", "e02a6e", "ffa0bd")


def jelly(field, tones):
    """Dark heart, bright rims: light leaves through the thin places and on the far side."""
    core, flesh, thin = tones

    def paint(q, n):
        z = q[:, 2]/field.hi[2]
        c = mix(flesh, thin, .75*np.clip(1-z*2.3, 0, 1)**1.2+.35*np.clip((z-.7)*3, 0, 1)+.12*noise(q, 6, 2)-.05)
        c = mix(c, core, .8*np.exp(-((z-.45)/.2)**2)*(.6+.4*noise(q, 3.1, 8)))
        return mix(c, thin, .3*np.clip(n[:, 1]*.6-n[:, 0]*.4, 0, 1))
    return paint


def sunk(p, field, tones, o, d, size, outline, paint, roll=0., n=18):
    """Something floating just below the skin. The patch follows the jelly and borrows its normals,
    so highlights run across it. outline(a) and paint(k, a) get the angle, k grows from middle to edge."""
    d = np.array(d, float)/np.linalg.norm(d)
    x = np.cross(UP, d)
    x /= np.linalg.norm(x)
    up = np.cross(d, x)
    far = np.linalg.norm(field.on(o, [d])[0]-o)
    points, colors, faces = [], [], []
    for i, k in enumerate((.02, .35, .62, .8, .9, 1.)):
        for a in angles(n):
            q = size*outline(a)*k
            u, v = cos(a+roll)*q, sin(a+roll)*q
            points.append(np.array(o)+d*far+x*u+up*v-np.array(o))
            veil = .3 if i < 4 else (.75 if i == 4 else 1)
            colors.append(mix(mix(paint(k, a), tones[1], np.array(veil)), tones[0], np.array(.55*(i == 4))))
        if i:
            m = (i-1)*n
            faces += [(m+j, m+(j+1) % n, m+n+(j+1) % n, m+n+j) for j in range(n)]
    faces.append(tuple(range(n)))
    q = field.on(o, points)
    normal = field.normal(q)
    a, b, c = (q[faces[0][i]] for i in (0, 1, 2))
    if np.cross(b-a, c-a)@normal[0] < 0:
        faces = [tuple(reversed(f)) for f in faces]
    p.use("glass").add([V(v) for v in q+normal*.004], faces, [tuple(c) for c in colors], True, 0, normals=[tuple(v) for v in normal])


def sunk_cherry(p, field, tones, o, d, size, roll=0.):
    def paint(k, a):
        glint = np.exp(-((k*cos(a)+.35)**2+(k*sin(a)-.4)**2)/.05)
        return mix(mix("7a0420", "ff3448", np.array(.62+.45*k*sin(a))), "ffe3e3", np.array(glint))
    sunk(p, field, tones, o, d, size, lambda a: 1-.14*np.exp(-((a-pi/2)/.35)**2), paint, roll)


def sunk_lemon(p, field, tones, o, d, size, roll=0.):
    sunk(p, field, tones, o, d, size, lambda a: 1,
         lambda k, a: rgb("fff6cf" if k < .1 or abs(sin(a*4.5)) < .3 or k == .8 else ("ffb51f" if k > .8 else "ffdc4a")), roll, 36)


def sunk_spoon(p, field, tones, o, d, size, roll=0.):
    sunk(p, field, tones, o, d, size, lambda a: max(.16/max(.16, abs(sin(a))) if cos(a) > 0 else 0, .42*(1+.35*cos(a)**2) if cos(a) < .3 else 0, .16),
         lambda k, a: mix("8c9fc0", "ffffff", np.array(.5+.5*sin(a*2+1))), roll, 28)


def blob_foot(s, tones):
    """The puddle each half slides along on."""
    x = -.245*s
    p = Clay("BeinL", (x, 0, .331*s))
    pool = join(.09*s, ell((x-.03*s, -.05*s, .1*s), (.27*s, .3*s, .125*s)), ell((x-.17*s, -.22*s, .06*s), (.13*s, .13*s, .07*s)),
                ell((x+.06*s, -.31*s, .055*s), (.1*s, .1*s, .062*s)), ell((x-.2*s, .14*s, .06*s), (.14*s, .15*s, .07*s)))
    pool = both(pool, half((0, 0, .002), (0, 0, -1)), .01*s)
    p.clay(pool, lambda q, n: mix(tones[1], tones[2], .75-q[:, 2]/s*4+.3*n[:, 2]), 420 if s == 1 else 240, .022*s, "glass", .05, 0)
    p.use("gloss").ball((x-.2*s, -.23*s, .118*s), (.035*s, .03*s, .012*s), "ffe3ef", 8, shade=0)
    mirrored(p, "BeinR")


def blob_arm(p, s, side, tones):
    c = np.array([side*.5*s, -.27*s, .45*s])
    p.bend(("hand", c+np.array([side*.05, -.15, .04])*s, lambda q: ease((c[1]/s-.13-q[1]/s)/.1)),
           ("elbow", (side*.42*s, -.16*s, .5*s), lambda q: ease((side*q[0]/s-.4)/.12)))
    arm = join(.05*s, tube([(side*.4*s, -.12*s, .5*s, .16*s), (*c, .125*s), (*(c+np.array([side*.05, -.14, .04])*s), .115*s)], 5),
               *[tube([(*(c+np.array([side*.05+x, -.17, .06])*s), .056*s), (*(c+np.array([side*.05+x*1.7, -.25, z])*s), .043*s)], 0)
                 for x, z in ((-.07, .12), (.0, .15), (.075, .11))])
    p.clay(arm, lambda q, n: mix(mix(tones[1], tones[2], .1+.6*np.clip(n[:, 2], 0, 1)+(-.2*s-q[:, 1])*1.2/s), tones[0], .35*np.clip(-n[:, 2], 0, 1)), 330 if s == 1 else 200, .02*s, "glass", .06, 0)
    p.bend()


def schleim():
    tones = BLACKCURRANT
    blob_foot(1, tones)
    p = Clay("Koerper")
    dome = join(.16, ell((0, 0, .36), (.59, .545, .33)), ell((-.02, .02, .68), (.455, .42, .34)), ell((.02, .03, .92), (.29, .27, .2)))

    def flutes(q):
        a = np.arctan2(q[:, 1], q[:, 0])
        front = np.clip(1+q[:, 1]/.3, 0, 1)
        return (.036*np.sin(a*9+.5*np.sin(q[:, 2]*3))*np.exp(-((q[:, 2]-.4)/.24)**2)*front+.016*noise(q, 5, 4))
    dome = both(dome.shift(flutes), half((0, 0, .07), (0, 0, -1)), .04)
    mouth_line = [(-.36, .5, .012), (-.29, .425, .05), (-.15, .36, .08), (.02, .345, .092), (.2, .375, .082), (.325, .46, .05), (.38, .56, .012)]
    line = curve(mouth_line, 6)
    at = dome.on((0, 0, .45), [(x, -.52, z-.45) for x, z, _ in line])
    maw = tube([(*q, r) for q, r in zip(at, line[:, 2])], 0)

    for a, top, end, thick in ((-2.5, .72, .42, .05), (.75, .75, .34, .055), (2.25, .74, .46, .05), (-.3, .72, .5, .045)):
        run = [dome.on((0, 0, z), [(cos(a), sin(a), 0)])[0] for z in np.linspace(top, end, 5)]
        dome = join(.06, dome, tube([(*q, thick*(.45+.6*k/4)) for k, q in enumerate(run)], 4))
    joints = muscles(line, (), (0, -.05, .55), 1.5)
    p.bend(*joints)
    p.clay(cut(dome, maw, .03), jelly(dome, tones), 2300, .0175, "glass", .04, 0)
    inner = dome.shift(lambda q: -.05+0*q[:, 0])
    p.clay(both(inner, tube([(*q, r+.03) for q, r in zip(at, line[:, 2])], 0)), "2c0420", 170, .017, "gloss")
    # Teeth of sugar lumps, one of them gone, one dipped in gold.
    for t, wide, long, up in ((.16, .06, .05, 1), (.29, .078, .075, 1), (.425, .084, .085, 1), (.57, .084, .08, 1), (.84, .062, .055, 1), (.35, .07, .055, -1), (.68, .075, .065, -1)):
        j = int(t*(len(line)-1))
        q, r = at[j], line[j, 2]
        flank = at[min(j+2, len(at)-1)]-at[j-1]
        roll = -np.arctan2(flank[2], flank[0])
        gold = t == .57
        c = q+np.array([sin(roll)*-0, .012, up*(r*.88-long*.35)])
        p.bend(*fixed(joints, q+(0, 0, .04*up)))
        p.clay(block(c, (wide, .07, long*1.5), .012, (0, roll+.06*(-1)**j, np.arctan2(flank[1], flank[0]))), GOLD if gold else lit("e8cdc0", "fffdf8", .6, .4, 5, .16, 60),
               90, .01, "gold" if gold else "plaster", .02)
    tongue = tube([(.08, at[20][1]+.06, .345, .06), (.1, -.56, .32, .062), (.125, -.64, .26, .058), (.135, -.645, .17, .042)], 6, ((0, 1, .5), .55))
    p.bend(*curl("tongue", [(.08, -.48, .345), (.1, -.57, .32), (.125, -.64, .26), (.135, -.645, .14)]), ("jaw", (0, -.05, .55), 1))
    p.clay(tongue, lit("c21d5c", "ff86a8", .5, .5), 170, .013, "gloss", .06)
    p.bend(*joints)
    # Swallowed today.
    for d, z, size, roll in (((-.42, .3), .5, .125, .3), ((.4, .32), .66, .11, -.4), ((.05, .5), .36, .14, .1), ((.5, -.2), .3, .1, .5),
                             ((-.45, -.28), .3, .085, -.3), ((-.12, .45), .82, .09, .6), ((.17, -.3), .92, .068, .2), ((-.27, -.42), .22, .075, .4), ((.4, -.36), .56, .06, -.3)):
        sunk_cherry(p, dome, tones, (0, 0, z), (*d, 0), size, roll)
    sunk_lemon(p, dome, tones, (0, 0, .62), (-.03, .5, 0), .15)
    sunk_lemon(p, dome, tones, (0, 0, .57), (.5, .02, 0), .1)
    sunk_lemon(p, dome, tones, (0, 0, .86), (-.03, -.3, .12), .085, .3)
    sunk_spoon(p, dome, tones, (0, 0, .62), (-.5, .06, 0), .2, 1.1)
    # Painted window reflections sell the gloss even in the shade.
    quilt(p, dome, [((0, 0, .88), [(-.36+.05*j+.02*k, -.17, .1-.05*k) for j in range(3)]) for k in range(3)], lambda i, j: rgb("ffd3ee"), .006, "gloss", False)
    for c, r in (((-.5, -.2, .56), .03), ((.4, -.33, .3), .035), ((.47, .12, .8), .02), ((-.12, .43, .52), .035)):
        q = dome.on((0, 0, c[2]), [(c[0], c[1], 0)])[0]
        p.use("gloss").ball(q, r, "ff9ccb", 8, shade=.4)
    p.bend()
    blob_arm(p, 1, -1, tones)

    # Eyes drift: one is bigger, both are certain they will outlive you.
    e = Clay("Augen", (0, -.3, .72), p)
    for side, big, dz in ((-1, 1.22, .03), (1, .92, -.02)):
        c = np.array([side*.185, -.365, .755+dz])
        eye(e, c, (.128*big, .088, .135*big), (side*-.18, -1, -.04), .22 if side < 0 else .02, side*.5, ("7a0f4e", "ff6fb4"), (.3, .48), h=.012, under=.6, cover="gloss")
        roll = tube([(side*.05, -.475, .87+dz, .03), (side*.18, -.47, .925+dz, .045), (side*.34, -.375, .985+dz*3, .02)], 6)
        brow(e, side, (side*.19, 0, .93+dz), -.1).clay(roll, lit(tones[0], tones[1], .4, .6), 130, .013, "gloss", .06)

    # On top: the lid it escaped through, a cherry, and the spoon of the last brave guest.
    h = Clay("Haube", (0, .03, .98), p)
    tilt = Euler((-.1, .24, 0)).to_matrix()
    seat = V((-.045, .04, 1.075))
    n = 32
    radii = [(-.05, .29), (-.02, .3), (.01, .27), (.05, .225), (.07, .165), (.082, .09), (.084, .0)]
    put = lambda r, t, z: seat+tilt@V((r*cos(t), r*sin(t), z))
    points, faces, colors = [], [], []
    for i, ((z0, r0), (z1, r1)) in enumerate(zip(radii, radii[1:])):
        for j in range(n):
            a, b = j*2*pi/n, (j+1)*2*pi/n
            wave = lambda t, r: r*(1+(.07*sin(t*8) if r > .26 else 0))
            faces.append(tuple(range(len(points), len(points)+4)))
            points += [put(wave(a, r0), a, z0), put(wave(b, r0), b, z0), put(wave(b, r1), b, z1), put(wave(a, r1), a, z1)]
            colors += [rgb((SCARF, "ffdf8c", CREAM)[(i % 2)+(j//2 % 2)])]*4
    h.use("cloth").add(points, faces, colors, False)
    cherry(h, put(-.05, 0, .19), .125, (.5, -.2))
    grip = put(.12, .3, .02)
    spoon = tube([(*grip, .032), (*(grip+V((.06, .02, .17))), .028), (*(grip+V((.13, .04, .34))), .03), (*(grip+V((.155, .045, .41))), .045), (*(grip+V((.165, .05, .45))), .03)], 5, ((.3, 1, 0), .55))
    h.clay(spoon, STEEL, 170, .011, "steel", .05)
    dribble = join(.03, ell(grip+V((0, 0, .0)), (.06, .06, .03)), tube([(*(grip+V((.02, -.025, .1))), .02), (*(grip+V((.015, -.025, .02))), .026)], 0))
    h.clay(dribble, tones[2], 80, .012, "glass", 0, 0)

    blob_arm(Clay("Werkzeug", (.378, -.22, .49)), 1, 1, tones)
    bake(Clay.parts, strength=.45, seen={"Koerper": ["Koerper"], "Werkzeug": ["Werkzeug"], "Augen": ["Augen"], "Haube": ["Haube", "Koerper"]})


def tropf():
    """A fresh drop: all eyes, no plan."""
    s, tones = .6, RASPBERRY
    blob_foot(s, tones)
    p = Clay("Koerper")
    drop = join(.09, ell((0, 0, .23), (.35, .33, .19)), ell((0, .005, .36), (.285, .27, .22)))
    drop = both(drop.shift(lambda q: .01*noise(q, 8, 4)), half((0, 0, .045), (0, 0, -1)), .03)
    line = curve([(-.17, .25, .01), (-.11, .195, .032), (-.02, .175, .045), (.08, .19, .042), (.14, .23, .026), (.165, .27, .008)], 6)
    at = drop.on((0, 0, .22), [(x, -.3, z-.22) for x, z, _ in line])
    maw = tube([(*q, r) for q, r in zip(at, line[:, 2])], 0)
    joints = muscles(line, (), (0, -.02, .32), .9)
    p.bend(*joints)
    p.clay(cut(drop, maw, .015), jelly(drop, tones), 1500, .013, "glass", .04, 0)
    for d, z, size, roll in (((.06, .5), .27, .1, .2), ((-.5, .15), .22, .062, -.5), ((.5, .05), .3, .055, .4), ((-.4, -.3), .14, .045, 0), ((.02, -.3), .49, .042, .2), ((.26, -.24), .16, .035, 0)):
        sunk_cherry(p, drop, tones, (0, 0, z), (*d, 0), size, roll)
    p.clay(both(drop.shift(lambda q: -.03+0*q[:, 0]), tube([(*q, r+.02) for q, r in zip(at, line[:, 2])], 0)), "4d0626", 90, .011, "gloss")
    p.clay(block(at[10]+(0, .004, .024), (.05, .04, .06), .008, (0, .1, 0)), lit("e8cdc0", "fffdf8", .6, .4, 5, .16, 60), 80, .008, "plaster", .02)
    quilt(p, drop, [((0, 0, .4), [(-.24+.045*j+.02*i, -.13, .17-.05*i) for j in range(3)]) for i in range(3)], lambda i, j: rgb("fff0f4"), .005, "gloss", False)
    p.bend()
    blob_arm(p, s, -1, tones)
    e = Clay("Augen", (0, -.2, .37), p)
    for side, big in ((-1, .95), (1, 1.2)):
        eye(e, (side*.115, -.22, .385), (.098*big, .065, .105*big), (side*-.1, -1, .12), .42, side*.32, ("8d0d48", "f0407f"), (.36, .48), h=.008, cover="gloss")
    # The tip that tore off its mother still points at her, cherry stone and all.
    h = Clay("Haube", (0, .02, .53), p)
    tip = tube([(0, .01, .5, .13), (.0, .02, .6, .098), (.03, .04, .7, .062), (.075, .05, .78, .034), (.13, .045, .795, .014)], 7)
    h.bend(*curl("crest", [(0, .01, .52), (.0, .02, .62), (.03, .04, .7), (.13, .045, .8)]))
    h.clay(tip, lambda q, n: mix(tones[1], tones[2], (q[:, 2]-.55)*3.2+.2*n[:, 2]), 420, .012, "glass", .05, 0)
    foliage(h, (.02, .03, .66), (-.17, -.05, .07), .055)
    blob_arm(Clay("Werkzeug", (.227, -.132, .294)), s, 1, tones)
    bake(Clay.parts, strength=.4, seen={"Koerper": ["Koerper"], "Werkzeug": ["Werkzeug"], "Augen": ["Augen"], "Haube": ["Haube"]})


# --- Baron von Pust the aeronaut ------------------------------------------------

WICKER = ("7a4522", "d9984a", "f3c77c")


def envelope(z):
    """Radius of the bag, stuffed until the seams complain."""
    t = np.clip((z-1.93)/(3.98-1.93), 0, 1)
    return .2+.86*np.sin(np.pi*np.minimum(1, t**.8*.985+.0))**.62*(1-.16*(1-t))*(t < 1)


def bag_point(a, z, out=0.):
    gore = abs(cos(a*6))**.5
    r = float(envelope(np.array(z)))*(.955+.055*gore)+out
    lump = 1+.02*sin(a*3+z*4)
    return V((cos(a)*r*lump, sin(a)*r*lump*.97, z))


def cloth_patch(p, a0, z0, w, h, colors, tilt=0., n=4):
    """A gingham rag with running stitches, sewn on crooked."""
    at = lambda u, v, out: bag_point(a0+((u-.5)*w*cos(tilt)-(v-.5)*h*sin(tilt))/max(.35, float(envelope(np.array(z0)))),
                                     z0+(u-.5)*w*sin(tilt)+(v-.5)*h*cos(tilt), out)
    points, shades, faces = [], [], []
    for i in range(n):
        for j in range(n):
            faces.append(tuple(range(len(points), len(points)+4)))
            points += [at((i+x)/n, (j+y)/n, .014) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))]
            shades += [rgb(colors[(i % 2)+(j % 2)])]*4
    p.use("cloth", .06).add(points, faces, shades, False, 0)
    edge = [(u, 0) for u in np.linspace(0, 1, 5)]+[(1, v) for v in np.linspace(.25, 1, 4)]+[(u, 1) for u in np.linspace(.75, 0, 4)]+[(0, v) for v in np.linspace(.75, .25, 3)]
    for u, v in edge[::2]:
        k = .84
        p.rod(at(u, v, .016), at(.5+(u-.5)*k, .5+(v-.5)*k, .024), .009, CREAM, 4)


def grimace(p):
    """War paint: the bag grins wider than its pilot."""
    front = -pi/2
    def shape(rows, color, out, slot="cloth"):
        points, faces = [], []
        for i, (a, low, high) in enumerate(rows):
            points += [bag_point(front+a, z, out) for z in np.linspace(low, high, 4)]
            if i:
                faces += [((i-1)*4+k, i*4+k, i*4+k+1, (i-1)*4+k+1) for k in range(3)]
        p.use(slot, .06).add(points, faces, color, False, 0)
    grin = lambda a: 2.62+.42*(a/.82)**2
    depth = lambda a: .27*max(0., 1-(abs(a)/.86)**2.4)**.5
    span = np.linspace(-.86, .86, 19)
    shape([(a, grin(a)-depth(a)-.03, grin(a)+depth(a)*.62+.03) for a in span], "2a0f38", .028)
    for i in range(9):
        a = -.72+i*.18
        for up in (1, -1):
            c = a+(.09 if up < 0 else 0)
            if abs(c) > .75:
                continue
            root = grin(c)+(depth(c)*.62 if up > 0 else -depth(c))
            tip = root-up*(depth(c)*.95+.02)*(.8 if up > 0 else .62)
            gold = up > 0 and i == 6
            w = .082
            q = [bag_point(front+c-w, root, .036), bag_point(front+c, root, .05), bag_point(front+c+w, root, .036), bag_point(front+c+.012, tip, .052)]
            p.use("cloth", .06).add(q, [(0, 1, 3), (1, 2, 3)] if up < 0 else [(3, 1, 0), (3, 2, 1)], SCARF if gold else CREAM, False, .1)
    for s, big in ((-1, 1.12), (1, .92)):
        def disc(ca, cz, ra, rz, color, out, cut_z=None):
            ring = [(ca+cos(t)*ra, cz+sin(t)*rz) for t in angles(18)]
            if cut_z:
                ring = [(a, min(z, cut_z(a))) for a, z in ring]
            points = [bag_point(front+ca, min(cz, cut_z(ca)-.02) if cut_z else cz, out)]+[bag_point(front+a, z, out) for a, z in ring]
            p.use("cloth", .06).add(points, [(0, i+1, (i+1) % 18+1) for i in range(18)], color, False, 0)
        lid = lambda a, s=s: 3.42+(abs(a)-.36)*.5
        disc(s*.37, 3.33, .25*big, .24*big, "2a0f38", .028, lambda a: lid(a)+.05)
        disc(s*.37, 3.33, .215*big, .205*big, SCARF, .038, lid)
        disc(s*.32, 3.3, .085*big, .115*big, "190b24", .05, lid)
        disc(s*.35, 3.37, .024, .03, "ffffff", .062)


def ballon():
    basket = Clay("Koerper")
    p = basket
    # A stolen picnic hamper, woven for real.
    n = 20
    weave = lambda a, z, k: (.375+.155*((z-.1)/.67)**1.2)*(1+.03*cos(a*n/2+k*pi))
    for i in range(9):
        z = .125+i*.071
        tone = mix(WICKER[0], WICKER[1], np.array(.45+.35*(i % 2)+.02*i))
        ring = lambda dz, out: [V((cos(a)*(weave(a, z, i)+out), sin(a)*(weave(a, z, i)+out)*.94, z+dz)) for a in angles(n)]
        p.use("straw").strips([ring(-.036, -.014), ring(-.015, .016), ring(.015, .016), ring(.036, -.014)], [tuple(tone)]*(n*4), True, True, .1, (1, 0, 0))
    p.use("wood").lathe((0, 0, .09), [(.33, 0), (.36, .02), (.36, .05), (.3, .06)], "7a4522", 18)
    p.lathe((0, 0, .5), [(.44, 0), (.02, .01)], "3a1f1c", 14)
    rim = [(cos(a)*.535, sin(a)*.505, .77+.008*sin(a*5)) for a in angles(22)]
    p.clay(tube([(*q, .045) for q in rim+rim[:1]], 0).shift(lambda q: .008*np.sin(np.arctan2(q[:, 1], q[:, 0])*22+q[:, 2]*80)), lit(*WICKER[:2], .45, .5), 280, .015, "straw", .1)
    # The picnic cloth still hangs over the edge.
    points, colors, faces = [], [], []
    for i in range(6):
        for j in range(12):
            quad = []
            for u, v in ((j, i), (j+1, i), (j+1, i+1), (j, i+1)):
                a = -pi/2-.82+u*1.64/12
                drop = v/6*(.3+.09*abs(sin(u*pi/4)))
                r = .588+.02*sin(u*1.7)*v/6-.05*drop
                quad.append(V((cos(a)*r, sin(a)*(r-.03), .822-drop)) if v else V((cos(a)*.5, sin(a)*.47, .82)))
            faces.append(tuple(range(len(points), len(points)+4))[::-1])
            points += quad
            colors += [rgb((CREAM, "ffb7d9", "d2529a")[(i % 2)+(j % 2)])]*4
    p.use("cloth", lambda q: max(0, (.8-q[2])*1.4)).add(points, faces, colors, False, .15)

    # Pilot: leather cap, monocle goggles, more nose than courage.
    chest = join(.09, ell((0, .02, .78), (.29, .25, .24)), ell((0, .02, .98), (.25, .2, .14)))
    p.clay(chest, fade(TUNIC, TUNIC_DEEP, .6, 1.05), 260, .018)
    for s in (-1, 1):
        p.use("gold").ball((s*.07, -.235, .9), .026, GOLD, 8)
    p.clay(tube([(-.25, .0, .98, .09), (-.4, -.1, .88, .085), (-.42, -.3, .84, .075), (-.4, -.42, .85, .07)], 5), fade(TUNIC, TUNIC_DEEP, .75, 1.0), 170, .015)
    p.clay(fingers((-.39, -.47, .87), [[(-.05, -.02, .03, .038), (-.06, -.085, .01, .036), (-.055, -.1, -.05, .03)], [(0, -.03, .04, .039), (0, -.1, .015, .037), (0, -.115, -.05, .031)],
                                          [(.05, -.02, .03, .038), (.055, -.085, .008, .036), (.05, -.1, -.045, .03)]]), lit(SKIN, SKIN_LIT, .3, .5), 190, .013, "skin", .05)
    scarf(p, (0, .01, 1.03), (.235, .21), (.075, .058), [(.12, .24, 1.02, .04), (.2, .42, 1.06, .06), (.25, .62, 1.0, .07), (.36, .8, 1.05, .07), (.4, .96, .98, .045)])
    k = Clay("Kopf", (0, 0, 1.06), p)
    skull = join(.06, ell((0, .0, 1.24), (.3, .275, .25)), ell((0, -.17, 1.13), (.19, .13, .11)))
    joints = muscles(np.array([(-.14, 1.095), (-.07, 1.07), (.03, 1.068), (.12, 1.11)]), (), (0, -.02, 1.16), .8)
    k.bend(*joints)
    k.clay(skull, lit(SKIN, SKIN_LIT, .25, .45), 300, .015, "skin", .04)
    cap = both(skull.shift(lambda q: .03+.004*np.sin(q[:, 0]*30)), half((0, -.17, 1.27), (0, -1, -.52)), .02)
    k.bend().clay(cap, lit(LEATHER, LEATHER_LIT, .4, .45), 340, .015, "leather", .1)
    for s in (-1, 1):
        k.bend(("tip", (s*.31, 0, 1.2), lambda q: ease((1.2-q[2])/.12)))
        flap = tube([(s*.29, .0, 1.25, .075), (s*.35, .0, 1.1, .062), (s*.38, -.02, .99, .03)], 5, ((1, 0, .2), .4))
        k.clay(flap, lit(LEATHER, LEATHER_LIT, .4, .45), 100, .014, "leather", .1)
        k.bend(*curl("ear_r" if s > 0 else "ear_l", [(s*.3, .06, 1.24), (s*.42, .1, 1.3), (s*.6, .2, 1.4)], .6, .3))
        ear = tube([(s*.29, .06, 1.24, .06), (s*.42, .1, 1.3, .07), (s*.6, .2, 1.4, .01)], 5, ((0, 1, .1), .42))
        k.clay(ear, lit(SKIN_LIT, "c868b4", .3, .4), 130, .013, "skin", .04)
        c = np.array([s*.125, -.245, 1.27])
        big = 1.1 if s < 0 else .95
        eye(k, c, (.098*big, .062, .1*big), (s*-.1, -1, -.28), .3, s*.42, ("2c1740", "7a4aa8"), (.34, .5))
        k.clay(hoop(c+(0, -.02, 0), .108*big, (.02, .035), aim((s*.18, -1, .05)) @ Euler((pi/2, 0, 0)).to_quaternion()), lit("b06a22", "ffcf6a", .45, .5), 220, .01, "gold", .08)
    k.bend(("nose", (0, -.25, 1.19), 1))
    k.clay(join(.03, ell((0, -.36, 1.185), (.075, .115, .07)), ell((0, -.45, 1.17), (.06, .06, .055))), lambda q, n: mix("7b3b8e", "ee8ab6", .3+.45*n[:, 2]+(-.36-q[:, 1])*5), 170, .011, "skin", .05)
    k.bend(*joints)
    k.clay(tube([(-.14, -.265, 1.095, .008), (-.07, -.295, 1.07, .022), (.03, -.3, 1.068, .026), (.12, -.275, 1.11, .01)], 5), "2a0f1e", 90, .01, "gloss", 0)
    teeth(k, [((-.07, -.292, 1.085), (-.066, -.31, 1.125), .021, CREAM), ((.075, -.292, 1.095), (.07, -.31, 1.03), .021, GOLD)], joints=joints)

    # Ballast: flour sacks with a mended seam, each on its own hook.
    for s, name in ((-1, "BeinL"), (1, "BeinR")):
        b = Clay(name, (s*.491, 0, .749))
        c = np.array([s*.63, 0, .4])
        sack = join(.05, ell(c+(0, 0, -.03), (.15, .14, .15)), ell(c+(0, 0, .09), (.085, .08, .07)), ell(c+(0, 0, .185), (.09, .085, .035)))
        sack = cut(sack, hoop(c+(0, 0, .135), .1, .026), .02).shift(lambda q: .007*np.sin(np.arctan2(q[:, 1], q[:, 0]-c[0])*8+q[:, 2]*20))
        b.clay(sack, lit("c79a5c", "fbe6b4", .5, .4), 220, .013, edge=.1)
        b.use("straw").ring(c+(0, 0, .135), .072, .016, "8a5a2e", 12, None, 5)
        b.path([c+(0, 0, .15), c+(-s*.02, 0, .3), (s*.56, 0, .8), (s*.5, 0, .81), (s*.485, 0, .76)], .018, "8a5a2e", 5)
        q = sack.on(c, [(s*.35, -1, -.1)])[0]
        for i, a in enumerate(((-.03, 0, 0), (.03, 0, 0))):  # Two stolen cherries as a mark.
            b.use("gloss").ball(q+a, (.026, .012, .026), "c8324a", 8, (0, 0, s*.33))
    # Bomb arm.
    t = Clay("Werkzeug", (.381, -.045, .975))
    t.clay(tube([(.25, 0, .98, .09), (.42, -.06, .93, .085), (.5, -.24, .9, .078), (.51, -.38, .88, .068)], 5), fade(TUNIC, TUNIC_DEEP, .8, 1.0), 170, .015)
    t.clay(hoop((.51, -.385, .88), .066, .026, (pi/2, 0, 0)), HOOD, 80, .013)
    t.clay(fingers((.515, -.44, .885), [[(-.05, -.02, -.02, .038), (-.075, -.07, -.05, .034), (-.06, -.11, -.09, .028)], [(0, -.04, 0, .039), (.0, -.11, -.01, .036), (.0, -.17, -.06, .029)],
                                           [(.05, -.02, -.02, .038), (.075, -.07, -.05, .034), (.06, -.11, -.09, .028)]]), lit(SKIN, SKIN_LIT, .3, .5), 190, .013, "skin", .05)
    bomb(Clay("Kirsche", (.52, -.52, .72), t), (.52, -.52, .72), .18)

    # The bag, its rigging and the kitchen stove that keeps it up.
    h = Clay("Huelle", (0, 0, .79), basket)
    zs = [1.93, 2.0, 2.12, 2.3, 2.52, 2.78, 3.06, 3.34, 3.58, 3.76, 3.88, 3.955, 3.98]
    points, colors, faces = [], [], []
    tones = [("4a1c78", HOOD), ("b0408f", "f07ac0"), (TUNIC_DEEP, "6a35a8"), ("d9861a", SCARF)]
    order = (0, 1, 0, 2, 0, 1, 2, 0, 1, 0, 2, 3)
    for g in range(12):
        for i, (z0, z1) in enumerate(zip(zs, zs[1:])):
            for j in range(4):
                quad = []
                for u, z in ((j, z0), (j+1, z0), (j+1, z1), (j, z1)):
                    a = (g-.5+u/4)*pi/6
                    quad.append(bag_point(a, z))
                    m = 1-abs(u/4-.5)*2
                    c = mix(*tones[order[g]], np.array(.3+.35*(z-2)/2+.35*m))
                    if i % 4 == 3 and order[g] == 1:
                        c = mix(c, CREAM, np.array(.55))
                    colors.append(tuple(c))
                faces.append(tuple(range(len(points), len(points)+4)))
                points += quad
    h.use("cloth", .06).add(points, faces, colors, True, .12)
    # Seams bulge like quilting; stitches cross them.
    for g in range(12):
        a = (g-.5)*pi/6
        h.use("cloth", .06).path([bag_point(a, z, .006) for z in zs[1:-1:2]], .016, SCARF_DEEP, 4)
        for z in np.linspace(2.35, 3.7, 7):
            h.rod(bag_point(a-.035/float(envelope(np.array(z))), z, .012), bag_point(a+.035/float(envelope(np.array(z))), z+.03, .012), .008, CREAM, 4)
    h.bend(("jaw", (0, .3, 2.75), lambda q: ease((2.72-q[2])/.2)*ease((-.2-q[1])/.4)*max(0, 1-abs(q[0])/.85)))
    grimace(h)
    h.bend()
    cloth_patch(h, .35, 3.0, .5, .5, (CREAM, "ffd36e", SCARF_DEEP), .25)
    cloth_patch(h, 2.35, 3.25, .42, .5, (CREAM, "f0a0c8", "c03a86"), -.3)
    cloth_patch(h, 1.5, 2.62, .5, .36, ("cfe8ff", "7fb3e8", "3a62b0"), .15)
    cloth_patch(h, 3.35, 2.55, .34, .34, (CREAM, "ffd36e", SCARF_DEEP), -.2)
    # Rope net, shrouds and the hoop they meet in.
    rope = "c98f45"
    for z, out in ((2.3, .02), (3.62, .02)):
        h.use("straw").path([bag_point(a, z+.025*sin(a*12), out) for a in np.linspace(0, 2*pi, 37)], .017, rope, 4)
    for i in range(6):
        a = i*pi/3
        foot = V((cos(a)*.53, sin(a)*.5, .8))
        h.use("straw").path([foot, V((cos(a)*.6, sin(a)*.58, 1.4)), bag_point(a, 2.12, .025), bag_point(a, 2.3, .025)], .018, rope, 5)
        h.ball(foot, .042, "8a5a2e", 6)
    h.use("wood").ring((0, 0, 1.9), .23, .03, OAK, 16, None, 6)
    skirt = [[V((cos(a)*r*(1+.05*sin(a*10)*k), sin(a)*r*(1+.05*sin(a*10)*k), z)) for a in angles(20)] for r, z, k in ((.2, 1.96, 0), (.24, 1.86, .5), (.3, 1.7, 1.6))]
    h.use("cloth", lambda q: max(0, (1.95-q[2])*2)).strips(skirt, "d2529a", True, True)
    # Copper kettle burner with a proper flame.
    h.use("gold").lathe((0, 0, 1.52), [(.0, 0), (.1, .0), (.13, .05), (.12, .1), (.07, .13)], "d9783a", 14)
    for i in range(3):
        a = i*2*pi/3+.5
        h.use("steel").rod((cos(a)*.1, sin(a)*.1, 1.56), (cos(a)*.225, sin(a)*.225, 1.89), .012, "525275", 5)
    flames(h, (0, 0, 1.62), .075, .34, lambda q: max(0, (q[2]-1.66)*1.5))
    # Topknot: flag, cherry and a very offended weathercock feather.
    h.use("cloth").lathe((0, 0, 3.93), [(.24, -.02), (.2, .04), (.06, .07)], SCARF, 14)
    cherry(h, (0, 0, 4.09), .13, (.2, .1))
    h.use("wood").rod((.02, .05, 3.98), (.05, .1, 4.5), .016, OAK, 5)
    rows = [[V((.05+x, .1+.03*sin(x*14), 4.46-x*.12+dz*(1-x*.75))) for dz in (0, -.11, -.22)] for x in np.linspace(0, .5, 6)]
    h.use("cloth", lambda q: min(1, max(0, (q[0]-.05)*2.2))).add([q for r in rows for q in r], [(i*3+k, i*3+3+k, i*3+4+k, i*3+1+k) for i in range(5) for k in range(2)], HOOD, True)

    # Egg-beater propeller, cranked by nobody in particular.
    w = Clay("Quirl", (0, .62, .56), basket)
    w.use("steel").rod((0, .5, .56), (0, .74, .56), .03, "8b97b8", 8)
    w.use("gold").ball((0, .75, .56), .05, GOLD, 10)
    for i in range(3):
        a = i*2*pi/3
        r, u = V((cos(a), 0, sin(a))), V((-sin(a), 0, cos(a)))
        loop = [V((0, .7, .56))+r*(.32*sin(t)**.8 if 0 < t < pi else 0)+u*(-.085*cos(t))*sin(t)+V((0, .05*cos(t), 0)) for t in np.linspace(0, pi, 11)]
        w.use("steel").path(loop, .016, STEEL, 5)
        w.use("cloth").ball(V((0, .7, .56))+r*.17, (.13, .012, .05), "f07ac0", 8, (0, -a, 0))
    bake(Clay.parts, strength=.65, floor=False, seen={"Koerper": ["Koerper"], "Werkzeug": ["Werkzeug"], "Kopf": ["Kopf"], "Huelle": ["Huelle"], "Quirl": ["Quirl"],
                                                    "BeinL": ["BeinL"], "BeinR": ["BeinR"]})


def bomb(p, c, r, n=14):
    """A cherry with a grudge: soot band, brass cap, lit fuse."""
    c = V(c)
    cherry(p, c, r, stem=False, tone=("6d0420", "ff2f45"), n=n)
    p.use("gold").lathe(c+V((0, 0, r*.6)), [(.36*r, 0), (.4*r, .12*r), (.4*r, .32*r), (.22*r, .4*r)], BRASS, 10)
    fuse = [c+V(q)*r for q in ((0, 0, .95), (.03, 0, 1.3), (.2, -.05, 1.55), (.42, -.08, 1.6))]
    p.use("straw").path(fuse, .075*r, CREAM, 5)
    tip = fuse[-1]
    p.use("glow").ball(tip, .16*r, "ffd84a", 6, smooth=False, shade=0)
    for i in range(5):
        d = V((cos(i*1.26)*.8+.4, sin(i*2.1)*.5, sin(i*1.26)*.8+.3)).normalized()
        p.rod(tip, tip+d*r*.42, .05*r, "ff8a1c", 4, .004)


def flames(p, c, r, high, wind=0.):
    """One curling tongue, white hot at the wick and red where it lets go."""
    c = np.array(c)
    tongue = tube([(*c, r*.55), (*(c+(r*.12, 0, high*.2)), r), (*(c+(-r*.25, 0, high*.6)), r*.6), (*(c+(r*.3, 0, high)), r*.05)], 6)

    def heat(q, n):
        t = (q[:, 2]-c[2])/high
        return mix(mix("fff6b0", "ffae1a", t*3), "e23a00", (t-.35)*1.7)
    p.clay(tongue, heat, 120, r*.17, "glow", 0, 0, wind=wind)


# --- The Cherry Giant ------------------------------------------------------------

HIDE, HIDE_LIT, HIDE_PALE = "47206b", "8a4fb5", "c79ad6"


def giant_leg():
    x = -.529
    p = Clay("BeinL", (x, 0, 1.06))
    walker(p, (x, .03, .74), (x, .06, .38), (x-.03, -.42, .2), 2.3)
    leg = tube([(x*.92, .06, 1.15, .43), (x, .02, .82, .4), (x-.02, .05, .6, .33)], 5)
    p.clay(leg.shift(lambda q: .02*np.sin(q[:, 2]*26+q[:, 0]*8)), lambda q, n: mix("2c1b56", "5b48a8", .3+.4*n[:, 2]+(q[:, 2]-.6)*.4+.12*noise(q, 7, 3)), 330, .038, edge=.12)
    knee = leg.shift(lambda q: .03+0*q[:, 0])
    quilt(p, knee, [((x, .02, .7+.075*i), [(-.62+.15*j, -1, 0) for j in range(6)]) for i in range(6)], lambda i, j: check(SCARF, "ffdc82", CREAM, i, j), closed=False)
    boot = join(.16, ell((x, .1, .3), (.33, .34, .3)), tube([(x, .06, .3, .3), (x, .04, .58, .31)], 0), ell((x-.03, -.3, .22), (.35, .4, .22)))
    boot = cut(boot, half((0, 0, .1), (0, 0, 1)), .03)
    p.clay(boot.shift(lambda q: .015*np.sin(q[:, 2]*34+q[:, 1]*9)*np.clip((q[:, 2]-.3)/.1, 0, 1)), lit("4a2118", "a15a2c", .35, .42, 3, .2, 6), 440, .034, "leather", .16)
    cap = both(boot.shift(lambda q: .03+0*q[:, 0]), half((x, -.42, .2), (0, 1, -.3)), .03)
    p.clay(cap, lit("7d8fa6", STEEL, .35, .6), 200, .03, "steel", .1)
    p.clay(hoop((x, .04, .6), .33, (.085, .075)).shift(lambda q: .018*np.sin(np.arctan2(q[:, 1], q[:, 0]-x)*9)), lit("8a4a22", "d08a48", .4, .5), 260, .03, "leather", .1)
    sole = both(join(.12, ell((x, .11, .05), (.365, .37, .13)), ell((x-.03, -.31, .05), (.385, .44, .13))), both(half((0, 0, .125), (0, 0, 1)), half((0, 0, .004), (0, 0, -1))), .02)
    p.clay(cut(sole, block((x, -.05, 0), (1, .16, .1), .02), .02), SOLE, 150, .03, "leather")
    for i in range(3):
        a = -.45+i*.42
        q = np.array([x+sin(a)*.3-.02, -.36-cos(a)*.35, .16])
        p.use("gold").ball(q, .035, GOLD, 8)
    for i in range(3):
        z = .35+i*.085
        q = boot.on((x, -.02, z-.08), [(0, -1, .75)])[0]
        p.use("straw").rod(q+(-.15, .02, (-1)**i*.03), q+(.15, .02, -(-1)**i*.03), .022, CREAM, 6)
    mirrored(p, "BeinR")


def big_hand(c, s, curl):
    """Four sausage fingers around local -Y. curl 0 is open, 1 a fist."""
    c = np.array(c, float)
    parts = [ell(c, (.33, .27, .33))]
    for i, z in enumerate((.2, .03, -.15)):
        a = c+(s*.16, -.12, z)
        if curl:
            parts.append(tube([(*a, .135), (*(a+(s*.05, -.24, .01)), .135), (*(a+(-s*.18, -.35, .0)), .125), (*(a+(-s*.32, -.26, 0)), .1)], 5))
        else:
            parts.append(tube([(*(c+((i-1)*.2, -.18, .06)), .125), (*(c+((i-1)*.27, -.42, .14)), .12), (*(c+((i-1)*.27, -.55, .32-.03*abs(i-1))), .09)], 5))
    if curl:
        parts.append(tube([(*(c+(-s*.2, -.02, .16)), .13), (*(c+(-s*.24, -.24, .26)), .12), (*(c+(-s*.06, -.39, .3)), .095)], 5))
    else:
        parts.append(tube([(*(c+(-s*.24, .0, .06)), .13), (*(c+(-s*.43, -.1, .16)), .12), (*(c+(-s*.45, -.17, .33)), .085)], 5))
    return join(.05, *parts)


def giant_arm(p, s, elbow, wrist, palm, curl):
    arm = join(.12, tube([(s*.98, .02, 2.52, .42), (s*1.32, .0, 2.3, .37), (*elbow, .31), (*wrist, .25)], 6), ell(((s*1.28, -.05, 2.34)), (.36, .34, .33)))
    hand = big_hand(palm, s, curl)
    skin = lambda q, n: mix(mix(HIDE, HIDE_LIT, .3+.45*n[:, 2]+.12*noise(q, 5, 4)), HIDE_PALE, np.exp(-((q-np.array(palm))**2).sum(1)/.3)*.35)
    p.clay(join(.08, arm, hand).shift(lambda q: .012*noise(q, 9, 7)), skin, 900, .036, "skin", .25)
    d = np.array(palm)-np.array(wrist)
    d /= np.linalg.norm(d)
    back = V(d).to_track_quat('Z', 'Y')
    p.clay(hoop(np.array(wrist)-d*.02, .27, (.065, .13), back).shift(lambda q: .008*noise(q, 12, 3)), lit("5b2c1c", "b56a35", .4, .45), 220, .03, "leather", .1)
    m = np.array(back.to_matrix())
    for i, a in enumerate(angles(6)):  # Forks he has finished with.
        q = np.array(wrist)-d*.02+m@np.array([cos(a)*.33, sin(a)*.33, 0])
        o = m@np.array([cos(a), sin(a), 0])
        p.use("steel").rod(q-o*.03, q+o*.15, .05, STEEL, 6, .006)


def giant_belly(parent):
    p = Clay("Bauch", (0, -.35, 1.62), parent)
    belly = ell((0, -.36, 1.62), (1.02, .84, .8))
    belly = join(.02, cut(belly, ell((.03, -1.22, 1.5), (.09, .1, .11)), .05), ell((0, -.3, 1.4), (.98, .8, .62)))
    def paint(q, n):
        c = mix(HIDE, HIDE_LIT, .35+.35*n[:, 2]+.1*noise(q, 5, 4))
        c = mix(c, HIDE_PALE, .85*np.exp(-((q[:, 0]/.72)**2+((q[:, 2]-1.65)/.55)**2))*(q[:, 1] < -.3))
        return mix(c, "7c1238", .6*np.exp(-(((q[:, 0]-.03)/.08)**2+((q[:, 2]-1.5)/.09)**2)))
    p.clay(belly, paint, 800, .04, "skin", .2)
    # Yesterday's jam, and a scar from the day he sat on a mill.
    for row in ([(-.34, 2.05, .04), (-.38, 1.9, .07), (-.36, 1.76, .055), (-.37, 1.66, .03)], [(-.2, 2.08, .05), (-.22, 1.98, .06), (-.2, 1.9, .03)]):
        way = belly.on((0, -.36, 1.62), [(x, -.8, z-1.62) for x, z, _ in row])
        p.clay(tube([(*q, r) for q, (_, _, r) in zip(way, row)], 5, ((0, 1, 0), .4)), lit(JAM_DEEP, JAM, .6, .5), 120, .02, "gloss", 0, 0)
    seam = belly.on((0, -.36, 1.62), [(.28+.07*i, -.8, .3-.085*i) for i in range(6)])
    p.use("skin").path([q for q in seam], .022, "f0a8c8", 5)
    for q in seam:
        p.use("cloth").rod(q+(-.055, -.02, -.05), q+(.055, -.02, .05), .014, SOLE, 5)
    # A ship's rope for a belt, hung with what the village misses most.
    ring = [ell((0, -.3, 1.3), (1.05, .88, .8)).on((0, -.3, 1.17), [(cos(a), sin(a), 0)])[0] for a in np.linspace(pi*.98, pi*2.02, 40)]
    twist = tube([(*q, .085) for q in ring], 0)
    p.clay(twist.shift(lambda q: .022*np.sin(np.arctan2(q[:, 1]+.3, q[:, 0])*46+q[:, 2]*28)), lit("9a6428", "efc277", .45, .45), 660, .026, "straw", .15)
    y = min(q[1] for q in ring)
    p.use("gold").lathe((-.02, y-.14, .78), [(.33, 0), (.335, .05), (.25, .14), (.2, .3), (.15, .42), (.05, .47)], "ffc044", 18)
    p.ring((-.02, y-.14, 1.27), .055, .022, GOLD, 10, (pi/2, 0, 0), 6)
    p.ring((-.02, y-.14, .92), .262, .018, "c57a34", 18, None, 5)
    p.use("steel").ball((-.0, y-.14, .77), .075, "525275", 10)
    q = V(ring[27])+V((.02, -.1, 0))  # Birdhouse, vacant.
    p.use("wood").box(q+V((0, 0, -.25)), (.24, .2, .26), "2f8577", (0, .08, .35), .015)
    for t in (-1, 1):
        p.use("tile").box(q+V((t*.075, -.02*t, -.09)), (.21, .28, .035), "e8582f", (0, t*.75, .35), .01)
    p.use("wood").ball(q+V((.035, -.1, -.24)), (.045, .02, .045), SOLE, 8, (0, 0, .35))
    p.use("straw").rod(q+V((0, 0, .02)), q+V((0, .02, .12)), .015, "9a6428", 5)
    q = V(ring[11])+V((0, -.09, -.02))  # The mayor's keys.
    p.use("gold").ring(q+V((0, 0, -.12)), .1, .016, BRASS, 14, (pi/2, .3, 0), 5)
    for t, long in ((-.35, .26), (.05, .32), (.4, .24)):
        d = V((sin(t), -.05, -cos(t)))
        a = q+V((0, 0, -.2))
        p.rod(a, a+d*long, .02, ("d9e2ee", GOLD, BRASS)[int(t*2.6+1)], 6)
        p.box(a+d*long*.9+V((.035, 0, 0)), (.07, .02, .05), GOLD, (0, -t, 0))


def giant_head(parent):
    p = Clay("Kopf", (0, -.32, 2.92), parent)
    skull = join(.16, ell((0, -.42, 3.2), (.68, .6, .56)), ell((0, -.62, 3.0), (.6, .5, .34)), ell((0, -.88, 3.4), (.52, .16, .13)))
    face = join(.1, skull, ell((-.42, -.72, 2.98), (.24, .22, .2)), ell((.42, -.72, 2.98), (.24, .22, .2)))
    throat = ell((0, -.95, 2.77), (.56, .5, .2))
    hide = lambda q, n: mix(mix(HIDE, HIDE_LIT, .3+.42*n[:, 2]+.1*noise(q, 6, 4)), "b45a9a", .5*np.exp(-((np.abs(q[:, 0])-.46)**2+(q[:, 2]-2.98)**2)/.03)*(q[:, 1] < -.6))
    for s in (-1, 1):
        face = cut(face, ell((s*.29, -1.07, 3.27), (.25, .16, .2), (0, s*.25, 0)), .06)
    joints = muscles(np.array([(-.52, 2.86), (.52, 2.86)]), ((-.27, 3.44), (.27, 3.44)), None, 2.3, -.4)
    p.bend(*joints)
    p.clay(cut(face, throat, .06), hide, 960, .03, "skin", .22)
    p.bend()
    p.clay(both(face.shift(lambda q: -.06+0*q[:, 0]), throat.shift(lambda q: .05+0*q[:, 0])), "4d0a2a", 200, .035, "gloss")
    nose = join(.06, ell((0, -1.13, 3.12), (.2, .2, .17)), ell((-.15, -1.07, 3.05), (.13, .13, .11)), ell((.15, -1.07, 3.05), (.13, .13, .11)))
    for s in (-1, 1):
        nose = cut(nose, ell((s*.12, -1.17, 2.96), (.055, .08, .06)), .03)
    p.bend(("nose", (0, -.8, 3.12), 1))
    p.clay(nose, lambda q, n: mix("7b3b8e", "e07fae", .3+.45*n[:, 2]+(-1.1-q[:, 1])*1.6), 300, .022, "skin", .12)
    p.use("gloss").ball((.11, -1.3, 3.2), .036, "f7a0c4", 8)
    p.use("gold").ring((0, -1.24, 2.9), .105, .026, GOLD, 18, (pi/2-.15, 0, 0), 7)
    cherry(p, (0, -1.27, 2.74), .075, stem=False, n=10)
    for s, big in ((-1, 1.1), (1, .94)):
        eye(p, (s*.29, -.96, 3.27), (.225*big, .16, .21*big), (s*-.16, -1, -.08), .2, s*.5, (HIDE, HIDE_LIT), (.26, .5), ("ff5a12", "ffd84a"), .02, .66)
        p.bend(*curl("ear_r" if s > 0 else "ear_l", [(s*.6, -.3, 3.15), (s*.86, -.24, 3.26), (s*1.2, -.08, 3.45)], reach=.6))
        ear = cut(tube([(s*.6, -.3, 3.15, .17), (s*.86, -.24, 3.26, .19), (s*1.2, -.08, 3.42+.06*s, .03)], 6, ((0, 1, .1), .42)),
                  tube([(s*.7, -.4, 3.17, .08), (s*.88, -.37, 3.27, .12), (s*1.1, -.2, 3.38+.06*s, .05)], 5, ((0, 1, .1), .5)), .04)
        if s < 0:
            ear = cut(ear, ell((-.98, -.2, 3.43), (.06, .2, .09), (0, .5, 0)), .02)
        p.clay(ear, lit(HIDE_LIT, "d070b8", .3, .45), 270, .024, "skin", .12)
    p.use("gold").ring((.93, -.33, 3.08), .09, .022, GOLD, 14, (pi/2, 0, .3), 6)
    for s in (-.05, .05):
        cherry(p, (.93+s, -.35, 2.9), .058, (-s*4, 0), n=10)
    p.bend()
    upper = [((x, -1.05+.4*x*x, 2.9), (x*.98, -1.1+.4*x*x, 2.9-long), .062, color)
             for x, long, color in ((-.36, .13, CREAM), (-.2, .1, CREAM), (.05, .09, CREAM), (.2, .13, GOLD), (.36, .11, CREAM))]
    teeth(p, upper, .014, joints)
    # Crown: the rim of a springform tin, stolen forks for points.
    crown = [(cos(a)*.6, -.38+sin(a)*.55, 3.6+.06*cos(a)+.05*sin(a)) for a in angles(26)]
    p.clay(tube([(*q, .07) for q in crown+crown[:1]], 0, ((0, 0, 1), 2.)).shift(lambda q: .006*noise(q, 14, 4)), lit("b4700f", "ffcf52", .45, .5), 440, .026, "gold", .1)
    p.use("gold").box((-.44, -.83, 3.6), (.12, .08, .2), BRASS, (0, 0, -.7), .02)
    for i, a in enumerate(angles(9)):
        base = V((cos(a)*.6, -.38+sin(a)*.55, 3.66+.06*cos(a)+.05*sin(a)))
        out = V((cos(a)*.18, sin(a)*.18, 1)).normalized()
        side = V((-sin(a), cos(a), 0))
        if i % 3 == 1:  # A birthday candle between the forks.
            p.use("gloss").rod(base, base+out*.3, .055, CREAM, 8)
            for k in range(3):
                p.ring(base+out*(.07+k*.08), .054, .014, (JAM, "d2529a")[k % 2], 9, (.3, 0, 0), 4)
            continue
        bent = side*(.05 if i == 5 else 0)
        p.use("steel").rod(base-out*.05, base+out*.17, .034, STEEL, 6)
        p.rod(base+out*.15-side*.1, base+out*.15+side*.1, .036, STEEL, 6)
        for t in (-1, 0, 1):
            p.path([base+out*.15+side*t*.09, base+out*.3+side*t*.1, base+out*.42+side*t*.088+bent], [.029, .027, .007], STEEL, 4)
    # Ruby of the kingdom: one glazed cherry, front and centre.
    cherry(p, (.0, -.99, 3.62), .13, (.3, .1))
    # Tufts of hair, moss and one daisy.
    for i, (x, y, lean) in enumerate(((-.12, -.3, -.2), (.08, -.35, .1), (.0, -.2, .25), (.18, -.22, .35), (-.2, -.18, -.35))):
        p.bend(("tip", (x, y, 3.7), lambda q: ease((q[2]-3.68)/.2)))
        p.clay(tube([(x, y, 3.68, .09), (x+lean*.3, y+.05, 3.86, .065), (x+lean, y+.13, 3.96, .012)], 5), lit("2a0f38", "7a35b0", .4, .5), 66, .024, "fur", .1)

    p.bend()
    j = Clay("Kiefer", (0, -.5, 2.9), p)
    j.bend(*joints[:2])
    jaw = join(.1, ell((0, -.72, 2.72), (.62, .52, .24)), ell((0, -1.08, 2.7), (.42, .22, .19)))
    bowl = ell((0, -.9, 2.92), (.47, .42, .17))
    j.clay(cut(jaw, bowl, .05), lambda q, n: mix(mix(HIDE, HIDE_LIT, .3+.4*n[:, 2]+.1*noise(q, 6, 4)), HIDE_PALE, .5*np.clip((-q[:, 1]-.9)*2.2, 0, 1)), 520, .03, "skin", .2)
    j.clay(both(jaw.shift(lambda q: -.035+0*q[:, 0]), bowl.shift(lambda q: .05+0*q[:, 0])), "6b0f33", 140, .035, "gloss")
    j.bend(("tongue", (0, -.75, 2.8), lambda q: ease((-.75-q[1])/.3)))
    j.clay(tube([(0, -.7, 2.8, .16), (.03, -1.02, 2.83, .16), (.06, -1.2, 2.81, .12)], 5, ((0, 0, 1), .45)), lit("b0174a", "ff7f9c", .5, .5), 150, .025, "gloss", .1)
    rows = [((x, -1.2+.62*x*x, 2.82), (x*1.02, -1.25+.62*x*x, 2.82+long), wide, color)
            for x, long, wide, color in ((-.25, .13, .06, CREAM), (-.1, .1, .058, GOLD), (.07, .13, .062, CREAM), (.22, .09, .055, CREAM))]
    j.bend()
    teeth(j, rows, .014)
    for s, long in ((-1, 1.), (1, .78)):  # Tusks. The short one is still in the bridge.
        tusk = tube([(s*.36, -1.07, 2.76, .115), (s*.43, -1.2, 2.92, .1), (s*.44, -1.2, 2.92+.2*long, .062), (s*.39, -1.15, 2.92+.33*long, .014)], 6)
        j.clay(tusk, lambda q, n: mix("c9955c", "fff3d6", (q[:, 2]-2.75)*3.2), 170, .02, "gloss", .06)
        if s > 0:
            j.use("gold").ring((s*.435, -1.2, 2.98), .088, .025, GOLD, 12, (.1, 0, 0), 6)
    for i in range(7):  # Goatee, combed with a rake.
        x = (i-3)*.09
        j.clay(tube([(x, -1.08+.4*x*x, 2.6, .07), (x*1.05, -1.13+.4*x*x, 2.45-.03*(i % 2), .05), (x*.8, -1.1+.4*x*x, 2.33+.5*abs(x), .01)], 5), lit("2a0f38", "7a35b0", .4, .5), 56, .022, "fur", .1)

    f = Clay("Flamme", (0, -.38, 3.7), p)  # Lit only when he loses his temper.
    for i, a in enumerate(angles(9)):
        if i % 3 == 1:
            base = np.array([cos(a)*.6+cos(a)*.06, -.38+sin(a)*.55+sin(a)*.06, 3.96+.06*cos(a)+.05*sin(a)])
            flames(f, base, .1, .46, lambda q: max(0, (q[2]-4.05)*.8))
    flames(f, (.02, -.3, 3.74), .3, 1.02, lambda q: max(0, (q[2]-3.9)*.6))
    for x, y, high in ((-.27, -.35, .62), (.28, -.28, .7), (.02, -.02, .6)):
        flames(f, (x, y, 3.72), .19, high, lambda q: max(0, (q[2]-3.9)*.7))


def riese():
    giant_leg()
    p = Clay("Koerper")
    trunk = join(.3, ell((0, .05, 1.55), (1.12, .95, .72)), ell((0, .12, 2.35), (1.05, .78, .62)), ell((0, .42, 2.62), (.8, .55, .5)),
                 ell((-.92, .06, 2.6), (.46, .44, .4)), ell((.92, .06, 2.6), (.46, .44, .4)))
    p.clay(trunk.shift(lambda q: .014*noise(q, 6, 7)), lit(HIDE, HIDE_LIT, .32, .4, 4, .12, 5), 760, .05, "skin", .3)
    pants = both(ell((0, .02, 1.2), (1.1, .92, .52)), half((0, 0, 1.3), (0, 0, 1)), .04)
    p.clay(pants.shift(lambda q: .025*np.sin(np.arctan2(q[:, 1], q[:, 0])*15)), lambda q, n: mix("2c1b56", "5b48a8", .3+.4*n[:, 2]+.15*noise(q, 7, 3)), 380, .05, edge=.12)
    rope = [(cos(a)*1.1, .02+sin(a)*.94, 1.24) for a in np.linspace(-.1, pi+.1, 26)]
    p.clay(tube([(*q, .085) for q in rope], 0).shift(lambda q: .022*np.sin(np.arctan2(q[:, 1], q[:, 0])*46+q[:, 2]*28)), lit("9a6428", "efc277", .45, .45), 380, .034, "straw", .15)
    # A picnic blanket for a loincloth at the back, the bigger half of it elsewhere.
    points, colors, faces = [], [], []
    for i in range(7):
        for j in range(10):
            for u, v in ((j, i), (j+1, i), (j+1, i+1), (j, i+1)):
                a, drop = pi*.22+u/10*pi*.56, v/7*(.72+.1*sin(u*1.9))
                r = 1+.06*sin(u*2.1)*v/7+.05*v/7
                points.append(V((cos(a)*1.12*r, .02+sin(a)*.97*r, 1.22-drop)))
            faces.append(tuple(range(len(points)-4, len(points))))
            colors += [rgb((CREAM, "ffb7d9", "d2529a")[(i % 2)+(j % 2)])]*4
    p.use("cloth", lambda q: max(0, (1.15-q[2])*.9)).add(points, faces, colors, False, .15)
    scarf(p, (0, -.1, 2.72), (.74, .66), (.19, .15), [(.6, .42, 2.66, .12), (.82, .72, 2.5, .17), (.98, .98, 2.2, .2), (1.05, 1.12, 1.85, .2), (1.12, 1.16, 1.55, .1)], .22)
    # Shoulder plates: a Gugelhupf mould and the lid of a soup pot.
    o, turn = np.array([1.12, .02, 2.78]), Euler((.05, .62, 0)).to_quaternion()
    m = np.array(turn.to_matrix())
    flute = lambda a, k: 1+.075*k*cos(a*9)
    rings = [[V(o+m@np.array([cos(a)*r*flute(a+z*1.5, k), sin(a)*r*flute(a+z*1.5, k), z])) for a in angles(27)] for r, z, k in
             ((.56, -.06, 0), (.57, -.02, 0), (.52, 0, 1), (.48, .13, 1), (.37, .25, 1), (.24, .29, .6), (.13, .26, 0), (.08, .12, 0))]
    p.use("steel").strips(rings, "b9c8dc", True, True, .3)
    o, turn = np.array([-1.1, .02, 2.78]), Euler((.05, -.6, 0)).to_quaternion()
    m = np.array(turn.to_matrix())
    p.use("steel").lathe(o, [(.57, -.05), (.6, -.01), (.56, .03), (.42, .15), (.22, .21), (.02, .22)], "e8582f", 22, turn)
    p.ring(o, .575, .035, "ffcf9a", 22, turn, 6)
    p.use("wood").ball(o+m@np.array([0, 0, .29]), (.1, .1, .085), "2a1830", 10)
    for t in (-.32, .3):  # Dents from people who said no.
        q = o+m@np.array([t, -.28, .13])
        p.use("steel").ball(q, (.08, .06, .02), "a8371c", 8, turn)

    # Picking basket on his back, loaded with cherries that tick.
    k = Clay("Kiepe", (0, .72, 2.5), p)
    n = 18
    for i in range(7):
        z = 2.03+i*.16
        rad = .43+.045*i
        ring = lambda dz, out: [V((cos(a)*(rad+out)*(1+.022*cos(a*n/2+i*pi)), 1.1+sin(a)*(rad+out)*.8*(1+.022*cos(a*n/2+i*pi)), z+dz)) for a in angles(n)]
        k.use("straw").strips([ring(-.084, -.026), ring(-.032, .028), ring(.032, .028), ring(.084, -.026)],
                              [tuple(mix(WICKER[0], WICKER[1], np.array(.4+.35*(i % 2)+.03*i)))]*(n*4), True, True, .1, (1, 0, 0))
    lip = [(cos(a)*.74, 1.1+sin(a)*.6, 3.08+.015*sin(a*4)) for a in angles(24)]
    k.clay(tube([(*q, .07) for q in lip+lip[:1]], 0).shift(lambda q: .014*np.sin(np.arctan2(q[:, 1]-1.1, q[:, 0])*26+q[:, 2]*50)), lit(*WICKER[:2], .45, .5), 420, .026, "straw", .1)
    k.use("wood").lathe((0, 1.1, 1.93), [(.05, 0), (.4, .0), (.42, .06)], "5a3318", 16)
    k.lathe((0, 1.1, 2.98), [(.68, 0), (.02, .02)], "2a1218", 16)
    for x, y, z, r in ((-.33, .95, 3.12, .27), (.3, .9, 3.14, .28), (.0, 1.3, 3.13, .28), (-.02, .98, 3.38, .26), (.42, 1.28, 3.08, .2), (-.42, 1.32, 3.07, .2)):
        if z > 3.3 or y < 1:
            bomb(k, (x, y, z), r, 11)
        else:
            cherry(k, (x, y, z), r, n=10)
    for s in (-1, 1):
        k.use("leather").path([(s*.42, .72, 3.0), (s*.6, .35, 3.13), (s*.7, -.1, 3.02), (s*.74, -.5, 2.6)], .055, LEATHER_LIT, 6)

    giant_belly(p)
    giant_head(p)
    left = Clay("Wurfarm", (-1.02, .02, 2.5), p)
    giant_arm(left, -1, (-1.62, -.12, 1.92), (-1.62, -.56, 1.78), (-1.6, -.84, 1.82), 0)
    b = Clay("Kirsche", (-1.6, -1.0, 2.12), left)
    bomb(b, (-1.6, -1.0, 2.22), .32)
    right = Clay("Werkzeug", (1.053, 0, 2.438))
    elbow = ("elbow", (1.62, -.08, 1.98), lambda q: ease((2.12-q[2])/.25) if q[2] < 2.2 and q[1] > -.6 else float(q[1] <= -.6))
    right.bend(("hand", (1.68, -.5, 1.72), lambda q: ease((-.42-q[1])/.12)), elbow)
    giant_arm(right, 1, (1.66, -.1, 1.9), (1.68, -.5, 1.72), (1.7, -.76, 1.72), 1)
    right.bend(("hand", (1.68, -.5, 1.72), 1), elbow[:2]+(1,))
    uprooted(right, (1.66, -.98))
    own = ["Koerper", "BeinL", "BeinR", "Bauch", "Kopf", "Kiefer", "Kiepe", "Wurfarm", "Kirsche", "Werkzeug"]
    bake(Clay.parts, reach=.8, rays=44, strength=.75, seen={**{name: [name] for name in own}, "Koerper": ["Koerper", "Bauch"], "Kiefer": ["Kiefer", "Kopf"], "Kopf": ["Kopf", "Kiefer"], "Flamme": []})


def uprooted(p, at):
    """His club was the prettiest cherry tree in the valley until this morning."""
    x, y = at
    trunk = tube([(x-.02, y, .95, .2), (x, y, 1.3, .15), (x+.02, y, 1.75, .14), (x-.01, y, 2.3, .15), (x+.05, y, 2.75, .17)], 6)
    bark = trunk
    for bend in ((-.32, -.1, 3.15), (.36, .02, 3.2), (.05, .22, 3.25)):
        bark = join(.08, bark, tube([(x+.04, y, 2.6, .12), (x+bend[0]*.6, y+bend[1]*.6, 2.88, .09), (x+bend[0], y+bend[1], bend[2], .05)], 4))
    for i, a in enumerate(angles(7)):
        r = .36+.1*(i % 2)
        bark = join(.05, bark, tube([(x, y, 1.02, .11), (x+cos(a)*r*.6, y+sin(a)*r*.6, .87-.03*(i % 3), .06), (x+cos(a+.3)*r, y+sin(a+.3)*r, .72-.06*(i % 3), .018)], 4))
    p.clay(bark.shift(lambda q: .012*np.sin(np.arctan2(q[:, 1]-y, q[:, 0]-x)*7+q[:, 2]*9)), lambda q, n: mix("4a2a22", "a8683f", .35+.35*n[:, 2]+.2*np.sin(q[:, 2]*40)*(np.sin(q[:, 2]*7) > .2)), 640, .032, "wood", .15)
    p.clay(ell((x, y, .98), (.3, .28, .15)).shift(lambda q: .05*noise(q, 11, 6)), lit("5a3018", "a5643a", .4, .4), 200, .035, "stone", .1)
    rng = np.random.default_rng(12)
    c = np.array([x+.02, y, 3.4])
    lobes = [(c+o, r) for o, r in (((0, 0, .1), .5), ((-.4, -.08, -.05), .37), ((.42, .02, .0), .38), ((.05, -.3, -.08), .36), ((.0, .32, .02), .36), ((-.12, .0, .42), .33), ((.24, .05, .4), .29))]
    crown = join(.12, *[ell(o, (r, r*.95, r*.86)) for o, r in lobes]).shift(lambda q: .035*noise(q, 9, 5))
    p.clay(crown, lambda q, n: mix("2f6b2a", "8cc23f", .3+.5*n[:, 2]+.15*noise(q, 8, 2)), 520, .045, "leaf", .3, wind=.16)
    hull = np.array([d/np.linalg.norm(d) for d in rng.normal(size=(100, 3))])
    seats = crown.on(c, hull)
    for q, d in zip(seats, crown.normal(seats)):
        along = V(d)*.35+V(rng.normal(size=3))*.55+V((0, 0, -.1))
        foliage(p, q-d*.03, along.normalized()*rng.uniform(.24, .34), .1, ("3f7f2c", ("9cc84a", "7fb53a", "c0d957")[int(rng.integers(3))]), .4)
    hull = np.array([d/np.linalg.norm(d) for d in rng.normal(size=(60, 3)) if d[2] < .9*np.linalg.norm(d)])
    placed = []
    for q in crown.on(c, hull):
        if len(placed) < 15 and all(np.linalg.norm(q-o) > .24 for o in placed):
            placed.append(q)
            cherry(p, q+(q-c)/np.linalg.norm(q-c)*.05, .085, (0, 0), stem=False, n=8)
