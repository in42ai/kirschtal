"""Village pickers and the five kitchen thieves."""
from math import cos, sin, pi
from forms import (Part, angles, radial, V, Z, OAK, HONEY, BARK, WOOD, INK,
                   RED, IVORY, LEAF, GOLD, RUBY, BRASS, IRON, TIN, SILVER, NAVY)

PLUM = "4e256e"
BERRY = "7c3dac"
MAUVE = "b66bd6"
GRAPE = "36184a"
TEAL = "259a92"
MINT = "85edd4"
LENS = "58b7d1"
PEACH = "e79565"
COCOA = "7e3930"
FRONT = (pi/2,0,0)


def legs(spacing, length, size, cloth, boot):
    for side, name in ((-1,"BeinL"),(1,"BeinR")):
        x = side*spacing
        p = Part(name, (x,0,length))
        p.rod((x,0,length),(x,0,.14*size),.127*size,cloth,8,.084*size)
        p.rod((x,0,.13*size),(x,0,.252*size),.114*size,boot,8,.139*size)
        p.rod((x,0,.218*size),(x,0,.248*size),.141*size,BRASS,8)
        p.ball((x,-.06*size,.128*size),(.144*size,.202*size,.122*size),boot,10,power=.75)
        p.ball((x,-.06*size,.044*size),(.144*size,.2*size,.044*size),INK,8,power=.55)


def spoon(p, x, y, z, s=1):
    p.rod((x,y,z-.824*s),(x,y,z-.214*s),.044*s,TIN,7,.025*s)
    p.ball((x,y,z-.837*s),(.063*s,.046*s,.081*s),SILVER,8)
    def oval(r, depth):
        return [(x+cos(a)*r*.177*s*(1+.12*sin(a)), y+depth*s, z+sin(a)*r*.262*s)
                for a in angles(16)]
    p.strips([[(x,y+.07*s,z)], oval(.683,.039),oval(1,-.034),oval(.977,-.059),
              oval(.861,-.057)],SILVER,closed=True)
    p.strips([oval(.861,-.057),oval(.66,-.014),oval(.22,.031), [(x,y+.033*s,z)]],
             TIN,closed=True,shade=.46)
    p.ball((x-.103*s,y-.018*s,z+.039*s),(.019*s,.007*s,.056*s),SILVER,8)


