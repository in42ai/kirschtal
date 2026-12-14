"""Half-timbered gables, rolled clay tiles and two landmarks on the pass."""
from contextlib import contextmanager
from math import atan, cos, pi, sin
from random import Random

from mathutils import Euler

from forms import (Part, angles, V, OAK, HONEY, BARK, WOOD, DARK, INK,
                   RED, IVORY, LEAF, GOLD, RUBY, BRASS, IRON, NAVY, PINE)

FRAME = "593023"
WALNUT = "844024"
CLAY = ("bb4d2c","b34325","cb5533","b84629","cf6134","df6742")
STONE = ("987e65","ab8e70","b69677","c4a688","94775f")
SLATE = ("405268","354559","4e5e6f")
CREAM = "f8dfa7"
GLASS = "334051"
JADE = "467a6b"
BARN = ("8c3629","a74431","aa4935","943e28","c45f45")
SIDES = ("S","E","N","W")
CORNERS = ("SW","SE","NE","NW")


@contextmanager
def side(p, angle):
    start = len(p.points)
    yield
    rotation = Euler((0,0,angle))
    for point in p.points[start:]:
        point.rotate(rotation)


def tiled_roof(p, w, d, eave, peak, rng):
    top, slope = peak, (peak-eave)/w
    for s in (-1,1):
        p.section("D_GiebelS" if s==1 else "D_GiebelN")
        if p.fracture:
            p.strips([[(-s*w,y,eave),(s*w,y,eave),(0,y,top)]
                      for y in [-s*(d-.157),-s*d]], CREAM, False)
        else:
            p.add([(-w,-s*d,eave),(w,-s*d,eave),(0,-s*d,top)],
                  [(0,1,2) if s==1 else (2,1,0)], CREAM)
        p.beam((-w,-s*d,eave),(w,-s*d,eave),.211,FRAME)
        p.beam((0,-s*d,eave),(0,-s*d,top),.166,FRAME)
        for t in (-1,1):
            p.beam((t*.92*w,-s*d,eave),(t*.42*w,-s*d,eave+(top-eave)*.551),.157,FRAME)
            p.beam((t*.4*w,-s*d,eave),(t*.4*w,-s*d,eave+(top-eave)*.57),.138,FRAME)
            p.beam((t*.18*w,-s*d,eave),(t*.36*w,-s*d,eave+(top-eave)*.5),.129,FRAME)
    # Thin overlapping courses with a curved pantile profile across the slope.
    p.section("Roof")
    if p.fracture:
        for y in (-d*.56,d*.56):
            p.box((0,y,eave-.06),(w*2,.188,.161),WALNUT)
            for s in (-1,1):
                p.beam((0,y,top-.226),(s*w,y,eave-.226),.196,FRAME)
    over, reach = w+.362, d+.382
    for s in (-1,1):
        length = over*(1+slope**2)**.5
        p.box((s*over/2,0,top-slope*over/2), (length,reach*2,.193), FRAME, (0,s*atan(slope),0))
        for t in (-1,1):
            p.beam((0,t*reach,top),(s*over,t*reach,top-slope*over),.23,WALNUT)
            p.beam((s*(over-.38),t*(reach-.23),top-slope*(over-.09)-.24),
                   (s*(over-.38),t*(reach-.62),top-slope*(over-.09)-.24), .18,FRAME)
        rows, columns = 10, round(2*reach/.445)
        step = over/rows
        for i in range(rows):
            for j in range(columns):
                points, faces = [], []
                x0 = i * step
                x1 = x0+step+.035+rng.uniform(-.026,.028)
                for k, rise in enumerate((.023,.095,.123,.095,.023)):
                    y = reach*((j+k/4)*2/columns-1)
                    points.extend([(s*x0,y,top-slope*x0+rise+.09),
                                   (s*x1,y,top-slope*x1+rise+.173),
                                   (s*x1,y,top-slope*x1+.063)])
                    if k:
                        a = (k-1)*3
                        for b in [a,a+1]:
                            f = (b,b+1,b+4,b+3)
                            faces.append(f if s>0 else tuple(reversed(f)))
                p.add(points,faces,rng.choice(CLAY))
    for i in range(13):
        y = reach*(2*i/13-1)
        p.rod((0,y-.024,top+.176),(0,y+2*reach/13+.024,top+.176),
              .201,rng.choice(CLAY),9,.151)


