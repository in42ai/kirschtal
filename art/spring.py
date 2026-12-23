"""Mossy limestone spring, facing west at the eastern edge of the mill pond.

A wayside shrine stands on the ledge beside the cascade. Its candle never goes out.
"""
from math import sin

from mathutils import Vector as V

from clay import Clay, bake, block as slab, join, mix, noise, half, both
from forms import Z, angles, radial
from kit import hewn, pick, plank, reseed, rng, wobble
from rocks import block, fern, flower, moss, rock_paint


def cliff():
    """Pillars left and right of the fall. Index, then height of the crown."""
    crowns = (9.6, 11.9, 10.5, 9., 7.4, 5.5)
    rocks, tops = [], []
    for side in (-1, 1):
        for i, crown in enumerate(crowns):
            y = -1-side*(3.9+i*2.3)
            high = crown+wobble(.5)
            rocks.append(block((4., y, high*.5+.6), (3.3, 2.0, high*.55), 100+i+side*20, 16))
            tops.append((3.4, y, high))
            step = high*rng.uniform(.42, .62)
            rocks.append(block((1.75, y+wobble(.5), step*.5), (1.65, 1.75, step*.62), 200+i+side*20, 15))
    for i in range(14):
        rocks.append(block((1.2, 15.2-i*2.3, -1.7+wobble(.4)), (1.75, 1.75, 2.6), 300+i, 14))
    # The lip the brook leaps from, hollowed behind the water.
    rocks.append(block((3.6, -1, 2.6), (3.3, 3.2, 3.75), 400, 16))
    rocks.append(slab((5.1, -.9, 2.4), (8., 23, 7.4), .4).shift(lambda q: .28*noise(q, 1.3, 31)))
    return rocks, tops


def quelle():
    reseed(122)
    p = Clay("Quelle")
    p.use("stone").box((4.9, 0, -4.167), (7.576, 31.356, 14.666), "5a5058")
    p.use("gloss").box((4.287, -1, 6.298), (8.738, 3.248, .104), "459d9c")
    rocks, tops = cliff()
    # Nothing above the pool may stand in the way of a shot across it.
    wall = both(join(.25, *rocks), half((.06, 0, 0), (-1, 0, 0), 40), .12)
    p.clay(wall, rock_paint(7, "bda98a", "65596a"), 7600, .24, "stone", edge=.4, shade=.12)
    for i, (x, y, z) in enumerate(tops):
        rock = [r for r in rocks[2*i:2*i+2]]
        moss(p, rock[0], 500+i, z*.93, 170, .16, 3.)
        moss(p, rock[1], 520+i, rock[1].hi[2]*.74, 130, .16, 3.)
    for s, y0 in ((-1, 1.05), (1, -3.05)):
        for i in range(3):
            q = block((1.+i*1.7, y0+wobble(.2), 6.3), (.95, .62, .55), 600+i+s*7, 13)
            p.clay(q, rock_paint(12+i, "c4b292", "766a72"), 120, .1, "stone")
            moss(p, q, 610+i+s*7, 6.45, 90, .07)
    # What the damp air lives on: ferns on the ledges, tongues of ivy, two crooked firs.
    front = join(.1, *rocks)
    for side in (-1, 1):
        for i in range(17):
            y = -1-side*rng.uniform(2.3, 13)
            z = rng.uniform(1.2, 8.)
            hit = front.on((9, y, z), [(-1, 0, .12)], 12)[0]
            if hit[0] > 7 or hit[0] < .5:
                continue
            fern(p, V(hit)+V((.1, 0, -.05)), rng.uniform(.55, .95), 7)
        for i in range(8):
            y = -1-side*rng.uniform(2.6, 12)
            z = rng.uniform(2.5, 7.)
            for k in range(11):
                hit = front.on((9, y+.13*sin(k*1.7+i), z-k*.19), [(-1, 0, 0)], 12)[0]
                a, size = V(hit)-V((.05, 0, 0)), .27*(1-.045*k)
                d = V((-.25, wobble(.6), -1)).normalized()*size
                s = d.cross(V((1, 0, 0))).normalized()*size*.5
                tone = mix(pick(("4f8f35", "3c7432", "6aa83c")), "b9d060", rng.random()*.25)
                p.use("leaf", .16).add([a, a+d*.45+s, a+d, a+d*.45-s], [(0, 1, 2, 3)], [tuple(tone)]*4, False, .2)
    for y, z, h in ((-8.6, 9.6, 4.4), (4.9, 11.2, 3.4), (8.6, 8.2, 5.)):
        conifer(p, V((3.6, y, z)), h)
    shrine(p, V((.98, 1.72, 6.62)))
    for i in range(9):
        flower(p, (rng.uniform(1.1, 3.), -1+pick((-1, 1))*rng.uniform(2.1, 2.7), 6.75), rng.uniform(.3, .55), pick(("daisy", "bell", "pink")))
    for q in p.points:
        if q.z > -.24:
            q.x = max(q.x, .037)
    bake([p], 1.6, 40, .75, floor=False)


def conifer(p, at, h):
    p.use("wood").path([at-Z*.6, at+V((-.12, .1, h*.4)), at+V((.05, 0, h*.95))], [.17, .11, .03], "6a4530", 6)
    for k in range(5):
        t = k/5
        low, r = h*(.16+t*.74), h*.27*(1-t*.8)
        tone = mix("1f4d3a", "3c7a48", .3+.5*t)
        rim = [at+radial(a+k)*r*(1 if i % 2 else .74)*(1+wobble(.1))+Z*(low-(.10 if i % 2 else 0)*h*.4) for i, a in enumerate(angles(12))]
        p.use("leaf", .12*t+.05).add(rim+[at+Z*(low+h*.30)], [(i, (i+1) % 12, 12) for i in range(12)],
                                    [tuple(tone*.7)]*12+[tuple(mix(tone, "a8c060", .25))], False, 0)


def shrine(p, at):
    """A roofed box on a post with a candle behind the arch."""
    hewn(p, at-Z*.3, at+Z*.95, .13)
    plank(p, at+V((-.02, 0, 1.0)), (.5, .5, .07), "a8622f")
    for y in (-.18, .18):
        p.use("wood").box(at+V((.04, y, 1.27)), (.34, .05, .5), "c98546")
    p.box(at+V((.2, 0, 1.27)), (.04, .36, .5), "2f8577")
    for s in (-1, 1):
        p.use("tile").beam(at+V((0, s*.32, 1.46)), at+V((0, -s*.02, 1.80)), .52, "b8432a", .05)
    p.use("glow").lathe(at+V((.02, 0, 1.05)), [(.05, 0), (.05, .13), (.0, .13)], "fff0c8", 8)
    p.ball(at+V((.02, 0, 1.24)), (.022, .022, .055), "ffb030", 6)
    p.use("gold").beam(at+V((0, 0, 1.78)), at+V((0, 0, 2.05)), .03, "ffc94f")
    p.beam(at+V((0, -.08, 1.96)), at+V((0, .08, 1.96)), .03, "ffc94f")
    for i in range(5):
        flower(p, at+V((-.12, -.2+i*.1, 1.02)), .16, pick(("pink", "daisy")))