def theft(kind):
    flying = kind == "segler"
    c = Part("Koerper")
    t = Part("Werkzeug", (.37,-.1,.884))
    accent = {"sieb":RED, "sahne":TEAL, "laeufer":GOLD, "segler":"f76e38"}[kind]
    if not flying:
        legs(.158,.51,1.08,PLUM,GRAPE)
    c.ball((0,.042,.641),(.401,.31,.378),PLUM,12,power=.84)
    c.ball((0,.016,.693),(.405,.316,.242),BERRY,12)
    c.ball((0,-.013,.71),(.412,.303,.12),PLUM,12)
    c.ball((0,.033,.51),(.38,.326,.128),INK,12)
    c.box((0,-.3,.51),(.174,.045,.112),GOLD,bevel=.014)
    c.box((0,-.326,.51),(.103,.016,.059),RUBY)
    c.ball((0,.021,.958),(.391,.333,.134),accent,12)
    c.ball((0,0,1.213),(.431,.379,.366),BERRY,16,power=.84,shade=.32)
    c.ball((0,-.233,1.21),(.375,.193,.236),PLUM,12,power=.82)
    c.ball((0,-.281,1.208),(.358,.176,.21),INK,14,power=.82)
    c.ball((.018,-.405,1.068),(.112,.034,.027),"ab4983",8,(0,-.23,0))
    c.rod((.086,-.429,1.101),(.099,-.428,1.023),.036,IVORY,6,.007)
    for s in (-1,1):
        x = .154*s
        c.ball((x,-.446,1.263),(.069,.034,.091),GOLD,10,(0,s*.14,0))
        c.ball((x-s*.017,-.476,1.27),(.025,.012,.038),IVORY,8)
        c.ball((x,-.466,1.349),(.14,.033,.041),GRAPE,8,(0,-s*.43,0))
        c.ball((.25*s,-.422,1.166),(.051,.016,.025),MAUVE,8)
        hand = t if s==1 else c
        pos = (s*.475, -.306 if s==1 else -.187, .705 if s==1 else .755)
        hand.ball((s*.378,-.054,.827),(.125,.152,.151),PLUM,10)
        hand.rod((s*.394,-.095,.795), pos, .118, BERRY,8,.085)
        hand.ball(pos,(.119,.12,.128),GRAPE)
        hand.ball((pos[0]-s*.085,pos[1]-.06,pos[2]+.045),.065,PLUM,8)
    if kind in ["laeufer","sieb"]:
        c.ball((.072,.166,1.466),(.315,.272,.146),PLUM,10)
        c.ball((.19,.224,1.576),(.141,.124,.101),accent,8)
        for i in (-1,1):
            c.leaf((.2,.23,1.563),(.42+i*.12,.565,1.61+i*.12),.099,accent)
        spoon(t,.485,-.318,1.339,.907)
    if kind == "sieb":
        # Nested steel rim and staggered punched holes along the curved face.
        x,z = -.124,.648
        c.path([(-.45,-.188,.74),(-.49,-.356,.722),(-.266,-.435,.682)],.053,IRON)
        c.ball((x,-.442,z),(.508,.263,.508),TIN,16)
        c.ring((x,-.458,z),.51,.045,SILVER,18,FRONT)
        c.ring((x,-.481,z),.474,.018,IRON,18,FRONT)
        for r, count in ((.155,6),(.297,10),(.403,12)):
            for a in angles(count):
                y = -.442 - .265*(1-(r/.508)**2)**.5
                normal = V((cos(a)*r/.508**2,(y+.442)/.265**2,sin(a)*r/.508**2)).normalized()
                center = V((x+cos(a)*r,y,z+sin(a)*r))
                c.rod(center-normal*.019,center,.049,NAVY,8,.041,False)
        c.ball((x,-.707,z),.061,GOLD,8)
        for s in (-1,1):
            c.path([(x+s*dx,-.438,z+dz) for dx,dz in [
                (.476,.127),(.605,.098),(.62,-.062),(.478,-.125)]],.027,BRASS)
    elif kind == "sahne":
        c.lathe((0,0,1.449),[(.374,0),(.408,.113),(.319,.214)],IVORY)
        c.ring((0,0,1.452),.365,.04,MINT)
        cream(c, (0,0,1.534), .417)
        c.ball((-.096,0,1.884),.103,RED)
        c.leaf((-.07,0,1.933),(.135,.024,1.995),.065,LEAF)
        t.rod((.49,-.309,.432),(.49,-.309,1.194),.043,TIN)
        t.ball((.49,-.309,1.228),(.194,.183,.245),TEAL,10)
        t.ring((.49,-.309,1.202),.18,.023,GOLD)
        cream(t,(.49,-.309,1.34),.191)
        for rot in (0,pi/2):
            t.box((.49,-.49,1.239),(.21,.039,.078),IVORY,(0,rot,0),.012)
    elif flying:
        c.ball((0,.044,.369),(.28,.266,.241),GRAPE,10)
        c.lathe((0,0,0),[(.04,0),(.114,.112),(.102,.18)],GOLD,8)
        for s,name in [(-1,"FluegelL"),(1,"FluegelR")]:
            c.ring((s*.172,-.416,1.264),.151,.031,BRASS,12,FRONT)
            c.ball((s*.227,-.488,1.321),(.057,.015,.029),LENS,8,(0,s*.51,0))
            w = Part(name, (s*.307,.022,1.288))
            w.rod((s*.261,.061,1.229),(s*.93,.108,1.496),.071,BRASS)
            tilt = (0,-s*.29,0)
            center = V((s*.93,.074,1.461))
            w.lathe(center,[(.62,0),(.56,.089),(.31,.196),(.074,.224)],TIN,14,tilt)
            w.ring(center,.607,.042,SILVER,16,tilt)
            w.ring(center + V((-s*.027,0,.095)),.544,.029,IRON,14,tilt)
            w.ball(center + V((-s*.073,0,.247)),(.132,.12,.092),accent,10)
        spoon(t,.484,-.314,1.097,.738)


def cream(c, origin, r):
    p = V(origin)
    for i in range(5):
        a = i * 1.24
        c.ball(p + (radial(a)*.55 + Z*.176)*r,(r*.5,r*.5,r*.397),IVORY,8)
    c.ball(p + Z*(r*.398),(r*.726,r*.704,r*.352),IVORY,10)
    c.path([p+V((x,0,z))*r for x,z in [(0,.471),(.035,.67),(-.256,.981)]],
           [r*.423,r*.291,r*.059],IVORY,8)