def window(p, x, y, z, trim, rng, flowers=False):
    p.box((x,y-.025,z),(.983,.146,1.238),FRAME)
    p.box((x,y-.103,z),(.801,.027,1.069),GLASS)
    p.box((x,y-.151,z),(.064,.046,1.092),OAK)
    for h in (-.166,.211):
        p.box((x,y-.151,z+h),(.864,.046,.069),OAK)
    p.box((x,y-.078,z+.681),(1.194,.229,.119),WALNUT)
    p.box((x,y-.124,z-.641),(1.247,.328,.109),CREAM)
    for s in (-1,1):
        dx = x+s*.741
        p.box((dx,y-.096,z),(.369,.097,1.136),trim,(0,0,s*.119))
        for a in range(5):
            p.box((dx,y-.172,z+(a-2)*.178),(.315,.041,.067),trim,(-.448,0,0))
        for a in (-1,1):
            p.box((dx,y-.16,z+a*.463),(.372,.043,.037),FRAME)
    if flowers:
        p.box((x,y-.256,z-.668),(1.231,.277,.222),WOOD,bevel=.034)
        p.box((x,y-.261,z-.6),(1.312,.296,.074),BARK)
        for i in range(9):
            pt = V((x-.533+i*.131,y-.308+rng.uniform(-.078,.07),z-rng.uniform(.434,.612)))
            p.ball(pt,(.139,.128,.132),LEAF if i%2 else PINE,6,smooth=False)
            p.ball(pt+V((.042,-.086,.092)),rng.uniform(.056,.097),rng.choice([RED,RUBY,"ff7d73"]),6)


def threshold(p, x, y):
    p.box((x,y-.084,1.024),(1.289,.211,1.934),FRAME)
    p.rod((x,y,1.816),(x,y-.194,1.816),.638,FRAME,16)
    for i in range(7):
        dx = (i-3)*.153
        z = 1.736+(.565**2-dx**2)**.5
        p.box((x+dx,y-.212,z*.5),(.142,.088,z),WALNUT if i%2 else WOOD)
    for z in (.451,1.492):
        p.box((x,y-.256,z),(1.114,.07,.095),BARK)
    p.ball((x+.313,y-.34,1.018),.076,BRASS,8)
    for s in (-1,1):
        for i in range(5):
            p.box((x+s*.751,y-.11,.185+i*.364),(.263,.277,.359),STONE[i],bevel=.033)
    for i in range(11):
        a = (i+.5)*pi/11
        p.box((x+.747*cos(a),y-.113,1.808+.747*sin(a)),
              (.313 if i==5 else .251,.291,.217),STONE[i%5],(0,-a,0),.026)
    p.box((x,y-.287,.103),(1.823,.846,.206),STONE[3],bevel=.045)


def pastry(p, d):
    x = 1.065
    p.box((x,-d-.1,1.366),(3.677,.242,1.929),FRAME)
    p.box((x,-d-.245,1.543),(3.405,.112,1.312),GLASS)
    for i in range(6):
        p.box((x-.5*3.25+i*.65,-d-.293,1.553),(.066,.077,1.338),OAK)
    for i in range(13):
        dx = x+(i-6)*.324
        color = RED if i%2==0 else IVORY
        p.box((dx,-d-.616,2.351),(.324,1.414,.086),color,(.371,0,0))
        p.box((dx,-d-1.284,1.993),(.324,.087,.254),color)
        p.rod((dx,-d-1.245,1.886),(dx,-d-1.328,1.886),.162,color,10)
    p.box((x,-d-.423,.91),(3.649,.917,.131),WOOD,bevel=.053)
    for s in (-1,1):
        p.beam((x+s*1.713,-d-.72,.004),(x+s*1.713,-d-.72,.911),.119,FRAME)
        p.beam((x+s*1.713,-d-.224,1.476),(x+s*1.713,-d-1.228,2.087),.078,FRAME)
    for i in range(7):
        dx = x+(i-3)*.458
        p.ball((dx,-d-.539,1.058),(.221,.287,.157),OAK,8)
        for j in [-1,0,1]:
            p.ball((dx,-d-.534+j*.111,1.19-abs(j)*.017),(.105,.026,.026),
                   HONEY,6,(0,0,.393))
    # Pretzel sign beside the awning.
    p.box((-1.049,-d-.681,2.739),(.111,1.461,.099),FRAME)
    p.rod((-1.049,-d-1.113,2.75),(-1.049,-d-1.113,2.422),.046,BRASS)
    p.path([(-1.049+x,-d-1.113,2.143+z) for x,z in
            [(-.247,-.169),(.097,.181),(.249,.229),(.373,.173),(.383,-.009),
             (.254,-.169),(0,-.214),(-.254,-.169),(-.383,-.009),(-.373,.173),
             (-.249,.229),(-.097,.181),(.247,-.169)]],.082,HONEY,8)


