"""What becomes of the four kitchen towers at level three.

Same foundation, spindle and scale as art/towers.py. Every machine wears a piece of the
tower it grew out of: the hopper, the jam pan, the soda kettle or the egg beater.
"""
from math import cos, pi, sin

import numpy as np
from mathutils import Vector as V

from clay import Clay, bake, curve, ell, hoop, join, mix, noise, tube
from forms import Part, Y, Z, angles
from kit import IRON, LEAVES, SHUTTER, cutout, disc, hewn, heart, leafy, pick, plank, reseed, rng, wobble
from towers import (BRASS, BRASS_LOW, CHERRY, CHERRY_DEEP, CHERRY_LIT, COPPER, CREAM, CREAM_LOW, KETTLE, NAVY,
                    OAK, STEEL, STEEL_LOW, band, beaten, bore, cherry, crate, crest, decal, egg, finish,
                    flame, glaze, oval, pennant, plinth, rivets, sparrow, spin, turned, out)

INK = "1c1226"
HONEY, HONEY_DEEP, HONEY_LIT = "ffae1a", "d9720c", "ffd65a"
STRAW, STRAW_LOW = "ffd673", "cf9038"
ICE, ICE_DEEP, SNOW = "a8e6ff", "3f9fe0", "f6fbff"
PEPPER, PEPPER_DEEP, PEPPER_LIT = "f0321c", "a3101c", "ff7a2e"
STALK = "4f8f35"
BANANA, BANANA_LOW = "ffd92e", "f0a81c"
WHISK_BLUE, WHISK_DEEP = "3f7fbf", "27508c"
AHEAD = V((0, -1, 0))


# --- shared toolbox ----------------------------------------------------------

def eye(p, at, r, look, n=10):
    """White, pupil and a catchlight on the side it looks to."""
    at, d = V(at), V(look).normalized()
    p.use("gloss").ball(at, r, "fffdf4", n, shade=.1)
    p.ball(at+d*r*.52, r*.66, INK, max(8, n), shade=0)
    p.use("enamel").ball(at+d*r*1.08+V((-.24, 0, .34))*r, r*.21, "ffffff", 5, shade=0)


def fan(p, rows, color, slot, wind=0., thick=0.):
    """A strip of cloth or leaf through rows of equally many points. thick closes it into a slab."""
    m = len(rows[0])
    if thick:
        p.use(slot, wind).strips([list(r)+[V(q)+V(thick) for q in reversed(r)] for r in rows], color, True, shade=.1)
    else:
        p.use(slot, wind).add([V(q) for r in rows for q in r], [(i*m+j, i*m+j+1, i*m+m+j+1, i*m+m+j) for i in range(len(rows)-1) for j in range(m-1)], color, True, .1)
    p.use(slot)


def icicle(p, at, length, r, lean=(0, 0)):
    at = V(at)
    tip = at+V((*lean, -length))
    p.use("glass").path([at+Z*r*.4, at.lerp(tip, .35), tip], [r, r*.66, .003], ICE if r > .03 else SNOW, 5)


def crystal(p, foot, tip, r, color=ICE):
    """Six-sided and sharp, facets catch the light one by one."""
    foot, tip = V(foot), V(tip)
    d = tip-foot
    m = d.to_track_quat('Z', 'Y').to_matrix()
    ring = lambda t, k: [foot+d*t+m@V((cos(a)*r*k, sin(a)*r*k, 0)) for a in angles(6)]
    p.use("glass").strips([ring(0, .7), ring(.62, 1), [tip]], [tuple(mix(color, "ffffff", (i % 3)*.22)) for i in range(12)]+[tuple(mix(color, "ffffff", .8))], False, shade=0)


def banana(p, at, size, yaw=0., roll=0., n=6, color=None):
    """One banana, belly down. at is its middle."""
    at = V(at)
    arc = ((-.5, .24, .045), (-.42, .15, .085), (-.2, .02, .13), (.08, -.02, .135), (.34, .1, .105), (.46, .22, .05), (.52, .33, .04))
    turn = lambda x, z: at+size*V((cos(yaw)*x-sin(yaw)*z*sin(roll), sin(yaw)*x+cos(yaw)*z*sin(roll), z*cos(roll)))
    tone = color or pick((BANANA, "ffe14a", "fbc926"))
    p.use("skin").path([turn(x, z) for x, z, r in arc], [r*size for *_, r in arc], tone, n)
    p.ball(turn(-.51, .25), .05*size, "6b4422", 6)
    p.ball(turn(.525, .34), .046*size, "7f8f2c", 6)


def peel(p, at, r, yaw=0.):
    """Thrown away with the skins outwards, exactly where somebody will step."""
    at = V(at)
    for i in range(4):
        a = yaw+i*pi/2+wobble(.2)
        d, s = out(a), out(a+pi/2)
        rows = []
        for t, h, w in ((0, .34, .05), (.3, .33, .12), (.65, .13, .15), (1., .05, .11), (1.28, .07, .02)):
            c = at+d*r*t+Z*r*h
            rows.append([c-s*r*w*1.3-Z*r*.05, c+Z*r*.03, c+s*r*w*1.3-Z*r*.05])
        for lift, tone in ((0, BANANA), (-.02*r, "fff0b8")):
            side = [[q+Z*lift for q in row] for row in rows]
            fan(p, side if lift else [row[::-1] for row in side], tone, "skin")
    p.use("skin").path([at+Z*r*.28, at+Z*r*.52, at+Z*r*.68+out(yaw)*r*.1], [r*.09, r*.07, r*.05], BANANA_LOW, 6)
    p.ball(at+Z*r*.69+out(yaw)*r*.1, r*.055, "6b4422", 5)


def bee(p, at, size, yaw, wings=True, crown=False):
    """Round, striped and determined. Flies towards the direction yaw."""
    at = V(at)
    with turned(p, yaw, at):
        rows = ((.62, .0), (.5, .2), (.3, .34), (.08, .39), (-.16, .37), (-.36, .25), (-.44, .1))
        rings = [[at+size*V((cos(a)*r, y, sin(a)*r)) for a in angles(9)] for y, r in rows[1:]]
        tones = [tuple(mix(c, c, 0)) for c in (INK, "ffc21c", "ffd640", INK, "ffc21c", INK) for _ in range(9)]
        p.use("fur").strips([[at+size*V((0, .56, 0))]]+rings, [tuple(mix(INK, INK, 0))]+tones, shade=.2)
        p.use("gloss").path([at+size*V((0, .5, 0)), at+size*V((0, .78, -.05))], [.07*size, .004], INK, 5)
        head = at+size*V((0, -.52, .05))
        p.use("fur").ball(head, size*.29, "4a2c22", 8)
        for s in (-1, 1):
            eye(p, head+size*V((s*.15, -.15, .08)), size*.155, (s*.1, -1, .05), 6)
            p.use("leather").path([head+size*V((s*.08, -.05, .24)), head+size*V((s*.15, -.14, .42)), head+size*V((s*.2, -.27, .46))], size*.026, INK, 4)
            p.use("skin").ball(head+size*V((s*.2, -.19, -.1)), size*.06, "ff8a70", 5)
            if wings:
                wing(p, at+size*V((s*.1, -.08, .34)), size, s)
        if crown:
            for i in range(5):
                a = i*2*pi/5
                foot = head+size*V((cos(a)*.13, sin(a)*.13, .25))
                p.use("gold").path([foot, foot+size*V((cos(a)*.05, sin(a)*.05, .2))], [size*.075, .003], BRASS, 5)


def wing(p, root, size, s):
    """A pair of veined wings on one side."""
    for dy, l, w, lift in ((-.05, .78, .24, .4), (.2, .55, .17, .24)):
        c = root+size*V((s*l*.55, dy, lift*l))
        rim = [root, c+size*V((-s*l*.15, -w, .02)), c+size*V((s*l*.33, -w*.8, lift*l*.5)), c+size*V((s*l*.47, w*.1, lift*l*.62)), c+size*V((s*l*.2, w, lift*l*.3)), c+size*V((-s*l*.3, w*.6, -.08))]
        for flip in (1, -1):
            p.use("glass", lambda q: .3*min(1, (V(q)-root).length/size)).add([q+Z*flip*.002 for q in rim], [tuple(range(6))[::flip]], [tuple(mix("cfeeff", "ffffff", k)) for k in (0, .4, .9, 1, .8, .3)], False, 0)
    p.use("glass")


# --- out of the coffee grinder ---------------------------------------------------

SKEP = [(r, 1.285+i*.19) for i, r in enumerate((.79, .85, .865, .83, .75, .62, .43))]