def laeufer():
    theft("laeufer")


def sieb():
    theft("sieb")


def segler():
    theft("segler")


def sahne():
    theft("sahne")


def tante():
    legs(.467,.877,2.38,GRAPE,PLUM)
    c = Part("Koerper")
    t = Part("Werkzeug",(1.008,0,1.969))
    c.lathe((0,0,0),[(.835,.553),(1.017,.734),(1.125,2.227),(1.15,2.334)],PLUM,20)
    c.ring((0,0,.74),1,.098,BRASS,20)
    c.ring((0,0,2.321),1.136,.119,GOLD,20)
    c.lathe((0,0,2.309),[(1.123,0),(.983,.2),(.878,.358),(.585,.463),(.13,.5)],BERRY,20)
    c.ring((0,0,2.473),1.079,.054,BRASS,20)
    c.ring((0,0,2.688),.765,.037,GOLD,18)
    c.rod((0,0,2.744),(0,0,2.946),.172,IRON,10)
    c.ball((0,0,2.986),(.344,.34,.199),RED,14)
    c.leaf((.07,0,3.124),(.502,.013,3.222),.143,LEAF)
    c.path([(0,0,3.147),(-.069,0,3.369),(-.209,.027,3.489)],.036,BARK)
    c.ball((0,-.891,1.786),(.906,.428,.52),GRAPE,16)
    c.ball((0,-1.024,1.789),(.837,.359,.465),INK,14)
    c.ball((0,-1.297,1.663),(.182,.147,.117),"ce466b",12)
    c.path([(-.285,-1.273,1.452),(0,-1.331,1.491),(.285,-1.271,1.452)],.043,MAUVE)
    for s in (-1,1):
        c.ball((s*.331,-1.32,1.859),(.131,.085,.161),GOLD)
        c.ball((s*.324,-1.386,1.86),(.061,.035,.086),IVORY)
        c.ball((s*.336,-1.347,2.032),(.289,.088,.067),BERRY,10,(0,-s*.379,0))
        c.ring((s*.356,-1.371,1.842),.276,.03,BRASS,14,FRONT)
        c.ball((s*.57,-1.215,1.581),(.138,.053,.074),"c24869")
        c.path([(s*x,.015,z) for x,z in [(1.065,2.064),(1.427,2.099),(1.537,1.962),
                                           (1.477,1.767),(1.019,1.675)]],.108,BRASS,8)
        c.rod((s*.973,-.524,2.042),(s*1.059,-.56,2.042),.075,GOLD)
        hand = t if s==1 else c
        hand.path([(s*1.04,-.089,1.862),(s*1.355,-.4,1.279),
                   (s*1.292,-.861,1.298)], [.187,.234,.212],BERRY,9)
        hand.ball((s*1.304,-.91,1.29),(.256,.253,.252),GRAPE)
        hand.ball((s*1.156,-1.022,1.411),.143,PLUM)
    c.rod((-.08,-1.395,1.823),(.08,-1.395,1.823),.038,GOLD)
    c.ring((0,0,.947),1.035,.094,RUBY,22)
    c.ball((0,-1.047,1.034),(.161,.123,.16),GOLD)
    for s in (-1,1):
        c.ball((s*.26,-1.038,1.078),(.23,.115,.156),RED,10,(0,-s*.35,0))
    spoon(t,1.308,-.934,2.526,1.924)
    # Steam whistle on the lid.
    c.path([(-.698,.013,2.626),(-.734,.015,2.854),(-.951,-.041,2.992)],.112,BRASS,9)
    c.rod((-.876,-.025,2.932),(-1.098,-.067,3.065),.134,GOLD,10,.218)
    c.rod((-1.092,-.069,3.061),(-1.116,-.071,3.072),.172,INK,10)


