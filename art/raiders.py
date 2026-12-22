"""The underground crew, jelly family, cherry aeronaut and cake monarch."""
from math import cos, sin, pi
from forms import (Part, angles, radial, V, Z, OAK, HONEY, BARK, WOOD, INK,
                   RED, IVORY, LEAF, GOLD, RUBY, BRASS, IRON, TIN, SILVER, NAVY)
from characters import legs, cream, FRONT, PLUM, BERRY, GRAPE, TEAL, MINT, LENS

ICE = "cefafe"
PINK = "ff7998"
FROST = "ffe6c1"
FUR = "693f53"
NUT = "ad4725"


def eyes(c, z, y, gap, r=1, furrow=True):
    for s in (-1, 1):
        x = gap*s
        c.ball((x, y, z), (.108*r, .063*r, .133*r), INK)
        c.ball((x, y-.053*r, z), (.064*r, .031*r, .09*r), GOLD)
        c.ball((x-.016*r, y-.078*r, z+.029*r), (.027*r, .016*r, .034*r), IVORY, 8)
        if furrow:
            c.ball((x, y-.041*r, z+.121*r), (.154*r,.052*r,.048*r), INK, 8,(0,-s*.43,0))


def cherry(c, origin, r):
    p=V(origin)
    c.ball(p, (r,r,.936*r), RED, 12, power=.86,shade=.47)
    c.ball(p+V((-.38,-.805,.398))*r, (.19*r,.06*r,.122*r), IVORY, 8, (0,.58,0))
    c.path([p+V(a)*r for a in [(0,0,.79),(.03,.07,1.3),(.4,0,1.68)]],r*.094,BARK)
    c.leaf(p+V((.02,0,1.15))*r,p+V((-.95,-.2,1.4))*r,.27*r,LEAF)


def maulwurf():
    legs(.19,.412,1.,FUR,NAVY)
    c=Part("Koerper")
    t=Part("Werkzeug",(.389,-.05,.661))
    c.ball((0,.02,.57),(.46,.395,.438),FUR,12)
    c.ball((0,-.214,.56),(.315,.199,.29),"dd8e78")
    c.ball((0,0,.916),(.497,.433,.377),FUR,14)
    c.ball((0,-.379,.82),(.246,.208,.147),"ffc499",10)
    c.ball((0,-.556,.852),(.176,.122,.114),PINK,12,power=.74)
    c.ball((0,0,.695),(.454,.412,.092),RED,10)
    c.lathe((0,0,1.065),[(.478,0),(.476,.137),(.361,.287),(.172,.351)],GOLD,16)
    c.ring((0,0,1.148),.468,.054,BRASS,16)
    c.ball((0,-.119,1.109),(.531,.48,.044),HONEY,12)
    c.rod((0,-.384,1.23),(0,-.542,1.23),.137,IRON,12)
    c.rod((0,-.533,1.23),(0,-.553,1.23),.103,"fffc83",12)
    c.ball((0,-.555,1.23),(.071,.032,.069),"ffffff",12)
    for s in (-1,1):
        c.ball((s*.069,-.648,.852),(.034,.024,.044),RUBY,8)
        c.rod((s*.087,-.512,.76),(s*.08,-.523,.66),.048,IVORY,7,.034)
        c.ring((s*.215,-.387,.98),.134,.034,BRASS,12,FRONT)
        c.ball((s*.215,-.38,.98),(.131,.06,.12),NAVY,10)
        c.ball((s*.2,-.44,.994),(.074,.023,.043),LENS,8,(0,-.5,0))
        c.ball((s*.161,-.458,1.008),.021,IVORY,8)
        for j in [-1,0,1]:
            c.rod((s*.159,-.491,.81),(s*.485,-.54,.79+j*.079),.008,IVORY,5,.004)
        hand=c if s<0 else t
        hand.rod((s*.345,0,.67),(s*.518,-.25,.592),.144,FUR)
        hand.ball((s*.487,-.328,.58),(.163,.157,.15),"fcac97",10)
        for i in [-1,0,1]:
            hand.rod((s*.493+i*.091,-.395,.59),(s*.49+i*.122,-.62,.534),.059,SILVER,6,.007)
    t.rod((.505,-.375,.52),(.522,-.43,.97),.042,WOOD)
    t.lathe((.522,-.43,.89),[(.161,0),(.124,.132),(.02,.382)],TIN,10)
    for j in range(4): t.ring((.522,-.43,.919+j*.074),.151-j*.027,.021,SILVER,10)