def bienenstock():
    """A straw hive with the mill's hopper for a hat and somebody very annoyed inside."""
    p = plinth("2f8577")
    spin(p, (0, 0, 0), [(.7, 1.09), (.93, 1.12), (.95, 1.15), (.93, 1.19), (.7, 1.2)], lambda q, n: mix(OAK[0], OAK[1], .6+.5*noise(q, 9, 2)), 24, "wood")
    band(p, (0, 0, 1.12), .92, .022, CHERRY, "enamel", 24)
    # Coils of straw, sewn with red yarn
    profile = [(r+b, z+h) for r, z in SKEP for h, b in ((-.085, -.05), (-.045, .01), (.03, .02), (.078, -.035))]+[(.0, 2.52)]
    spin(p, (0, 0, 0), profile, lambda q, n: mix(STRAW_LOW, mix(STRAW, "ffe39a", .5*noise(q, 5, 3)), .25+np.hypot(n[:, 0], n[:, 1])*.75+.2*noise(q, 24, 2)), 26, "straw", shade=.08)
    for i, (r, z) in enumerate(SKEP[:-1]):
        for j in range(11):
            a = (j+.5*(i % 2)+.12)*2*pi/11
            if abs(sin(a/2)) < .36 and i in (2, 3, 4):
                continue  # The face sits here.
            p.use("cloth").beam(out(a-.03, r+.014, z-.055), out(a+.03, r+.01, z+.05), .026, CHERRY, .016)
    # The door is the mouth, the landing board its lower lip.
    door = V((0, -.91, 1.763))
    spin(p, door-AHEAD*.17, [(.2, 0), (.285, .02), (.3, .08), (.29, .135), (.25, .17), (.2, .16), (.185, .1)], lambda q, n: mix("8a4c28", "d99a55", .5+.4*n[:, 2]+.3*noise(q, 14, 1)), 18, "wood", AHEAD)
    bore(p, door, .2, AHEAD, .006)
    plank(p, (0, -.98, 1.46), (.62, .34, .05), "d99a55", .02, .012)
    for s in (-1, 1):
        p.use("wood").path([(s*.22, -1.08, 1.44), (s*.2, -.88, 1.27)], .03, OAK[0], 6)
    # Attic windows with a light on. Honeycomb panes, brows of bark.
    for s in (-1, 1):
        c = out(s*.36, .85, 2.12)
        d = out(s*.36, 1, .12)
        spin(p, c-d*.06, [(.13, 0), (.165, .02), (.165, .075), (.125, .085), (.12, .05)], CREAM, 12, axis=d)
        p.use("glow").rod(c-d*.02, c, .127, "ffc23a", 12)
        for i in range(3):
            u = V((cos(s*.36), sin(s*.36), 0))*cos(i*pi/3)+Z*sin(i*pi/3)
            p.use("wood").beam(c+d*.012-u*.12, c+d*.012+u*.12, .014, OAK[0])
        side = V((cos(s*.36), sin(s*.36), 0))
        p.use("wood").path([c+d*.045-side*s*.17+Z*.14, c+d*.05+Z*.215, c+d*.03+side*s*.2+Z*.25], [.02, .036, .022], OAK[0], 6)
    # One canvas of the mill makes an awning
    stripes = 6
    for i in range(stripes):
        x0, x1 = ((i+k)/stripes-.5 for k in (0, 1))
        at = lambda x, t: V((x*(.62+.2*t), -.85-.33*t+.25*x*x, 2.075-.13*t-.04*sin(pi*t)))
        fan(p, [[at(x, t) for x in (x0, x1)] for t in (0, .5, .92, 1.08)], CREAM if i % 2 else CHERRY, "cloth", lambda q: .3*max(0, min(1, (-1.05-q[1])*8)))
    for s in (-1, 1):
        p.use("wood").rod(at(s*.5, 0)-Z*.02, at(s*.5, .95)-Z*.02, .016, OAK[1], 5)
    # Honey has found every gap
    r_at = lambda z: np.interp(z, [q[1] for q in SKEP], [q[0] for q in SKEP])
    flow = []
    for a, drop, r in ((1.05, .74, .07), (-1.2, .5, .06), (1.75, .36, .05), (-2.1, .82, .07), (2.75, .55, .065), (-.72, .3, .045)):
        path = [(*out(a, .36, 2.52), r*1.3)]
        for t in (.1, .35, .7, 1.):
            z = 2.44-drop*t
            path.append((*out(a+.05*sin(t*4+a), r_at(z)+.03, z), r*(.85 if t < 1 else 1.3)))
        flow.append(tube(path, 4))
    flow.append(tube([(.07, -.93, 1.55, .05), (.09, -1.13, 1.5, .055), (.1, -1.17, 1.4, .035), (.1, -1.17, 1.29, .045)], 4))
    p.clay(join(.03, *flow), lambda q, n: mix(mix(HONEY_DEEP, HONEY, .5+.6*n[:, 2]+.3*noise(q, 6, 2)), HONEY_LIT, np.clip(n[:, 2]-.55, 0, .5)), 760, .024, "gloss", .06)
    # The hopper from downstairs, worn at an angle, with one cherry nobody could reach
    with turned(p, .13, (0, 0, 2.5), Y):
        hat = [(.46, 2.5), (.525, 2.51), (.53, 2.54), (.5, 2.57), (.35, 2.74), (.31, 2.83), (.28, 2.87), (.0, 2.88)]
        spin(p, (0, 0, 0), hat, beaten, 24, "gold", dent=.18)
        band(p, (0, 0, 2.755), .345, .026, BRASS, n=18)
        rivets(p, (0, 0, 2.62), .462, 10, .02)
        cherry(p, (.02, 0, 2.95), .085, (.05, .02, .08), True, 9)
        cherry(p, (-.14, .06, 2.93), .07, None, n=8)
    guest = sparrow((-.36, -.2, 2.63), p)  # He has learned his lesson and dresses for it.
    c = guest.origin
    spin(guest, c+V((0, -.05, .205)), [(.12, 0), (.125, .008), (.06, .022), (.055, .06), (0, .07)], STRAW, 12, "straw")
    guest.use("cloth").strips([[c+V((sin(a)*r, -cos(a)*r-.05, z)) for a in np.linspace(.85, 2*pi-.85, 9)] for r, z in ((.112, .205), (.12, .13), (.1, .07))], CREAM, True, True, 0)
    pennant(p, (.62, .5, 2.2), .72, .34)

    swarm = Clay("Wache", (0, 0, 2.39), p)
    for a, r, z, s in ((0., 1.02, 2.74, .23), (2.2, 1.1, 2.1, .21), (4.1, 1.05, 2.45, .31)):
        bee(swarm, out(a, r, z), s, a+pi/2, crown=s > .25)

    base = Part.parts[0]
    for x, y, r, h in ((.82, .94, .13, .26), (1.04, .74, .1, .2)):
        spin(base, (x, y, 0), [(r*.9, 0), (r, .02), (r, h*.78), (r*.8, h*.9), (r*.8, h)], glaze(HONEY_LIT, HONEY_DEEP, 0, h), 12, "gloss")
        spin(base, (x, y, h-.01), [(r*.92, 0), (r*.94, .05), (0, .055)], CHERRY, 12)
        band(base, (x, y, h*.45), r*1.01, .012, CREAM, "cloth", 12)
    # A clear message for the neighbour with the paws
    with turned(base, 2.36+pi/2+.35, (-.92, .92, 0)):
        x, y = -.92, .92
        hewn(base, (x, y+.03, 0), (x, y+.03, .5), .055, .05, OAK, .8)
        cutout(base, disc(x, .56, .2, 16), y, CREAM, "wood", .03)
        for u, v, r in ((-.075, .075, .045), (.075, .075, .045), (0, 0, .098)):
            cutout(base, disc(x+u, .555+v, r, 10), y-.034-(.002 if r > .05 else 0), "8a5230")
        cutout(base, disc(x, .53, .045, 8), y-.038, "e8c08a")
        for u, v, r in ((-.04, .03, .014), (.04, .03, .014), (0, -.012, .018)):
            cutout(base, disc(x+u, .555+v, r, 6), y-.041, INK)
        band(base, (x, y-.032, .56), .185, .018, CHERRY, "enamel", 18, Y, 4)
        base.use("enamel").beam((x-.125, y-.046, .685), (x+.125, y-.046, .435), .03, CHERRY, .012)
    finish()


# --- out of the jam pan ------------------------------------------------------------

PAN = curve([(.4, 1.14), (.62, 1.17), (.78, 1.28), (.85, 1.43), (.865, 1.56), (.88, 1.6)], 2)


def pan(p, paint, rim=BRASS):
    """The copper jam pan, now a low bowl on its trivet."""
    band(p, (0, 0, 1.12), .5, .04, IRON, "steel", 18)
    spin(p, (0, 0, 0), PAN, paint, 22, "gold", dent=.2)
    band(p, (0, 0, 1.6), .88, .034, rim, "gold", 24)
    for s in (-1, 1):
        p.use("gold").path(curve([(s*.83, -.18, 1.49), (s*1.01, -.17, 1.52), (s*1.07, 0, 1.55), (s*1.01, .17, 1.52), (s*.83, .18, 1.49)], 2), .034, rim, 6)


def penguin(at, parent):
    """Gunner. The only one here who thinks it is too warm."""
    q = Clay("Pinguin", at, parent)
    c = np.array(at, float)
    body = join(.07, ell(c+(0, 0, .2), (.185, .165, .215)), ell(c+(0, -.02, .42), (.145, .14, .135)))
    front = lambda s: (-(s[:, 1]-c[1])-.035)*14-np.abs(s[:, 0]-c[0])*5+.6*((s[:, 2]-c[2]) < .36)
    q.clay(body, lambda s, n: mix("26345e", "fffaf0", front(s)), 330, .018, "fur", .05)
    q.use("enamel").path([c+(0, -.13, .4), c+(0, -.2, .385), c+(0, -.25, .365)], [.045, .032, .006], "ff9a24", 7)
    for s in (-1, 1):
        eye(q, c+(s*.062, -.115, .455), .04, (s*.15, -1, .1), 6)
        q.use("skin").ball(c+(s*.1, -.11, .4), (.026, .015, .02), "ff9aa0", 6)
        q.use("enamel").ball(c+(s*.1, -.15, .02), (.075, .11, .03), "ff9a24", 8, (0, 0, s*.35))
        # Flippers out, for balance
        q.use("fur").path([c+(s*.16, 0, .31), c+(s*.27, -.01, .24), c+(s*.35, -.03, .21)], [.05, .045, .012], "26345e", 6)
        spin(q, c+(s*.13, -.0, .44), [(.055, 0), (.07, .02), (.055, .045), (0, .05)], CHERRY, 9, "cloth", (s, 0, 0))
    q.use("steel").path([c+(cos(a)*.155, 0, .44+sin(a)*.15) for a in np.linspace(.2, pi-.2, 7)], .014, STEEL, 5)
    band(q, c+(0, -.01, .33), .135, .036, CHERRY, "cloth", 14)
    q.use("cloth", lambda v: .5*min(1, max(0, (v[1]-c[1]-.1)/.3)))
    for t0, t1, tone in ((0, .34, CHERRY), (.34, .62, CREAM), (.62, 1, CHERRY)):
        q.add([c+(.06+u*.05, .12+.3*t, .33+.05*sin(t*4)-.05*t) for t in (t0, t1) for u in (-1, 1)], [(0, 1, 3, 2)], tone, True, 0)
    q.use("cloth")
    return q