def spieler():
    from fair import outfits
    outfits()
    # The trouser assembly also appears below the camera in first person.
    waist = Part("Hose")
    waist.ball((0,.018,.712),(.303,.222,.221),NAVY,12,power=.78)
    for x,name in ((-.155,"BeinL"),(.155,"BeinR")):
        heel = (x,0,.662)
        b = Part(name,heel,waist)
        b.rod(heel,(x,0,.245),.142,NAVY,10,.108)
        b.rod((x,0,.125),(x,0,.319),.122,BARK,10,.158)
        b.rod((x,0,.284),(x,0,.326),.161,OAK,10)
        b.ball((x,-.089,.061),(.156,.249,.059),INK,12,power=.61)
        b.ball((x,-.089,.137),(.151,.246,.112),WOOD,12,power=.75)
        b.ball((x,-.232,.132),(.145,.118,.103),OAK,12,power=.75)
        for j in range(3):
            b.rod((x-.066,-.114-j*.034,.252-j*.004),
                  (x+.066,-.114-j*.034,.252-j*.004),.012,IVORY,6)
    c = Part("Koerper")
    uniform = Part("Schuerze")
    uniform.ball((0,.018,.726),(.305,.227,.259),"ffffff",12,power=.78)
    uniform.box((0,-.174,.879),(.351,.083,.237),"ffffff",bevel=.036)
    c.ball((0,0,.847),(.286,.202,.366),IVORY,14)
    c.ball((0,-.01,1.106),(.287,.251,.106),RED,12)
    c.ball((-.196,-.177,1.063),(.091,.077,.091),RUBY)
    c.leaf((-.169,-.161,1.061),(-.308,-.245,.874),.07,RED)
    hair = Part("Zopf")
    hair.ball((0,.061,1.367),(.356,.313,.32),"ffffff",14)
    c.ball((0,-.047,1.348),(.313,.287,.277),PEACH,16,power=.82)
    c.ball((0,-.321,1.309),(.066,.054,.047),"bd5d48")
    c.path([(-.066,-.318,1.24),(0,-.326,1.218),(.066,-.318,1.24)],.013,COCOA,5)
    for s in (-1,1):
        x = s*.129
        uniform.beam((x,-.221,.922),(x,.016,1.181),.072,"ffffff",.041)
        c.ball((x,-.234,.936),.031,GOLD,8)
        c.ball((x,-.321,1.372),(.033,.023,.051),INK)
        c.ball((x-.01,-.342,1.397),.011,IVORY,8)
        c.ball((x,-.31,1.461),(.059,.021,.018),COCOA,8,(0,s*.124,0))
        c.ball((x*1.39,-.289,1.306),(.049,.022,.026),"dc6c55")
        c.ball((s*.316,-.015,1.349),(.068,.051,.081),PEACH)
        for j in range(3):
            hair.ball((s*(.299+.024*(j%2)),.102,1.257-.084*j),(.091,.131,.086),"ffffff",8)
        c.ball((s*.312,.128,1.031),.067,GOLD,8)
    for j in range(3):
        hair.ball((-.119+j*.088,-.246,1.556),(.104,.063,.071),"ffffff")
    straw = Part("Hut0")
    straw.lathe((0,.025,1.531),[(.515,0),(.523,.036),(.302,.083),(.269,.242),
                              (.226,.29),(.13,.297)],HONEY,18,(-.13,0,0))
    straw.lathe((0,.025,1.531),[(.316,.064),(.302,.161)],RED,18,(-.13,0,0))
    for s in (-1,1):
        straw.ball((.307+s*.043,-.208,1.633),.054,RED)
    straw.leaf((.301,-.196,1.641),(.411,-.173,1.787),.046,LEAF)
    chef = Part("Hut1")
    chef.lathe((0,0,1.531),[(.35,0),(.345,.061),(.33,.209)],IVORY,16)
    chef.ring((0,0,1.594),.344,.021,TEAL,16)
    for a in angles(7):
        chef.ball(radial(a)*.259+Z*1.792,(.165,.165,.141),IVORY)
    chef.ball((0,0,1.835),(.304,.304,.167),IVORY,12)
    apple = Part("Hut2")
    apple.ball((0,0,1.631),(.392,.384,.235),RED,16,power=.8)
    apple.ring((0,0,1.554),.367,.035,RUBY,16)
    apple.rod((0,0,1.803),(.052,0,2.01),.035,BARK)
    apple.leaf((.043,0,1.931),(-.273,-.063,2.012),.101,LEAF)
    rabbit = Part("Hut3")
    rabbit.ball((0,0,1.588),(.378,.377,.222),BERRY,16)
    rabbit.ring((0,0,1.551),.359,.041,MAUVE,16)
    for s in (-1,1):
        rabbit.ball((s*.215,0,1.867),(.091,.061,.279),BERRY,10,(0,s*.451,0))
        rabbit.ball((s*.215,-.04,1.867),(.059,.034,.218),"ff93ac",10,(0,s*.451,0))