def cottage(shop, variant=None):
    p = Part("Backstube" if shop else "Haus")
    w, d = 3.346, 2.828
    rng = Random(87 if shop else 31)
    trim, base, lime = {
        "blau": ("9c432a", "6492ab", "95bfc4"),
        "rosa": ("3c626b", "cd775e", "eda18a"),
        None: ("66839b","f3ca85","ffe8bd") if shop else (JADE, CREAM, IVORY)
    }[variant]
    p.shell((0,0,1.366),(w*2-.217,d*2-.218,2.732), base)
    p.shell((0,0,3.911),(w*2,d*2,2.435), lime)
    for idx, a in enumerate(angles(4)):
        p.section(SIDES[idx])
        with side(p,a):
            width, depth = (w,d) if idx%2==0 else (d,w)
            front = -depth
            for z in (2.661,2.872,5.052):
                p.box((0,front,z),(width*2+.183,.212,.149),FRAME)
            for i in range(3):
                x = (i-1)*width*.927
                p.beam((x,front+.066,0),(x,front+.066,2.684),.218,FRAME)
            for i in range(4):
                x = (i-1.5)*width*.636
                p.beam((x,front,2.663),(x,front,5.115),.192,FRAME)
                p.box((x,front-.169,2.64),(.18,.487,.187),WALNUT)
            for s in (-1,1):
                p.beam((s*(width-.186),front,4.395),(s*(width-.813),front,5.041),.13,FRAME)
                p.beam((s*(width-.186),front+.044,2.204),(s*(width-.65),front+.044,2.671),.13,FRAME)
            for i in range(12):
                x = (i-5.5)*width/6
                p.box((x,front+.021,.284),(width/6-.01,.241,.568),rng.choice(STONE),bevel=.052)
            for s in (-1,1):
                window(p, s*width*.622,front,3.963,trim,rng,idx in [0,1,3])
            if idx%2==0:
                window(p,0,front,3.963,trim,rng,idx==0)
            else:
                p.beam((-.877,front,2.848),(.872,front,5.059),.157,FRAME)
                p.beam((.877,front,2.848),(-.872,front,5.059),.157,FRAME)
            if idx==0:
                threshold(p,-1.98 if shop else 0,front+.086)
                if shop:
                    pastry(p,d)
                    continue
            for s in (-1,1):
                window(p,s*width*.618,front+.098,1.557,trim,rng,idx==0)
    tiled_roof(p,w,d,5.098,7.648,rng)
    for s in (-1,1):
        p.section("D_GiebelS" if s==1 else "D_GiebelN")
        with side(p,0 if s==1 else pi):
            window(p,0,-d,5.986,trim,rng,s==1)
    if variant:
        p.section("S")
        areas = ((0,3.11),) if variant=="blau" else ((-2.053,1.146),(2.053,1.146))
        for x,radius in areas:
            p.box((x,-d-.572,2.88),(2*radius,1.242,.172),WOOD)
            for h in (3.042,3.714):
                p.box((x,-d-1.133,h),(2*radius+.073,.119,.122),FRAME)
                for sign in (-1,1):
                    p.box((x+sign*radius,-d-.603,h),(.116,1.184,.113),FRAME)
            slots = round(2*radius/.257)
            for j in range(slots+1):
                dx = x+radius*(2*j/slots-1)
                p.box((dx,-d-1.118,3.358),(.128,.096,.713),OAK)
                p.box((dx,-d-1.114,3.247),(.211,.111,.16),WOOD,(0,.785,0))
            for sign in (-1,1):
                dx = x+sign*(radius-.157)
                p.beam((dx,-d,2.061),(dx,-d-1.078,2.867),.144,FRAME)
                p.lathe((dx,-d-.89,2.927),[(.126,0),(.273,.434),(.289,.487)],CLAY[1],8)
                p.ball((dx,-d-.888,3.621),(.317,.298,.358),PINE,8,smooth=False)
                for a in angles(7):
                    p.ball((dx+.238*cos(a),-d-.874+.267*sin(a),3.799),.104,RED,6)
    p.section("D_Kamin")
    x,y = (-1.9,.661) if shop or variant=="blau" else (1.927,1.296)
    p.box((x,y,6.562),(.71,.761,2.718),CREAM)
    for i in range(8):
        p.box((x+.104*bool(i%2),y-.382,6.412+i*.206),(.333,.05,.148),rng.choice(CLAY))
    p.box((x,y,7.966),(.91,.967,.24),WALNUT,bevel=.054)
    p.box((x,y,8.094),(.756,.8,.123),CLAY[1])
    p.box((x,y,8.158),(.43,.412,.018),INK)