def eis():
    """The jam froze solid, so they bolted an ice cream cone on top. It fires."""
    p = plinth("3a86cf")
    pan(p, lambda q, n: mix(beaten(q, n), "e4f6ff", np.clip((q[:, 2]-1.36)*3.4+.35*noise(q, 8, 3), 0, .92)), STEEL)
    # Frozen jam and what was dripping at the time
    lumps = [ell((0, 0, 1.58), (.85, .85, .11)), ell((-.4, -.45, 1.62), (.24, .22, .13)), ell((.5, -.35, 1.6), (.26, .24, .12)), ell((.1, .6, 1.62), (.3, .2, .13)), ell((-.55, .3, 1.6), (.22, .26, .12))]
    p.clay(join(.08, *lumps), lambda q, n: mix(mix("ffb6c4", "c4eeff", .6+.8*noise(q, 4, 5)), SNOW, np.clip((q[:, 2]-1.64)*14+.4*noise(q, 7, 1), 0, 1)), 250, .04, "gloss", .06)
    for i in range(16):
        a = i*2*pi/16+wobble(.06)
        icicle(p, out(a, .9+wobble(.01), 1.6), .16+.24*rng.random()**2+.12*(i % 5 == 0), .042+wobble(.01))
    for a, l in ((.75, .3), (-.8, .36), (2.4, .34), (-2.5, .28), (1.5, .24)):
        for k in (-1, 0, 1):
            crystal(p, out(a+k*.1, .68, 1.6), out(a+k*.2, .78+.05*abs(k), 1.62+l*(1-.35*abs(k))), .06-.012*abs(k), ICE if k else "d6f5ff")
    # Cradle
    for s in (-1, 1):
        p.use("steel").path(curve([(s*.5, .05, 1.55), (s*.68, .05, 1.72), (s*.7, .02, 1.92), (s*.6, 0, 2.07)], 2), [.085, .085, .08, .075, .07, .07, .07], ICE_DEEP, 8)
        spin(p, (s*.42, 0, 2.073), [(.13, 0), (.13, .2), (.16, .21), (.16, .27), (.1, .3), (0, .305)], "2f7fcf", 14, axis=(s, 0, 0))
        p.use("gold").ball((s*.73, 0, 2.073), .055, BRASS, 8)

    q = Clay("Rohr", (0, 0, 2.073), p)
    rear = V((0, 1.02, 2.073))
    cone = [(.0, 0), (.055, .015), (.2, .42), (.33, .85), (.45, 1.28), (.49, 1.42), (.5, 1.46), (.44, 1.47)]
    spin(q, rear, cone, lambda s, n: mix("c9803a", "f4bd6a", .55+.35*n[:, 2]+.25*noise(s, 7, 1)), 22, "straw", AHEAD, shade=0)
    r_at = lambda t: np.interp(t, [c[1] for c in cone], [c[0] for c in cone])
    for way in (-1, 1):  # Waffle ribs
        for i in range(8):
            path = [rear+V((cos(b)*r_at(t), -t, sin(b)*r_at(t)))*1. for t in np.linspace(.62, 1.42, 4) for b in [i*pi/4+way*t*1.15]]
            q.use("straw").path(path, .019, "a85f26", 4)
    # Paper sleeve
    spin(q, rear, [(.03, -.03), (.225, .42), (.305, .69), (.312, .7), (.27, .7)], lambda s, n: mix(CREAM, CREAM_LOW, .3-.4*n[:, 2]), 16, "cloth", AHEAD, shade=0)
    for t in (.16, .34, .52):
        spin(q, rear, [(r_at(t)+.02+.02*(t < .2), t), (r_at(t+.085)+.027+.012*(t < .2), t+.085)], CHERRY, 16, "cloth", AHEAD, shade=0)
    # Soft ice, squeezed round the nozzle
    coil = [(cos(b)*r, -y, 2.073+sin(b)*r, w) for t in np.linspace(0, 1, 40) for b, r, y, w in [(t*3.1*2*pi+1.2, .43-.17*t, .42+.44*t, .15-.045*t)]]
    ridges = lambda s: .014*np.sin(np.arctan2(s[:, 2]-2.073, s[:, 0])*14+s[:, 1]*22)
    q.clay(join(.025, tube(coil, 0), hoop((0, -.4, 2.073), .43, .12, (pi/2, 0, 0))).shift(ridges),
           lambda s, n: mix(mix("8fd6f8", SNOW, .62+.4*n[:, 2]), "ffc3cc", .8*(np.sin(np.arctan2(s[:, 2]-2.073, s[:, 0])+s[:, 1]*14) > .55)), 1100, .026, "gloss", .25)
    tip = V((0, -1.065, 2.073))
    spin(q, tip-AHEAD*.3, [(.2, 0), (.2, .12), (.17, .17), (.2, .24), (.255, .285), (.25, .3), (.2, .29), (.16, .2)], lambda s, n: mix("5fb8ee", SNOW, .5+.5*n[:, 2]), 18, "steel", AHEAD)
    bore(q, tip, .19, AHEAD, .07)
    for i in range(8):
        a = i*pi/4+.2
        v = V((cos(a), 0, sin(a)))
        crystal(q, tip-AHEAD*.17+v*.2, tip-AHEAD*(-.0 if i % 2 else .06)+v*(.36 if i % 2 else .3)+AHEAD*-.03, .055, ICE if i % 2 else "e2f8ff")
    for i in range(12):  # Hundreds and thousands
        a, y = rng.uniform(-.3, pi+.3), rng.uniform(.38, .72)
        v = V((cos(a), 0, sin(a)))
        c = V((0, -y, 2.073))+v*(.6-.32*max(0, y-.42))
        w = v.cross(V((wobble(1), wobble(1), wobble(1)))).normalized()*.035
        q.use("enamel").beam(c-w, c+w, .022, pick((CHERRY, BRASS, SHUTTER, "fffdf4", CHERRY_LIT)))
    # Wafer, cherry, icicles along the barrel
    q.use("straw").rod((.2, -.36, 2.45), (.37, -.2, 2.93), .05, "d99448", 9)
    band(q, (.32, -.247, 2.79), .052, .012, "8a4c28", "straw", 9, (.17, .16, .48))
    cherry(q, (-.17, -.5, 2.64), .1, (.05, .03, .1), True, 10)
    for y, l in ((.62, .12), (.42, .2), (.2, .15), (-.02, .24), (-.22, .17)):
        icicle(q, (wobble(.05), y, 2.073-r_at(1.02-y)), l, .036)
    penguin((0, .3, 2.36), q)

    base = Part.parts[0]
    c = crate(base, .87, .86, .78, 1.05)
    base.use("cloth").ball(c-Z*.04, (.18, .14, .06), SNOW, 8, power=.7)
    with turned(base, .78, c):
        for u, v, tone in ((-.12, .05, CHERRY_LIT), (0, .06, "ffb52e"), (.12, .04, "7ed0f5"), (-.06, -.06, "a6d45a"), (.07, -.06, CHERRY)):
            o = c+V((u, v, .1))
            base.use("gloss").box(o, (.085, .05, .16), tone, (wobble(.15), wobble(.2), 0), .02)
            base.use("wood").box(o+Z*.11, (.028, .014, .09), "e9c48a")
    # A snowman who took the lid of the jam jar and the spoon that went with it
    o = V((-.9, .9, 0))
    for z, r in ((.14, .19), (.38, .135), (.555, .1)):
        base.use("cloth").ball(o+Z*z, (r, r, r*.93), SNOW, 10, shade=.12)
    d = (o*1.).normalized()
    side = d.cross(Z)
    for s in (-1, 1):
        base.use("gloss").ball(o+Z*.58+d*.088+side*s*.036, .015, INK, 6)
        base.use("wood").path([o+Z*.41+side*s*.12, o+Z*.47+side*s*.24, o+Z*.55+side*s*.28], [.013, .01, .006], "6a3a22", 4)
    base.use("enamel").path([o+Z*.55+d*.09, o+Z*.545+d*.19], [.022, .003], "ff8a1c", 6)
    spin(base, o+Z*.63, [(.13, -.03), (.115, .01), (.1, .04), (0, .05)], CHERRY, 12, "cloth")
    band(base, o+Z*.47, .1, .026, "ffbe2e", "cloth", 12)
    finish(Pinguin=["Rohr"])


