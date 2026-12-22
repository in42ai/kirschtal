"""Orchard props and the two carpenters of the Mühlbach."""
from math import cos, sin, pi
from forms import (Part, V, Z, angles, radial, IVORY, INK, LEAF, PINE, WOOD,
                   HONEY, OAK, BARK, BRASS, GOLD, RUBY, RED, NAVY, IRON, SILVER)

BROWN = "9a5131"
CREAM = "ffcc85"
TEAL = "268e8d"


def _twig(p, a, b, r):
    a, b = V(a), V(b)
    axis = (b-a).normalized()
    p.rod(a, b, r, BARK, 9, end=r*.85, smooth=False)
    for pt, direction in [(a, -axis), (b, axis)]:
        p.rod(pt, pt+direction*.012, r*.8, HONEY, 9, smooth=False)
        p.rod(pt, pt+direction*.013, r*.38, OAK, 8, smooth=False)


def biber():
    coat = "b86632"
    body = Part("Koerper")
    body.ball((0,.086,.36),(.383,.46,.374), BROWN, 18)
    body.ball((0,-.074,.34),(.31,.349,.32), CREAM, 14)
    # A red kerchief and loose knot on the hip.
    body.ring((0,-.086,.558),.291,.054,RUBY,16)
    body.ball((.282,.009,.53),(.17,.072,.062),RED,10,(0,.59,0))
    head = Part("Kopf", (0,-.17,.54))
    head.ball((0,-.19,.704),(.412,.345,.317),coat,18,power=.85)
    head.ball((0,-.486,.597),(.27,.094,.145),BROWN,14)
    for s, suffix in [(-1,"L"),(1,"R")]:
        head.ball((s*.301,-.145,.945),(.116,.08,.134),BROWN,12)
        head.ball((s*.301,-.19,.95),(.084,.05,.092),"de8b69",12)
        head.ball((s*.21,-.467,.794),(.093,.067,.111),IVORY,12)
        head.ball((s*.201,-.508,.79),(.065,.046,.078),INK,12)
        head.ball((s*.184,-.548,.818),.022,"ffffff",8)
        head.ball((s*.213,-.425,.921),(.081,.036,.025),BARK,8,(0,s*.23,0))
        head.box((s*.063,-.576,.5),(.112,.074,.178),IVORY,rot=(0,-s*.13,0),bevel=.014)
        head.ball((s*.126,-.511,.608),(.15,.128,.112),CREAM,12)
        for i in range(3):
            head.ball((s*(.116+.036*i),-.633+i*.009,.605+.033*(i%2)),.012,BROWN,6)
        arm = Part("Pfote"+suffix,(s*.286,-.163,.42))
        arm.ball((s*.307,-.318,.354),(.114,.23,.118),coat,12,rot=(.42,0,-s*.23))
        arm.ball((s*.31,-.478,.287),(.121,.13,.09),BARK,10)
        foot = Part("Fuss"+suffix,(s*.229,.16,.126))
        foot.ball((s*.235,.089,.092),(.13,.21,.096),BARK,12)
        for i in range(-1,2):
            foot.ball((s*.235+.061*i,-.064,.087),(.048,.101,.063),BARK,8)
    head.ball((0,-.614,.683),(.118,.074,.069),INK,12)
    head.ball((-.032,-.673,.712),(.034,.009,.011),SILVER,8)
    for i in range(3):
        head.ball((.047*(i-1),-.205,1.016),(.045,.109,.04),coat,10,(-.31,-.14,i*.48))
    branch = Part("Ast",(0,-.656,.39),head)
    _twig(branch,(-.66,-.656,.39),(.56,-.656,.39),.057)
    branch.rod((.374,-.656,.39),(.514,-.63,.547),.036,BARK,8,end=.012)
    branch.leaf((.505,-.638,.54),(.72,-.657,.66),.061,LEAF)
    branch.leaf((.492,-.638,.517),(.43,-.65,.71),.05,PINE)
    paddle = Part("Schwanz",(0,.409,.22))
    paddle.ball((0,.775,.122),(.214,.416,.072),BARK,16,rot=(-.17,0,0))
    for j in range(5):
        y = .556+j*.102
        for s in (-1,1):
            paddle.rod((0,y,.236-j*.017),(s*.139,y+.07,.196-j*.017),.012,WOOD,6)


def damm():
    """Each knot of branches sits on one new ridge of packed mud."""
    p = Part("Geflecht")
    for j in range(5):
        angle = j*1.35
        a = V((.65*cos(angle),.64*sin(angle),.066*j))
        b = V((-.59*cos(angle),-.75*sin(angle),-.12+.08*j))
        _twig(p,a,b,.084)
        p.rod(a.lerp(b,.39),a+Z*.19,.043,WOOD,6,end=.021)
    for i in (-1,1):
        p.rod((.22*i,.31,-.35),(.34*i,.25,.5),.09,WOOD,8,end=.04)
        p.leaf((.31*i,.28,.37),(.59*i,.32,.49),.079,PINE)


def pilze():
    p = Part("Fliegenpilze")
    for x,y,size,color in [(.11,.05,1.,RED),(-.21,-.073,.68,"ff7221"),(.114,-.224,.46,RUBY)]:
        base = V((x,y,-.035))
        p.lathe(base,[(r*size,z*size) for r,z in [(.092,0),(.105,.078),(.053,.285),(.113,.365)]],IVORY,12)
        p.lathe(base,[(r*size,z*size) for r,z in [(.072,.317),(.144,.312),(.235,.324)]],CREAM,12)
        p.lathe(base,[(r*size,z*size) for r,z in [(.229,.32),(.264,.352),(.217,.466),(.111,.545),(.026,.57)]],color,14)
        p.ball(base+Z*.568*size,(.053*size,.051*size,.014*size),IVORY,8)
        for j,a in enumerate(angles(7)):
            r,h = (.165,.516) if j%2==0 else (.234,.428)
            p.ball(base+(radial(a)*r+Z*h)*size,(.039*size,.049*size,.01*size),IVORY,8,rot=(0,.7+.43*(j%2),a))
    for a in angles(6):
        p.leaf((0,0,0),radial(a)*.41+Z*.152,.063,LEAF)