def haus():
    cottage(False)


def backstube():
    cottage(True)


def scheune():
    p = Part("Scheune")
    rng = Random(162)
    w, d = 3.89, 2.88
    p.shell((0,0,2.073),(w*2,d*2,4.146),WALNUT)
    for idx, a in enumerate(angles(4)):
        p.section(SIDES[idx])
        with side(p,a):
            width,depth = (w,d) if idx%2==0 else (d,w)
            n = int(width*4.843)
            for i in range(n):
                x = ((i+.5)*2/n-1)*width
                p.box((x,-depth,2.107),(2*width/n-.014,.12,4.02),rng.choice(BARN))
            for z in (.248,3.862):
                p.box((0,-depth-.071,z),(2*width+.19,.178,.218),FRAME)
            for s in (-1,1):
                x = s*(width-.127)
                p.box((x,-depth-.096,2.064),(.229,.22,4.11),FRAME)
                p.box((x,-depth-.096,.363),(.582,.432,.726),rng.choice(STONE),bevel=.043)
            if idx%2:
                for s in (-1,1):
                    p.beam((.84*width*s,-depth-.112,.34),(-.84*width*s,-depth-.112,3.76),
                           .188,WALNUT)
                continue
            for s in (-1,1):
                x = s*.957
                p.box((x,-d-.15,1.82),(1.872,.145,3.521),WOOD)
                for i in range(7):
                    p.box((x+(i-3)*.253,-d-.217,1.789),(.241,.053,3.414),rng.choice([WOOD,WALNUT,OAK]))
                for sign in (-1,1):
                    p.beam((x-.911,-d-.258,1.777+sign*1.588),
                           (x+.911,-d-.258,1.777-sign*1.588),.151,CREAM)
                    p.box((x,-d-.26,1.777+sign*1.624),(1.891,.093,.132),CREAM)
                    p.box((x+.874*sign,-d-.26,1.777),(.128,.093,3.52),CREAM)
                p.box((x-s*.696,-d-.391,1.73),(.073,.154,.334),FRAME)
                p.box((s*2.841,-d-.114,2),(.827,.122,1.156),DARK)
                for i in range(5):
                    p.box((s*2.841,-d-.189,2+(i-2)*.204),(.871,.096,.116),WOOD,(.381,0,0))
    tiled_roof(p,w,d,4.106,6.753,rng)
    for a in [0,pi]:
        p.section("D_GiebelS" if a==0 else "D_GiebelN")
        with side(p,a):
            p.box((0,-d-.164,4.985),(1.353,.22,1.029),DARK)
            for s in (-1,1):
                p.box((s*.85,-d-.296,4.985),(.436,.121,1.056),WOOD)
            p.box((0,-d-.308,4.481),(2.38,.571,.116),BARK)
            for s in (-1,1):
                p.ball((s*.278,-d-.425,4.673),(.323,.223,.201),HONEY,8,power=.67)