def monkey(at, parent):
    """Commander, quality control and the reason why the crates are half empty."""
    q = Clay("Affe", at, parent)
    c = np.array(at, float)
    fur, light = lambda s, n: mix("6f3f22", "b3713a", .55+.35*n[:, 2]+.35*noise(s, 34, 2)), "ffd9a8"
    body = join(.05, ell(c+(0, .02, .16), (.15, .135, .17)), ell(c+(0, .0, .4), (.165, .15, .15)), *[ell(c+(s*.17, .02, .42), (.055, .035, .065)) for s in (-1, 1)],
                *[tube([(*(c+(s*.08, -.04, .06)), .062), (*(c+(s*.17, -.2, .1)), .05), (*(c+(s*.16, -.24, -.06)), .042)], 4) for s in (-1, 1)])
    q.clay(body, fur, 320, .022, "fur", .04)
    mask = join(.03, ell(c+(-.062, -.1, .43), (.07, .055, .075)), ell(c+(.062, -.1, .43), (.07, .055, .075)), ell(c+(0, -.12, .345), (.105, .075, .065)))
    q.clay(mask, light, 120, .019, "skin", .05)
    q.use("skin").ball(c+(0, -.105, .15), (.095, .05, .11), light, 8)
    for s in (-1, 1):
        eye(q, c+(s*.058, -.135, .44), .038, (.35, -1, .25), 7)
        q.use("skin").ball(c+(s*.18, -.012, .42), (.03, .02, .04), "f0a878", 7)
        q.use("skin").ball(c+(s*.16, -.27, -.08), (.045, .07, .03), light, 7)
        q.use("gloss").ball(c+(s*.02, -.195, .36), .009, INK, 5)
    q.use("skin").path([c+(-.06, -.176, .318), c+(0, -.194, .302), c+(.07, -.172, .33)], .009, "7a2a22", 5)
    # Left hand on the rim, the right one busy with lunch
    q.use("fur").path([c+(-.13, 0, .27), c+(-.24, -.06, .16), c+(-.26, -.06, .02)], [.05, .042, .038], "8a5230", 6)
    q.path([c+(.13, 0, .27), c+(.27, -.08, .2), c+(.24, -.2, .29)], [.05, .042, .038], "8a5230", 6)
    q.use("skin").ball(c+(.235, -.22, .31), .045, light, 7)
    q.path([c+(.235, -.23, .24), c+(.24, -.235, .33), c+(.225, -.23, .43)], [.03, .042, .036], BANANA, 7)
    q.path([c+(.225, -.23, .42), c+(.21, -.225, .48)], [.034, .024], "fff4cc", 7)
    for a in (0, 2.1, 4.2):
        v = V((cos(a), sin(a), 0))
        fan(q, [[c+V((.225, -.23, .41))+v*r+Z*z-v.cross(Z)*w, c+V((.225, -.23, .41))+v*r+Z*z+v.cross(Z)*w] for r, z, w in ((.03, .02, .025), (.08, .0, .025), (.1, -.07, .006))], BANANA, "skin", .02, v*.008)
    q.use("fur").path(curve([c+(0, .13, .06), c+(-.1, .27, .1), c+(-.22, .3, .28), c+(-.18, .24, .42), c+(-.1, .26, .38)], 3), [.035]*8+[.03]*4+[.022], "8a5230", 6)
    peel(q, c+(0, .01, .5), .17, .4)  # Haute couture
    return q


def palm(p, s):
    """A trunk that grew into a catapult post, with its tuft of leaves."""
    path = curve([(s*.5, .1, 1.45), (s*.7, .06, 1.75), (s*.78, .0, 2.2), (s*.75, -.02, 2.62)], 4)
    n = len(path)-1
    rings, tones = [], []
    for i, c in enumerate(path):
        r = .115-.04*i/n
        for k, shade in ((.8, .1), (1.12, .9)):
            rings.append([V(c)+V((cos(a)*r*k, sin(a)*r*k, .0 if k < 1 else .055)) for a in angles(7)])
            tones += [tuple(mix("7a4524", "d39a58", shade+wobble(.1)))]*7
    p.use("wood").strips(rings, tones, False, shade=0)
    top = V(path[-1])+Z*.05
    for i in range(8):
        a = i*pi/4+.3*s+wobble(.15)
        d, side = out(a), out(a+pi/2)
        l = .56+wobble(.06)
        row = []
        for t in np.linspace(0, 1, 5):
            c = top+d*l*t+Z*l*(.62*t-.95*t*t)
            w = .105*sin(pi*min(1, .12+t*.88))**.7*(1.25 if len(row) % 2 else .72)+.004
            row.append([c-side*w-Z*w*.55, c, c+side*w-Z*w*.55])
        tones = [tuple(mix(mix(LEAVES[0], LEAVES[3], t*.8+.1*(i % 2)), "e2f07a", .35*(j == 1))) for t in np.linspace(0, 1, 5) for j in range(3)]
        fan(p, row, tones, "leaf", lambda q: .45*min(1, (V(q)-top).length/.6))
    for a in (.4, 2.4, 4.6):
        p.use("wood").ball(top+out(a, .1, -.07), .068, "7a4524", 8)


def banane():
    """Two palms, a jam spoon and an unlimited supply of ammunition."""
    p = plinth("6f9a2c")
    pan(p, beaten)
    crest(p, PAN, pi, 1.41, 1.05)
    p.use("wood").rod((0, 0, 1.45), (0, 0, 1.55), .83, "5b3a22", 18)
    for i in range(14):
        ring = i < 9
        a = i*2*pi/(9 if ring else 5)+.2
        r = .62 if ring else .3
        if ring and abs(sin(a/2)) < .3:
            continue  # Reserved for the commander.
        banana(p, out(a, r, 1.62+(0 if ring else .06)+wobble(.02)), .46, a+wobble(.6), wobble(.5), 5)
    for s in (-1, 1):
        palm(p, s)
    axle = V((0, -.1, 1.88))
    p.use("steel").rod(axle-V((.76, 0, 0)), axle+V((.76, 0, 0)), .042, STEEL_LOW, 8)
    for s in (-1, 1):
        p.use("straw").path([axle+V((s*(.69+.02*(i % 2)), cos(i*1.7)*.12+.09, sin(i*1.7)*.12)) for i in range(7)], .024, "e8c88a", 4)
    pennant(p, (-.74, .1, 2.6), .52, .32)

    arm = Clay("Schleuder", tuple(axle), p)
    bowl = V((0, .47, 2.27))
    d = (bowl-axle).normalized()
    up = V((0, -d.z, d.y))
    arm.clay(tube([(*(axle-d*.32), .05), (*axle, .062), (*(axle+d*.24), .04), (*(axle+d*.44), .045)], 4), lambda q, n: mix(OAK[0], "e8b070", .6+.35*noise(q, 20, 2)), 150, .019, "wood", grain=d)
    # The bowl still carries a stain of jam.
    spin(arm, bowl-up*.12, [(0, 0), (.14, .012), (.23, .06), (.27, .13), (.272, .15), (.245, .145), (.2, .085), (.0, .05)], lambda q, n: mix(mix(OAK[0], "e8b070", .6+.35*noise(q, 14, 2)), "e3175a", np.clip(noise(q, 8, 7)*3-1.3, 0, .8)), 16, "wood", up)
    band(arm, axle, .075, .024, BRASS, "gold", 12, (1, 0, 0))
    spin(arm, axle-d*.5, [(.09, 0), (.12, .02), (.12, .17), (.08, .19)], beaten, 12, "gold", d)
    band(arm, axle-d*.41, .122, .014, CHERRY, "enamel", 12, d)
    for t in (.17, .2, .23):
        band(arm, axle+d*t, .046, .015, CHERRY, "cloth", 8, d, 4)
    fruit = Clay("Frucht", (0, .424, 2.381), arm)
    c = fruit.origin
    for i, (dy, tilt) in enumerate(((-.13, -.5), (0, 0), (.13, .5))):
        banana(fruit, c+V((.0, dy, .02-abs(tilt)*.03)), .66, wobble(.06), tilt, 8, (BANANA, "ffe450", "fbc926")[i])
    fruit.use("skin").ball(c+V((.345, 0, .24)), (.05, .13, .045), "8a7a2c", 8)

    monkey((0, -.8, 1.66), p)
    base = Part.parts[0]
    c = crate(base, .87, .86, .78, 1.1)
    for i in range(5):
        banana(base, c+V((wobble(.08), wobble(.07), .02+.025*i)), .34, .78+wobble(.5), wobble(.7), 4)
    peel(base, (-.8, .95, .01), .2, .5)
    finish(Affe=["Rotor", "Affe"])


# --- out of the soda kettle ----------------------------------------------------------

