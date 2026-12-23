"""The jam thieves: Löffelfuß, Siebträger, Deckelsegler, Sahneschläger and Tante Einmach.

Every thief has four free parts, which fly off separately: two legs or wings, body and
tool. The head and the like hang under the body and only move with it. Within a part the
joints of forms.py bend jaw, lids, brows, ears, elbows, knees and whatever else is alive.
"""
from math import atan, cos, exp, pi, sin

import numpy as np
from mathutils import Euler, Matrix

from forms import Part, angles, curl, ease, radial, rgb, transform, V, Z
from clay import (Clay, Field, bake, block, both, curve, cut, ell, half, hoop, join, mirrored, mix, noise, tube, turn)

HOOD, HOOD_DEEP = "7a35b0", "4a1c78"
TUNIC, TUNIC_DEEP = "56268a", "32134f"
SKIN, SKIN_LIT = "301b45", "6a4394"
EAR = "c868b4"
LEATHER, LEATHER_LIT = "7a4326", "b3703c"
SOLE = "2a1830"
CREAM = "fff0cf"
SCARF, SCARF_DEEP = "ffbe2e", "e07f16"
GOLD = "ffb52e"
STEEL = "dfe9f2"
JAM, JAM_DEEP = "e0142f", "8d0626"
CLOTH_RED = "e23240"
HANDLE = "a33a4c"


def fade(top, low, z0, z1, seed=1, grain=.06):
    """Vertical gradient with a little hand-painted unevenness."""
    def paint(p, n):
        t = (p[:, 2]-z0)/(z1-z0)+grain*noise(p, 11, seed)
        return mix(low, top, t)
    return paint


def stocking(p, x, light, dark):
    """Slouching stripes."""
    for i in range(5):
        z = .475-i*.052
        p.clay(ell((x-.004*(i % 2), .012, z), (.098+.007*(i % 2), .098+.007*(i % 2), .037)),
               light if i % 2 else dark, 64, .012, edge=.02)


def boot(p, x):
    """Curled toe, floppy cuff and a bell."""
    toe = curve([(x, -.02, .115, .118), (x-.02, -.15, .1, .112), (x-.034, -.262, .112, .086),
                 (x-.04, -.334, .172, .052), (x-.038, -.336, .232, .032)], 5)
    shoe = join(.07, ell((x, .055, .105), (.112, .118, .108)), tube(toe, 0),
                tube([(x, .035, .12, .102), (x, .022, .225, .106)], 0))
    shoe = shoe.shift(lambda q: .006*np.sin(q[:, 2]*95+q[:, 1]*18)*np.clip((q[:, 2]-.13)/.07, 0, 1))
    shoe = cut(shoe, half((0, 0, .034), (0, 0, 1)), .012)
    p.clay(shoe, lambda q, n: mix(LEATHER, LEATHER_LIT, .35+q[:, 2]*1.6+.25*noise(q, 16, 3)-(q[:, 1] > .05)*.1),
           380, .013, "leather", .07)
    p.clay(hoop((x, .02, .258), .108, (.036, .034)).shift(lambda q: .007*np.sin(np.arctan2(q[:, 1], q[:, 0]-x)*7)),
           "cf8a4c", 130, .012, "leather")
    outline = join(.05, ell((x, .055, .03), (.128, .132, .05)), tube(toe[:12]*[1, 1, .3, 1.12], 0))
    p.clay(both(outline, both(half((0, 0, .05), (0, 0, 1)), half((0, 0, .002), (0, 0, -1)))), SOLE, 120, .012, "leather")
    p.use("gold").ball((x-.04, -.337, .252), .036, GOLD, 10)


def fingers(palm, curl):
    """Three fat fingers and a thumb. curl lists control points relative to the palm."""
    c = np.array(palm)
    parts = [ell(c, (.088, .078, .092))]
    for row in curl:
        parts.append(tube([(*(c+np.array(q[:3])), q[3]) for q in row], 4))
    return join(.014, *parts)


def paw(p, palm, curl):
    """Dark goblin hand, lighter at the back and the fingertips."""
    p.clay(fingers(palm, curl), lambda q, n: mix(SKIN, SKIN_LIT, .25+.45*n[:, 2]+(palm[1]-.05-q[:, 1])*2.2), 330, .011, "skin", .05)


def fist(p, grip):
    """Closed around a handle that stands at grip+(0, -.032, 0)."""
    paw(p, np.array(grip)+(0, .02, 0), [
        [(.05, -.02, .052, .038), (.052, -.092, .056, .037), (-.012, -.112, .056, .034)],
        [(.054, -.02, -.002, .039), (.056, -.098, -.002, .038), (-.014, -.118, -.002, .035)],
        [(.05, -.02, -.054, .037), (.05, -.09, -.056, .035), (-.012, -.108, -.056, .032)],
        [(-.054, .0, .038, .038), (-.066, -.07, .066, .035), (-.03, -.112, .098, .03)]])


def sleeve(p, rows, cuff, rot, low, trim=HOOD):
    p.clay(tube(rows, 5).shift(lambda q: .008*np.sin(q[:, 0]*52+q[:, 1]*44)),
           fade(TUNIC, TUNIC_DEEP, low, .95), 220, .014)
    p.clay(hoop(cuff, .071, .029, rot), trim, 100, .011)


def limb(joint_path, bent, hand=None):
    """Joints of an arm from shoulder over elbow to wrist. hand: where the fingers start to curl."""
    shoulder, elbow, wrist = (np.array(q, float) for q in joint_path)
    fore = wrist-elbow
    long = fore@fore
    half_way = lambda q: ease(((np.array(q)-elbow)@fore)/long*2.2+.45)
    joints = [("elbow", elbow, half_way if bent else 1)]
    if hand is not None:
        hand = np.array(hand, float)
        joints.insert(0, ("hand", hand, lambda q: ease((np.linalg.norm(np.array(q)-hand)-.05)/.1)))
    return joints+[("shoulder", shoulder, 1)]


def walker(p, knee, foot, toe, size=1.):
    """Joints of a leg. The toes start in front of their pivot."""
    p.bend(("toe", toe, lambda q: ease((toe[1]/size+.02-q[1]/size)/.1)),
           ("foot", foot, lambda q: ease((foot[2]/size+.06-q[2]/size)/.07)),
           ("knee", knee, lambda q: ease((knee[2]/size+.06-q[2]/size)/.12)))


def right_arm(p):
    """The arm with the tool. The handle stands at x=.485, y=-.347. What is added next hangs on the wrist."""
    elbow = ("elbow", (.475, -.12, .73), lambda q: ease((-.05-q[1])/.12))
    p.bend(elbow)
    sleeve(p, [(.27, 0, .875, .108), (.41, -.03, .79, .092), (.475, -.14, .72, .082), (.482, -.235, .72, .074)],
           (.482, -.248, .72), (pi/2, 0, 0), .64)
    p.bend(("hand", (.484, -.25, .72), 1), elbow)
    fist(p, (.485, -.335, .725))


def cowl(p, solid, opening, look, tris=820, rolled=340, aim=(0, 0, 1.18), top=HOOD):
    """Hood with a rolled rim around the face."""
    p.clay(cut(solid, opening, .035), fade(top, HOOD_DEEP, .85, 1.55), tris, .016)
    rim = solid.on(aim, look)
    rim = np.vstack([rim, rim[:1]])
    p.clay(tube([(*q, .034) for q in rim], 0).shift(lambda q: .004*np.sin(q[:, 0]*40+q[:, 2]*33)), "9a52d1", rolled, .012)


def rim_look(w=.36, h=.288, drop=.02):
    return [(cos(a)*w, -.33, sin(a)*h-drop+.018*cos(a*2)) for a in angles(34)]


def skin(p, field, tris=760, h=.012):
    p.clay(field, lambda q, n: mix(SKIN, SKIN_LIT, .12+.42*np.clip(n[:, 2], 0, 1)+.12*noise(q, 9, 4)), tris, h, "skin", .04)


def fixed(joints, at):
    """The same joints for something hard: all of it follows the point it grows from."""
    return [(name, pivot, w(at) if callable(w) else w) for name, pivot, w in joints]


def muscles(line, brows=(), hinge=(0, -.02, 1.12), size=1., deep=0.):
    """Joints under the skin of a face: corners of the mouth, brows and the jaw below the mouth line.

    line: x, z along the mouth. deep: how far forward the corners and brows have their pivots.
    Without a hinge the jaw is a part of its own.
    """
    xs, zs = line[:, 0], line[:, 1]
    middle, wide = (xs[0]+xs[-1])/2, (xs[-1]-xs[0])/2
    spot = lambda x, z, rx, rz: lambda q: exp(-((q[0]-x)/rx/size)**2-((q[2]-z)/rz/size)**2)*(q[1] < deep+.05*size)

    def jaw(q):
        below = ease((np.interp(q[0], xs, zs)+.01*size-q[2])/(.04*size))
        return below*max(0., 1-(abs(q[0]-middle)/wide)**3)*ease((hinge[1]+.12*size-q[1])/(.2*size))
    joints = [(f"mouth_{side}", (x, deep, z), spot(x, z, .085, .075)) for side, x, z in (("l", xs[0], zs[0]), ("r", xs[-1], zs[-1]))]
    joints += [(f"brow_{'l' if x < 0 else 'r'}", (x, deep, z), spot(x, z, .12, .06)) for x, z in brows]
    return (*joints, ("jaw", hinge, jaw)) if hinge else tuple(joints)


def bite(p, face, line, rows, gold=-1, aim=(0, -.05, 1.12), tris=760, brows=()):
    """Cut a mouth along x, z, radius and fill it with teeth. Returns its points and the joints.

    rows: place along the mouth, width, length and 1 for the upper or -1 for the lower jaw.
    """
    at = face.on(aim, [(x*1.02, -.36, z-aim[2]) for x, z, _ in line])
    joints = muscles(line, brows)
    p.bend(*joints)
    skin(p, cut(face, tube([(*q, r) for q, r in zip(at, line[:, 2])], 0), .018), tris)
    inner = face.shift(lambda q: -.028+0*q[:, 0])
    p.clay(both(inner, tube([(*q, r+.02) for q, r in zip(at, line[:, 2])], 0)), "7c1238", 130, .012, "gloss")
    # Roots hide behind the lip.
    for i, (t, wide, long, up) in enumerate(rows):
        j = t*(len(line)-1)
        q, r = at[int(round(j))], line[int(round(j)), 2]
        flank = at[min(int(j)+2, len(at)-1)]-at[int(j)-1]
        drop = np.cross(flank/np.linalg.norm(flank), (0, 1, 0))
        drop *= -np.sign(drop[2])*up
        a = q-drop*(r*(.86 if up > 0 else .5))+(0, .008, 0)
        tooth = tube([(*a, wide), (*(a+drop*long*.6), wide*.82), (*(a+drop*long*1.25+(.004*(-1)**i, -.006, 0)), wide*.2)], 4, ((0, 1, 0), .6))
        p.bend(*fixed(joints, a))
        p.clay(tooth, GOLD if i == gold else "fff4d9", 52, .008, "gold" if i == gold else "gloss", .02)
    p.bend()
    return at, joints


def lashes(p, cover, c, slope, scale=1.):
    """A dark lash line makes a closed eye readable from far away."""
    edge = [(cos(a), -sin(a), slope*cos(a)-.12*sin(a)) for a in np.linspace(.12, pi-.12, 9)]
    p.use("skin").path(cover.on(c, edge), [r*scale for r in (.004, .009, .011, .012, .012, .012, .011, .009, .004)], "190b24", 5)


def eye(p, c, size, tilt, gaze, lid=(.036, .5), pupil=(.033, .052), colors=("ff8a12", "ffe25a"), shadow="8453b8", scale=1.):
    """Eyeball, slit pupil, catchlight and two lids that slide around the ball.

    gaze: a point the pupil looks at. lid: height of the upper edge over the centre and its slant,
    positive frowns, negative worries.
    """
    c = np.array(c, float)
    s, k = (1 if c[0] > 0 else -1), size*scale
    side = "r" if s > 0 else "l"
    ball = ell(c, (.099*k, .064*scale, .106*k), tilt)
    frame = (tuple(turn(tilt)[:, 1]), .064/.102/size)
    ahead = np.array(gaze, float)-c
    ahead /= np.linalg.norm(ahead)
    p.bend().clay(ball, lambda q, n: mix(*colors, .5+(c[2]-q[:, 2])*6/scale), 180, .011*scale, "glow", 0, 0)
    at = ball.on(c, [ahead])[0]
    p.bend(("pupil", at, 1), ("gaze", c, 1), frame=frame)
    p.clay(ell(at+(0, .009*scale, 0), (pupil[0]*k, .017*scale, pupil[1]*k), tilt), "190b24", 70, .007*scale, "gloss", 0, 0)
    shine = ball.on(c, [ahead+np.array([-.2, 0, .12])])[0]
    p.bend(("pupil", shine, 1), ("gaze", c, .5), frame=frame)
    p.use("gloss").ball(shine+(0, -.004*scale, 0), (.019*scale, .008*scale, .023*scale), "ffffff", 8, shade=0)
    paint = lambda q, n: mix(SKIN, shadow, .3+.6*n[:, 2])
    cover = ell(c, (.114*k, .087*scale, .12*k), tilt)
    p.bend((f"lid_{side}", c, 1), frame=frame)
    p.clay(cut(cover, half(c+(0, 0, lid[0]*scale), (-s*lid[1], -.12, 1)), .012*scale), paint, 170, .011*scale, "skin", .05)
    lashes(p, cover, c+(0, 0, lid[0]*scale), s*lid[1], scale)
    p.lids[f"lid_{side}"] = atan(s*lid[1])
    p.bend(("under", c, 1), frame=frame)
    p.clay(cut(ell(c, (.111*k, .08*scale, .117*k), tilt), half(c+(0, 0, -.078*k), (0, .1, -1)), .012*scale), paint, 80, .011*scale, "skin", .05)
    p.bend()


def brow(p, s, c, y=0.):
    """What is added next hangs on one brow."""
    return p.bend((f"brow_{'r' if s > 0 else 'l'}", (c[0], y, c[2]), 1))


def scarf(p, tails, r=(.29, .26), z=.93, tris=620):
    wrap = hoop((0, -.01, z), r, (.09, .066), (.1, 0, 0))
    wrap = wrap.shift(lambda q: .009*np.sin(np.arctan2(q[:, 1], q[:, 0])*5+q[:, 2]*60)+.004*np.sin(q[:, 2]*110+np.arctan2(q[:, 1], q[:, 0])*2))
    p.clay(wrap, fade(SCARF, SCARF_DEEP, z-.07, z+.05), tris, .013, edge=.03)
    for row, sway in tails:
        root = np.array(row[0][:3])
        p.bend(*curl("scarf", [q[:3] for q in row]))
        p.clay(tube(row, 5, ((-.2, 1, .7), .3)).shift(lambda q: .006*np.sin(q[:, 0]*70)),
               fade(SCARF, SCARF_DEEP, .66, z), 120, .012, edge=.08,
               wind=lambda q, o=root, k=sway: float(np.clip((V(q)-V(o)).length*k, 0, 1)))
    p.bend()


def on_foot(paint):
    """Legs for everybody who walks. paint(part, x) dresses one of them."""
    x = -.165
    p = Clay("BeinL", (x, 0, .51))
    walker(p, (x, 0, .36), (x, .02, .17), (x-.03, -.24, .08))
    paint(p, x)
    mirrored(p, "BeinR")


def torso():
    """Body and head, which turns on the neck."""
    p = Clay("Koerper")
    return p, Clay("Kopf", (0, .02, .95), p)