def shingles(p, courses):
    p.section("Roof")
    for i, ((r, z), (top, high)) in enumerate(zip(courses,courses[1:])):
        p.strips([[(-x,-x,h),(x,-x,h),(x,x,h),(-x,x,h)]
                  for x,h in [(r,z),(r,z+.062),(top,high)]], SLATE[i%3], False)
    w, z = courses[0]
    for s in (-1,1):
        for t in (-1,1):
            p.path([(s*x,t*x,h+.039) for x,h in courses],.066,IRON,5)
    p.box((0,0,z-.079),(2*w,2*w,.161),FRAME)


def clock(p):
    p.rod((0,-1.815,5.156),(0,-1.972,5.156),.975,FRAME,20)
    p.rod((0,-1.955,5.156),(0,-2.015,5.156),.827,IVORY,20)
    p.ring((0,-1.995,5.156),.877,.07,BRASS,20,(pi/2,0,0))
    for a in angles(12):
        p.box((.685*cos(a),-2.038,5.156+.685*sin(a)),(.163,.035,.064),FRAME,(0,-a,0))
    p.beam((0,-2.091,5.156),(-.38,-2.091,5.289),.094,NAVY)
    p.beam((0,-2.093,5.156),(.257,-2.093,5.669),.082,NAVY)
    p.ball((0,-2.131,5.156),.094,BRASS,8)


def glockenturm():
    p = Part("Glockenturm")
    rng = Random(621)
    p.shell((0,0,3.257),(3.68,3.68,6.514),IVORY)
    for z, half, h, color in [(0,2,.414,STONE[0]),(.397,1.951,.329,STONE[1]),
                              (6.351,1.939,.228,STONE[1]),(6.574,2.035,.194,STONE[2]),
                              (9.166,1.963,.24,STONE[1]),(9.371,2.01,.167,CREAM)]:
        p.shell((0,0,z+h/2),(2*half,2*half,h),color,bevel=.038)
    for i,a in enumerate(angles(4)):
        p.section(SIDES[i])
        with side(p,a):
            for j in range(13):
                w = .451 if j%2==0 else .704
                p.box((-1.877+w*.5,-1.774,.913+j*.439),(w,.241,.413),
                      rng.choice(STONE),bevel=.042)
                p.box((1.879-(1.14-w)*.5,-1.775,.923+j*.439),(1.14-w,.25,.415),
                      rng.choice(STONE),bevel=.042)
            if i==0:
                threshold(p,0,-1.82)
            else:
                window(p,0,-1.824,2.357,JADE,rng,True)
            if i in (0,1):
                clock(p)
            else:
                window(p,0,-1.824,5.213,JADE,rng)
            # Piers and keystones leave a real opening onto the bell.
            for s in [-1,1]:
                p.box((1.293*s,-1.438,7.982),(1.045,.76,2.428),CREAM)
                p.box((1.285*s,-1.448,8.094),(1.155,.917,.169),STONE[2])
                p.box((1.306*s,-1.481,6.891),(1.16,.863,.263),STONE[3])
                p.box((1.447*s,-1.476,8.692),(.948,.839,.991),CREAM)
            for j in range(11):
                u,v = j*pi/11,(j+1)*pi/11
                rings = []
                for y in (-1.069,-1.919):
                    rings.append([(r*cos(a),y,8.104+r*sin(a)) for r,a in
                                  [(.749,u),(.993,u),(.993,v),(.749,v)]])
                p.strips(rings,rng.choice(STONE),False)
                # Plaster between the round arch and horizontal cornice.
                front = [(cos(b)*.98,-1.791,8.104+.98*sin(b)) for b in [u,v]]
                p.add(front+[(x,y,9.197) for x,y,z in front],[(0,3,2,1)],CREAM)
            for j in range(15):
                z = 5.968-j*.192
                x = 1.581-.183*sin(j*.653)
                for k in (-1,1):
                    p.leaf((x,-1.96,z),(x+k*rng.uniform(.214,.568),-2.027,z-.251),
                           .174,rng.choice([LEAF,PINE,"8daa47"]))
    p.section("D_Glocke")
    p.rod((0,-1.23,7.166),(0,-1.23,9.276),.096,FRAME)
    p.ball((0,-1.23,7.188),.167,BRASS)
    p.lathe((0,-1.23,7.314),[(.709,0),(.725,.114),(.587,.201),(.449,.736),
                          (.408,.82),(.202,.946),(.135,1.123)],GOLD,16)
    p.ring((0,-1.23,7.472),.65,.042,BRASS,16)
    shingles(p,[(2.231,9.658),(1.81,10.03),(1.429,10.476),(1.123,10.953),
                (.852,11.507),(.627,12.096),(.414,12.731),(.164,13.497)])
    p.section("D_Spitze")
    p.rod((0,0,13.332),(0,0,14.088),.071,BRASS)
    p.ball((0,0,13.653),.218,GOLD)
    p.leaf((-.756,0,13.999),(.59,0,13.999),.156,GOLD)
    p.ball((0,0,14.119),.095,GOLD)