def chili():
    """It ate something hot. It is something hot."""
    p = plinth("d9822b")
    band(p, (0, 0, 1.12), .55, .04, IRON, "steel", 18)
    tub = [tuple(q) for q in KETTLE if q[1] < 1.5]+[(.85, 1.55), (.875, 1.585), (.85, 1.6), (.8, 1.5)]
    spin(p, (0, 0, 0), tub, glaze(CHERRY, "a5122f", 1.1, 1.75, .25), 26)
    band(p, (0, 0, 1.2), .665, .026, CREAM, "enamel", 24)
    for i in range(24):
        a = (i+.25)*2*pi/24
        decal(p, KETTLE, a, 1.33+.14*(i % 2), oval(.062, .062, 10), CREAM)
    # Bath of embers
    n = 18
    bed = [(0, 0, 1.55)]+[(*out(a, r)[:2], z) for r, z in ((.45, 1.55), (.82, 1.52)) for a in angles(n)]
    p.use("glow").add(bed, [(0, 1+i, 1+(i+1) % n) for i in range(n)]+[(1+i, 1+n+i, 1+n+(i+1) % n, 1+(i+1) % n) for i in range(n)],
                      [tuple(mix("ff8a1c", "ffb52e", .5))]+[tuple(mix("ff5a14", "ff9a24", rng.random())) for _ in range(n)]+[tuple(mix("8d1a1c", "d83a1a", rng.random())) for _ in range(n)], True, 0)
    for i in range(13):
        a, r = i*2.4, .3+.42*rng.random()
        p.use("stone").ball(out(a, r, 1.56), (.085, .07, .06), pick(("3a2434", "4d2a30", "2c1c2e")), 6, (wobble(1), wobble(1), wobble(1)), smooth=False)
    for s in (-1, 1):  # Kettle handle stubs hold the axle
        p.use("gold").path(curve([(s*.8, .08, 1.5), (s*.83, .06, 1.78), (s*.72, .03, 2.0), (s*.5, 0, 2.073)], 2), [.05, .055, .06, .06, .06, .055, .05], BRASS, 8)
        spin(p, (s*.4, 0, 2.073), [(.14, 0), (.14, .12), (.11, .15), (0, .155)], BRASS, 12, "gold", (s, 0, 0))

    q = Clay("Rohr", (0, 0, 2.073), p)
    shape = join(.12, tube([(0, -.52, 2.13, .4), (0, -.1, 2.1, .435), (0, .38, 2.08, .35), (0, .78, 2.2, .22), (0, 1.0, 2.5, .115), (.03, .96, 2.78, .05), (.1, .8, 2.88, .012)], 5),
                 ell((0, -.76, 2.03), (.31, .24, .22)), *[ell((s*.17, -.52, 2.42), (.17, .15, .16)) for s in (-1, 1)])
    folds = lambda v: .014*np.sin(np.arctan2(v[:, 2]-2.1, v[:, 0])*6)*np.clip((v[:, 1]+.2)*2, 0, 1)-.03*np.exp(-((v[:, 2]-2.0-.25*v[:, 0]**2)/.035)**2)*np.clip((-v[:, 1]-.6)*6, 0, 1)
    glow = lambda v, n: mix(mix(PEPPER_DEEP, PEPPER, .55+.55*n[:, 2]+.15*noise(v, 4, 2)), PEPPER_LIT, .8*np.exp(-((v[:, 1]+.95)/.2)**2)+.25*np.clip(noise(v, 5, 6), 0, 1))
    q.clay(shape.shift(folds), glow, 1500, .03, "skin", .12)
    # A brass burner between the teeth
    tip = V((0, -1.11, 2.073))
    spin(q, tip-AHEAD*.24, [(.2, 0), (.21, .05), (.16, .08), (.16, .15), (.215, .215), (.225, .24), (.18, .24), (.14, .16)], BRASS, 18, "gold", AHEAD)
    band(q, tip-AHEAD*.13, .165, .02, CHERRY_DEEP, "enamel", 16, AHEAD)
    bore(q, tip, .165, AHEAD, .06)
    q.use("glow").rod(tip-AHEAD*.055, tip-AHEAD*.05, .11, "ff8a1c", 10)
    for i in range(7):
        a = pi*(i+.5)/7
        v = V((cos(a), 0, sin(a)))
        q.use("enamel").path([V((0, -.9, 2.05))+v*.225, V((0, -1.01, 2.06))+v*.2], [.038, .004], "fffaf0", 5)
    for s in (-1, 1):
        c = V((s*.175, -.61, 2.47))
        eye(q, c, .15, (-s*.28, -1, -.06), 12)
        # Bloodshot, furious and close to tears
        for u, v in ((.09, .05), (.1, -.02)):
            q.use("gloss").path([c+V((s*u, -.105, v)), c+V((s*u*.72, -.137, v*.6))], [.008, .003], "e8412c", 4)
        q.use("leather").path([c+V((-s*.13, -.13, .07)), c+V((0, -.13, .15)), c+V((s*.15, -.06, .23))], [.032, .052, .02], "5a1420", 7)
        q.use("gloss").lathe(c+V((s*.13, -.07, -.2)), [(.005, .15), (.03, .06), (.04, .02), (.03, -.015), (0, -.03)], "8fdcff", 8)
        q.use("skin").ball((s*.3, -.74, 2.2), (.075, .05, .055), "ff9a3c", 8)
        q.use("gloss").ball((s*.08, -.965, 2.2), (.03, .02, .025), PEPPER_DEEP, 7)
    # Calyx for a haircut, sunny little cousins for a mane
    crown = V((0, -.24, 2.57))
    q.use("leaf").path([crown-Z*.06, crown+V((0, .03, .1)), crown+V((.03, .12, .24)), crown+V((.02, .28, .3))], [.12, .075, .055, .065], STALK, 8)
    for i in range(7):
        a = i*2*pi/7+.2
        d, side = out(a), out(a+pi/2)
        rows = []
        for t, w in ((.1, .05), (.34, .11), (.6, .075), (.82, .004)):
            ways = [Z*cos(t)+d*sin(t)+side*k*w*2.3 for k in (-1, 0, 1)]
            rows.append([V(c)+v.normalized()*(.022+.012*(k == 1)) for k, (c, v) in enumerate(zip(shape.on((0, -.2, 2.1), ways), ways))])
        fan(q, rows, [tuple(mix(STALK, "9cc84a", t)) for t in (0, .2, .5, .9) for _ in range(3)], "leaf")
    for y, z, h, tone in ((.1, 2.5, .3, "ffb52e"), (.36, 2.42, .27, "ff9320"), (.6, 2.4, .22, "ffc83a"), (.8, 2.44, .16, "ff9320")):
        q.use("gloss").path([(0, y, z-.05), (.01, y+.05, z+h*.5), (-.01, y+.15, z+h)], [.085*h/.3, .06*h/.3, .004], tone, 7)
        q.use("leaf").ball((0, y, z-.02), (.09*h/.3, .1*h/.3, .035), STALK, 7)
    lids = Clay("Lider", (0, -.6, 2.47), q)
    for s in (-1, 1):
        lids.use("gloss").ball((s*.175, -.615, 2.47), .168, PEPPER, 12)
        lids.use("leather").path([(s*.05, -.77, 2.445), (s*.175, -.79, 2.41), (s*.3, -.745, 2.445)], .012, "5a1420", 5)
    pilot = Clay("Zunge", (0, -1.08, 2.12), q)
    flame(pilot, (0, -1.1, 2.06), .3, .075, .02)
    flame(pilot, (.05, -1.08, 2.07), .19, .05, .05)

    base = Part.parts[0]
    c = crate(base, .87, .86, .78, 1.06)
    with turned(base, .78, c):  # First aid
        for i, (u, v) in enumerate(((-.13, .06), (0, .06), (.13, .06), (-.07, -.07), (.08, -.07))):
            o = V((c.x+u, c.y+v, .04))
            spin(base, o, [(.055, 0), (.058, .19), (.04, .26), (.03, .29), (.03, .33), (.036, .34)], "fffdf6" if i else "cfe6ee", 9, "gloss")
            if i:
                spin(base, o+Z*.34, [(.042, -.02), (.042, .012), (0, .018)], CHERRY if i % 2 else "3f7fbf", 9, "steel")
    with turned(base, -2.36):  # The lid gave up on the first day.
        d = V((0, -1, .5))
        o = V((0, -1.05, .27))
        spin(base, o, [(.26, 0), (.275, .015), (.25, .05), (.17, .095), (.07, .12), (0, .122)], glaze(CREAM, CREAM_LOW, .05, .4), 18, axis=d)
        band(base, o+d.normalized()*.012, .268, .015, CHERRY, "enamel", 18, d)
        spin(base, o+d.normalized()*.115, [(.04, 0), (.03, .02), (.05, .05), (.03, .08), (0, .085)], BRASS, 10, "gold", d)
    finish(Lider=["Rohr"])


# --- out of the egg beater -------------------------------------------------------------

def cog(p, at, r):
    """The red gear with its wooden handle, as on the egg beater."""
    g = Clay("Zahnrad", at, p)
    c, x = g.origin, V((1, 0, 0))
    band(g, c, r, .034, CHERRY, "enamel", 20, x, 5)
    for a in angles(16):
        g.use("enamel").box(c+V((0, cos(a)*(r+.045), sin(a)*(r+.045))), (.045, .05, .05), CHERRY, (a, 0, 0))
    for a in angles(4):
        v = V((0, cos(a), sin(a)))
        g.use("enamel").path([c+v*.05, c+v*r*.6, c+v*r], [.04, .026, .036], CHERRY, 5)
    spin(g, c-x*.04, [(.08, 0), (.08, .07), (.04, .1), (0, .105)], BRASS, 10, "gold", x)
    g.use("steel").path([c+x*.05, c+x*.08+V((0, .08, .08)), c+x*.09+V((0, .15, .15))], .02, STEEL, 6)
    g.use("wood").path([c+x*.08+V((0, .15, .15)), c+x*.14+V((0, .15, .15)), c+x*.21+V((0, .15, .15)), c+x*.25+V((0, .15, .15))], [.022, .046, .05, .026], OAK[1], 7)
    return g


def chick(at, parent):
    """Hatched during the match. Trains the glove, still wears half the egg."""
    q = Clay("Kueken", at, parent)
    c = np.array(at, float)
    q.clay(join(.05, ell(c+(0, .01, .11), (.115, .125, .105)), ell(c+(0, -.03, .25), .09), ell(c+(0, .13, .15), (.03, .05, .03), (.6, 0, 0))), lambda s, n: mix("ffb81c", "ffe862", .6+.5*n[:, 2]+.2*noise(s, 40, 1)), 330, .015, "fur", .03)
    q.use("enamel").path([c+(0, -.11, .245), c+(0, -.16, .235)], [.028, .004], "ff8a1c", 6)
    for s in (-1, 1):
        eye(q, c+(s*.045, -.095, .275), .027, (s*.1, -1, .1), 8)
        q.use("fur").ball(c+(s*.112, .02, .12), (.025, .07, .05), "ffc62e", 7, (.3, 0, s*.2))
        q.use("enamel").path([c+(s*.04, 0, .02), c+(s*.045, -.02, 0), c+(s*.05, -.07, 0)], .012, "ff8a1c", 4)
    n = 12
    edge = [.29+.05*(i % 2) for i in range(n)]
    shell = [[c+(cos(a)*r, sin(a)*r-.02, z if z else edge[i]) for i, a in enumerate(angles(n))] for r, z in ((.098, 0), (.092, .35), (.055, .395))]
    q.use("skin").strips(shell+[[c+(0, -.02, .41)]], "fff0dc", True, True, .1)
    # Towel round the neck, whistle on a string
    band(q, c+(0, -.015, .185), .088, .024, "6fc0e8", "cloth", 10)
    for s in (-1, 1):
        fan(q, [[c+(s*.05+u, -.1-.02*t, .185-.12*t) for u in (-.028, .028)][::1] for t in (0, .5, 1.)], "6fc0e8", "cloth", 0, (0, -.012, 0))
    return q