def grin():
    p, head = torso()
    # --- tunic: a pear with a lopsided, ragged hem
    trunk = join(.12, ell((0, .035, .62), (.345, .29, .27)), ell((0, .02, .84), (.285, .235, .2)),
                 ell((-.27, 0, .87), (.12, .12, .115)), ell((.27, 0, .87), (.12, .12, .115)))

    def folds(q):
        a = np.arctan2(q[:, 1], q[:, 0])
        low = np.clip((.66-q[:, 2])/.25, 0, 1)
        return .016*low*np.sin(a*9+1.2*np.sin(q[:, 2]*9))+.006*np.sin(q[:, 2]*46+3*np.sin(a*2))*np.clip((q[:, 2]-.7)/.1, 0, 1)
    tunic = trunk.shift(folds)
    p.clay(tunic, fade(TUNIC, TUNIC_DEEP, .4, .95), 560, .016)
    skirt = both(join(.02, ell((0, .035, .53), (.385, .33, .19))),
                 half((0, 0, .55), (0, 0, 1))).shift(folds)
    hem = cut(skirt, ell((0, .035, .36), (.33, .28, .17)), .02)
    for i, a in enumerate(angles(11)):
        r = .36+.02*(i % 2)
        hem = cut(hem, ell((cos(a+.2)*r, .035+sin(a+.2)*r*.86, .385), (.052+.016*(i % 3), .052+.016*(i % 3), .062+.022*(i % 2))), .02)
    p.clay(hem, fade(HOOD, TUNIC_DEEP, .37, .56), 420, .014)

    # --- belt with an oversized buckle and two stolen cherries
    ring = trunk.shift(lambda q: .02+0*q[:, 0]).on((0, .035, .575), [(cos(a), sin(a), 0) for a in angles(26)])
    belt = tube([(*q, .034) for q in np.vstack([ring, ring[:1]])], 0, ((0, 0, 1), 1.32))
    p.clay(belt, LEATHER, 220, .013, "leather", .1)
    p.use("gold")
    front = ring[np.argmin(ring[:, 1])]
    y = front[1]-.028
    p.clay(cut(block((0, y, .575), (.168, .05, .142), .024), block((0, y, .575), (.094, .2, .07), .014), .008), GOLD, 170, .008)
    p.rod((-.052, y-.012, .575), (.056, y-.02, .575), .011, GOLD, 6)
    # A pouch for whatever is not nailed down.
    o = trunk.on((0, .035, .5), [(-.3, -.2, 0)])[0]
    yaw = (.0, 0, -.98)
    bag = join(.04, block(o+(-.035, -.022, -.0), (.155, .1, .15), .045, yaw), ell(o+(-.035, -.022, -.045), (.082, .06, .06), yaw))
    p.clay(bag, lambda q, n: mix(LEATHER, LEATHER_LIT, .3+.5*n[:, 2]), 150, .012, "leather", .08)
    p.clay(block(o+(-.04, -.027, .045), (.178, .118, .078), .03, yaw), "cf8a4c", 90, .012, "leather", .08)
    p.use("gold").ball(o+(-.088, -.06, .02), .02, GOLD, 8)

    # --- strap across the chest carrying the jar
    strap = [(.23, .16, .98), (.26, -.05, .985), (.16, -.2, .87), (0, -.28, .74), (-.17, -.255, .645), (-.31, -.06, .59)]
    path = curve(strap, 5)
    centre = np.array([0, .03, 0])
    lay = []
    for q in path:
        o = centre+[0, 0, q[2]]
        lay.append(trunk.on(o, [q-o])[0]+(q-o)/np.linalg.norm(q-o)*.012)
    p.clay(tube([(*q, .029) for q in lay], 0, ((.45, 0, .9), 1.25)), LEATHER_LIT, 150, .013, "leather", .1)

    # --- free arm: reaching out, itching to grab
    bones = ((-.25, 0, .87), (-.445, -.07, .74), (-.455, -.228, .748))
    p.bend(*limb(bones, True))
    sleeve(p, [(-.27, .0, .875, .108), (-.41, -.02, .775, .09), (-.462, -.13, .72, .08), (-.455, -.215, .745, .072)],
           (-.455, -.228, .748), (pi/2-.13, 0, 0), .66)
    p.bend(*limb(bones, False, (-.452, -.33, .785)))
    paw(p, (-.452, -.312, .775), [
        [(-.052, -.035, .05, .04), (-.082, -.1, .1, .037), (-.066, -.166, .105, .029)],
        [(-.004, -.04, .06, .041), (-.008, -.11, .125, .038), (.004, -.182, .125, .029)],
        [(.046, -.035, .046, .039), (.068, -.1, .088, .036), (.066, -.162, .088, .028)],
        [(.054, .0, -.04, .038), (.09, -.072, -.052, .035), (.086, -.126, -.028, .028)]])
    p.bend()

    # Everything from here up to the scarf turns with the head.
    p, chest = head, p
    # --- hood with a drooping tip
    skull = join(.1, ell((0, .02, 1.2), (.405, .375, .345)), ell((0, .06, 1.33), (.33, .32, .27)))
    tail = tube([(0, .08, 1.43, .23), (.02, .23, 1.6, .155), (.07, .4, 1.63, .1), (.13, .53, 1.52, .068), (.155, .565, 1.38, .046)], 6)
    solid = join(.13, skull, tail)

    def drape(q):
        back = np.clip((q[:, 1]+.05)/.3, 0, 1)
        return .011*back*np.sin(q[:, 2]*34+5*q[:, 0])+.007*np.sin(q[:, 0]*21+q[:, 2]*8)*np.clip((q[:, 2]-1.35)/.1, 0, 1)
    solid = solid.shift(drape)
    p.bend(*curl("tip", [(0, .1, 1.5), (.02, .23, 1.6), (.07, .4, 1.63), (.13, .53, 1.52), (.158, .575, 1.27)]))
    cowl(p, solid, ell((0, -.43, 1.165), (.33, .28, .262)), rim_look())
    p.use("gold").ball((.158, .572, 1.318), .062, GOLD, 14)
    p.use("leather").ball((.158, .575, 1.268), .018, SOLE, 8)
    p.bend()
    # A stitched patch on the crown.
    patch = solid.on((0, .02, 1.25), [(.25+.095*cos(a)*(1+.12*cos(4*a)), -.06+.05*sin(a)*2, .24-.03*cos(a)) for a in angles(16)])
    mid = patch.mean(0)
    out = (mid-(0, .02, 1.25))/np.linalg.norm(mid-(0, .02, 1.25))
    p.use("cloth").add([mid+out*.022, *(patch+out*.011), *(patch-out*.02)],
                       [(0, i+1, (i+1) % 16+1) for i in range(16)]+[(i+1, i+17, (i+1) % 16+17, (i+1) % 16+1) for i in range(16)],
                       "d2529a", True)
    for i in range(0, 16, 2):
        q = patch[i]
        d = (mid-q)/np.linalg.norm(mid-q)
        p.rod(q+out*.014-d*.018, q+out*.02+d*.022, .0065, CREAM, 5)

    # --- ears poking through the hood
    for s in (-1, 1):
        lift = .03 if s > 0 else -.02
        tip = np.array([s*.79, .1, 1.42+lift])
        root = np.array([s*.37, .02, 1.225])
        p.bend(*curl("ear_r" if s > 0 else "ear_l", [root, (s*.5, .02, 1.3+lift*.5), (s*.64, .055, 1.375+lift), tip], reach=.3))
        ear = tube([(*root, .1), (s*.5, .02, 1.3+lift*.5, .112), (s*.64, .055, 1.375+lift, .066), (*tip, .014)], 6, ((0, 1, .1), .42))
        hollow = tube([(s*.42, -.052, 1.24, .058), (s*.52, -.052, 1.3+lift*.5, .072), (s*.65, .012, 1.373+lift, .032)], 5, ((0, 1, .1), .5))
        ear = cut(ear, hollow, .02)
        if s < 0:
            ear = cut(ear, ell((-.61, .04, 1.445), (.032, .1, .05), (0, .5, 0)), .012)  # An old bite.
        p.clay(ear, lambda q, n, h=hollow: mix(SKIN_LIT, EAR, np.clip(.75-h(q)*42, 0, 1)), 230, .011, "skin", .04)
        if s > 0:
            p.use("gold").ring((.585, -.015, 1.235), .047, .0125, GOLD, 14, (pi/2, 0, .3), 7)
        p.bend().clay(hoop((s*.405, .025, 1.24), .098, .026, (0, pi/2-.25*s, 0)), "9a52d1", 90, .012)

    # --- face
    face = join(.06, ell((0, -.05, 1.155), (.355, .285, .275)), ell((0, -.27, 1.05), (.225, .09, .115)),
                ell((-.14, -.285, 1.335), (.12, .05, .04), (0, .42, 0)), ell((.14, -.285, 1.335), (.12, .05, .04), (0, -.42, 0)))
    line = curve([(-.272, 1.122, .01), (-.222, 1.05, .034), (-.12, .995, .058), (.02, .984, .068), (.15, 1.018, .056),
                  (.238, 1.088, .03), (.284, 1.17, .009)], 6)
    at, joints = bite(p, face, line, [(.17, .024, .034, 1), (.27, .031, .05, 1), (.375, .035, .058, 1), (.485, .034, .044, 1),
                              (.595, .037, .062, 1), (.705, .033, .05, 1), (.805, .026, .038, 1),
                              (.33, .026, .03, -1), (.44, .029, .036, -1), (.76, .026, .034, -1)], 5, brows=((-.14, 1.335), (.14, 1.335)))
    tongue = tube([(.0, at[20][1]+.05, .97, .045), (.04, -.36, .955, .044), (.082, -.402, .915, .041), (.094, -.4, .866, .029)], 6, ((0, 1, .5), .55))
    p.bend(*curl("tongue", [(.0, -.32, .97), (.04, -.37, .955), (.082, -.402, .915), (.094, -.4, .85)]), ("jaw", (0, -.02, 1.12), 1))
    p.clay(tongue, "f0587f", 130, .01, "gloss", .06)

    # --- eyes: big, amber, not quite the same size
    for s, big, lid in ((-1, 1.14, .036), (1, .98, .016)):
        eye(p, (s*.142, -.292, 1.232), big, (.08, s*.16, s*.24), (s*.092, -1.2, 1.2), (lid, .5))

    # --- jam: evidence around the mouth
    p.bend(*joints)
    for row in ([(-.292, 1.07, .014), (-.272, 1.03, .022), (-.235, .99, .016), (-.2, .965, .008)],
                [(.305, 1.12, .012), (.3, 1.06, .026), (.268, 1.01, .03), (.258, .95, .018)]):
        way = face.on((0, -.05, 1.12), [(x, -.34, z-1.12) for x, z, _ in row])
        p.clay(tube([(*q, r) for q, (_, _, r) in zip(way, row)], 5, ((0, 1, 0), .32)), JAM, 130, .01, "gloss", 0, 0)
    p.bend()

    p = chest
    # --- scarf
    scarf(p, [([(.16, .33, .9, .04), (.23, .45, .85, .058), (.3, .5, .72, .066)], .5),
              ([(.1, .34, .9, .04), (.095, .47, .825, .058), (.09, .53, .67, .066)], .5)])
    p.clay(ell((.13, .325, .93), (.066, .055, .058)), SCARF, 60, .012)

    # --- the loot: a jam jar with a gingham cap, slung over the back
    tilt = .16
    o = np.array([-.03, .43, .64])
    p.bend(("load", (0, .25, .95), 1))

    def jar(q):
        q = V(q)
        q.rotate(Euler((-.22, tilt, 0)))
        return V(o)+q
    rot = (-.22, tilt, 0)
    glass = [(.05, -.2), (.145, -.195), (.172, -.165), (.176, .05), (.165, .1), (.125, .14), (.125, .175)]
    p.use("gloss").lathe(o, glass, JAM, 20, rot, shade=.42)
    for z in (-.14, .055):
        p.use("gloss").ring(jar((0, 0, z)), .172, .011, "ff5a62", 20, rot, 5)
    # Gingham as real squares of paint on a pleated cap.
    n = 28
    radii = [(0, .235), (.06, .232), (.115, .218), (.152, .188), (.16, .15), (.2, .108), (.222, .088)]
    points, colors, faces = [], [], []
    for i in range(len(radii)-1):
        for j in range(n):
            quad = []
            for (r, z), a in ((radii[i], j), (radii[i+1], j), (radii[i+1], j+1), (radii[i], j+1)):
                t = a*2*pi/n
                frill = 1+(.085*sin(t*9) if r > .19 else 0)
                quad.append(jar((r*frill*cos(t), r*frill*sin(t), z)))
            check = (i % 2)+(j//2 % 2)
            faces.append(tuple(range(len(points), len(points)+4)))
            points += quad
            colors += [rgb((CREAM, "f58a8a", CLOTH_RED)[check])]*4
    p.use("cloth").add(points, faces, colors, False)
    p.use("leather").ring(jar((0, 0, .15)), .15, .014, "d9a55c", 18, rot, 6)
    label = [jar((.175*sin(t)*1.02, .175*cos(t)*1.02, z)) for t in np.linspace(-.62, .62, 7) for z in (-.115, .03)]
    p.use("cloth").add(label, [(i*2, i*2+1, i*2+3, i*2+2) for i in range(6)], CREAM, True, .05)
    for s in (-1, 1):
        p.use("gloss").ball(jar((s*.03, .182, -.062)), (.026, .012, .026), JAM_DEEP, 10, rot)
        p.use("cloth").path([jar((s*.03, .186, -.04)), jar((s*.018, .188, -.012)), jar((0, .186, .008))], .005, "4d7a2c", 4)
    p.bend()


def spoon():
    p = Clay("Werkzeug", (.37, -.1, .884))
    right_arm(p)
    # A serving spoon nearly as tall as its owner.
    x, y = .485, -.347
    lean = lambda z: x+.05*(z-.72)
    stem = [(lean(.40), y+.004, .4, .047), (lean(.47), y+.004, .47, .036), (lean(.6), y, .6, .026),
            (lean(.85), y, .85, .025), (lean(1.05), y+.006, 1.05, .03), (lean(1.17), y+.024, 1.17, .042)]
    c = np.array([lean(1.41), y-.004, 1.41])
    rot = (.09, .05, 0)
    scoop = cut(ell(c, (.196, .092, .275), rot), ell(c+(0, -.062, .006), (.168, .093, .245), rot), .012)
    spoon = join(.05, scoop, tube(stem, 5))
    spoon = cut(spoon, ell(c+(.215, -.02, .1), (.035, .1, .045)), .02)  # Dented on someone's helmet.
    p.clay(spoon, STEEL, 640, .011, "steel", .05, .05)
    p.use("gold").ring((lean(.4), y-.036, .398), .021, .008, GOLD, 10, (pi/2, 0, 0), 6)
    jam = both(ell(c+(0, -.012, -.055), (.165, .055, .185), rot), ell(c, (.186, .083, .264), rot))
    lumps = join(.05, jam, ell(c+(-.04, -.045, -.05), (.07, .045, .062)), ell(c+(.055, -.04, -.12), (.06, .042, .05)),
                 tube([(c[0]-.1, y-.066, 1.25, .034), (c[0]-.106, y-.078, 1.17, .02), (c[0]-.107, y-.076, 1.115, .027)], 5))
    p.clay(lumps, lambda q, n: mix(JAM_DEEP, JAM, .5+.7*n[:, 2]), 260, .011, "gloss", .06)


def finish():
    bake(Clay.parts, seen={p.name: {"BeinL": ["BeinL", "BeinR"], "BeinR": ["BeinL", "BeinR"], "Werkzeug": ["Werkzeug"]}
                           .get(p.name, ["Koerper", "Kopf"]) for p in Clay.parts})


def laeufer():
    on_foot(lambda p, x: (stocking(p, x, CREAM, HOOD), boot(p, x)))
    grin()
    spoon()
    finish()


# --- Siebträger: a coward in house slippers behind a very big colander ------

FELT, FELT_DEEP = "6f9a3a", "3f6328"
PASTA, PASTA_LIT = "f0b94a", "ffe08c"


def slipper(p, x):
    """Felt house shoe with a pompom, worn down at the heel."""
    p.clay(tube([(x+.03, .01, .5, .078), (x+.012, .0, .32, .068), (x+.004, .022, .1, .06)], 5), SKIN, 130, .013, "skin", .04)
    for z, r in ((.235, .088), (.2, .098)):
        p.clay(ell((x+.004, .022, z), (r, r, .034)), CREAM, 60, .012)
    shoe = join(.06, ell((x, -.12, .09), (.128, .19, .095)), ell((x, .05, .08), (.108, .12, .08)))
    shoe = cut(shoe, ell((x, .065, .17), (.082, .115, .1)), .02)
    shoe = both(shoe, half((0, 0, .03), (0, 0, -1)), .01)

    p.clay(shoe, lambda q, n: mix(FELT_DEEP, FELT, .2+.8*n[:, 2]+.2*noise(q, 20, 3)), 330, .011, "fur", .06)
    p.clay(both(join(.05, ell((x, -.12, .03), (.14, .204, .05)), ell((x, .05, .03), (.12, .132, .05))),
                both(half((0, 0, .045), (0, 0, 1)), half((0, 0, .002), (0, 0, -1)))), SOLE, 110, .012, "leather")
    p.clay(ell((x, -.2, .2), .052).shift(lambda q: .009*noise(q, 70, 2)), SCARF, 100, .011, "fur", .05)


def colander(p):
    """Its bearer is terrified. The holes still laugh at you."""
    c = np.array([-.1, -.43, .66])
    bowl = both(cut(ell(c, (.5, .27, .5)), ell(c+(0, .03, 0), (.476, .262, .476)), .008), half(c, (0, 1, 0)), .01)
    bowl = cut(bowl, ell(c+(.3, -.27, -.3), (.1, .06, .13), (0, 0, .5)), .04)  # Somebody's boot.
    holes = [(cos(a)*.425, sin(a)*.425, .022) for a in angles(16)]
    holes += [(s*.155+dx, .1+dz, .036) for s in (-1, 1) for dx, dz in ((-.05, 0), (.05, 0), (0, .075), (0, -.075))]
    holes += [(sin(a)*.27, .02-cos(a)*.27, .046) for a in np.linspace(-1.25, 1.25, 7)]
    spots = np.array(holes)

    def pattern(q):
        best = np.full(len(q), 9.)
        for x, z, r in spots:
            best = np.minimum(best, np.hypot(q[:, 0]-c[0]-x, q[:, 2]-c[2]-z)-r)
        return best
    shell = cut(bowl, Field(pattern, bowl.lo, bowl.hi), .006)
    first = len(p.points)
    p.clay(shell, lambda q, n: mix(STEEL, "8a93b8", .2+.35*noise(q, 5, 3)), 1650, .0105, "steel", 0, .1)
    # The smooth bowl's normals. Real ones would fold into stars around every hole.
    p.normals[first:] = [tuple(n) for n in bowl.normal(np.array([v+p.origin for v in p.points[first:]]))]
    # Burnt edges make the grin readable from far away.
    for x, z, r in holes:
        around = np.array([(x+cos(a)*w, z+sin(a)*w) for w in (r*.93, r+.011) for a in angles(9)])
        depth = -.27*np.sqrt(np.maximum(.01, 1-(around**2).sum(1)/.25))-.004
        ring = [V(c+(q[0], y, q[1])) for q, y in zip(around, depth)]
        p.use("steel").strips([ring[9:], ring[:9]], "2a2140", closed=True)
    p.clay(hoop(c+(0, .005, 0), .5, (.03, .03), (pi/2, 0, 0)), STEEL, 330, .013, "steel", 0, .12)
    for s in (-1, 1):
        a = c+(s*.5, .0, 0)
        p.clay(tube([(*(a+(0, 0, .13)), .024), (*(a+(s*.095, -.01, .12)), .024), (*(a+(s*.12, -.015, 0)), .026),
                     (*(a+(s*.095, -.01, -.12)), .024), (*(a+(0, 0, -.13)), .024)], 4), GOLD, 130, .011, "gold")
    # Yesterday's lunch still hangs in there.
    out = ell(c, (.5, .27, .5))
    p.use("gloss")
    for x, z, sway, long in ((-.39, .16, .03, .24), (.0, -.25, -.05, .24), (.1, -.23, .06, .17), (.3, .3, .02, .26), (.36, .22, -.03, .15)):
        a = out.on(c, [(x, -.27*(1-(x*x+z*z)/.25)**.5, z)])[0]
        rows = [a+(0, .03, .005), a+(0, -.022, 0)]
        for t in (.25, .5, .75, 1):
            low = np.array([a[0]-c[0]+sway*sin(t*4.5), 0, a[2]-c[2]-long*t])
            depth = -.27*max(.02, 1-(low[0]**2+low[2]**2)/.25)**.5
            rows.append(c+(low[0], depth-.017, low[2]))
        p.path(curve(rows, 2), .0135, PASTA_LIT, 4)
    # A basil leaf, the chef would be proud.
    a = out.on(c, [(.3, -.2, .08)])[0]
    p.use("leaf").leaf(a+(-.05, -.015, .05), a+(.1, -.01, -.03), .045, "7fbf3f")


def hide():
    p, head = torso()
    trunk = join(.12, ell((0, .05, .62), (.355, .3, .26)), ell((0, .03, .82), (.285, .24, .2)),
                 ell((-.25, 0, .85), (.12, .12, .115)), ell((.27, 0, .87), (.12, .12, .115)))
    folds = lambda q: .012*np.sin(np.arctan2(q[:, 1], q[:, 0])*8+np.sin(q[:, 2]*12))*np.clip((.75-q[:, 2])/.2, 0, 1)
    p.clay(trunk.shift(folds), fade(TUNIC, TUNIC_DEEP, .4, .95), 340, .016)
    hem = both(ell((0, .05, .52), (.385, .335, .2)), half((0, 0, .52), (0, 0, 1))).shift(folds)
    p.clay(cut(hem, ell((0, .05, .35), (.33, .28, .17)), .02), fade(HOOD, TUNIC_DEEP, .33, .53), 200, .015)

    # --- his unprotected side gets a pillow, tied on with kitchen string
    o = np.array([.02, .4, .62])
    pad = join(.1, *[ell(o+(x*.17, .02, z*.14), (.14, .125, .13)) for x in (-1, 1) for z in (-1, 1)], ell(o, (.25, .15, .22)))
    for x in (-1, 1):
        for z in (-1, 1):
            pad = join(.05, pad, ell(o+(x*.285, 0, z*.235), (.045, .035, .045)))
    pad = cut(pad, tube([(*(o+(-.4, .16, .01)), .018), (*(o+(0, .2, 0)), .024), (*(o+(.4, .16, .01)), .018)], 4), .05)
    p.clay(pad, lambda q, n: mix("e2cdb8", CREAM, .5+.6*n[:, 2]), 340, .013, "cloth", .06)
    for x in (-.24, -.13, -.02, .09, .2):  # Ticking
        line = pad.on(o+(x, 0, 0), [(0, cos(a), sin(a)*1.5) for a in np.linspace(-1.25, 1.25, 6)])
        p.use("cloth").path(line, .009, "8f6bc0", 4)
    ring = join(.0, trunk, pad).on((0, .05, .625), [(cos(a), sin(a), 0) for a in angles(30)])
    p.use("straw").path([*ring, ring[0]], .015, "d9a55c", 6)
    for s in (-1, 1):
        k = trunk.on((0, .05, .625), [(-.1, -1, 0)])[0]
        p.path(curve([k+(0, -.02, 0), k+(s*.07, -.045, .05), k+(s*.12, -.04, -.01), k+(0, -.03, -.01)], 4), .012, "d9a55c", 5)
    for a, b in (((.2, .5, .8), (.32, .6, .93)), ((-.24, .47, .47), (-.34, .56, .43))):  # Feathers escape.
        p.use("fur", lambda q, a=a: min(1., (V(q)-V(a)).length*3)).leaf(a, b, .03, "ffffff")
    p.use("cloth")

    # --- left arm clings to the rim from behind
    sleeve(p, [(-.25, .0, .86, .105), (-.41, .0, .84, .09), (-.5, -.12, .9, .08), (-.46, -.26, .99, .072)],
           (-.457, -.27, .995), (pi/2+.45, 0, 0), .66)
    p.bend(("hand", (-.45, -.33, 1.02), lambda q: ease((q[2]-1.03)/.06)))
    paw(p, (-.43, -.35, 1.03), [
        [(-.045, -.02, .03, .038), (-.062, -.1, .05, .037), (-.05, -.16, -.01, .031)],
        [(.0, -.02, .05, .04), (.0, -.11, .085, .038), (.006, -.175, .03, .031)],
        [(.05, -.02, .05, .038), (.064, -.1, .09, .036), (.064, -.165, .045, .03)]])
    p.bend()
    colander(p)
    scarf(p, [([(-.14, .33, .9, .04), (-.24, .44, .88, .058), (-.36, .53, .8, .066)], .5),
              ([(-.1, .34, .9, .04), (-.13, .48, .85, .056), (-.2, .6, .74, .06)], .5)], tris=320)

    # --- hood under a milk pan
    p = head
    solid = join(.1, ell((0, .03, 1.2), (.39, .365, .33)), ell((0, .06, 1.3), (.33, .32, .25)))
    solid = solid.shift(lambda q: .01*np.clip((q[:, 1]+.05)/.3, 0, 1)*np.sin(q[:, 2]*36+5*q[:, 0]))
    cowl(p, solid, ell((0, -.43, 1.2), (.335, .28, .27)), rim_look(.365, .295, 0), 360, 200)
    tilt = (.07, -.12, 0)
    pot = [(.35, .0), (.352, .022), (.325, .03), (.31, .05), (.3, .19), (.27, .235), (.06, .246), (0.001, .246)]
    p.use("steel").lathe((0, .04, 1.42), pot, STEEL, 20, tilt, shade=.3)
    p.use("steel").ring((0, .04, 1.425), .347, .014, "ffffff", 20, tilt, 4)
    # Handle for a pigtail, with the hook hole every pan has.
    grip = tube([(-.24, .16, 1.55, .035), (-.4, .32, 1.6, .034), (-.56, .47, 1.63, .046), (-.64, .55, 1.63, .04)], 5, ((0, 0, 1), .5))
    grip = cut(grip, ell((-.6, .51, 1.63), (.022, .022, .2)), .01)
    p.clay(grip, "4a2a3f", 210, .011, "leather", .06)
    for q in ((-.25, .19, 1.575), (-.3, .24, 1.59)):
        p.use("gold").ball(q, .016, GOLD, 8)
    p.use("gloss").path(curve([(.06, -.29, 1.62), (.1, -.33, 1.56), (.085, -.345, 1.48), (.12, -.36, 1.41), (.1, -.375, 1.36)], 3), .0125, PASTA_LIT, 5)
    p.path(curve([(.0, .0, 1.68), (.09, -.12, 1.675), (.02, -.22, 1.66), (.06, -.3, 1.6)], 3), .0125, PASTA, 5)

    # --- ears hang when he is scared, so always
    for s in (-1, 1):
        p.bend(*curl("ear_r" if s > 0 else "ear_l", [(s*.37, .03, 1.24), (s*.55, .04, 1.23), (s*.67, .07, 1.1), (s*.72, .06, .9)], reach=.3))
        ear = tube([(s*.35, .03, 1.24, .1), (s*.5, .03, 1.25, .108), (s*.64, .06, 1.15, .085), (s*.715, .08, 1.0, .05), (s*.72, .06, .9, .014)], 6, ((.35*s, 1, .1), .42))
        hollow = tube([(s*.44, -.035, 1.24, .05), (s*.53, -.03, 1.23, .066), (s*.655, .0, 1.13, .05), (s*.72, .03, 1.0, .024)], 5, ((.35*s, 1, .1), .5))
        p.clay(cut(ear, hollow, .02), lambda q, n, h=hollow: mix(SKIN_LIT, EAR, np.clip(.75-h(q)*42, 0, 1)), 190, .011, "skin", .04,
               wind=lambda q: max(0., 1.12-q[2])*.7)
        p.bend().clay(hoop((s*.395, .03, 1.24), .098, .026, (0, pi/2, 0)), "9a52d1", 90, .012)

    # --- face: all eyes, and a nose that hangs over the parapet
    face = join(.06, ell((0, -.04, 1.18), (.355, .285, .275)), ell((0, -.26, 1.05), (.2, .09, .1)))
    line = curve([(-.17, 1.045, .02), (-.09, 1.02, .032), (0, 1.028, .034), (.09, 1.014, .032), (.17, 1.045, .02)], 5)
    bite(p, face, line, [(t, .024, .024, up) for up in (1, -1) for t in (.2, .4, .6, .8)], 6, (0, -.05, 1.12), 560)
    p.bend(*curl("nose", [(0, -.29, 1.21), (0, -.42, 1.25), (.004, -.56, 1.245), (.012, -.68, 1.125)]))
    nose = tube([(0, -.26, 1.2, .07), (0, -.42, 1.25, .056), (.004, -.56, 1.245, .058), (.01, -.655, 1.19, .072), (.012, -.68, 1.125, .074)], 5)
    p.clay(nose, lambda q, n: mix(SKIN_LIT, "d0569a", (-.42-q[:, 1])*3+.3*n[:, 2]), 230, .011, "skin", .05)
    for s, big in ((-1, 1.2), (1, 1.32)):
        eye(p, (s*.158, -.285, 1.285), big, (.06, s*.16, -s*.1), (-.55, -1.2, 1.42), (.082, -.5), (.021, .026))
        brow(p, s, (s*.165, 0, 1.44)).clay(tube([(s*.075, -.325, 1.455, .013), (s*.165, -.345, 1.44, .023), (s*.27, -.29, 1.37, .013)], 5), "190b24", 70, .01, "fur")
    p.bend()


def rolling_pin():
    p = Clay("Werkzeug", (.37, -.1, .884))
    right_arm(p)
    lean = lambda z: np.array([.485+.07*(z-.72), -.347+.02*(z-.72), z])
    for low, high, rows in ((.5, .93, (.036, .044, .034)), (1.46, 1.66, (.034, .044, .036))):
        p.clay(tube([(*lean(z), r) for z, r in zip(np.linspace(low, high, 3), rows)], 4), HANDLE, 100, .011, "leather", .05)
    barrel = tube([(*lean(z), .112) for z in (.99, 1.22, 1.44)], 0)
    barrel = both(barrel, both(half(lean(.93), (-.07, -.02, -1)), half(lean(1.49), (.07, .02, 1))), .03)
    barrel = cut(barrel, ell(lean(1.4)+(.115, -.03, 0), (.045, .06, .05)), .015)  # Met a helmet once.
    p.clay(barrel, lambda q, n: mix("c98146", "f0b878", .5+.6*noise(q*(1, 1, .3), 16, 2)), 320, .012, "wood", .05)
    # Dough with a missing star.
    m = lean(1.17)
    dough = both(ell(m, (.128, .13, .13)), half(m+(0, -.05, 0), (.25, 1, 0)), .02).shift(lambda q: .01*noise(q, 22, 8))
    star = lambda q: .042+.02*np.cos(5*np.arctan2(q[:, 2]-m[2], q[:, 0]-m[0]+.02))
    hole = Field(lambda q: np.maximum(np.hypot(q[:, 0]-m[0]+.02, q[:, 2]-m[2])-star(q), q[:, 1]-m[1]), m-.3, m+.3)
    p.clay(cut(dough, hole, .008), "ffeac2", 260, .009, "cloth", .08)


def sieb():
    on_foot(slipper)
    hide()
    rolling_pin()
    finish()


# --- Deckelsegler: borrowed the lids of the two biggest jars, never had a lesson

ORANGE = "f7772f"


def graft(p, build, move):
    """Run build on a scratch part and add the result, moved by a 4x4 matrix."""
    piece = Clay("Rohling")
    Part.parts.pop()
    build(piece)
    turn = move.to_3x3()
    base = len(p.points)
    p.points += [move @ v-p.origin for v in piece.points]
    p.faces += [tuple(i+base for i in f) for f in piece.faces]
    p.normals += [n and tuple(turn @ V(n)) for n in piece.normals]
    p.grain += [tuple(turn @ V(g)) for g in piece.grain]
    p.pivots.update({name: move @ pivot-p.origin for name, pivot in piece.pivots.items()})
    p.rig += [[(joint, weight, move @ pivot-p.origin) for joint, weight, pivot in held] for held in piece.rig]
    for key in ("colors", "smooth", "slots", "sway", "flat"):
        getattr(p, key).extend(getattr(piece, key))


def lid_wing():
    p = Clay("FluegelL", (-.307, .022, 1.288))
    c, tilt = V((-.93, .074, 1.461)), (0, .29, 0)
    at = transform(c, tilt)
    rot = Euler(tilt).to_matrix()
    n = 30
    ring = lambda r, z, k=0: [at((r*(1+k*(i % 2))*cos(a), r*(1+k*(i % 2))*sin(a), z)) for i, a in enumerate(angles(n))]
    # Knurled gold skirt, rolled edges, cream enamel inside with an old jam ring.
    p.use("gold").strips([ring(.58, -.095), ring(.598, -.108), ring(.614, -.095), ring(.6, -.075, .025), ring(.6, .0, .025), ring(.617, .02),
                          ring(.6, .034), ring(.565, .03)], GOLD, closed=True, shade=.3)
    p.use("enamel").strips([ring(.5, .012), ring(.572, .0), ring(.58, -.095)], "fff0d8", closed=True, shade=.1)
    p.use("gloss").strips([ring(.44, .012), ring(.47, -.004), ring(.5, .01)], ORANGE, closed=True, shade=0)
    p.use("enamel").strips([[at((0, 0, .036))], ring(.2, .03), ring(.44, .012)], "fff0d8", closed=True, shade=.05)
    for a in (.5, 2.1, 3.6, 5.2):  # The lugs that make it twist off.
        p.use("gold").path([at((.57*cos(a+d), .57*sin(a+d), -.085)) for d in (-.14, 0, .14)], [.012, .032, .012], GOLD, 5)
    smear = join(.05, *[ell(at((x, y, .012)), (r, r*.8, .02), tilt) for x, y, r in ((-.2, .12, .12), (-.1, .17, .08), (-.27, .02, .07), (.16, -.2, .06))])
    p.clay(smear, JAM, 150, .014, "gloss", .02, 0)
    # Gingham, printed straight across the tin.
    m = 12
    def print_at(i, j):
        u, v = i/m*2-1, j/m*2-1
        x, y = u*(1-v*v/2)**.5, v*(1-u*u/2)**.5
        return at((x*.568, y*.568, .03+.115*(1-x*x-y*y)**.8 if x*x+y*y < 1 else .03))
    points, faces, paint = [], [], []
    for i in range(m):
        for j in range(m):
            k = len(points)
            points += [print_at(i, j), print_at(i+1, j), print_at(i+1, j+1), print_at(i, j+1)]
            faces.append((k, k+1, k+2, k+3))
            paint += [rgb((CREAM, "fbab78", ORANGE)[i % 2+j % 2])]*4
    hill = [tuple((rot @ V(((q-c).dot(rot.col[0])*.5, (q-c).dot(rot.col[1])*.5, 1))).normalized()) for q in points]
    p.use("enamel").add(points, faces, paint, True, 0, normals=hill)
    # Dent from the last landing, spar from a cooking spoon, held by string.
    spar = tube([(-.24, .06, 1.215, .05), (-.5, .066, 1.296, .038), (-.8, .07, 1.376, .036), (-1.02, .074, 1.436, .05), (-1.2, .076, 1.49, .062), (-1.31, .078, 1.523, .035)],
                5, ((.29, 0, -1), .6))
    p.clay(spar, lambda q, n: mix("a9683a", "e2a45f", .5+.5*noise(q*(.4, 1, 1), 18, 3)), 170, .012, "wood", .05, grain=(1, 0, .28))
    for x, z in ((-.62, 1.33), (-.95, 1.418)):
        for d in (-.018, .018):
            p.use("straw").ring((x+d, .07, z), .056, .013, "e9c98f", 9, (0, pi/2-.28, 0), 4)
    p.clay(ell((-.262, .055, 1.222), (.085, .1, .085)), TUNIC, 90, .014)  # Knotted to the shoulder.
    mirrored(p, "FluegelR")


def stowaway():
    p, head = torso()
    trunk = join(.12, ell((0, .03, .64), (.29, .25, .25)), ell((0, .02, .84), (.27, .22, .19)), ell((0, .1, .5), (.24, .22, .17)),
                 ell((-.25, 0, .87), (.11, .11, .11)), ell((.27, 0, .87), (.12, .12, .115)))
    folds = lambda q: .007*np.sin(q[:, 2]*44+3*np.sin(np.arctan2(q[:, 1], q[:, 0])*2))
    p.clay(trunk.shift(folds), fade(TUNIC, TUNIC_DEEP, .4, .95), 320, .015)
    ring = trunk.shift(lambda q: .02+0*q[:, 0]).on((0, .05, .565), [(cos(a), sin(a), .06*sin(a)) for a in angles(24)])
    p.clay(tube([(*q, .03) for q in np.vstack([ring, ring[:1]])], 0, ((0, 0, 1), 1.3)), LEATHER, 190, .013, "leather", .1)
    y = ring[:, 1].min()
    p.use("gold").ring((0, y-.02, .56), .062, .018, GOLD, 12, (pi/2, 0, 0), 6)

    # --- two straps hold the harness, a cork is his life jacket
    for s in (-1, 1):
        lay = trunk.on((0, .03, .72), [(s*.24, .1, .3), (s*.2, -.12, .24), (s*.14, -.3, .08), (s*.1, -.3, -.08)])
        p.clay(tube([(*(q+(0, -.004, 0)), .026) for q in lay], 3, ((0, 1, .3), .6)), LEATHER_LIT, 90, .012, "leather", .1)
    o = np.array([0, .3, .72])
    p.use("wood").lathe(o+(0, 0, -.16), [(.1, 0), (.115, .02), (.135, .3), (.125, .32), (.001, .322)], "d9a874", 14)
    for i in range(9):
        a, z = i*2.4, -.12+i*.031
        p.use("wood").ball(o+(cos(a)*(.12+z*.05), sin(a)*(.12+z*.05), z), (.018, .018, .011), "8f5f3a", 6)

    # --- legs trail behind, one boot is already lost
    kick = lambda a: Matrix.Translation((0, .13, .52)) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Translation((0, 0, -.5))
    hip = lambda q, side, x: q.bend((f"leg_{side}", (x, 0, .52), 1))
    graft(p, lambda q: (hip(q, "l", -.15), stocking(q, -.15, CREAM, ORANGE), boot(q, -.15)), kick(.95))

    def barefoot(q):
        hip(q, "r", .15)
        for i in range(8):
            z = .475-i*.05
            q.clay(ell((.15, .012, z), (.09-.002*i, .09-.002*i, .036)), CREAM if i % 2 else ORANGE, 44, .012, edge=.02)
        q.clay(join(.05, ell((.15, .02, .085), (.08, .095, .075)), ell((.155, -.1, .06), (.078, .12, .058))), ORANGE, 160, .012, edge=.04)
        for i in range(3):
            q.use("skin").ball((.115+i*.04, -.21+.012*i, .066), (.03-.004*i, .034, .032-.004*i), SKIN_LIT, 8)
    graft(p, barefoot, kick(.62))

    # --- the rudder is a paper doily
    c = V((0, .22, .5))
    fan = lambda r, a: c+V((sin(a)*r, cos(a)*r*.93, .1*r+.09*cos(a*2)*r+.03*(r > .35)*sin(a*9)))
    p.use("cloth", lambda q: max(0., (V(q)-c).length-.2)*.5)
    steps = 27
    for k, (r0, r1) in enumerate(((.05, .26), (.26, .37), (.37, .48), (.48, .58))):
        for i in range(steps):
            if k == 1 and i % 3 == 1 or k == 2 and i % 3 != 1 and i % 2:
                continue
            a, b = (-1.15+2.3*(i+d)/steps for d in (0, 1))
            edge = [r1+(.035*abs(sin((i+d)*pi/3)) if k == 3 else 0) for d in (0, 1)]
            p.add([fan(r0, a), fan(r0, b), fan(edge[1], b), fan(edge[0], a)], [(0, 1, 2, 3)], ("fffaf0", "ffe9cf")[k % 2], True, 0)

    # --- the free hand waves to the crowd
    bones = ((-.24, 0, .87), (-.42, -.1, .81), (-.418, -.255, .945))
    p.bend(*limb(bones, True))
    sleeve(p, [(-.25, .0, .87, .1), (-.4, -.06, .8, .086), (-.44, -.18, .84, .078), (-.42, -.25, .93, .07)],
           (-.418, -.255, .945), (pi/2-1.1, 0, 0), .66)
    p.bend(*limb(bones, False, (-.415, -.28, .99)))
    paw(p, (-.415, -.29, 1.02), [
        [(-.05, .0, .05, .038), (-.09, -.005, .12, .036), (-.12, -.01, .175, .03)],
        [(-.005, .0, .06, .04), (-.01, .0, .14, .038), (-.012, -.01, .2, .031)],
        [(.045, .0, .05, .038), (.075, -.005, .12, .036), (.1, -.015, .17, .03)],
        [(.06, -.02, -.02, .037), (.125, -.045, .01, .034), (.165, -.06, .05, .028)]])
    p.bend()
    scarf(p, [([(.12, .26, .93, .04), (.22, .48, .97, .06), (.2, .72, .9, .064), (.3, .95, .97, .07)], 1.),
              ([(.05, .28, .93, .04), (.03, .5, .9, .056), (.1, .7, .98, .06), (.08, .86, .93, .062)], 1.)], r=(.27, .24), tris=360)

    # --- leather cap, straps loose
    p = head
    solid = join(.09, ell((0, .03, 1.2), (.375, .355, .325)), ell((0, .06, 1.3), (.31, .31, .24)))
    seam = lambda q: -.012*np.exp(-(q[:, 0]/.02)**2)*(q[:, 2] > 1.2)
    p.clay(cut(solid.shift(seam), ell((0, -.43, 1.165), (.32, .28, .262)), .035),
           lambda q, n: mix(LEATHER, LEATHER_LIT, .2+.4*n[:, 2]+.25*noise(q, 12, 5)), 360, .015, "leather", .08)
    rim = solid.on((0, 0, 1.18), rim_look())
    p.clay(tube([(*q, .042) for q in np.vstack([rim, rim[:1]])], 0).shift(lambda q: .006*noise(q, 60, 4)), "ffe6bf", 220, .013, "fur")
    for s in (-1, 1):
        p.bend(("tip", (s*.36, -.03, 1.1), lambda q: ease((1.1-q[2])/.12)))
        flap = tube([(s*.36, -.03, 1.12, .1), (s*.42, -.03, .98, .085), (s*.5, .0, .86, .05)], 5, ((1, 0, .3*s), .36))
        p.clay(flap, LEATHER_LIT, 110, .012, "leather", .08, wind=lambda q: max(0., 1.05-q[2])*2)
        p.use("gold").ball((s*.5, -.03, .87), .024, GOLD, 8)
    p.bend()

    # --- bat ears laid back by the speed
    for s in (-1, 1):
        p.bend(*curl("ear_r" if s > 0 else "ear_l", [(s*.35, .11, 1.34), (s*.46, .22, 1.44), (s*.56, .42, 1.54), (s*.61, .62, 1.58)], .5, .3))
        ear = tube([(s*.33, .1, 1.32, .09), (s*.46, .22, 1.44, .108), (s*.56, .42, 1.54, .072), (s*.61, .62, 1.58, .014)], 6, ((.8, -.6*s, .3) if s > 0 else (.8, .6, -.3), .4))
        hollow = tube([(s*.4, .1, 1.37, .05), (s*.51, .2, 1.45, .068), (s*.61, .4, 1.545, .035)], 5, ((.8, -.6*s, .3) if s > 0 else (.8, .6, -.3), .5))
        ear = cut(ear, hollow, .02)
        if s > 0:
            ear = cut(ear, ell((.565, .4, 1.62), (.05, .04, .045)), .012)
        p.clay(ear, lambda q, n, h=hollow: mix(SKIN_LIT, EAR, np.clip(.75-h(q)*42, 0, 1)), 180, .011, "skin", .04,
               wind=lambda q: max(0., q[1]-.3)*.8)
    p.bend()

    # --- face: enjoying himself far too much
    face = join(.06, ell((0, -.04, 1.155), (.345, .285, .275)), ell((0, -.27, 1.03), (.24, .1, .13)))
    line = curve([(-.235, 1.115, .014), (-.17, 1.06, .05), (-.06, 1.025, .078), (.07, 1.025, .08), (.18, 1.07, .05), (.24, 1.13, .014)], 6)
    bite(p, face, line, [(.14, .024, .024, 1), (.3, .032, .034, 1), (.44, .038, .056, 1), (.56, .038, .06, 1), (.72, .03, .034, 1), (.86, .024, .026, 1),
                         (.38, .026, .03, -1), (.66, .028, .034, -1)], 0)
    p.bend(("jaw", (0, -.02, 1.12), 1))
    p.clay(tube([(0, -.24, .985, .05), (.03, -.34, .985, .05), (.05, -.385, .965, .04)], 5, ((0, 0, 1), .5)), "f0587f", 90, .011, "gloss", .06)
    p.bend(("nose", (0, -.3, 1.17), 1))
    nose = np.array([0, -.4, 1.165])
    p.clay(ell(nose, (.055, .06, .046)), lambda q, n: mix(SKIN_LIT, "d0569a", .4+.5*n[:, 2]), 80, .01, "skin", .05)
    # The fly he cannot stop looking at.
    fly = nose+(.004, -.075, .035)
    p.use("gloss").ball(fly, (.017, .024, .016), "2c3a2c", 8)
    for s in (-1, 1):
        p.use("gloss").ball(fly+(s*.011, -.02, .006), .0095, "d8322a", 6)
        p.use("glass", .3).leaf(fly+(0, .004, .012), fly+(s*.05, .035, .036), .014, "e8f4ff")

    # --- goggles make big eyes bigger
    for s, big in ((-1, 1.18), (1, 1.04)):
        c = (s*.152, -.3, 1.272)
        eye(p, c, big, (.08, s*.16, 0), (0, -.56, 1.2), (.085, .22) if s < 0 else (.07, -.25), (.026, .034))
        p.clay(hoop((s*.154, -.335, 1.272), .127*big, (.024, .034), (pi/2+.06, 0, s*.24)), GOLD, 170, .011, "gold", .04)
    p.use("gold").rod((-.03, -.385, 1.285), (.045, -.385, 1.285), .017, GOLD, 7)
    band = solid.shift(lambda q: .012+0*q[:, 0]).on((0, 0, 1.28), [(cos(a), sin(a), .06*sin(a)) for a in np.linspace(-.55, pi+.55, 20)])
    p.clay(tube([(*q, .03) for q in band], 0, ((0, 0, 1), 1.2)), "4a2a3f", 170, .013, "leather", .08)
    q = np.array([-.152-.05, -.4, 1.32])  # A crack in the left lens.
    p.use("glass").path([q, q+(.03, -.004, -.02), q+(.022, -.004, -.045), q+(.055, -.002, -.075)], .004, "ffffff", 3)


def cake_fork():
    p = Clay("Werkzeug", (.37, -.1, .884))
    right_arm(p)
    x, y = .485, -.347
    stem = [(x-.01, y, .42, .03), (x-.006, y, .52, .044), (x, y, .72, .026), (x+.012, y, .95, .026), (x+.018, y+.01, 1.06, .055), (x+.02, y+.012, 1.12, .085)]
    fork = tube(stem, 5, ((0, 1, 0), .55))
    for i, top in ((-1, 1.43), (0, 1.45), (1, 1.43)):
        fork = join(.03, fork, tube([(x+.02+i*.062, y+.012, 1.12, .027), (x+.022+i*.068, y-.004, 1.28, .024), (x+.024+i*.066, y+.014, top, .008)], 4))
    p.clay(fork, STEEL, 420, .0105, "steel", .05, .05)
    p.use("gold").ring((x-.012, y, .4), .026, .009, GOLD, 10, (pi/2, 0, 0), 5)
    # The slice came along by accident.
    c = np.array([x+.022, y-.01, 1.27])
    for z, h, tint, slot in ((-.085, .05, "c98146", "cloth"), (-.035, .045, CREAM, "gloss"), (.012, .05, "d99452", "cloth"), (.062, .05, CREAM, "gloss")):
        wedge = both(block(c+(0, -.02, z), (.24, .24, h), .014), both(half(c+(0, .07, 0), (-.8, .6, 0)), half(c+(0, .07, 0), (.8, .6, 0))), .014)
        p.clay(wedge.shift(lambda q: .004*noise(q, 50, 1)), tint, 70, .011, slot, .05)
    p.use("gloss").ball(c+(.0, -.05, .125), (.047, .047, .05), JAM, 10)
    p.use("leaf").leaf(c+(0, -.05, .17), c+(.06, -.07, .19), .02, "7fbf3f")


def segler():
    lid_wing()
    stowaway()
    cake_fork()
    finish()


# --- Sahneschläger: the cook who patches the others up with whipped cream ---

MINT, MINT_DEEP = "8ff0cf", "2fae8c"
FOAM, FOAM_DEEP = "fffaf0", "f3dcc6"


def whipped(p, field, tris, h=.013):
    p.clay(field, lambda q, n: mix(FOAM_DEEP, FOAM, .45+.6*n[:, 2]), tris, h, "gloss", .1, .1)


def swirl(c, r, height, turns=3, lean=(0, 0)):
    """A dollop from the star nozzle."""
    rows = []
    for t in np.linspace(0, 1, 26):
        a = t*turns*2*pi
        w = r*(1-t)**.75
        rows.append((c[0]+cos(a)*w*.62+lean[0]*t*t, c[1]+sin(a)*w*.62+lean[1]*t*t, c[2]+height*t, .02+w*.5))
    rows.append((c[0]+lean[0]*1.25, c[1]+lean[1]*1.25, c[2]+height*1.02, .008))
    body = join(.03, tube(rows, 0), ell((c[0], c[1], c[2]+height*.3), (r*.7, r*.7, height*.4)))
    return body


def clog(p, x):
    """White kitchen clogs, sensible and full of icing sugar."""
    p.clay(tube([(x, .012, .5, .1), (x, .01, .3, .094), (x, .02, .13, .08)], 4), HOOD, 120, .014)
    p.clay(ell((x, .015, .235), (.108, .108, .036)), MINT, 80, .012)
    shoe = join(.06, ell((x, -.13, .115), (.132, .18, .095)), ell((x, .06, .1), (.11, .11, .085)))
    shoe = both(cut(shoe, ell((x, .06, .19), (.088, .11, .07)), .02), half((0, 0, .045), (0, 0, -1)), .01)
    p.clay(shoe, FOAM, 280, .012, "enamel", .05)
    for i in range(3):
        p.use("enamel").ball((x-.05+i*.05, -.2+.02*abs(i-1), .2-.012*abs(i-1)), (.012, .014, .008), "6a4394", 6)
    p.clay(both(join(.05, ell((x, -.13, .03), (.138, .19, .06)), ell((x, .06, .03), (.118, .12, .06))),
                both(half((0, 0, .055), (0, 0, 1)), half((0, 0, .002), (0, 0, -1)))), "b3703c", 110, .012, "wood")


def cook():
    p, head = torso()
    trunk = join(.12, ell((0, .035, .62), (.39, .33, .27)), ell((0, .02, .84), (.3, .245, .2)),
                 ell((-.27, 0, .87), (.12, .12, .115)), ell((.27, 0, .87), (.12, .12, .115)))
    folds = lambda q: .012*np.clip((.62-q[:, 2])/.2, 0, 1)*np.sin(np.arctan2(q[:, 1], q[:, 0])*10)
    p.clay(trunk.shift(folds), fade(TUNIC, TUNIC_DEEP, .4, .95), 460, .016)
    hem = both(ell((0, .035, .53), (.42, .36, .2)), half((0, 0, .53), (0, 0, 1))).shift(folds)
    p.clay(cut(hem, ell((0, .035, .36), (.36, .3, .17)), .02), fade(HOOD, TUNIC_DEEP, .33, .54), 260, .015)

    # --- apron with proof of work
    shell = trunk.shift(lambda q: .022+0*q[:, 0])
    window = join(.06, block((0, -.4, .6), (.44, .7, .3), .06), block((0, -.4, .78), (.3, .7, .26), .04))
    p.clay(both(cut(shell, trunk, .006), window, .012), lambda q, n: mix(FOAM_DEEP, FOAM, .6+.5*noise(q, 9, 2)), 330, .012, "cloth", .05)
    ring = shell.on((0, .035, .6), [(cos(a), sin(a), 0) for a in np.linspace(-.95, pi+.95, 20)])
    p.use("cloth").path(ring, .018, FOAM, 6)
    for s in (-1, 1):
        k = shell.on((0, .035, .6), [(0, 1, 0)])[0]
        p.clay(tube([(*k, .02), (*(k+(s*.08, .05, .07)), .04), (*(k+(s*.14, .03, .0)), .034), (*(k+(0, .01, -.01)), .02)], 5, ((0, 1, 0), .5)), FOAM, 100, .011)
        p.clay(tube([(*k, .02), (*(k+(s*.05, .05, -.11)), .035), (*(k+(s*.07, .05, -.23)), .044)], 4, ((0, 1, 0), .35)), FOAM, 70, .011,
               wind=lambda q: max(0., .55-q[2])*1.5)
    front = lambda x, z: trunk.on((0, .035, z), [(x, -.4, 0)])[0]+(0, -.026, 0)
    for size, turn_ in ((.15, 0), (.15, pi/2)):  # Mint cross made of two plasters.
        p.clay(block(front(0, .62), (size, .026, .054), .012, (0, turn_, 0)), MINT_DEEP, 70, .01, "cloth")
    p.clay(join(.02, *[ell(front(x, z), (r, .014, r*1.1)) for x, z, r in ((.13, .74, .034), (.15, .7, .02), (-.15, .52, .03))]), JAM, 90, .01, "gloss", 0, 0)

    # --- left arm hugs a bowl
    sleeve(p, [(-.27, .0, .875, .11), (-.43, -.05, .8, .1), (-.5, -.2, .7, .088), (-.44, -.33, .64, .076)],
           (-.43, -.34, .636), (pi/2+.4, 0, .5), .6, MINT)
    paw(p, (-.375, -.4, .61), [
        [(-.03, -.04, .02, .038), (.03, -.085, .03, .036), (.09, -.085, .04, .03)],
        [(-.02, -.03, -.035, .038), (.045, -.075, -.035, .036), (.1, -.07, -.03, .029)],
        [(-.045, .0, .05, .036), (-.05, -.03, .1, .034), (-.02, -.06, .14, .028)]])
    o, rot = V((-.33, -.36, .665)), (-.1, -.14, 0)
    f = transform(o, rot)
    p.use("enamel").lathe(o, [(.07, -.09), (.115, -.07), (.165, .0), (.19, .09), (.203, .1), (.2, .115), (.178, .1)], MINT, 20, rot, shade=.2)
    p.use("enamel").ring(f((0, 0, .107)), .195, .0125, FOAM, 20, rot, 5)
    p.bend(("load", f((0, 0, .05)), lambda q: ease((q[2]-.72)/.2)))
    whipped(p, join(.05, ell(f((0, 0, .09)), (.17, .17, .07)), swirl(f((.02, .01, .12)), .1, .12, 1.6, (.03, -.02)), ell(f((-.1, -.04, .13)), .06)), 330)
    whipped(p, tube([(*f((.11, -.15, .12)), .04), (*f((.125, -.185, .07)), .032), (*f((.12, -.17, .0)), .03), (*f((.105, -.15, -.035)), .022)], 5), 80)
    p.bend()
    scarf(p, [([(.16, .33, .9, .04), (.24, .43, .84, .056), (.32, .47, .72, .064)], .5)], tris=520)

    # --- the hood is a piping bag, nozzle up
    p = head
    solid = join(.12, ell((0, .02, 1.18), (.41, .375, .33)),
                 tube([(0, .05, 1.36, .315), (.01, .07, 1.52, .235), (.03, .1, 1.66, .15), (.045, .12, 1.74, .1)], 5))

    def twist(q):
        a = np.arctan2(q[:, 1]-.09, q[:, 0]-.02)
        return .03*np.clip((q[:, 2]-1.4)/.12, 0, 1)*np.clip((1.8-q[:, 2])/.1, 0, 1)*np.sin(a*5+q[:, 2]*17)
    p.bend(*curl("crest", [(0, .05, 1.38), (.02, .09, 1.6), (.045, .12, 1.72), (.02, .15, 2.1)], reach=.5))
    cowl(p, solid.shift(twist), ell((0, -.43, 1.165), (.335, .28, .262)), rim_look(), 900, 300)
    band = solid.shift(twist).on((.02, .08, 1.55), [(cos(a), sin(a), 0) for a in angles(30)])
    p.use("straw").path([*band, band[0]], .024, SCARF, 5)
    # Star nozzle.
    lean = (-.16, .1, 0)
    f = transform((.045, .12, 1.69), lean)
    star = lambda r, z, k: [f((r*(1+k*(-1)**i)*cos(a), r*(1+k*(-1)**i)*sin(a), z)) for i, a in enumerate(angles(16))]
    p.use("steel").strips([star(.128, 0, 0), star(.134, .045, 0), star(.112, .055, 0), star(.082, .17, .06), star(.066, .235, .26), star(.04, .23, .26)], STEEL, closed=True, shade=.25)
    whipped(p, swirl(f((0, 0, .2)), .125, .19, 2.2, (-.06, .06)), 330, .011)
    p.bend()

    # --- ears
    for s in (-1, 1):
        p.bend(*curl("ear_r" if s > 0 else "ear_l", [(s*.38, .02, 1.2), (s*.52, .02, 1.23), (s*.66, .05, 1.235), (s*.79, .09, 1.2)], reach=.3))
        ear = tube([(s*.37, .02, 1.2, .098), (s*.52, .02, 1.23, .112), (s*.66, .05, 1.235, .07), (s*.79, .09, 1.2, .014)], 6, ((0, 1, .1), .42))
        hollow = tube([(s*.42, -.052, 1.21, .056), (s*.53, -.052, 1.23, .072), (s*.66, .005, 1.235, .034)], 5, ((0, 1, .1), .5))
        p.clay(cut(ear, hollow, .02), lambda q, n, h=hollow: mix(SKIN_LIT, EAR, np.clip(.75-h(q)*42, 0, 1)), 210, .011, "skin", .04,
               wind=lambda q: max(0., abs(q[0])-.55)*.6)
        p.bend().clay(hoop((s*.4, .025, 1.2), .098, .026, (0, pi/2, 0)), "9a52d1", 90, .012)
    p.use("wood").rod((.36, -.1, 1.33), (.6, -.13, 1.42), .02, "e2a45f", 7)  # Always a pencil at hand.
    p.use("wood").rod((.6, -.13, 1.42), (.64, -.135, 1.435), .02, "ffe9c8", 7, .004)

    # --- face: kindly, for a thief
    face = join(.06, ell((0, -.05, 1.155), (.355, .285, .275)), ell((0, -.27, 1.03), (.24, .09, .11)),
                ell((-.19, -.26, 1.1), (.1, .07, .08)), ell((.19, -.26, 1.1), (.1, .07, .08)))
    skin(p, face, 420)
    p.bend(("nose", (0, -.27, 1.16), 1))
    p.clay(ell((0, -.36, 1.155), (.078, .08, .062)), lambda q, n: mix(SKIN_LIT, "d0569a", .4+.5*n[:, 2]), 110, .01, "skin", .05)
    beard = join(.05, *[tube([(x, -.3, 1.07-abs(x)*.1, .07), (x*1.12, -.375, .99-abs(x)*.05, .075), (x*.95+k, -.41, .9+abs(x)*.42, .05), (x*.8+2*k, -.43, .85+abs(x)*.6, .012)], 5)
                        for x, k in ((-.22, .01), (-.11, .03), (0, .03), (.11, -.02), (.22, .0))])
    hinge = ("jaw", (0, -.02, 1.12), lambda q: ease((1.1-q[2])/.1))
    p.bend(hinge)
    whipped(p, beard, 520, .012)
    for s in (-1, 1):
        p.bend((f"mouth_{'r' if s > 0 else 'l'}", (s*.05, -.1, 1.08), lambda q, s=s: ease((s*q[0]-.02)/.18)))
        whipped(p, tube([(s*.02, -.4, 1.1, .045), (s*.12, -.42, 1.075, .055), (s*.225, -.38, 1.09, .042), (s*.29, -.35, 1.155, .028), (s*.265, -.37, 1.205, .012)], 5), 150, .011)
        brow(p, s, (s*.16, 0, 1.4))
        whipped(p, tube([(s*.07, -.36, 1.375, .024), (s*.16, -.375, 1.41, .036), (s*.26, -.31, 1.375, .018)], 5), 80, .011)
    p.bend(("tongue", (.1, -.38, 1.02), 1), hinge)
    p.clay(tube([(.1, -.4, 1.02, .03), (.15, -.45, 1.035, .036), (.185, -.455, 1.075, .03)], 4, ((.3, 1, 0), .5)), "f0587f", 70, .01, "gloss", .06)
    for s, big, lid in ((-1, 1.02, .016), (1, 1.1, .0)):
        eye(p, (s*.145, -.292, 1.255), big, (.08, s*.16, s*.1), (s*.05, -1.2, 1.14), (lid, .12), (.036, .046))
        p.clay(both(hoop((s*.148, -.385, 1.225), .098, .0125, (pi/2, 0, s*.12)), half((0, 0, 1.232), (0, 0, 1))), GOLD, 90, .009, "gold")
        p.use("gold").rod((s*.05, -.395, 1.228), (s*.246, -.375, 1.228), .009, GOLD, 5)
    p.use("gold").path([(-.05, -.395, 1.215), (0, -.43, 1.232), (.05, -.395, 1.215)], .01, GOLD, 5)


def cream_staff():
    p = Clay("Werkzeug", (.37, -.1, .884))
    right_arm(p)
    x, y = .485, -.347
    p.clay(tube([(x, y, .42, .042), (x, y, .5, .034), (x, y, .72, .034), (x, y, .98, .036), (x, y, 1.05, .05)], 4), STEEL, 170, .011, "steel", .04, .1)
    p.use("gold").ring((x, y, .4), .026, .009, GOLD, 10, (pi/2, 0, 0), 5)
    p.use("gold").lathe((x, y, 1.03), [(.05, 0), (.062, .02), (.062, .06), (.05, .08)], GOLD, 12)
    # Six wires, bulging with cream.
    for i in range(5):
        a = i*pi/5
        d = V((cos(a), sin(a), 0))
        loop = curve([(-.03, 1.09), (-.1, 1.19), (-.175, 1.33), (-.165, 1.47), (-.09, 1.565), (0, 1.595), (.09, 1.565), (.165, 1.47), (.175, 1.33), (.1, 1.19), (.03, 1.09)], 1)
        p.use("steel").path([V((x, y, z))+d*r for r, z in loop], .0115, "ffffff", 5)
    whipped(p, join(.05, ell((x, y, 1.37), (.15, .15, .185)), *[ell((x+cos(a)*.1, y+sin(a)*.1, 1.33+.05*(i % 2)), (.075, .075, .1)) for i, a in enumerate(angles(6))]), 300)
    whipped(p, swirl((x, y, 1.53), .125, .19, 2.2, (.02, -.03)), 330, .011)
    # A sugar cross, so that everybody knows whom to call.
    f = (x, y-.185, 1.36)
    for r in (0, pi/2):
        p.clay(block(f, (.2, .04, .074), .016, (0, r, 0)), MINT_DEEP, 90, .01, "gloss", .03)
        p.clay(block((x, y-.198, 1.36), (.16, .04, .036), .012, (0, r, 0)), MINT, 60, .009, "glow", 0, 0)


def sahne():
    on_foot(clog)
    cook()
    cream_staff()
    finish()


# --- Tante Einmach: preserved herself in 1897 and has been under pressure since

HAIR, HAIR_DEEP = "cdb6ea", "8562b8"
PLUM, PLUM_LIT, BLOOM = "3d0a35", "7c1650", "e05a9a"
RUBBER = "ff7f38"
LIPS = "d81e5b"


def aunt_leg():
    x = -.467
    p = Clay("BeinL", (x, 0, .877))
    walker(p, (x, .02, .6), (x, .06, .33), (x-.03, -.36, .1), 1.75)
    for i in range(7):
        z = .86-i*.075
        p.clay(ell((x, .02, z), (.2-.008*i+.01*(i % 2), .2-.008*i+.01*(i % 2), .054)), HOOD if i % 2 else CREAM, 90, .022, edge=.03)
    shoe = join(.1, ell((x, .1, .2), (.2, .21, .19)), tube([(x, .0, .2, .19), (x-.02, -.22, .17, .175), (x-.03, -.42, .15, .12), (x-.03, -.53, .19, .07)], 5),
                tube([(x, .06, .24, .18), (x, .04, .42, .185)], 0))
    shoe = cut(shoe, half((0, 0, .085), (0, 0, 1)), .02).shift(lambda q: .008*np.sin(q[:, 2]*60+q[:, 1]*14)*np.clip((q[:, 2]-.25)/.08, 0, 1))
    p.clay(shoe, lambda q, n: mix("5b1f52", "a03a7c", .3+.6*n[:, 2]+.15*noise(q, 10, 3)), 560, .02, "leather", .06)
    outline = join(.05, ell((x, .1, .06), (.215, .22, .07)), tube([(x, .0, .06, .2), (x-.02, -.22, .06, .185), (x-.03, -.42, .06, .13), (x-.03, -.52, .07, .08)], 5))
    p.clay(both(outline, both(half((0, 0, .1), (0, 0, 1)), half((0, 0, .002), (0, 0, -1)))), SOLE, 190, .018, "leather")
    p.clay(hoop((x, .04, .44), .175, (.045, .04)).shift(lambda q: .012*np.sin(np.arctan2(q[:, 1]-.04, q[:, 0]-x)*9)), "fff0cf", 190, .018, "fur")
    for i in range(3):  # Buttoned all the way up the outside.
        p.use("gold").ball((x-.17+.012*i, -.11+.012*i, .23+i*.075), .03, GOLD, 8)
    p.clay(join(.02, *[ell((x-.03+s*.055, -.42, .29), (.062, .035, .042), (0, s*.5, 0)) for s in (-1, 1)], ell((x-.03, -.43, .285), .03)), SCARF, 130, .012)
    mirrored(p, "BeinR")


def pane(z, a=0., out=0.):
    """A point on the outside of the preserving jar."""
    r = np.interp(z, *JAR)+out
    return V((r*cos(a), r*sin(a), z))


JAR = ([.56, .62, .8, 1.15, 1.75, 2.0, 2.14, 2.24, 2.32, 2.4], [.84, .96, 1.05, 1.09, 1.09, 1.06, 1.0, .94, .93, .95])


def preserving_jar(p):
    level = 1.93
    heights = [.56, .62, .7, .8, .97, 1.15, 1.35, 1.55, 1.75, level-.02, level, level+.035, 2.0, 2.07, 2.14, 2.24, 2.32, 2.4]
    n = 40
    rng = np.random.default_rng(3)
    fruit = [(rng.uniform(0, 2*pi), rng.uniform(.75, 1.85), rng.uniform(.12, .19)) for _ in range(36)]
    rings, paint = [], []
    for z in heights:
        ring = [pane(z+(.018*sin(a*3+1) if abs(z-level) < .04 else 0), a) for a in angles(n)]
        rings.append(ring)
        for q, a in zip(ring, angles(n)):
            if z > level:
                c = mix("e4d3f4", "a98fd0", (q.z-level)*1.6+.25*sin(a*5))
            elif z == level:
                c = np.array(rgb("ff9cc0"))
            else:
                near = max(0., *(1-(((a-b+pi) % (2*pi)-pi)**2+((q.z-h)/1.09)**2)**.5/r for b, h, r in fruit))
                c = mix(mix(PLUM, PLUM_LIT, (q.z-.5)/1.6), BLOOM, near*1.3)
            paint.append(c)
    p.use("gloss").strips(rings, "ffffff", closed=True, shade=0)
    p.colors = [c for q in paint for c in (*q, 1)]
    # What is left of the harvest swims behind the glass.
    for a, z, r in fruit:
        if -2.45 < (a if a < pi else a-2*pi) < -.7 or abs(a-pi/2) < .72:
            continue  # Behind the face or the label.
        q = pane(z, a, -r*.62)
        p.use("gloss").ball(q, (r, r, r*.93), ("c23a78", "8a2fa0", "d84a5c")[int(r*1000) % 3], 10, (0, 0, a), shade=.45)
        p.use("gloss").ball(pane(z+r*.35, a-.05, r*.27), (r*.13, r*.2, r*.1), "ffd9ea", 6, (0, 0, a), shade=0)
    # Handwritten label. The year is a lie.
    around = np.linspace(pi/2-.52, pi/2+.52, 11)
    def tag(a, z, out):
        return pane(z+.24+.12*(a-pi/2), a, out)
    points = [tag(a, z+.018*sin(a*23), .014) for a in around for z in (1.0, 1.25, 1.45, 1.62)]
    p.use("cloth").add(points, [(k+4, k+5, k+1, k) for i in range(10) for k in range(i*4, i*4+3)], "fff0cf", True, .06)
    for z, a0, a1 in ((1.56, -.42, .42), (1.06, -.42, .42)):
        p.use("cloth").path([tag(pi/2+a, z, .016) for a in np.linspace(a0, a1, 6)], .009, LIPS, 4)
    for z, a0, a1 in ((1.44, .05, .4), (1.36, .0, .4), (1.28, .08, .4), (1.17, .05, .36)):
        p.use("cloth").path([tag(pi/2-a, z+.014*(-1)**i, .016) for i, a in enumerate(np.linspace(a0, a1, 9))], .009, "4a2a6a", 4)
    for a, z in ((.2, 1.27), (.33, 1.23)):
        q = tag(pi/2+a, z, .01)
        p.use("gloss").ball(q, (.075, .03, .085), "6a2f9a", 10, (0, 0, a))
        p.use("cloth").path([q+V((0, .01, .07)), tag(pi/2+.25, 1.43, .02)], .009, "4d7a2c", 4)
    p.use("gloss").strips([[pane(2.38, a, -.03) for a in angles(24)], [V((0, 0, 2.4))]], PLUM_LIT, closed=True, shade=0)


def aunt():
    p = Clay("Koerper")
    preserving_jar(p)

    # --- petticoats: the jar stands in two rows of ruffles
    for z0, z1, r0, r1, waves, tint, trim, slot in ((.98, .5, 1.1, 1.3, 15, TUNIC, CREAM, "cloth"), (1.08, .74, 1.1, 1.27, 13, HOOD, SCARF, "cloth")):
        n = waves*4
        p.bend(("load", (0, 0, 1.1), lambda q, z0=z0, z1=z1: ease((z0-q[2])/(z0-z1))))
        wave = lambda a, t, w=waves: 1+.055*t*sin(a*w+.7*sin(a*3))
        rows = [[V((cos(a)*(r0+(r1-r0)*t**.7)*wave(a, t), sin(a)*(r0+(r1-r0)*t**.7)*wave(a, t), z0+(z1-z0)*t+.02*t*sin(a*4)+d))
                 for a in angles(n)] for t, d in ((1, 0), (.93, .0), (.6, 0), (.25, 0), (0, 0))]
        p.use(slot).strips(rows[:2], trim, closed=True, shade=0)
        p.strips(rows[1:], tint, closed=True, shade=.45)
        inside = [[q*.985+V((0, 0, .012)) for q in row] for row in (rows[4], rows[2], rows[0])]
        p.strips(inside, TUNIC_DEEP, closed=True)
    p.bend()
    sash = tube([(*pane(1.08, a, .0), .062) for a in np.linspace(0, 2*pi, 33)], 0, ((0, 0, 1), 1.35))
    p.clay(sash.shift(lambda q: .006*np.sin(q[:, 2]*120+np.arctan2(q[:, 1], q[:, 0])*4)), fade(SCARF, SCARF_DEEP, 1.0, 1.14), 420, .024)

    # --- face, squeezed out through the glass
    face = join(.16, ell((0, -.82, 1.72), (.72, .5, .5)), ell((-.44, -1.0, 1.5), (.3, .27, .25)), ell((.44, -1.0, 1.5), (.3, .27, .25)),
                ell((0, -.98, 2.0), (.5, .27, .2)))
    mouth = join(.08, ell((0, -1.2, 1.36), (.4, .34, .17)), ell((0, -1.2, 1.3), (.3, .34, .2)))
    cheeks = muscles(np.array([(-.46, 1.53), (.46, 1.53)]), (), None, 2.2, -.55)
    p.bend(*cheeks)
    skin(p, cut(face, mouth, .05), 1150, .019)
    p.clay(ell((0, -.93, 1.36), (.42, .26, .26)), "5a0e30", 170, .026, "gloss")
    p.clay(tube([(0, -1.02, 1.24, .13), (.03, -1.2, 1.25, .13), (.05, -1.3, 1.23, .09)], 5, ((0, 0, 1), .5)), "f0587f", 170, .02, "gloss", .06)
    lip = face.on((0, -.9, 1.5), [(x, -.62, z) for x, z in ((-.46, .03), (-.34, .035), (-.2, .05), (-.08, .085), (0, .06), (.08, .085), (.2, .05), (.34, .035), (.46, .03))])
    p.clay(tube([(*q, r) for q, r in zip(lip, (.022, .05, .064, .066, .056, .066, .064, .05, .022))], 4), LIPS, 330, .015, "gloss", .06)
    p.bend()
    for x, wide, long, gold in ((-.23, .062, .1, 0), (-.085, .075, .15, 0), (.085, .078, .13, 1), (.24, .06, .1, 0)):
        root = np.array([x, -1.24+abs(x)*.45, 1.5])
        tooth = tube([(*root, wide), (*(root+(0, -.02, -long*.6)), wide*.9), (*(root+(x*.05, -.02, -long*1.15)), wide*.35)], 4, ((0, 1, 0), .55))
        p.clay(tooth, GOLD if gold else "fff4d9", 90, .014, "gold" if gold else "gloss", .02)
    p.bend(*curl("nose", [(0, -1.2, 1.95), (0, -1.36, 1.86), (.01, -1.5, 1.74), (.012, -1.5, 1.6)], .8, .4))
    nose = join(.06, tube([(0, -1.2, 1.93, .08), (0, -1.36, 1.86, .1), (.01, -1.5, 1.74, .125), (.012, -1.5, 1.64, .1)], 6),
                ell((-.1, -1.37, 1.7), (.075, .085, .065)), ell((.12, -1.37, 1.7), (.075, .085, .065)), ell((.1, -1.55, 1.79), .035))
    p.clay(nose, lambda q, n: mix(SKIN_LIT, "d0569a", (-1.2-q[:, 1])*2.4+.3*n[:, 2]), 430, .016, "skin", .05)
    for a in (-.5, .1, .6):
        p.use("fur").rod((.1, -1.57, 1.81), (.1+.05*a, -1.65, 1.84+.03*abs(a)), .006, "190b24", 4, .003)
    p.bend(*cheeks)
    for s in (-1, 1):  # Rouge
        cheek = face.on((0, -.9, 1.6), [(s*.62, -.5, -.03)])[0]
        p.clay(ell(cheek+(-s*.03, .03, 0), (.12, .07, .1), (0, 0, s*.7)), "c23a78", 130, .016, "skin", 0, 0)

    # --- lashes, eyeshadow and opera glasses
    for s, big, lid in ((-1, 1.05, .008), (1, .95, .04)):
        c = (s*.29, -1.2, 1.92)
        eye(p, c, big, (.05, s*.2, 0), (s*.2, -4, 1.45), (lid, .32), (.034, .046), ("ff8a12", "ffe98a"), "e452a4", 1.75)
        p.bend((f"lid_{'r' if s > 0 else 'l'}", c, 1), frame=(tuple(turn((.05, s*.2, 0))[:, 1]), .064/.102/big))
        for k in range(4):
            a = np.array(c)+(s*(.02+.055*k), -.12+.022*k*k*.4, .06*lid/.04+.04+.018*k)
            p.use("fur").path([a, a+(s*.04, -.06, .02), a+(s*(.07+.015*k), -.075, .075)], [.015, .012, .004], "190b24", 5)
        p.bend()
        rim = [(s*x, -1.36+.42*max(0, x-.3)**1.3, z) for x, z in ((.08, 1.96), (.12, 2.09), (.28, 2.13), (.44, 2.15), (.62, 2.26), (.57, 2.02), (.5, 1.82), (.34, 1.73), (.18, 1.76), (.09, 1.86))]
        p.clay(tube([(*q, .026) for q in [*rim, rim[0]]], 4), SCARF, 330, .015, "gold", .05)
        p.use("gloss").ball((s*.6, -1.27, 2.21), .032, LIPS, 8)
        arch = [(s*.1, -1.28, 2.2+(.1 if s > 0 else 0), .022), (s*.28, -1.27, 2.27+(.12 if s > 0 else 0), .042), (s*.52, -1.12, 2.24+(.04 if s > 0 else 0), .02)]
        brow(p, s, arch[1], -.65).clay(tube(arch, 5), HAIR_DEEP, 110, .015, "fur", .1)
    p.bend()
    p.use("gold").path([(-.085, -1.36, 1.93), (0, -1.4, 1.97), (.085, -1.36, 1.93)], .024, SCARF, 6)

    # --- a perm that needs no hat pin
    rng = np.random.default_rng(8)
    curls = []
    for i, a in enumerate(angles(19)):
        curls.append(ell(pane(2.24, a-pi/2, .07)+V((0, 0, .05*rng.uniform(-1, 1))), (.17, .17, .19-.03*(i % 2))))
    for s in (-1, 1):
        for a, z, r in ((.5, 1.98, .19), (.66, 1.76, .175), (.76, 1.55, .15)):
            curls.append(ell(pane(z, -pi/2+s*a, .05), (r, r, r)))
    middle = np.array([(f.lo+f.hi)/2 for f in curls])

    def coil(q):
        """Each curl winds around its own middle."""
        far = np.stack([np.linalg.norm(q-m, axis=1) for m in middle])
        d = q-middle[far.argmin(0)]
        return np.sin(np.arctan2(d[:, 2], d[:, 0]*-q[:, 1]+d[:, 1]*q[:, 0])*1+np.hypot(d[:, 2], d[:, 0]*-q[:, 1]+d[:, 1]*q[:, 0])*58)
    lock = lambda s: (f"ear_{'r' if s > 0 else 'l'}", (s*.62, -.85, 2.12), lambda q: ease((2.12-q[2])/.45)*(s*q[0] > 0 and q[1] < -.2))
    p.bend(lock(-1), lock(1))
    p.clay(join(.02, *curls).shift(lambda q: .016*coil(q)), lambda q, n: mix(HAIR_DEEP, HAIR, .5+.3*n[:, 2]+.45*coil(q)), 3100, .02, "fur", .1, grain=(1, 0, 0))
    for a in (-.1, .75, 2.4, 3.3, 4.2-.9):  # Cinnamon sticks make fine curlers.
        q = pane(2.17, a, .2)
        t = V((-sin(a), cos(a), .15))*.2
        p.use("wood").rod(q-t, q+t, .05, "a55a2c", 8)
    for s in (-1, 1):  # Earrings from the cherry tree next door
        q = pane(1.52, -pi/2+s*.84, .17)
        p.use("cloth").path([q+V((0, 0, .02)), q+V((s*.02, -.02, -.14))], .012, "4d7a2c", 5)
        p.use("gloss").ball(q+V((s*.02, -.02, -.21)), .085, JAM, 12)
    p.bend()

    # --- bow with a cameo
    c = np.array([0, -1.2, 1.0])
    for s in (-1, 1):
        wing = tube([(*c, .05), (*(c+(s*.2, -.05, .06)), .15), (*(c+(s*.4, .02, .07)), .19), (*(c+(s*.48, .07, .05)), .12)], 5, ((0, 1, 0), .5))
        wing = cut(wing, ell(c+(s*.42, -.08, .06), (.12, .07, .1)), .04)
        p.clay(wing.shift(lambda q: .01*np.sin(q[:, 2]*46+q[:, 0]*8)), fade(SCARF, SCARF_DEEP, .85, 1.2), 260, .018, edge=.08)
        p.bend(("load", c, lambda q: ease((.95-q[2])/.4)))
        tail = tube([(*c, .05), (*(c+(s*.12, -.1, -.16)), .09), (*(c+(s*.2, -.14, -.36)), .12)], 5, ((0, 1, 0), .32))
        p.clay(cut(tail, ell(c+(s*.21, -.14, -.5), (.07, .2, .1)), .02), fade(SCARF, SCARF_DEEP, .6, 1.0), 120, .018, edge=.08,
               wind=lambda q: max(0., .95-q[2])*.7)
        p.bend()
    p.use("gold").ball(c+(0, -.06, .02), (.12, .07, .14), GOLD, 14)
    p.use("gloss").ball(c+(0, -.105, .02), (.088, .04, .105), LIPS, 12)
    p.use("gloss").ball(c+(-.02, -.14, .045), (.03, .012, .04), "ffd9ea", 8, shade=0)

    # --- puff sleeve and a fist on the hip
    p.bend(("shoulder", (-1.1, .02, 1.95), .22))
    puff(p, -1)
    arm = tube([(-1.16, .02, 1.78, .19), (-1.47, .0, 1.58, .175), (-1.47, -.22, 1.3, .16), (-1.27, -.5, 1.17, .13)], 6)
    skin(p, arm, 330, .02)
    p.clay(hoop((-1.35, -.4, 1.215), .145, .045, (1.05, 0, -.72)), CREAM, 150, .017, "fur")
    c = np.array([-1.17, -.67, 1.16])
    knuckles = join(.03, ell(c, (.17, .15, .16)), *[tube([(*(c+(-.07+.02*i, -.1, .1-.075*i)), .066), (*(c+(.07, -.16, .1-.075*i)), .064), (*(c+(.16, -.08, .08-.07*i)), .055)], 4) for i in range(4)],
                    tube([(*(c+(-.06, -.05, .13)), .062), (*(c+(.02, -.13, .19)), .058), (*(c+(.1, -.13, .16)), .045)], 4))
    p.clay(knuckles, lambda q, n: mix(SKIN, SKIN_LIT, .35+.5*n[:, 2]), 430, .018, "skin", .05)
    p.use("gold").ring(c+(.07, -.17, .03), .068, .02, GOLD, 12, (0, pi/2, .1), 6)
    p.use("gloss").ball(c+(.07, -.25, .04), (.045, .035, .045), "38d6a0", 8)
    p.bend()

    # --- wire clamps and the seal
    for s in (-1, 1):
        wire = [(s*.97, .3, 2.1), (s*1.13, .22, 2.2), (s*1.16, .0, 2.42), (s*1.02, -.06, 2.6)]
        p.use("steel").path(curve(wire, 4), .028, STEEL, 6)

    jaw(p)
    hat(p)


def puff(p, side):
    ball = ell((side*1.12, .02, 1.93), (.29, .3, .27)).shift(lambda q: .02*np.sin(np.arctan2(q[:, 1]-.02, q[:, 2]-1.93)*11))
    p.clay(ball, fade(HOOD, TUNIC, 1.7, 2.2), 420, .022, edge=.08)
    p.clay(hoop((side*1.22, .01, 1.76), .185, .045, (0, side*.6, 0)), SCARF, 170, .018)


def jaw(parent):
    """Hinged at the ears. Drops when she whistles."""
    p = Clay("Kiefer", (0, -.8, 1.42), parent)
    chin = join(.1, ell((0, -.93, 1.2), (.46, .33, .17)), ell((0, -1.0, 1.08), (.52, .3, .15)))
    bowl = cut(chin, ell((0, -1.02, 1.36), (.37, .3, .19)), .04)
    skin(p, bowl, 480, .019)
    rim = chin.on((0, -.93, 1.2), [(sin(a)*.95, -cos(a)*.75, .47-.06*cos(a)) for a in np.linspace(-1.3, 1.3, 11)])
    p.clay(tube([(*q, .05*(1-.55*abs(t)**2)) for q, t in zip(rim, np.linspace(-1, 1, 11))], 0), LIPS, 260, .015, "gloss", .06)
    for x, long in ((-.17, .11), (.02, .07), (.19, .12)):
        root = np.array([x, -1.16+abs(x)*.35, 1.26])
        p.clay(tube([(*root, .06), (*(root+(0, -.01, long*.7)), .052), (*(root+(0, -.01, long*1.2)), .02)], 4, ((0, 1, 0), .55)), "fff4d9", 80, .014, "gloss", .02)


def hat(parent):
    """The lid. Rubber seal, gingham cover and a steam whistle in place of flowers."""
    p = Clay("Deckel", (0, .9, 2.44), parent)
    p.use("gloss").lathe((0, 0, 0), [(.9, 2.4), (1.06, 2.4), (1.09, 2.44), (1.06, 2.48), (.9, 2.48)], RUBBER, 32, shade=.1)
    # The tab you pull to open it. Nobody has dared.
    p.clay(both(join(.03, block((.5, -1.06, 2.44), (.17, .3, .05), .024, (.35, 0, .42)), ell((.56, -1.2, 2.39), (.1, .09, .03), (.35, 0, .42))), half((0, 0, 0), (0, 0, -1))), RUBBER, 100, .016, "gloss")
    n = 48
    shape = [(1.34, 2.44), (1.26, 2.5), (1.1, 2.56), (1.04, 2.62), (.99, 2.74), (.84, 2.88), (.58, 2.98), (.3, 3.03), (.0001, 3.04)]
    points, faces, paint = [], [], []
    def cover(i, j):
        r, z = shape[i]
        a = j*2*pi/n
        t = max(0., (r-1.06)/.28)
        return V((r*(1+.05*t*sin(a*12))*cos(a), r*(1+.05*t*sin(a*12))*sin(a), z+.07*t*sin(a*12+1.2)+.03*sin(a*2)*t))
    for i in range(len(shape)-1):
        for j in range(n):
            quad = [cover(i, j), cover(i, j+1), cover(i+1, j+1), cover(i+1, j)]
            k = len(points)
            points += quad
            faces.append((k, k+1, k+2, k+3))
            check = (i % 2)+(j//2 % 2 if i < 6 else j//4 % 2)
            paint += [rgb((CREAM, "b07ad8", HOOD)[check])]*4
    smooth = {}
    for f in faces:
        q = [points[i] for i in f]
        m = (q[2]-q[0]).cross(q[3]-q[1])
        for v in q:
            key = tuple(round(x, 3) for x in v)
            smooth[key] = smooth.get(key, V())+m
    normals = [tuple(smooth[tuple(round(x, 3) for x in v)].normalized()) for v in points]
    p.use("cloth", lambda q: max(0., (q[0]**2+q[1]**2)**.5-1.12)*.5).add(points, faces, paint, True, .1, normals=normals)
    band = [(*pane(2.6, a, .1), .042) for a in np.linspace(0, 2*pi, 33)]
    p.clay(tube(band, 0), SCARF, 330, .022, "straw", .05)

    # --- whistle, salvaged from a locomotive
    o = V((-.3, .05, 2.93))
    lean = (.0, -.2, 0)
    f = transform(o, lean)
    p.use("gold").lathe(o, [(.2, -.05), (.2, .03), (.12, .06), (.085, .1), (.085, .2), (.14, .22), (.14, .25), (.085, .27), (.16, .29), (.17, .31), (.17, .34), (.1, .345)], GOLD, 18, lean)
    p.use("gold").lathe(f((0, 0, .39)), [(.1, 0), (.165, .0), (.17, .03), (.17, .23), (.13, .3), (.05, .33), (.045, .37), (.0001, .38)], GOLD, 18, lean, shade=.35)
    p.use("gloss").rod(f((0, 0, .33)), f((0, 0, .4)), .075, "2a1830", 10)
    p.use("steel").path([f(q) for q in ((.14, 0, .235), (.3, 0, .27), (.42, 0, .22), (.45, 0, .1))], .02, STEEL, 6)
    p.use("wood").ball(f((.45, 0, .06)), .055, HANDLE, 10)
    # --- and fruit, as fashion demands
    for x, y, z, r, tint in ((.3, -.42, 3.04, .16, "7b35b5"), (.56, -.28, 2.98, .15, "5b2494"), (.42, -.12, 3.13, .165, "8d45c4"), (.24, -.62, 2.9, .12, "5b2494")):
        q = V((x, y, z))
        plum = ell(q, (r, r*.95, r*1.08)).shift(lambda v, c=x, k=r: -.02*np.exp(-((v[:, 0]-c)/(k*.18))**2))
        p.clay(plum, lambda v, m, t=tint: mix(t, "c9a0ee", .1+.35*m[:, 2]), 150, .018, "gloss", .06)
    for a, b, w in (((.38, -.2, 3.2), (.1, .1, 3.34), .1), ((.45, -.2, 3.2), (.78, .05, 3.27), .11), ((.5, -.35, 3.05), (.86, -.5, 3.02), .1)):
        p.use("leaf", lambda q, o=a: min(.35, (V(q)-V(o)).length*.8)).leaf(a, b, w, "6f9a3a")
    p.use("steel").rod((.7, -.55, 2.98), (-.02, -.95, 2.72), .014, "ffffff", 5)
    p.use("gloss").ball((.72, -.54, 2.99), .055, "fff4e6", 10)

    steam = Clay("Dampf", f((0, 0, .36)), p)
    a = f((0, 0, .36))
    puffs = [(.13, 0, 0, .1), (.3, .05, .09, .17), (.5, -.05, .2, .22), (.68, .07, .42, .16), (-.13, .02, .02, .09), (-.3, -.04, .12, .15), (-.46, .06, .3, .18), (-.52, -.05, .52, .12)]
    cloud = join(.09, *[ell(a+V((x, y, z)), (r, r, r*.92)) for x, y, z, r in puffs])
    steam.clay(cloud, lambda q, m: mix("d9c6ee", "ffffff", .5+.7*m[:, 2]), 700, .03, "cloth", .06, 0)


def ladle():
    p = Clay("Werkzeug", (1.008, 0, 1.969))
    elbow = ("elbow", (1.38, -.2, 1.5), lambda q: ease((-.1-q[1])/.2))
    p.bend(elbow)
    puff(p, 1)
    skin(p, tube([(1.16, .02, 1.78, .19), (1.38, -.2, 1.5, .175), (1.4, -.48, 1.32, .155), (1.33, -.7, 1.29, .13)], 6), 330, .02)
    p.clay(hoop((1.355, -.6, 1.3), .145, .045, (pi/2-.1, 0, -.2)), CREAM, 150, .017, "fur")
    p.bend(("hand", (1.345, -.62, 1.3), 1), elbow)
    x, y = 1.308, -.934
    c = np.array([x, y+.02, 1.3])
    knuckles = join(.03, ell(c+(.02, .06, 0), (.17, .15, .17)), *[tube([(*(c+(.13, -.02, .12-.085*i)), .068), (*(c+(.1, -.15, .125-.085*i)), .067), (*(c+(-.05, -.16, .12-.08*i)), .06)], 4) for i in range(4)],
                    tube([(*(c+(-.12, .04, .1)), .066), (*(c+(-.13, -.09, .17)), .06), (*(c+(-.05, -.15, .22)), .048)], 4))
    p.clay(knuckles, lambda q, n: mix(SKIN, SKIN_LIT, .35+.5*n[:, 2]), 460, .018, "skin", .05)
    # A ladle for eighty guests. It has never been washed.
    stem = tube([(x+.02, y+.13, .86, .045), (x+.0, y+.16, .78, .045), (x, y+.08, .72, .045), (x, y, .8, .045), (x, y, 1.3, .042), (x, y, 1.9, .045), (x, y+.03, 2.2, .055), (x, y+.1, 2.36, .07)], 5)
    o = np.array([x, y-.1, 2.6])
    rot = (.62, 0, 0)
    axis = np.array(Euler(rot).to_matrix() @ V((0, 0, 1)))
    cup = both(ell(o, (.36, .36, .33), rot), half(o+axis*.06, axis), .02)
    cup = cut(cup, ell(o+axis*.02, (.325, .325, .3), rot), .012)
    p.clay(cut(join(.05, cup, stem), ell(o+axis*.04, (.325, .325, .3), rot), .012), lambda q, n: mix(STEEL, "a9b4d4", .3+.5*noise(q, 4, 2)), 1150, .017, "steel", .04, .1)
    p.use("steel").ring(o+axis*.055, .353, .02, "ffffff", 24, rot, 6)
    fill = both(ell(o, (.335, .335, .31), rot), half(o+axis*.02, axis), .02)
    front = np.array(Euler(rot).to_matrix() @ V((0, -1, 0)))
    side = np.array([1, 0, 0])
    lip = o+axis*.06
    drip = lambda k, long, r: tube([(*(lip+side*k*.2+front*.2), r*1.4), (*(lip+side*k+front*(.36**2-k*k)**.5*1.02+axis*.01), r*1.2),
                                    (*(lip+side*k+front*(.36**2-k*k)**.5*1.04+(0, -.01, -long*.6)), r*.8), (*(lip+side*k+front*(.36**2-k*k)**.5*1.0+(0, 0, -long)), r*1.15)], 5)
    jam = join(.05, fill, drip(-.12, .42, .05), drip(.07, .22, .045), drip(.17, .52, .04))
    p.clay(jam, lambda q, n: mix(JAM_DEEP, JAM, .5+.7*n[:, 2]), 560, .017, "gloss", .06)
    for a, r in ((.4, .1), (2.4, .085), (4.4, .09)):
        q = o+axis*.05+np.array(Euler(rot).to_matrix() @ V((cos(a)*.16, sin(a)*.16, 0)))
        p.use("gloss").ball(q, r, "ff3b4e", 10)


def tante():
    aunt_leg()
    aunt()
    ladle()
    inner = ["Koerper", "Kiefer", "Deckel"]
    bake(Clay.parts, .8, seen={"BeinL": ["BeinL", "BeinR"], "BeinR": ["BeinL", "BeinR"], "Werkzeug": ["Werkzeug"], "Koerper": inner,
                               "Kiefer": inner, "Deckel": inner, "Dampf": ["Dampf"]})


# --- gepaeck: loot to wear. Each piece can leave its thief on its own -------

RUBBER_RED, RUBBER_DEEP = "e8283a", "a3142c"
BAKED, BAKED_DEEP = "c8742e", "7c3d18"


def bowler():
    """Bought for a wedding, by somebody else. The price tag is still on."""
    p = Clay("Melone")
    shell = join(.05, both(ell((0, 0, .06), (.335, .335, .345)), half((0, 0, .05), (0, 0, -1)), .01), ell((0, 0, .04), (.46, .44, .032)))
    curl = lambda q: np.stack([q[:, 0], q[:, 1], q[:, 2]-.5*np.clip(np.abs(q[:, 0])-.27, 0, 1)**1.5], 1)
    bent = Field(lambda q: shell(curl(q)), shell.lo, shell.hi+(0, 0, .12))
    bent = cut(bent, ell((0, 0, -.03), (.3, .3, .37)), .012)
    bent = cut(bent, tube([(-.12, -.05, .43, .045), (.02, .0, .425, .05), (.13, .05, .43, .04)], 4), .06)
    p.clay(bent, lambda q, n: mix("26123a", "5d3a7d", .35+.35*n[:, 2]+.15*noise(q, 11, 2)), 760, .014, "fur", .06)
    p.clay(hoop((0, 0, .115), .325, (.022, .045)), SCARF, 220, .013, "cloth", .05)
    p.clay(join(.02, *[ell((.32, -.06+s*.055, .125), (.03, .055, .042), (s*.5, 0, 0)) for s in (-1, 1)]), SCARF, 90, .011)
    p.use("fur", lambda q: max(0., q[2]-.2)*1.2)
    for a, b, w, c in (((.3, .05, .12), (.43, .22, .52), .055, "2fd0c0"), ((.3, .04, .12), (.5, .1, .42), .045, "f05a9a")):
        p.leaf(a, b, w, c)
    p.use("straw").path([(-.3, -.1, .1), (-.42, -.16, .06), (-.47, -.18, -.05)], .008, CREAM, 4)
    p.clay(block((-.475, -.185, -.11), (.018, .09, .13), .008, (0, .1, .3)), CREAM, 60, .009)
    p.use("cloth").path([(-.488, -.205, -.09), (-.488, -.17, -.09)], .007, JAM, 4)
    p.path([(-.488, -.21, -.12), (-.488, -.165, -.12)], .007, JAM, 4)


def rubber_boot():
    """Ladybird wellingtons. A child in the valley is very cross."""
    p = Clay("Stiefel")
    foot = join(.09, ell((0, .03, .13), (.158, .17, .14)), ell((0, -.17, .135), (.16, .24, .14)), ell((0, -.29, .17), (.16, .15, .155)),
                tube([(0, .03, .14, .155), (0, .02, .37, .163)], 0))
    foot = both(foot, both(half((0, 0, .365), (0, 0, 1)), half((0, 0, .03), (0, 0, -1))), .012)
    foot = foot.shift(lambda q: .005*np.sin(q[:, 2]*70)*np.clip((q[:, 2]-.2)/.04, 0, 1)*np.clip((q[:, 1]+.12)/.1, 0, 1))
    foot = cut(foot, tube([(0, .02, .3, .148), (0, .02, .5, .15)], 0), .01)
    p.clay(foot, lambda q, n: mix(RUBBER_DEEP, RUBBER_RED, .5+.6*n[:, 2]+.8*q[:, 2]), 820, .013, "gloss", .06)
    p.clay(hoop((0, .02, .36), .157, (.018, .026)), CREAM, 200, .011, "gloss")
    outline = join(.07, ell((0, .03, .03), (.17, .182, .05)), ell((0, -.2, .03), (.17, .25, .05)))
    p.clay(both(outline, both(half((0, 0, .052), (0, 0, 1)), half((0, 0, -.004), (0, 0, -1)))), "2a1830", 150, .014, "leather")
    p.use("gloss")
    for x, y, z, r in ((.12, -.12, .16, .034), (-.12, -.16, .17, .03), (.1, -.23, .25, .03), (-.13, .06, .2, .036), (.15, .05, .23, .03), (0, .185, .22, .034), (-.05, -.2, .265, .026)):
        q = foot.on((0, y*.7, .13), [(x, y*.3, z-.13)])[0]
        d = (q-(0, y*.7, .13))
        p.clay(ell(q, (r, r, .012), tuple(V(d).to_track_quat('Z', 'Y').to_euler())), "2a1420", 40, .009, "gloss", 0, 0)
    for s in (-1, 1):
        p.use("gloss").ball((s*.068, -.36, .315), (.052, .05, .056), "ffffff", 10)
        p.use("gloss").ball((s*.06, -.4, .325), (.025, .018, .03), "190b24", 8, shade=0)
    p.path(curve([(-.07, -.445, .19), (0, -.455, .165), (.075, -.44, .195)], 3), .009, "2a1420", 4)


def roasting_fork():
    """With a pretzel, because a thief gets hungry too."""
    p = Clay("Gabel")
    p.clay(tube([(0, 0, -.55, .038), (0, 0, -.42, .05), (.004, 0, -.2, .038), (0, 0, -.1, .046)], 5), HANDLE, 170, .012, "wood", .06)
    p.use("gold").lathe((0, 0, -.1), [(.046, 0), (.05, .01), (.05, .05), (.034, .07)], GOLD, 10)
    p.use("gold").ring((0, 0, -.575), .03, .01, GOLD, 10, (pi/2, 0, 0), 5)
    fork = tube([(0, 0, -.06, .024), (0, 0, .2, .024), (0, 0, .28, .032)], 4)
    for s in (-1, 1):
        fork = join(.03, fork, tube([(0, 0, .28, .028), (s*.075, 0, .33, .026), (s*.085, 0, .45, .023), (s*.08, .01, .69, .007)], 5))
    p.clay(fork, STEEL, 340, .011, "steel", .04, .1)
    knot = curve([(-.03, .03, .36), (.07, .0, .43), (.17, -.0, .55), (.12, .0, .66), (.0, -.01, .6), (-.12, .0, .66), (-.17, .0, .55), (-.07, -.03, .43), (.04, -.05, .36)], 5)
    thick = .036+.02*np.exp(-((np.linspace(-1, 1, len(knot)))/.3)**2)
    pretzel = tube([(*q, r) for q, r in zip(knot-(0, .045, .02), thick)], 0)
    p.clay(pretzel, lambda q, n: mix(BAKED_DEEP, BAKED, .55+.5*noise(q, 14, 5)-.4*n[:, 1]), 520, .012, "gloss", .06)
    for i in (6, 11, 15, 20, 24, 29, 33):
        p.use("cloth").box(knot[i]-(0, .045+thick[i]+.0, .02), (.016, .014, .016), "ffffff", (i, i*.7, 0))


def firewood():
    p = Clay("Holz")
    for j, (y, r, long) in enumerate(((.0, .1, .64), (.02, .105, .67), (-.01, .092, .61))):
        z = (j-1)*.158
        log = tube([(-long, y, z+.008*j, r*.96), (-.2, y+.008, z, r), (.25, y-.006, z+.01, r*.97), (long, y, z, r)], 4)
        log = both(log, both(half((long-.05, 0, 0), (1, .06*j, .1)), half((-long+.05, 0, 0), (-1, .1, -.05*j))), .006)
        log = log.shift(lambda q: .007*np.sin(np.arctan2(q[:, 1], q[:, 2]-z)*9+4*np.sin(q[:, 0]*5)))
        p.clay(log, lambda q, n: mix(mix("4a2a26", "8a5636", .5+.5*noise(q*(.3, 1, 1), 24, j)), "f0bd77", (np.abs(n[:, 0])-.7)*6), 330, .016, "wood", .08, grain=(1, 0, 0))
        for s in (-1, 1):
            for k in (.35, .7):
                end = s*(long-.047)
                p.use("wood").ring((end, y, z), r*k, .004, "b06f38", 10, (0, pi/2, 0), 3)
    for x in (-.31, .33):
        rope = [(x+.01*sin(a*2), .125*cos(a)*(1 if abs(sin(a)) < .8 else .8), .262*sin(a)) for a in angles(16)]
        p.use("straw").path([*rope, rope[0]], .02, "e0ad62", 5)
    p.use("wood").rod((-.1, .02, .22), (-.16, .03, .34), .018, "6b4028", 6, .012)
    p.use("leaf").leaf((-.16, .03, .33), (-.27, .0, .43), .05, "7fbf3f")
    p.leaf((-.16, .03, .33), (-.06, .02, .45), .045, "a3cf4f")
    # A snail came along for the ride.
    p.use("skin").path([(.06, 0, .255), (.13, 0, .25), (.19, 0, .262), (.21, 0, .3)], [.012, .022, .022, .018], "e8c39a", 6)
    p.use("gloss").ball((.11, 0, .3), (.05, .035, .05), ORANGE, 10)
    p.ring((.11, -.028, .3), .026, .007, CREAM, 10, (pi/2, 0, 0), 4)
    for s in (-1, 1):
        p.use("skin").rod((.212, s*.008, .305), (.232, s*.02, .345), .005, "e8c39a", 4)


def gepaeck():
    bowler()
    rubber_boot()
    roasting_fork()
    firewood()
    bake(Clay.parts, .25, floor=False, seen={p.name: [p.name] for p in Clay.parts})


# --- ausruestung: what the specialists wear. Modelled in place on the wearer ---

SKY, SKY_DEEP = "62e2ff", "0f86d8"


def temple_wing():
    """Ordered from the back page of a comic. Works, apparently."""
    p = Clay("FittichL", (-.33, .03, 1.45))
    root = np.array([-.33, .03, 1.45])
    for i, (x, y, z, r) in enumerate(((-.2, .06, .46, .062), (-.36, .14, .42, .07), (-.49, .23, .33, .068), (-.54, .3, .21, .06), (-.48, .32, .09, .05))):
        end = root+(x, y, z)
        mid = root+(np.array((x, y, z))*.55+(-.05, .0, .05))
        feather = tube([(*(root+(-.03, .01, .02*(2-i))), .045), (*mid, r), (*end, .012)], 6, ((.4, .9, .1), .3))
        p.clay(feather, lambda q, n, o=root: mix(SKY_DEEP, SKY, np.linalg.norm(q-o, axis=1)*2-.1), 150, .012, "fur", .08,
               wind=lambda q, o=V(root): max(0., (V(q)-o).length-.25)*.5, grain=tuple(end-root))
    down = join(.03, *[ell(root+(-.07-.055*i, -.015+.03*i, .11-.03*abs(i-1)), (.07, .04, .075)) for i in range(4)])
    p.clay(down, "ffffff", 200, .013, "fur", .08)
    p.clay(ell(root+(-.015, -.02, 0), (.07, .075, .08)), GOLD, 100, .012, "gold")
    bolt = [root+(-.075, -.07, 0)+np.array(q)*.9 for q in ((-.01, 0, .06), (.018, -.01, .015), (-.008, -.012, .008), (.016, -.01, -.055))]
    p.use("glow").path(bolt, [.004, .013, .013, .003], "ffffff", 4)
    mirrored(p, "FittichR")


def fluted(p, at, rot, profile, folds, n, depth=.05, twist=0., color=GOLD, slot="gold"):
    """Baking tin."""
    f = transform(at, rot)
    z0 = profile[0][1]
    rings = [[f((r*(1+depth*cos(folds*(a+twist*(z-z0))))*cos(a), r*(1+depth*cos(folds*(a+twist*(z-z0))))*sin(a), z)) for a in angles(n)] for r, z in profile]
    p.use(slot).strips(rings, color, closed=True, shade=.3)


def tin_armour():
    helm = Clay("Helm", (0, .02, .95))
    # Marble cake for twelve, minus the cake.
    fluted(helm, (0, .03, 1.385), (.1, 0, 0), [(.41, .02), (.44, 0), (.462, .012), (.452, .03), (.43, .035), (.425, .12), (.39, .24), (.31, .34), (.21, .385), (.13, .375), (.1, .33), (.095, .2)],
           12, 48, .055, .9)
    helm.use("gold").ring((0, .035, 1.4), .45, .018, "fff0a8", 28, (.1, 0, 0), 5)
    helm.use("gloss").ball((0, -.425, 1.5), (.06, .035, .07), LIPS, 12)
    helm.use("gold").ring((0, -.42, 1.5), .06, .014, "fff0a8", 14, (pi/2, 0, 0), 5)
    p = Clay("Panzer")
    for s in (-1, 1):
        fluted(p, (s*.29, .0, .93), (0, s*1.05, 0), [(.2, .02), (.235, .03), (.225, .05), (.17, .16), (.09, .2), (.0001, .205)], 10, 40, .06)
        p.use("gold").ball((s*.475, 0, 1.035), .035, "fff0a8", 8)
        lay = [(s*.24, -.16, .93), (s*.21, -.285, .8), (s*.13, -.33, .74)]
        p.use("leather").path(lay, .022, LEATHER, 6)
    # The heart tin from Mother's Day covers the vital parts.
    c = np.array([0, -.305, .69])
    lobe = lambda k: join(.03, *[tube([(*(c+(s*.075, .0, .05)), .1*k), (*(c+(0, .0, -.115)), .045*k)], 0) for s in (-1, 1)])
    slab = lambda k, a, b: both(lobe(k), both(half(c+(0, a, 0), (0, -1, 0)), half(c+(0, b, 0), (0, 1, 0))), .012)
    p.clay(cut(slab(1.35, -.055, .05), slab(1.05, -.2, -.02), .012), "ffc846", 460, .011, "gold", .06, .1)
    p.clay(slab(.62, -.07, .0), LIPS, 130, .011, "gloss", .05)


def boss_armour():
    helm = Clay("HelmTante", (0, .9, 2.44))
    # Springform ring for a crown, cookie cutters for spikes.
    fluted(helm, (0, 0, 2.56), None, [(1.09, .3), (1.07, .02), (1.1, 0), (1.16, .0), (1.18, .03), (1.15, .05), (1.17, .3), (1.2, .32), (1.18, .35), (1.12, .35), (1.09, .3)], 24, 96, .018)
    for a in angles(9):
        out = radial(a+pi/2)
        side = Z.cross(out)
        c = out*1.155+Z*3.06
        star = lambda k, d: [c+(side*sin(t)+Z*cos(t))*k*(.12 if i % 2 else .215)+out*d for i, t in enumerate(angles(10))]
        helm.use("cloth").strips([[c+out*.05], star(.8, .05), star(1, .03), star(1, -.03), star(.8, -.05), [c-out*.05]], BAKED, True, True, .2)
        for d in (-.056, .056):
            icing = star(.74, d)
            helm.use("gloss").path([*icing, icing[0]], .012, "fffaf0", 4)
        helm.use("gloss").ball(c+out*.055, .035, JAM, 8)
    helm.use("gloss").ball((0, -1.2, 2.74), (.13, .07, .13), LIPS, 14)
    helm.use("gold").ring((0, -1.19, 2.74), .135, .03, "fff0a8", 18, (pi/2, 0, 0), 6)
    p = Clay("PanzerTante")
    for s in (-1, 1):
        at, tip = (s*1.19, .02, 2.05), (0, s*.75, 0)
        fluted(p, at, tip, [(.4, -.02), (.5, -.03), (.52, -.01), (.5, .02), (.42, .04), (.36, .2), (.33, .22), (.3, .2), (.0001, .19)], 14, 56, .045)
        p.use("gold").ring(transform(at, tip)((0, 0, -.015)), .515, .022, "fff0a8", 28, tip, 5)
        p.use("gloss").ball(transform(at, tip)((0, 0, .2)), (.12, .12, .1), LIPS, 12)
        # Tartlet moulds all around the waist.
        for a in (.62, .98, 1.34, 1.7, 2.06, 2.42):
            q = pane(1.02, -pi/2+s*a, .16)
            d = radial(-pi/2+s*a)
            fluted(p, q, tuple(d.to_track_quat('Z', 'Y').to_euler()), [(.18, -.03), (.2, -.02), (.19, .0), (.13, .075), (.0001, .08)], 8, 24, .07, color=(GOLD, "ffd257")[int(a*10) % 2])


def cherry_bomb():
    p = Clay("Bombe")
    c = np.array([-.58, -.42, 1.075])
    fruit = ell(c, (.265, .265, .25)).shift(lambda q: -.05*np.exp(-(((q-c-(0, 0, .25))**2).sum(1))/.012))
    p.clay(fruit, lambda q, n: mix("8d0626", "ff2f45", .45+.55*n[:, 2]), 420, .015, "gloss", .04)
    p.use("gloss").ball(c+(-.1, -.2, .13), (.05, .018, .032), "ffffff", 8, (.4, -.5, 0), shade=0)
    p.use("steel").lathe(c+(0, 0, .2), [(.095, -.02), (.1, .03), (.085, .05), (.0001, .052)], "8a93b8", 12)
    fuse = curve([c+q for q in ((0, 0, .24), (.02, .0, .32), (.0, -.02, .41), (-.07, -.03, .455), (-.13, -.03, .43))], 4)
    p.use("straw").path(fuse, .022, "b98a55", 6)
    p.use("leaf").leaf(c+(.015, 0, .3), c+(.21, .03, .4), .06, "6fae3a")
    # Skull and crossed spoons.
    ahead = np.array([.12, -1, .02])
    s = fruit.on(c, [ahead])[0]
    p.clay(join(.025, ell(s+(0, .012, .028), (.088, .03, .075)), ell(s+(0, .012, -.05), (.05, .028, .04))), "fff4d9", 150, .009, "cloth", .05)
    for k in (-1, 1):
        p.use("cloth").ball(s+(k*.035, -.012, .025), (.023, .014, .026), "2a1420", 8)
        a, b = fruit.on(c, [ahead+(k*.52, .0, -.5), ahead+(-k*.52, .0, .32)])
        way = fruit.on(c, [np.array(a-c)*(1-t)+np.array(b-c)*t for t in np.linspace(0, 1, 5)])
        p.use("cloth").path(way, .014, "fff4d9", 5)
        p.ball(way[-1], (.034, .016, .044), "fff4d9", 8, (0, k*.7, 0))
    p.use("cloth").ball(s+(0, -.017, -.005), (.009, .008, .012), "2a1420", 6)
    tip = fuse[-1]
    f = Clay("Flamme", tip, p)
    fire = lambda k, lean: tube([(*tip, .045*k), (*(tip+(lean*.3, 0, .05*k)), .062*k), (*(tip+(lean, 0, .13*k)), .035*k), (*(tip+(lean*.6, 0, .22*k)), .006)], 5)
    f.clay(join(.03, fire(1., -.02), fire(.7, .05), fire(.65, -.075)), lambda q, n: mix("ffcf3a", "ff5a1c", (q[:, 2]-tip[2])*6), 200, .012, "glow", 0, 0)
    f.clay(ell(tip+(0, -.035, .035), (.034, .034, .05)), "fff6c0", 60, .01, "glow", 0, 0)


def pannier():
    """Wicker basket with a spade. The soil is a part of its own, it gets tipped into your trench."""
    p = Clay("Kiepe")
    c = np.array([0, .53])
    n = 40
    rows = 13
    def weave(i, j, k=1.):
        t = i/rows
        a = j*2*pi/n
        r = (.255+.13*t**1.3)*k*(1+(.055 if (i+j//2) % 2 else -.02))
        return V((c[0]+cos(a)*r*1.12, c[1]+sin(a)*r*.8, .47+.62*t))
    p.use("straw").strips([[weave(i, j) for j in range(n)] for i in range(rows+1)], "d99a4e", closed=True, shade=.35)
    p.strips([[weave(i, j, .93) for j in range(n)] for i in (rows, 6, 1)]+[[V((0, .53, .53))]], "7a4a2a", closed=True, shade=.3)
    for t, r in ((0, .024), (.5, .02), (1, .036)):
        k = .255+.13*t**1.3
        ring = [V((cos(a)*k*1.14, .53+sin(a)*k*.82, .47+.62*t)) for a in angles(22)]
        p.use("straw").path([*ring, ring[0]], r, "a9662f", 6)
    for s in (-1, 1):
        lay = curve([(s*.2, .28, 1.05), (s*.25, .12, 1.03), (s*.27, -.1, .98), (s*.25, -.27, .84), (s*.27, -.27, .68), (s*.36, -.02, .56), (s*.3, .28, .54)], 4)
        p.clay(tube([(*q, .03) for q in lay], 0, ((.3*s, -.9, .3), .5)), LEATHER, 130, .014, "leather", .1)
    # Spade, freshly borrowed from the cherry festival.
    a, b = np.array([-.4, .42, .42]), np.array([-.66, .52, 1.42])
    up = (b-a)/np.linalg.norm(b-a)
    side = np.cross(up, (0, 1, 0))
    p.clay(tube([(*a, .028), (*((a+b)/2), .03), (*b, .028)], 4), "c07a3e", 130, .012, "wood", .05, grain=tuple(up))
    p.use("wood").rod(a-side*.09, a+side*.09, .03, HANDLE, 8)
    m = b+up*.18
    flat = np.cross(up, side)
    pose = Matrix((V(side), V(flat), V(up))).transposed().to_quaternion()
    blade = both(ell(m, (.16, .045, .27), pose), half(m-up*.15, -up), .015)
    blade = cut(blade, ell(m-flat*.06, (.14, .055, .25), pose), .015)
    p.clay(blade, lambda q, n: mix(STEEL, "7d5236", ((q-m)@up-.06)*9+.5*noise(q, 25, 4)), 300, .012, "steel", .06)
    p.use("steel").rod(b-up*.1, b+up*.05, .04, "8a93b8", 8)

    e = Clay("Erde")
    heap = join(.12, ell((0, .53, 1.07), (.36, .25, .13)), ell((-.08, .52, 1.16), (.24, .2, .13)), ell((.15, .57, 1.12), (.18, .16, .12)))
    heap = heap.shift(lambda q: .022*noise(q, 20, 7)+.01*noise(q, 55, 3))
    e.clay(heap, lambda q, n: mix("4a2a1e", "8a5534", .45+.5*noise(q, 18, 5)+.2*n[:, 2]), 620, .017, "stone", .1)
    sod = both(ell((-.06, .52, 1.2), (.27, .22, .12)), half((0, 0, 1.2), (0, 0, -1)), .02).shift(lambda q: .015*noise(q, 24, 1))
    e.clay(sod, lambda q, n: mix("4f8a2c", "8fc944", .5+.5*noise(q, 20, 2)), 240, .016, "leaf", .06)
    rng = np.random.default_rng(4)
    e.use("leaf", lambda q: max(0., q[2]-1.27)*2.2)
    for _ in range(22):
        x, y = rng.uniform(-.25, .13), rng.uniform(.38, .66)
        e.leaf((x, y, 1.24), (x+rng.uniform(-.07, .07), y+rng.uniform(-.06, .06), 1.42+rng.uniform(-.03, .07)), .018, ("6fb035", "9ad24b")[_ % 2])
    top = V((.02, .46, 1.5))
    e.path([(.0, .48, 1.26), (.015, .47, 1.4), top], .008, "5c9a30", 4)
    for a in angles(8):
        e.leaf(top, top+V((cos(a)*.07, sin(a)*.045-.02, sin(a)*.05)), .018, "ffffff")
    e.use("cloth", .5).ball(top+V((0, -.012, .006)), .022, SCARF, 6)
    # He was asleep five minutes ago.
    worm = curve([(.24, .4, 1.13), (.27, .36, 1.23), (.31, .32, 1.27), (.35, .29, 1.21), (.37, .27, 1.13)], 4)
    e.use("skin").path(worm, [.024]*(len(worm)-1)+[.012], "f08a9a", 7)
    for s in (0, 1):
        e.use("gloss").ball(V(worm[-3])+V((-.012+.03*s, -.02, .012)), .012, "ffffff", 6, shade=0)
        e.ball(V(worm[-3])+V((-.012+.03*s, -.03, .012)), .006, "190b24", 6, shade=0)


def ausruestung():
    temple_wing()
    tin_armour()
    boss_armour()
    cherry_bomb()
    pannier()
    bake(Clay.parts, .3, floor=False, seen={p.name: [p.name] for p in Clay.parts})