def aussicht():
    p = Part("Aussicht")
    for i,a in enumerate(angles(4)):
        with side(p,a):
            p.section("S_"+CORNERS[i])
            p.box((-1.634,-1.634,.264),(.689,.685,.528),STONE[1],bevel=.09)
            p.beam((-1.634,-1.634,.324),(-1.39,-1.39,5.395),.338,WOOD)
            p.section("W_"+SIDES[i]+"_0_0")
            p.beam((-1.589,-1.566,.744),(1.39,-1.379,4.956),.212,OAK)
            p.beam((1.591,-1.711,.744),(-1.39,-1.474,4.956),.221,WALNUT)
            p.box((0,-1.671,2.818),(3.468,.197,.193),WOOD)
            p.box((0,-1.477,5.004),(4.106,.266,.254),BARK)
            for x in (-1.546,1.546):
                p.beam((x,-1.457,4.019),(x,-2.156,5.132),.194,WOOD)
            p.section("W_"+SIDES[i]+"_1_0")
            p.box((-1.692,-1.692,6.509),(.254,.257,2.696),WOOD)
            for j in range(5):
                p.box(((j-2)*.571,-1.729,5.884),(.109,.112,1.039),OAK)
            for z in [5.594,6.294,7.621]:
                p.box((0,-1.731,z),(3.918,.167,.148),WALNUT)
            for s in [-1,1]:
                p.beam((s*1.685,-1.697,6.885),(s*.974,-1.698,7.646),.136,OAK)
    for i in range(13):
        plank = OAK if i%2 else WOOD
        x = (i-6)*.309
        if abs(x) < .571:
            for s in (-1,1):
                p.section("W_N_1_0" if s>0 else "W_S_1_0")
                p.box((x,s*1.301,5.241),(.302,1.417,.203),plank)
        else:
            p.section("W_E_1_0" if x>0 else "W_W_1_0")
            p.box((x,0,5.241),(.302,4.019,.203),plank)
    p.section("W_S_0_1")
    for s in [-1,1]:
        p.beam((s*.449,-1.038,.106),(s*.449,-.078,5.279),.102,WALNUT)
    for j in range(14):
        p.box((0,-1.034+j*.069,.312+j*.346),(1.047,.119,.09),OAK)
    shingles(p,[(2.216,7.863),(1.531,8.164),(.942,8.551),(.275,9.063),(.081,9.199)])
    p.section("D_Fahne")
    p.rod((0,0,9.134),(0,0,10.739),.069,OAK,9,.044)
    p.ball((0,0,10.743),.099,BRASS)
    p.strips([[(x,y-.025,z-h),(x,y+.025,z-h),(x,y+.025,z),(x,y-.025,z)]
              for x,y,z,h in [(0,0,10.614,.833),(.633,.216,10.638,.794),
                             (1.055,-.155,10.471,.651),(1.687,-.072,10.362,.347)]],RED,False)