def clock(p):
    """A cuckoo clock without a cuckoo. y from .1 to .74, walls to z 2.42, ridge at 2.84."""
    w, y0, y1, z0, z1, peak = .5, .12, .74, 1.58, 2.4, 2.8
    boards = ("a9602f", "b97038", "9a5228")
    for y, face in ((y0, 0), (y1, pi)):
        with turned(p, face, (0, y, 0)):
            for i in range(5):
                u = (i-2)*w*.4
                top = peak-abs(u)/w*(peak-z1)-.03
                plank(p, (u, y+.02, (z0+top)/2), (w*.39, .05, top-z0), pick(boards), 0, .01)
    for s in (-1, 1):
        with turned(p, s*pi/2, (0, (y0+y1)/2, 0)):
            for i in range(3):
                plank(p, ((i-1)*.2, (y0+y1)/2-w+.02, (z0+z1)/2), (.195, .05, z1-z0), pick(boards), 0, .01)
        for y in (y0, y1):
            hewn(p, (s*w, y, z0-.03), (s*w, y, z1), .09, .09, ("6a3a22", "a8622f"), .3)
        # Shingles
        d = V((s*(w+.16), 0, -(w+.16)/w*(peak-z1)))
        for j in range(3):
            for i in range(4):
                a, b = V((0, 0, peak+.05))+d*(j/3), V((0, 0, peak+.05))+d*((j+1.2)/3)
                y = y0-.13+(i+.5)*(y1-y0+.26)/4
                tone = pick(("3b9a88", "2f8577", "49ab97", "358f7e"))
                v = d.normalized()
                up = V((-v.z*s, 0, v.x*s))
                hw = (y1-y0+.26)/8*.95
                lift = up*(.03+.012*(i % 2))
                ring = [a+V((0, y-hw, 0)), a+V((0, y+hw, 0)), b+V((0, y+hw, 0)), b+V((0, y, 0))+v*.03, b+V((0, y-hw, 0))]
                p.use("tile").strips([ring[::s], [q+lift+up*.012*(k in (2, 3, 4)) for k, q in enumerate(ring)][::s]], tone, False, shade=0)
        for y in (y0-.14, y1+.14):
            hewn(p, (0, y, peak+.05), (s*(w+.18), y, peak+.05-(w+.18)/w*(peak-z1)), .07, .05, ("8a4c28", "d6934e"), .4)
    p.use("wood").box((0, (y0+y1)/2, z0-.02), (1.1, .74, .07), "6a3a22", None, .02)
    # The hatch, its two doors knocked open for good
    mouth = V((0, .1, 2.035))
    bore(p, mouth, .37, AHEAD, -.025)
    band(p, mouth+AHEAD*.03, .39, .045, BRASS, "gold", 22, AHEAD)
    for s in (-1, 1):
        with turned(p, s*.5, (s*.47, .06, 0)):
            plank(p, (s*.6, .06, 2.03), (.27, .035, .62), CHERRY, 0, .012, "enamel")
            plank(p, (s*.6, .035, 2.03), (.17, .02, .46), CREAM, 0, .008, "enamel")
            heart(p, s*.6, .02, 2.03, .075, CHERRY)
    # Dial at the back: always time for the next round
    with turned(p, pi, (0, y1, 0)):
        spin(p, (0, y1-.03, 2.12), [(.27, 0), (.28, .02), (.25, .035), (0, .036)], CREAM, 20, axis=AHEAD)
        band(p, (0, y1-.065, 2.12), .265, .02, BRASS, "gold", 20, AHEAD)
        for i in range(12):
            a = i*pi/6
            p.use("enamel").box((sin(a)*.21, y1-.07, 2.12+cos(a)*.21), (.02, .008, .045), CHERRY if i == 0 else "3b2a3c", (0, a, 0))
        p.use("steel").beam((0, y1-.076, 2.1), (.01, y1-.076, 2.27), .022, INK, .008)
        p.beam((.01, y1-.076, 2.115), (-.1, y1-.076, 2.19), .028, INK, .008)
        p.use("gold").ball((0, y1-.076, 2.12), .025, BRASS, 6)
    # Carved leaves on the gable
    p.use("wood")
    for s in (-1, 1):
        p.leaf((s*.03, -.05, 2.86), (s*.36, -.08, 2.74), .09, "e0a050")
        p.leaf((s*.05, -.05, 2.8), (s*.26, -.08, 2.6), .075, "c98546")
        p.leaf((s*.0, -.05, 2.84), (s*.14, -.07, 3.0), .06, "e8b465")
    p.use("gold").ball((0, -.09, 2.81), (.07, .04, .07), BRASS, 10)


def box():
    """In the blue corner: a cuckoo clock with a temper."""
    p = plinth(NAVY)
    h = .66
    p.use("wood").box((0, 0, 1.13), (2*h+.1, 2*h+.1, .1), "8a4c28", None, .03)
    p.use("cloth").box((0, 0, 1.19), (2*h, 2*h, .035), "f7ead0", None, .012)
    with turned(p, pi/4):
        for i in range(4):
            with turned(p, i*pi/2):
                q = V((0, -h*1.3, 1.19))
                tone = (CHERRY, "3f7fbf", CREAM, CREAM)[i]
                p.use("steel").rod(q, q+Z*.5, .035, STEEL_LOW, 7)
                p.use("gloss").box(q+V((0, .035, .28)), (.11, .1, .4), tone, None, .03)
                p.use("gold").ball(q+Z*.51, .045, BRASS, 8)
    for i in range(4):
        with turned(p, i*pi/2):
            for z, tone in ((1.36, CHERRY), (1.5, CREAM), (1.62, "3f7fbf")):
                if i == 0 and z > 1.6:
                    continue  # Snapped long ago.
                p.use("cloth").path([(-h*.9, -h*.92, z), (0, -h*.96, z-.035), (h*.9, -h*.92, z)], .017, tone, 5)
    bell = [(.4, 1.2), (.41, 1.23), (.3, 1.3), (.22, 1.42), (.2, 1.52), (.27, 1.58)]
    spin(p, (0, .38, 0), bell, glaze(WHISK_BLUE, WHISK_DEEP, 1.15, 1.5), 18)
    band(p, (0, .38, 1.225), .405, .022, CREAM, "enamel", 18)
    band(p, (0, .38, 1.5), .21, .02, BRASS, n=14)
    clock(p)
    # Two fir cones keep it running
    for s, z in ((-1, 1.36), (1, 1.27)):
        p.use("gold").rod((s*.36, .85, 1.6), (s*.36, .85, z+.1), .012, BRASS_LOW, 4)
        spin(p, (s*.36, .85, z-.13), [(0, 0), (.05, .03), (.075, .1), (.06, .18), (.02, .24)], lambda q, n: mix("6a3a22", "c98546", .5+.8*noise(q, 60, 3)), 9, "wood")
    pennant(p, (0, .82, 2.8), .42, .32)
    cog(p, (.62, .43, 1.98), .25)

    spring = Clay("Feder", (0, .11, 2.035), p)
    spring.use("steel").path([(.25*cos(i*2*pi/9), .14-i*.0125, 2.035+.25*sin(i*2*pi/9)) for i in range(32)], .042, STEEL, 5)
    glove(p)

    chick((-.7, -.69, 1.74), p)
    gong = Clay("Glocke", (.62, -.62, 1.98), p)
    c = gong.origin
    gong.use("steel").path([c+V((0, .0, -.27)), c+V((0, .03, -.05)), c+V((0, 0, .02))], .018, IRON, 5)
    spin(gong, c+V((0, .03, -.03)), [(.15, 0), (.155, .02), (.13, .055), (.06, .075), (0, .08)], BRASS, 16, "gold", AHEAD)
    gong.use("enamel").ball(c+V((0, -.055, -.03)), .028, CHERRY, 7)

    base = Part.parts[0]
    # Bucket, sponge and what the last opponent left behind
    o = V((.87, .88, 0))
    spin(base, o, [(.13, 0), (.14, .01), (.185, .24), (.195, .25), (.175, .25), (.165, .19), (0, .19)], glaze("6fb0dc", WHISK_BLUE, 0, .25), 16)
    band(base, o+Z*.25, .19, .013, STEEL, "steel", 16)
    base.use("steel").path([o+V((cos(a)*.19, sin(a)*.03, .25+sin(a)*.17)) for a in np.linspace(0, pi, 7)], .01, STEEL, 4)
    base.use("straw").box(o+V((.05, -.06, .24)), (.14, .1, .07), "ffc83a", (.2, .1, .5), .02)
    fan(base, [[o+V((u, -.15-.05*t+.02*(t > .5), .26-.2*t)) for u in (-.09, .09)] for t in (-.2, .1, .5, 1.)], CREAM, "cloth", 0, (0, .012, 0))
    with turned(base, .55, (-.88, .9, 0)):
        a, b = V((-1.05, .9, .085)), V((-.71, .9, .085))
        base.use("steel").rod(a, b, .022, STEEL, 6)
        for c, s in ((a, -1), (b, 1)):
            spin(base, c-V((s*.03, 0, 0)), [(.06, 0), (.09, .015), (.09, .075), (.06, .09), (0, .092)], NAVY, 12, axis=(s, 0, 0))
    egg(base, V((-.86, 1.06, .07)), .06)
    finish(Kueken=["Rotor", "Kueken"])