def holzfaeller():
    legs(.181,.488,1.18,NAVY,BARK)
    c=Part("Koerper")
    t=Part("Werkzeug",(.36,0,.945))
    c.ball((0,0,.758),(.461,.355,.415),RED,12,power=.71)
    for z in [.585,.738,.914]:
        c.ball((0,0,z),(.47,.36,.065),RUBY,12,power=.71)
    for s in (-1,1):
        c.box((s*.233,-.306,.765),(.081,.109,.527),NAVY,bevel=.014)
        c.ball((s*.233,-.364,.707),.043,GOLD,8)
        for i in range(3): c.box((s*.233,-.366,.587+i*.155),(.08,.011,.029),IRON)
    c.ball((0,0,.48),(.425,.359,.099),BARK)
    c.box((0,-.363,.467),(.193,.054,.129),GOLD,bevel=.014)
    c.ball((0,.03,1.293),(.432,.365,.389),PLUM,14,power=.8)
    c.ball((0,-.289,1.302),(.377,.14,.223),GRAPE)
    eyes(c,1.339,-.419,.152,.79)
    for i in range(7):
        x=(i-3)*.102
        c.ball((x,-.341,1.088),(.108,.132,.177+.143*(1.-abs(x)*3)),NUT if i%2 else WOOD)
    for s in (-1,1):
        c.ball((s*.157,-.469,1.162),(.211,.068,.084),OAK,10,(0,s*.14,0))
        arm=t if s==1 else c
        arm.rod((s*.357,0,.91),(s*.551,-.241,.729),.147,RUBY)
        arm.ball((s*.519,-.297,.697),.152,BARK)
        arm.ball((s*.449,-.383,.734),.087,OAK,8)
    c.ball((0,-.443,1.219),(.141,.092,.098),PINK)
    c.ball((0,.033,1.563),(.442,.398,.311),TEAL,12)
    c.ring((0,.033,1.54),.405,.084,"176c65",16)
    for a in angles(16): c.ball(radial(a)*.441+V((0,.033,1.54)),(.041,.045,.086),TEAL,8)
    c.ball((.066,.038,1.895),.146,FROST)
    t.rod((.546,-.287,.317),(.546,-.316,1.354),.052,WOOD)
    t.box((.545,-.328,1.231),(.244,.17,.222),IRON,bevel=.028)
    t.box((.545,-.522,1.231),(.155,.32,.256),TIN,bevel=.028)
    t.ball((.545,-.666,1.231),(.052,.098,.261),SILVER,10)
    t.rod((.546,-.315,1.276),(.546,-.315,1.36),.065,BRASS)


def jelly(kid):
    s=.6 if kid else 1.
    color="1fbcbf" if kid else "67d243"
    shade="257da2" if kid else "249954"
    light="9df3ff" if kid else "c3ff5e"
    c=Part("Koerper")
    t=Part("Werkzeug",(.378*s,-.22*s,.49*s))
    for sign,name in [(-1,"BeinL"),(1,"BeinR")]:
        foot=Part(name,(sign*.245*s,0,.331*s))
        foot.ball((sign*.267*s,-.069*s,.163*s),(.312*s,.338*s,.163*s),shade,12)
        hand=c if sign<0 else t
        hand.ball((sign*.49*s,-.261*s,.445*s),(.171*s,.172*s,.182*s),color)
        hand.ball((sign*.49*s,-.397*s,.513*s),.051*s,light,8)
    c.lathe((0,0,0),[(a*s,z*s) for a,z in [(.364,.104),(.554,.247),(.585,.409),
        (.498,.791),(.366,.981),(.194,1.076),(.03,1.10)]],color,16,shade=.41)
    c.ball((0,-.371*s,.415*s),(.368*s,.207*s,.182*s),shade)
    c.ball((0,-.501*s,.395*s),(.236*s,.102*s,.113*s),INK)
    eyes(c,.696*s,-.485*s,.218*s,1.04*s,not kid)
    for x in [-.135,.121]:
        c.ball((x*s,-.562*s,.469*s),(.051*s,.034*s,.056*s),IVORY,8)
        c.ball((x*2.7*s,-.394*s,.523*s),(.084*s,.038*s,.051*s),PINK,8)
    for i in range(8):
        a=i*pi/4
        c.ball((radial(a)*.493+Z*(.56+.1*(i%3)))*s,(.087*s,.087*s,.128*s),light,8)
    c.ball((-.224*s,-.224*s,.938*s),(.106*s,.079*s,.046*s),IVORY,8,(.42,-.57,0))
    cherry(c,(.096*s,.03*s,1.124*s),.174*s)
    c.leaf(V((.03,0,1.12))*s,V((-.321,0,1.318))*s,.126*s,LEAF)


