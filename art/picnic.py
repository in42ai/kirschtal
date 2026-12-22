"""Knödel, his sun chair, checked cloth and enamel prize bowl."""
from math import cos, sin
from random import Random

from forms import (Part, angles, OAK, HONEY, BARK, WOOD, INK, RED,
                   IVORY, LEAF, PINE, GOLD, RUBY, BRASS)

FUR = "de8f4f"
SAND = "ffca86"
MILK = "fff0cf"
SPOT = "a65733"
LIP = "673631"
PAW = "a65a4a"
BLUE = "264f96"


def blanket():
    cloth = Part("Decke")
    def hem(i, j):
        x, y = (i-10) * .2, (j-6) * .2
        return (x + .035*sin(j), y+.025*sin(i*.82), .036 + .009*cos(i*1.6+j*1.5))
    for j in range(12):
        for i in range(20):
            cloth.add([hem(i,j),hem(i+1,j),hem(i+1,j+1),hem(i,j+1)],
                      [(0,1,2,3)], (IVORY, "f58574", "d61938")[i%2+j%2], shade=0)
        for i, d in ((0,-1), (20,1)):
            for offset in (.04,.105,.17):
                x,y,z = hem(i, j+offset/.2)
                cloth.rod((x,y,z), (x+.09*d,y+.024*sin(j+offset),.012),.013,
                          IVORY if j%2 else RED, 4)
    for i in range(20):
        for j in [0,12]:
            cloth.rod(hem(i,j), hem(i+1,j), .012, RUBY if i%2 else IVORY, 5)
    return cloth


def chair(p):
    for side in (-1,1):
        x = -.88 + .725*side
        for lower, upper in [((-.48,.08),(.81,1.56)), ((.7,.08),(-.46,.65))]:
            p.beam((x,*lower), (x,*upper), .078, OAK)
        p.beam((x,-.44,.78), (x,.58,.82), .098, HONEY)
        p.beam((x,-.26,.45),(x,-.26,.78), .063, WOOD)
        for y,z in [(-.26,.74),(.18,.49),(.75,1.49)]:
            p.rod((x,y,z),(x+.065*side,y,z),.045,BARK)
            p.rod((x+.05*side,y,z),(x+.077*side,y,z),.028,GOLD)
    for y,z in [(-.47,.112),(.66,.107),(-.43,.625),(.79,1.53)]:
        p.rod((-1.63,y,z),(-.13,y,z),.043,OAK)
    for i in range(9):
        x = -.88+(i-4)*.152
        for u,v in [((-.43,.618),(.29,.44)), ((.29,.44),(.8,1.53))]:
            p.beam((x,*u), (x,*v), .152, RED if i%2==0 else IVORY, .023)