def glove(p):
    """The fist. Its mesh is also what flies, so its origin is the muzzle."""
    q = Clay("Faust", (0, -.36, 2.035), p)
    fist = join(.1, ell((0, -.86, 2.1), (.43, .4, .39)), ell((0, -1.08, 2.02), (.4, .22, .3)), tube([(0, -.4, 2.035, .3), (0, -.62, 2.05, .33)], 0))
    thumb = tube([(.26, -.62, 1.98, .16), (.42, -.8, 1.96, .17), (.4, -1.04, 1.95, .15)], 4)
    crease = lambda v: -.03*np.exp(-((v[:, 1]+1.02+.25*(v[:, 2]-2.1))/.03)**2)*(v[:, 2] < 2.2)*(np.abs(v[:, 0]) < .4)-.024*sum(np.exp(-((v[:, 0]-x)/.034)**2) for x in (-.2, 0, .2))*np.clip((-v[:, 1]-1.02)*7, 0, 1)*np.clip((v[:, 2]-1.85)*8, 0, 1)
    q.clay(join(.06, fist.shift(crease), thumb), lambda v, n: mix(mix("a00f28", CHERRY, .5+.7*n[:, 2]), CHERRY_LIT, .7*np.clip(n[:, 2]-.55, 0, 1)), 900, .029, "gloss", .2)
    spin(q, (0, -.36, 2.035), [(.26, -.0), (.335, .01), (.35, .05), (.35, .17), (.33, .2), (.28, .2)], lambda v, n: mix(CREAM, CREAM_LOW, .3-.4*n[:, 2]), 18, "leather", AHEAD, shade=.1)
    band(q, (0, -.45, 2.035), .352, .018, CHERRY, "leather", 18, AHEAD)
    bore(q, (0, -.36, 2.035), .26, (0, 1, 0), .02)
    for i in range(4):  # Laces on top, where the player looks down on them
        y = -.6-i*.085
        z = 2.035+(.375, .41, .44, .458)[i]
        q.use("cloth").path([(-.09, y, z-.02), (0, y-.02, z+.012), (.09, y, z-.02)], .015, CREAM, 5)
    for s in (-1, 1):
        q.path([(0, -.57, 2.43), (s*.09, -.52, 2.49), (s*.15, -.5, 2.42), (s*.03, -.55, 2.42)], .014, CREAM, 5)
    # Two strips of plaster from a rough childhood
    for turn in (.7, -.75):
        c = V((-.36, -.8, .5)).normalized()
        u = c.cross(Z).normalized()
        v = c.cross(u)
        a, b = u*cos(turn)+v*sin(turn), v*cos(turn)-u*sin(turn)
        points = [V(fist.on((0, -.86, 2.1), [c+a*i*.13+b*j*.075])[0]) for i in (-2, -1, 0, 1, 2) for j in (-1, 1)]
        points = [w+(w-V((0, -.86, 2.1))).normalized()*(.02+.006*(turn > 0)) for w in points]
        faces = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(4)]
        if (points[1]-points[0]).cross(points[2]-points[0]).dot(c) < 0:
            faces = [f[::-1] for f in faces]
        q.use("skin").add(points, faces, "f6cf9c", True, 0)
    return q


def hamster(at, parent):
    """Main drive. Runs for sunflower seeds, faces +X, never arrives."""
    q = Clay("Hamster", at, parent)
    c = np.array(at, float)
    body = join(.05, ell(c+(-.05, 0, .13), (.17, .125, .12)), ell(c+(.12, 0, .18), (.105, .1, .095)), *[ell(c+(.15, s*.07, .145), (.06, .045, .05)) for s in (-1, 1)])
    q.clay(body, lambda s, n: mix(mix("c9702a", "f2a94e", .5+.5*noise(s, 30, 2)), "fff4dc", (-n[:, 2]*.9+(s[:, 0]-c[0]-.1)*4-.1)*2), 520, .016, "fur", .04)
    for s in (-1, 1):
        eye(q, c+(.195, s*.055, .205), .025, (1, s*.35, .1), 8)
        q.use("skin").ball(c+(.075, s*.075, .27), (.022, .032, .036), "f2a080", 7, (s*.3, 0, 0))
        for x, lift in ((.1, .035), (-.12, -.005)):
            q.use("skin").ball(c+(x+s*.05, s*.065, .015+lift*(s > 0)), (.045, .025, .022), "f7b89a", 6)
    q.use("gloss").ball(c+(.228, 0, .185), .014, "d8506a", 6)
    q.use("fur").ball(c+(-.23, 0, .13), .03, "fff4dc", 6)
    # Sweatband
    q.use("cloth").path([c+(.115+.02*cos(a), cos(a)*.1, .195+sin(a)*.095) for a in np.linspace(-.4, pi+.4, 9)], .017, CHERRY, 5)
    return q


def ventilator():
    """The whisk was bent into a cage and given a propeller. Guess who has to run."""
    p = plinth(NAVY)
    bell = [(.62, 1.1), (.64, 1.13), (.61, 1.17), (.43, 1.24), (.28, 1.33), (.2, 1.46), (.19, 1.56), (.24, 1.62), (.2, 1.66)]
    spin(p, (0, .06, 0), bell, glaze(WHISK_BLUE, WHISK_DEEP, 1.1, 1.55), 22)
    band(p, (0, .06, 1.135), .635, .026, CREAM, "enamel", 22)
    band(p, (0, .06, 1.6), .235, .022, BRASS, n=14)
    axle = V((0, 0, 2.131))
    for s in (-1, 1):  # Fork between propeller and wheel
        p.use("enamel").path(curve([(s*.1, .06, 1.6), (s*.26, .04, 1.78), (s*.24, .03, 2.0), (s*.06, .03, 2.13)], 2), .045, WHISK_BLUE, 7)
    spin(p, axle+Y*.15, [(.1, 0), (.15, .02), (.16, .12), (.24, .2), (.27, .3), (.2, .34), (.08, .345)], glaze(CREAM, CREAM_LOW, 1.9, 2.3), 18, axis=AHEAD)
    band(p, axle+AHEAD*.05, .25, .02, CHERRY, "enamel", 18, AHEAD)
    # Whisk wires, now a cage. The front ring leaves room for the nose.
    wires = [(.17, .1), (.52, .1), (.8, .2), (.875, .36), (.8, .54), (.55, .66), (.24, .7)]
    for i in range(14):
        a = i*pi/7
        p.use("steel").path([axle+V((cos(a+.05*j)*r, -y, sin(a+.05*j)*r)) for j, (r, y) in enumerate(wires)], .019, STEEL if i % 2 else "f4f8ff", 5)
    band(p, axle+AHEAD*.36, .885, .045, SHUTTER, "enamel", 30, AHEAD)
    band(p, axle+AHEAD*.7, .24, .026, BRASS, "gold", 18, AHEAD)
    band(p, axle+AHEAD*.625, .6, .016, "f4f8ff", "steel", 26, AHEAD, 5)
    # Rag ribbons tied to the grille show that it is on
    for i, a in enumerate((.35, .95, 2.2, 2.9, 4.1, 5.3)):
        k = axle+V((cos(a)*.7, -.61, sin(a)*.7))
        d = V((cos(a)*.1, -1, sin(a)*.1))
        s = V((-sin(a), 0, cos(a)))*.045
        fan(p, [[k+d*t*.5-s*(1-t*.5)+Z*.035*sin(t*5+i), k+d*t*.5+s*(1-t*.5)+Z*.035*sin(t*5+i)] for t in np.linspace(0, 1, 7)], (CHERRY, "ffbe4a", CREAM)[i % 3], "cloth", lambda q: min(1, max(0, (-q[1]-.62)/.4)))
    # Wind sock
    pole = [V((.36, .12, 1.7)), V((.58, .16, 2.2)), V((.62, .16, 3.02))]
    p.use("wood").path(pole, .025, OAK[1], 6)
    p.use("gold").ball(pole[-1]+Z*.02, .042, BRASS, 8)
    o = pole[-1]-Z*.06
    p.use("steel").ring(o+AHEAD*.05, .115, .012, STEEL, 12, (pi/2, 0, 0), 4)
    loose = lambda q: .8*min(1, max(0, (o.y-.05-q[1])/.7))
    ring = lambda t: [o+V((cos(a)*(.115-.055*t), -.05-.72*t, sin(a)*(.115-.055*t)-.1*t*t)) for a in angles(9)]
    for i in range(5):
        p.use("cloth", loose).strips([ring(i/5), ring((i+1)/5)], CREAM if i % 2 else CHERRY, True, True, .1)
    p.use("cloth")

    blades = Clay("Fluegel", (0, -.36, 2.131), p)
    c = blades.origin
    for i in range(4):
        with turned(blades, i*pi/2+.3, c, Y):
            rows = []
            for t, w, twist in ((.1, .06, .9), (.26, .13, .75), (.48, .2, .58), (.66, .2, .46), (.76, .12, .4)):
                e = V((cos(twist), sin(twist), 0))
                m = c+Z*t
                rows.append([m-e*w*.8, m-e*w*.3+Y*-.02, m+e*w*.5+Y*-.02, m+e*w*1.1])
            fan(blades, rows, CREAM if i % 2 else CHERRY, "enamel", 0, (0, .022, 0))
            tip = rows[-1]
            blades.use("gold").path([tip[0], tip[1]+Z*.02, tip[2]+Z*.02, tip[3]], .016, BRASS, 5)
    spin(blades, c+Y*.1, [(.12, 0), (.18, .03), (.185, .16), (.17, .3), (.13, .42), (.07, .51), (0, .552)], glaze(CHERRY, CHERRY_DEEP, 1.95, 2.25), 16, axis=AHEAD)
    band(blades, c+AHEAD*.1, .183, .022, BRASS, "gold", 16, AHEAD)
    spiral = [c+AHEAD*(.2+.23*t)+V((cos(t*7), 0, sin(t*7)))*np.interp(.2+.23*t, [.2, .32, .41, .452], [.172, .132, .072, .02]) for t in np.linspace(0, 1, 14)]
    blades.use("enamel").path(spiral, .017, CREAM, 5)

    wheel = Clay("Laufrad", (0, .5, 2.131), p)
    c = wheel.origin
    for y in (-.2, .2):
        band(wheel, c+Y*y, .47, .026, CHERRY, "enamel", 24, Y, 5)
    for a in angles(16):
        v = V((cos(a), 0, sin(a)))*.462
        wheel.use("wood").box(c+v, (.022, .4, .065), pick(("d99a55", "c98546", "e2ab66")), (0, -a, 0))
    for a in angles(5):
        v = V((cos(a), 0, sin(a)))
        wheel.use("enamel").path([c-Y*.2, c-Y*.2+v*.25, c-Y*.2+v*.46], .02, CREAM, 5)
    wheel.use("steel").rod(c-Y*.42, c-Y*.16, .04, STEEL_LOW, 8)
    wheel.use("gold").ball(c-Y*.17, .06, BRASS, 8)
    hamster((0, .52, 1.695), p)

    base = Part.parts[0]
    # Pay day: a sack of sunflower seeds
    o = np.array((-.88, .9, 0.))
    sack = join(.05, ell(o+(0, 0, .15), (.19, .17, .16)), ell(o+(0, 0, .29), (.14, .125, .07)))
    base.clay(sack.shift(lambda q: .01*np.sin(np.arctan2(q[:, 1]-o[1], q[:, 0]-o[0])*9)), lambda q, n: mix("c99a5c", "f0d6a0", .5+.5*n[:, 2]+.2*noise(q, 30, 1)), 260, .021, "straw")
    for i in range(17):
        a, r = i*2.4, .025*i**.5
        at = (o+(cos(a)*r, sin(a)*r, .37-r*.25)) if i < 12 else o+(.12+wobble(.2), -.26+wobble(.05), .015)
        base.use("gloss").ball(at, (.02, .034, .014), "3b2a3c" if i % 3 else "f0e2c8", 5, (0, 0, a))
    # Somebody's hat did not hold
    with turned(base, .7, (.9, .88, 0)):
        o = V((.9, .88, .02))
        spin(base, o, [(.2, 0), (.205, .012), (.12, .025), (.115, .14), (.08, .17), (0, .165)], "56268a", 16, "cloth", (.25, 0, 1))
        band(base, o+V((.01, 0, .045)), .12, .018, "ffbe2e", "cloth", 14, (.25, 0, 1))
    for a, r in ((.35, 1.2), (-.7, 1.25), (1.3, 1.2)):
        leafy(base, out(a, r, .06), .16, pick(("d98a2e", "c9502b", LEAVES[3])))
    finish()