def schleim():
    jelly(False)


def tropf():
    jelly(True)


def ballon():
    c=Part("Koerper")
    t=Part("Werkzeug",(.381,-.045,.975))
    # Braided basket with struts and two sandbags on separate hinges.
    c.lathe((0,0,0),[(.379,.112),(.531,.772)],OAK,12, smooth=False)
    for i in range(6): c.ring((0,0,.171+i*.106),.39+i*.024,.041,WOOD,12)
    for a in angles(8):
        c.rod(radial(a)*.36+Z*.129,radial(a)*.527+Z*.751,.041,HONEY,7)
    for i in [0,1]: c.ring((0,0,.146+i*.6),.388+i*.141,.06,BRASS,14)
    for s,name in [(-1,"BeinL"),(1,"BeinR")]:
        bag=Part(name,(s*.491,0,.749))
        bag.path([(s*.431,0,.693),(s*.55,0,.822),(s*.599,0,.526)],.026,FROST)
        bag.ball((s*.602,0,.399),(.156,.148,.194),HONEY,10)
        bag.ring((s*.603,0,.526),.106,.037,WOOD,8)
        for side in (-1,1):
            c.rod((s*.392,side*.29,.748),(s*.584,side*.517,2.127),.024,HONEY,6)
    c.ball((0,0,.929),(.36,.301,.359),GRAPE)
    c.ball((0,.01,1.178),(.423,.337,.353),BERRY,12,power=.81)
    c.ball((0,-.251,1.176),(.356,.156,.198),INK)
    eyes(c,1.209,-.393,.152,.93)
    for s in (-1,1):
        c.ring((s*.151,-.417,1.221),.148,.026,GOLD,14,FRONT)
        c.ball((s*.362,0,1.218),(.083,.159,.179),BARK)
    c.ball((0,.032,1.443),(.422,.353,.172),OAK)
    c.ball((0,0,.888),(.396,.399,.109),RED)
    t.rod((.355,0,.967),(.533,-.408,.849),.091,PLUM)
    t.ball((.533,-.408,.849),.122,GRAPE)
    cherry(t,(.59,-.513,.788),.191)
    c.lathe((0,0,1.756),[(.281,0),(.201,.263)],BRASS,10)
    # Colored gores meeting in the cherry-shaped crown.
    for i in range(12):
        def arc(r,z):
            return [radial((i+j/4)*pi/6)*r*(1.+.046*sin(j*pi/4))+Z*z for j in range(5)]
        c.strips([arc(r,z) for r,z in [(.193,1.946),(.641,2.226),(.993,2.695),
            (1.041,3.126),(.92,3.558),(.591,3.82),(.061,3.934)]],
            RED if i%2 else FROST,closed=True)
    for z,r in [(1.985,.259),(2.319,.767),(3.799,.651)]:
        c.ring((0,0,z),r,.029,GOLD,24)
    cherry(c,(0,0,3.956),.22)