def bulldog():
    body = Part("Hund", (-.88,.18,.49))
    h = Part("Kopf", (-.88,.14,1.25), body)
    def p(x,y,z):
        return (-.88+x,y,z)
    body.ball(p(0,.075,.94),(.696,.538,.585),FUR,22)
    body.ball(p(0,-.116,.91),(.563,.47,.508),MILK,20)
    body.ball(p(0,.04,1.24),(.581,.46,.255),SAND,18)
    body.ball(p(0,.026,1.293),(.544,.455,.192),RED,18)
    body.rod(p(0,-.418,1.23),p(0,-.51,1.23),.098,BRASS,12)
    body.rod(p(0,-.51,1.23),p(0,-.522,1.23),.086,GOLD,12)
    body.ball(p(0,-.527,1.215),(.035,.013,.024),BARK,8)
    for i in range(3):
        body.ball(p((i-1)*.032,-.528,1.251+.01*(i%2)),.013,BARK,8)
    for s in (-1,1):
        paw = Part("PfoteL" if s<0 else "PfoteR",p(s*.41,-.09,.645),body)
        paw.ball(p(s*.448,-.104,.629),(.259,.388,.251),FUR,14)
        paw.ball(p(s*.41,-.43,.546),(.169,.267,.167),SAND,12)
        paw.ball(p(s*.409,-.595,.549),(.169,.128,.176),MILK,16)
        paw.ball(p(s*.41,-.711,.54),(.076,.021,.063),PAW)
        body.ball(p(s*.591,-.145,1.021),(.154,.263,.173),FUR,14,(.38,0,s*.17))
        body.ball(p(s*.547,-.317,1.001),(.145,.215,.126),SAND,12,(0,.2,s*-.47))
        body.ball(p(s*.476,-.441,.976),(.156,.135,.12),MILK,14)
        for dx in (-.08,0,.08):
            paw.ball(p(s*.41+dx,-.684,.631-.025*bool(dx)),(.032,.026,.037),PAW,8)
            body.ball(p(s*.471+dx,-.526,.942+dx*s*.1),(.051,.055,.064),MILK)
            body.ball(p(s*.471+dx,-.568,.916+dx*s*.1),(.014,.02,.025),BARK,8)
    body.path([p(.19,.46,.653),p(.279,.68,.682),p(.183,.806,.821),
               p(.018,.808,.804),p(-.036,.783,.708),p(.067,.761,.689)],
              [.087,.093,.092,.075,.061,.041],FUR,9)

    # Broad cheeks taper up to the blaze and muzzle. The ears fold towards the eyes.
    h.ball(p(0,.113,1.643),(.568,.455,.494),FUR,24,power=.82)
    h.ball(p(0,-.018,1.473),(.542,.42,.269),SAND,20)
    h.ball(p(0,-.256,1.84),(.152,.128,.268),MILK,16,(-.42,0,0))
    h.ball(p(0,-.218,1.395),(.386,.237,.135),MILK,16)
    h.ball(p(0,-.328,1.463),(.401,.182,.153),LIP,20)
    h.ball(p(0,-.4,1.479),(.362,.158,.131),INK,18)
    h.ball(p(.1,-.564,1.402),(.144,.159,.059),"ef7273",16,(.47,-.15,0))
    h.path([p(.09,-.539,1.469),p(.1,-.601,1.448),p(.106,-.674,1.4)],.009,"bd4254")
    for s in (-1,1):
        h.ball(p(s*.452,.146,1.944),(.216,.195,.162),SPOT,16,(0,s*.39,0))
        h.ball(p(s*.561,.051,1.865),(.131,.172,.181),BARK,14,(0,-s*.275,0))
        h.ball(p(s*.238,-.224,1.776),(.22,.152,.204),SPOT,16)
        eye=Part("AugeL" if s<0 else "AugeR",p(s*.247,-.316,1.765),h)
        eye.ball(p(s*.247,-.316,1.765),(.165,.079,.114),LIP,14)
        eye.ball(p(s*.248,-.353,1.797),(.114,.056,.098),INK,16)
        eye.ball(p(s*.234-.021,-.408,1.831),.028,IVORY)
        h.ball(p(s*.229,-.301,1.919),(.155,.066,.059),SAND,14,(0,s*.19,0))
        h.ball(p(s*.362,-.199,1.512),(.153,.146,.119),FUR,14)
        h.ball(p(s*.36,-.349,1.557),(.068,.016,.028),"ed946c")
        h.ball(p(s*.166,-.441,1.601),(.224,.164,.153),MILK,18,(0,s*.227,0))
        h.ball(p(s*.264,-.512,1.496),(.093,.066,.068),MILK,12)
        for x,y,z in [(.156,-.606,1.598),(.226,-.602,1.589),(.196,-.599,1.55)]:
            h.ball(p(s*x,y,z),.014,SPOT,8)
    h.ball(p(0,-.405,1.746),(.192,.128,.081),MILK,14)
    h.ball(p(0,-.556,1.719),(.155,.107,.094),INK,18,power=.7)
    for s in (-1,1):
        h.ball(p(s*.075,-.651,1.719),(.034,.016,.027),"100d20")
    h.ball(p(-.046,-.633,1.782),(.046,.019,.013),"86606a")