def kuerbis():
    p = Part("Hokkaido")
    for i,a in enumerate(angles(10)):
        p.ball(radial(a)*.245+Z*.32,(.262,.19,.359),("ef6d11","ff8c17")[i%2],12,rot=(0,0,a))
    p.path([(0,0,.47),(0,0,.68),(.07,.01,.785),(.057,0,.86)],[.12,.081,.05,.04],PINE,9)
    for a in [.32,.99,4.4]:
        p.leaf((0,0,.73),radial(a)*.46+Z*.558,.159,"85ab27")
    p.path([(.06-.025*i,-.035+.035*cos(i*.64),.794-.035*sin(i*.64)) for i in range(14)],.011,LEAF)


def zaun():
    p = Part("Lattenzaun")
    for i in range(7):
        x = (i-3)*.4
        h = 1.07+.085*cos(i*4.5)
        p.box((x,0,h*.46),(.262,.145,h*1.15),OAK if i%2 else WOOD,rot=(0,.04*sin(i),0),bevel=.018)
        p.box((x,0,h+.075),(.182,.162,.182),HONEY,rot=(0,pi*.25,0),bevel=.012)
        for z in [.26,.776]:
            p.ball((x,-.188,z),(.032,.014,.032),IRON,8)
    for z in [.26,.776]:
        p.box((0,-.119,z),(2.81,.123,.155),OAK,bevel=.011)
    for s in (-1,1):
        for i in range(4):
            p.leaf((s*1.2,-.18,.08+i*.144),(s*(1.15+.27*(-1)**i),-.286,.35+i*.144),.09,LEAF if i%2 else PINE)


def pulverfass():
    p = Part("Kirschpulver")
    p.lathe((0,0,0),[(.386,0),(.452,.35),(.457,.64),(.398,1.04)],RUBY,16,smooth=False)
    for i,a in enumerate(angles(16)):
        p.path([radial(a)*r+Z*z for r,z in [(.386,0),(.452,.35),(.457,.64),(.398,1.)]],.011,BARK)
    for r,z in [(.413,.087),(.456,.791),(.415,.981)]:
        p.lathe((0,0,z),[(r-.017,-.053),(r,-.037),(r,.036),(r-.018,.056)],NAVY,16,smooth=False)
        for a in angles(8):
            p.ball(radial(a)*r+Z*z,.022,BRASS,6)
    p.lathe((0,0,1.035),[(.359,0),(.359,.028)],WOOD,16)
    p.lathe((0,0,1.07),[(.101,0),(.08,.067)],BRASS,10)
    p.path([(0,0,1.13),(.035,.024,1.26),(.17,.028,1.34),(.24,.025,1.29)],.033,BARK)
    p.ball((.244,.025,1.29),.045,GOLD,8)
    for sign in (-1,1):
        p.box((0,sign*.453,.493),(.339,.051,.339),IVORY,rot=(0,pi/4,0),bevel=.01)
        p.ball((0,sign*.491,.51),(.027,.013,.103),RUBY,10)
        p.ball((0,sign*.491,.369),.03,RUBY,8)


def vogelhaus():
    p = Part("Meisenkasten")
    p.rod((0,0,-.2),(0,0,1.4),.072,WOOD,8)
    p.box((0,0,1.38),(.654,.623,.09),OAK,bevel=.012)
    p.box((0,0,1.651),(.51,.443,.525),TEAL,bevel=.022)
    p.box((0,0,1.837),(.346,.445,.346),TEAL,rot=(0,pi/4,0))
    for side in (-1,1):
        p.box((side*.173,0,1.996),(.517,.659,.102),RED,rot=(0,side*.64,0),bevel=.028)
    p.rod((0,-.213,1.71),(0,-.256,1.71),.121,IVORY,16)
    p.rod((0,-.25,1.71),(0,-.268,1.71),.094,INK,16)
    p.rod((0,-.246,1.523),(0,-.416,1.523),.024,HONEY,8)
    for i in range(9):
        p.ball((.168*sin(i*7),-.257+.019*cos(i),1.436),(.024,.037,.021),GOLD,6)
    for j,a in enumerate(angles(8)):
        p.leaf((0,0,.36+j*.1),radial(a)*.22+Z*(.53+j*.1),.064,PINE if j%2 else LEAF)


def laterne():
    p = Part("Messing")
    p.rod((0,0,-.19),(0,0,2.77),.065,WOOD,8)
    p.beam((0,0,2.62),(.654,0,2.62),.09,OAK)
    p.beam((0,0,2.22),(.388,0,2.61),.065,BARK)
    p.rod((.509,0,2.59),(.509,0,2.36),.022,NAVY,6)
    p.lathe((.509,0,2.26),[(.255,0),(.254,.039),(.086,.145)],RUBY,8,smooth=False)
    for a in angles(4):
        base = V((.509,0,1.816))+radial(a)*.179
        p.rod(base,base+Z*.45,.022,NAVY,6)
    p.lathe((.509,0,1.769),[(.123,0),(.225,.053),(.225,.08)],BRASS,8)
    p.ball((.509,0,1.707),.065,GOLD,8)
    glass = Part("Glas")
    glass.lathe((.509,0,1.842),[(.154,0),(.182,.113),(.163,.412)],CREAM,8,smooth=False)