def riese():
    legs(.529,1.06,2.69,GRAPE,RED)
    c=Part("Koerper")
    t=Part("Werkzeug",(1.053,0,2.438))
    # Three tiers of black forest cake, dripping icing and a crown of candles.
    for i,(r,z,h) in enumerate([(1.354,.724,.803),(1.228,1.492,1.288),(.911,2.788,.653)]):
        c.lathe((0,0,z),[(r*.88,0),(r,.115),(r,h-.085),(r*.939,h)],NUT if i!=1 else PLUM,20)
        c.ring((0,0,z+.086),r*.978,.088,GOLD,20)
        if i!=1: c.ring((0,0,z+h*.5),r,.073,RUBY,20)
        c.ring((0,0,z+h-.047),r*.976,.132,FROST,20)
        for j,a in enumerate(angles(15)):
            if i==1 and sin(a)<-.54: continue
            c.ball(radial(a)*r+Z*(z+h-.085),(.125,.124,.168+.068*(j%3)),FROST,8)
            if i==0: c.ball(radial(a)*(r+.04)+Z*(z+.28),.112,RED,8)
    c.ball((0,-1.043,2.204),(1.008,.384,.536),GRAPE)
    c.ball((0,-1.119,2.218),(.883,.383,.471),INK)
    eyes(c,2.287,-1.483,.34,1.86)
    c.ball((0,-1.469,1.989),(.287,.112,.129),RUBY)
    for s in (-1,1):
        c.rod((s*.225,-1.574,2.092),(s*.216,-1.57,1.948),.072,IVORY,8,.018)
        arm=c if s<0 else t
        arm.path([(s*1.092,0,2.359),(s*1.609,-.148,1.802),(s*1.602,-.681,1.722)],
                 [.248,.314,.254],BERRY,10)
        arm.ball((s*1.61,-.763,1.747),.357,PLUM)
        arm.ball((s*1.41,-.926,1.853),.171,BERRY)
        arm.ring((s*1.434,0,2.081),.313,.097,GOLD,12,(0,-s*.678,0))
    c.lathe((0,0,3.328),[(.672,0),(.773,.298)],GOLD,16)
    for i,a in enumerate(angles(8)):
        p=radial(a)*.741+Z*3.549
        c.rod(p,p+Z*.313,.111,IVORY if i%2 else RED,8)
        c.ring(p+Z*.111,.107,.026,RUBY if i%2 else FROST,8)
        c.ball(p+Z*.427,(.082,.082,.14),"ff9824",8)
        c.ball(p+Z*.405,(.068,.068,.091),"fff699",8)
    cherry(c,(0,0,3.737),.483)
    t.rod((1.66,-.793,.833),(1.66,-.793,3.291),.102,HONEY)
    t.ring((1.66,-.793,3.333),.611,.106,IVORY,20,FRONT)
    for i in range(31):
        a=i*.457
        p=V((1.66,-.844,3.333))+V((cos(a),0,sin(a)))*i*.0182
        t.ball(p,(.142,.101,.142),RED if i%3 else PINK,8)
    for s in (-1,1):
        t.ball((1.66+s*.18,-.909,2.552),(.223,.136,.092),TEAL,10,(0,s*.42,0))


def gepaeck():
    # Clipped to the live actor. Each piece can leave the rig independently.
    hat=Part("Melone")
    hat.lathe((0,0,0),[(.465,0),(.483,.058),(.333,.084),(.302,.318),(.219,.391),(.067,.414)],NAVY,18)
    hat.ring((0,0,.142),.323,.045,RED,16)
    hat.ball((.211,-.271,.142),.069,GOLD,8)
    shoe=Part("Stiefel")
    shoe.ball((0,-.081,.108),(.18,.26,.115),RED,10,power=.69)
    shoe.ball((0,-.084,.044),(.184,.265,.043),BARK,8,power=.55)
    shoe.rod((0,0,.134),(0,0,.267),.142,RUBY,10,.155)
    shoe.ring((0,0,.261),.151,.031,GOLD,10)
    for i in [-1,0,1]:
        shoe.box((0,-.148+i*.042,.216),(.154,.021,.022),IVORY)
    whisk=Part("Gabel")
    whisk.rod((0,0,-.467),(0,0,.327),.047,TIN,8)
    whisk.rod((0,0,-.51),(0,0,.024),.069,BRASS,8)
    whisk.ball((0,0,-.501),.078,RED,8)
    whisk.box((0,0,.346),(.284,.067,.104),SILVER,bevel=.017)
    for i in [-1,0,1]:
        whisk.rod((.111*i,0,.359),(.12*i,0,.691),.037,SILVER,7,.017)
    wood=Part("Holz")
    for j in [-1,0,1]:
        wood.rod((-.66,0,.144*j),(.66,0,.144*j),.096,BARK,8)
        for s in (-1,1): wood.rod((s*.654,0,.144*j),(s*.675,0,.144*j),.079,HONEY,8)
    for s in (-1,1): wood.box((s*.312,0,0),(.071,.209,.5),OAK,bevel=.022)