# --- what they fire and what that does -------------------------------------------------

def wirkung():
    """Projectiles, particles and what sticks to a thief. One node each, never shown as a whole."""
    reseed(6)
    o = np.zeros(3)
    bee(Clay("Biene"), o, .3, 0, False)
    blade = Clay("Schwinge")
    wing(blade, V(o), .3, 1)
    honey = Clay("Honig")
    honey.use("gloss").lathe((0, 0, -.09), [(.02, 0), (.065, .025), (.075, .065), (.045, .13), (.004, .21)], HONEY, 8)

    lump = Clay("Eisbrocken")
    lump.clay(ell(o, (.2, .26, .2)).shift(lambda q: .02*noise(q, 14, 2)), lambda q, n: mix("5cbcf0", SNOW, .45+.45*n[:, 2]+.3*noise(q, 9, 4)), 160, .03, "glass")
    for i in range(9):
        d = V((cos(i*2.4), -.9+1.8*i/8, sin(i*2.4))).normalized()
        crystal(lump, d*.12, d*(.42 if i % 2 else .34), .075, ICE if i % 2 else "e2f8ff")
    shard = Clay("Kristall")
    crystal(shard, (0, 0, -.09), (0, 0, .13), .045, "c8f0ff")
    flake = Clay("Schneeflocke")
    for a in angles(3):
        v = V((cos(a/2), 0, sin(a/2)))
        flake.use("glow").beam(-v*.13, v*.13, .022, "f2fbff", .014)
        for s in (-1, 1):
            for t in (-1, 1):
                w = V((cos(a/2+t*.9), 0, sin(a/2+t*.9)))
                flake.beam(v*s*.07, v*s*.07+w*s*.05, .016, "f2fbff", .01)
    # The block is drawn see-through by tower_art.gd, frost and snow on it are not.
    block = Clay("Eisblock")
    rows = ((-.02, .8), (.35, .86), (1.1, .83), (1.75, .78), (2.02, .62))
    rings = [[V((cos(a)*r*k, sin(a)*r*k, z+.05*sin(a*3+z*4)*(z > .3))) for i, a in enumerate(angles(9)) for k in [1+.07*sin(i*2.7+z*3)]] for z, r in rows]
    block.use("glass").strips(rings, [tuple(mix("4fb4ee", "d8f5ff", z/2.1+wobble(.12))) for z, r in rows for _ in range(9)], False, shade=0)
    frost = Clay("Reif")
    drift = [ell((0, 0, 2.06), (.64, .62, .1)), ell((-.22, .1, 2.14), (.34, .3, .13)), ell((.28, -.2, 2.1), (.26, .24, .1))]
    drift += [tube([(cos(a)*.58, sin(a)*.58, 2.05, .1), (cos(a)*.73, sin(a)*.73, 1.96, .075), (cos(a)*.79, sin(a)*.79, 1.96-l, .05)], 3) for a, l in ((.3, .3), (1.2, .16), (2.3, .34), (3.4, .2), (4.3, .38), (5.4, .22))]
    frost.clay(join(.09, *drift), lambda q, n: mix("b5dcf5", SNOW, .55+.6*n[:, 2]), 620, .035, "cloth", .06)
    for i in range(11):
        a = i*2*pi/11+wobble(.2)
        crystal(frost, (cos(a)*.7, sin(a)*.7, -.03), (cos(a)*(.98+wobble(.1)), sin(a)*(.98+wobble(.1)), .28+.3*rng.random()), .085, ICE if i % 2 else "e2f8ff")
    for a, z in ((.3, 1.62), (2.3, 1.58), (4.3, 1.55), (5.4, 1.7)):
        icicle(frost, (cos(a)*.8, sin(a)*.8, z), .3, .04)
    for a, z in ((4.9, 1.45), (4.5, .85), (.2, 1.), (2.1, .9)):  # Glints
        d, s = V((cos(a), sin(a), 0)), V((-sin(a), cos(a), 0))
        c = d*.855+Z*z
        frost.use("glow").add([c-s*.03-Z*.2, c+s*.025-Z*.19, c+s*.12+Z*.2, c+s*.07+Z*.2], [(0, 1, 2, 3)], "f4fcff", False, 0)

    tongue = Clay("Flamme")
    flame(tongue, (0, 0, -.32), .95, .2, .06)
    ember = Clay("Funke")
    flame(ember, (0, 0, -.12), .3, .085)
    pod = Clay("Schote")
    pod.clay(tube([(0, .3, .02, .12), (0, .1, 0, .165), (0, -.15, -.02, .125), (0, -.4, .02, .06), (0, -.56, .1, .008)], 5), lambda q, n: mix(mix(PEPPER_DEEP, PEPPER, .55+.6*n[:, 2]), "ffb52e", np.clip(-q[:, 1]*2.2-.35, 0, .9)), 260, .022, "gloss", .06)
    pod.use("leaf").ball((0, .32, .02), (.13, .08, .13), STALK, 8)
    pod.path([(0, .36, .02), (0, .48, .06), (.02, .56, .16)], [.045, .032, .036], STALK, 6)

    # A cartoon gust: long strokes that end in a curl
    gust = Clay("Boe")
    for a, r, l, curl in ((.4, .3, 1.7, .24), (2.4, .42, 1.3, .2), (4.5, .36, 1.5, .22)):
        c, side = V((cos(a)*r, 0, sin(a)*r)), V((cos(a), 0, sin(a)))
        path = [c+V((0, .9*l-t*1.25*l, 0))+side*.05*sin(t*5) for t in np.linspace(0, 1, 6)]
        end = path[-1]
        path += [end+side*curl*(1-cos(t))*(1-t*.07)+V((0, -sin(t)*curl*(1-t*.07), 0)) for t in np.linspace(.5, 5., 9)]
        n = len(path)
        gust.use("glow").path(path, [.006+.034*sin(pi*(i+.4)/n)**.7 for i in range(n)], "f2fffb", 5)
    leafy_ = Clay("Blatt")
    leafy_.use("leaf")
    for flip in (1, -1):
        leafy_.add([V((0, y, .006*flip+y*1.1)) for y in (-.1, .1)]+[V((-.055, 0, .02+.006*flip)), V((.055, 0, .02+.006*flip))], [(0, 3, 1, 2)[::flip]], "86b84a" if flip > 0 else "5f9a35", False, 0)

    coil = Clay("Spirale")  # One metre of it. Pressed flat, so that the wire is round again at eight.
    turns, n = 9, 72
    coil.use("steel").path([(cos(i*turns*2*pi/n)*.2, 8*i/n, sin(i*turns*2*pi/n)*.2) for i in range(n+1)], .034, STEEL, 4)
    for q in coil.points:
        q.y /= 8
    bang = Clay("Wumms")
    for k, y, tone in ((1., .02, CHERRY), (.78, -.02, "ffbe2e"), (.5, -.06, "fff6d8")):
        rim = [V((cos(pi/9*i)*r, y, sin(pi/9*i)*r)) for i in range(18) for r in [(.5+.14*sin(i*4.1) if i % 2 == 0 else .3)*k]]
        for flip in (1, -1):
            bang.use("glow").add([V((0, y*flip-.05*flip, 0))]+[V((q.x, y*flip, q.z)) for q in rim], [(0, i+1, (i+1) % 18+1)[::flip] for i in range(18)], tone, False, 0)
    skin = Clay("Schale")
    peel(skin, o, .46)
    bit = Clay("Mus")
    bit.use("skin").ball(o, (.07, .06, .055), "fff0b0", 6, smooth=False)