def enamel():
    bowl = Part("Schale", (.926,-.064,.06))
    def p(x,y,z):
        return (.926+x, -.064+y,z)
    bowl.lathe(p(0,0,0),[(.622,.055),(.687,.085),(.739,.189),(.867,.847),
                         (.848,.865),(.815,.822),(.666,.2)],IVORY,32,shade=.43)
    bowl.ring(p(0,0,.848),.855,.047,BLUE,32,k=8)
    bowl.ring(p(0,0,.091),.65,.028,BLUE,26)
    for s in (-1,1):
        bowl.path([p(s*x,0,z) for x,z in [(.833,.745),(.992,.729),(1.041,.67),
                  (1.01,.571),(.966,.524),(.794,.458)]],.039,BLUE,9)
        bowl.ball(p(s*.126,-.791,.412),(.123,.045,.112),RED,14,(.17,0,0))
        bowl.ball(p(s*.126-.037,-.831,.454),(.025,.014,.021),IVORY,8)
        bowl.path([p(s*.127,-.803,.466),p(s*.089,-.823,.591),p(0,-.857,.717)],.014,BARK)
        bowl.leaf(p(0,-.86,.712),p(s*.28,-.818,.634),.074,LEAF)
    rng = Random(954)
    for count, dist, z in [(15,.662,.855),(12,.501,.994),(8,.344,1.117),(4,.163,1.23),(1,0,1.334)]:
        for a in angles(count):
            x = dist*cos(a) + rng.uniform(-.027,.027)
            y = dist*sin(a) + rng.uniform(-.027,.027)
            h = z + rng.uniform(-.042,.042)
            r = rng.uniform(.14,.164)
            bowl.ball(p(x,y,h),(r,r,r*.91),rng.choice([RED,"c20c2a","ab1035","df0a2f"]),
                      12,shade=.48)
            bowl.ball(p(x-.46*r,y-.66*r,h+.528*r),(.029,.014,.024),"ffcab9",8)
            if rng.random()<.54 or count == 1:
                s = rng.choice([-1,1])
                tip = p(x+s*.128,y,h+.385)
                bowl.path([p(x,y,h+.094),p(x+s*.049,y,h+.289),tip],.013,PINE,5)
                if rng.random()<.45 or count == 1:
                    bowl.leaf(tip,p(x+s*.344,y-.06,h+.265),.068,LEAF)


def knoedel():
    chair(blanket())
    bulldog()
    enamel()


def laufhund():
    torso=Part("Rumpf")
    torso.ball((0,.046,.712),(.593,.815,.481),FUR,20)
    torso.ball((0,-.35,.728),(.587,.49,.468),MILK,18)
    torso.ball((0,.33,1.057),(.323,.312,.18),SPOT,14)
    torso.ring((0,-.36,1.01),.514,.067,RED,20,(.21,0,0))
    torso.ball((0,-.887,.875),(.123,.052,.131),GOLD)
    for s in (-1,1):
        for j in range(2):
            x=s*.375
            y=.477 if j else -.481
            limb=Part(('Hinten' if j else 'Vorne')+('L' if s<0 else 'R'),(x,y,.697),torso)
            limb.ball((x,y,.542),(.218,.257,.324),FUR,14)
            limb.rod((x,y,.507),(x,y,.131),.163,SAND,12,.126)
            limb.ball((x,y-.061,.138),(.188,.228,.136),MILK,14)
            for dx in (-.091,0,.091):
                limb.ball((x+dx,y-.226,.109),(.054,.071,.061),IVORY)
    tail=Part("Schwanz",(0,.717,.834),torso)
    tail.path([(0,.717,.834),(0,.965,.949),(0,.951,1.144),(0,.83,1.224),(0,.746,1.125)],
              [.103,.095,.082,.057,.032],FUR,9)
