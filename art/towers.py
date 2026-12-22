"""Clockwork kitchen towers. Each upper assembly turns on a vertical spindle."""

from math import cos, sin
from random import Random

from forms import (Part, angles, radial, V, Y, Z, OAK, HONEY, BARK, WOOD,
                   RED, IVORY, LEAF, GOLD, RUBY, BRASS, IRON, TIN, SILVER, NAVY)


def plinth(lacquer):
    p = Part("Sockel")
    p.lathe((0,0,0),[(1.014,0),(1.095,.086),(1.095,.218),(.955,.303),(.829,.46)],NAVY,12,smooth=False)
    p.lathe((0,0,0),[(.938,.238),(.983,.292),(.873,.421),(.747,.961)],lacquer,12,smooth=False)
    p.ring((0,0,.26),1.01,.058,BRASS,12)
    p.ring((0,0,.48),.832,.036,IVORY,12)
    p.ring((0,0,.929),.777,.064,GOLD,12)
    p.lathe((0,0,.93),[(.725,0),(.828,.067),(.785,.175),(.443,.197)],IRON,16)
    for a in angles(12):
        v = radial(a)
        if abs(sin(a))<.8:
            p.ball(v*.827 + Z*.678,.055,GOLD,8)
        if abs(cos(a))>.2:
            p.box(v*.965+Z*.141,(.357,.194,.207),BARK,(0,0,a),.031)
    # Two cherries on each enamel plate, front and back.
    for sign in (-1,1):
        for s in (-1,1):
            p.ball((s*.092,.817*sign,.617),.091,RED)
            p.rod((s*.092,.831*sign,.65),(0,.826*sign,.832),.013,IVORY,5)
            p.leaf((0,.826*sign,.832),(s*.184,.811*sign,.829),.052,"9cca55")
    return Part("Rotor",(0,0,1.091))


def muehle():
    p = plinth("388177")
    p.lathe((0,0,1.086),[(.678,0),(.621,.228),(.493,.861),(.504,1.052)],IVORY,14)
    for a in angles(8):
        v = radial(a)
        p.beam(v*.655+Z*1.193,v*.487+Z*2.15,.082,WOOD)
    p.lathe((0,0,2.067),[(.778,0),(.779,.084),(.638,.193),(.334,.459),(.123,.542)],RED,16)
    p.ring((0,0,2.076),.764,.036,RUBY,16)
    p.ring((0,0,2.294),.582,.037,"f25238",16)
    p.ball((0,0,2.629),.156,RUBY)
    p.leaf((0,0,2.713),(.314,0,2.879),.114,LEAF)
    p.path([(0,0,2.721),(-.082,.021,2.875),(-.159,.022,2.909)],.03,BARK)
    p.rod((0,-.469,1.83),(0,-.882,1.83),.163,BRASS,12)
    sails = Part("Muehlrad", (0,-.853,1.83), p)
    hub = sails.origin
    for a in angles(4):
        angle = a+.658
        d = V((cos(angle),0,sin(angle)))
        side = V((-sin(angle),0,cos(angle)))
        sails.rod(hub+d*.081,hub+d*.942,.049,OAK,7)
        for i in range(5):
            pt = hub + d*(.292+i*.138) + side*.097
            sails.box(pt,(.129,.064,.221+i*.02),IVORY if i%2==0 else RED,
                      (0,-angle,0))
        sails.rod(hub+d*.237+side*.191,hub+d*.942+side*.232,.032,WOOD,6)
    sails.ball(hub,(.206,.148,.206),BRASS,14)
    sails.ball(hub-Y*.107,(.136,.069,.136),GOLD,12)
    sails.ball(hub-Y*.16,(.069,.037,.069),RUBY,12)


def gelee():
    p = plinth("c63865")
    jam = "dc226e"
    p.lathe((0,0,1.014),[(.502,0),(.653,.135),(.834,.404),(.9,.818),(.902,.95)],"469a91",18)
    p.ring((0,0,1.282),.745,.048,BRASS,16)
    p.ring((0,0,1.904),.909,.075,GOLD,18)
    p.ring((0,0,1.658),.873,.042,IVORY,18)
    for s in (-1,1):
        p.path([(s*x,.026,z) for x,z in [(.759,1.431),(1.053,1.503),
                                            (1.147,1.611),(1.143,1.809),(.857,1.834)]],.079,BRASS,8)
    p.ball((0,0,1.986),(.929,.929,.248),jam,18)
    rng = Random(53)
    for i,a in enumerate(angles(11)):
        v = radial(a)
        h = rng.uniform(.097,.406)
        p.ball(v*.925+Z*(1.986-h*.67),(.101,.107,h),jam,10)
        pos = v*.46+Z*2.137
        r = rng.uniform(.128,.233)
        p.ball(pos,r,"f0417a",10)
        p.ball(pos+V((-.35,-.67,.61))*r,r*.174,IVORY,6)
    p.ball((0,0,2.132),(.397,.382,.317),jam,12)
    p.ball((-.012,-.207,2.368),.054,IVORY,8)
    for x,y,z,r in [(-.497,0,2.495,.133),(-.307,.11,2.684,.069),(.039,-.108,2.729,.118)]:
        p.ball((x,y,z),r,"ff5793",10)
        p.ball((x-r*.42,y-r*.68,z+r*.48),r*.203,IVORY,6)
    p.rod((.317,.347,1.924),(.772,.312,2.712),.057,WOOD,9,.096)
    p.ball((.783,.3,2.738),(.166,.093,.239),HONEY,12,(0,.6,0))
    p.ball((.796,.263,2.757),(.111,.071,.165),WOOD,10,(0,.6,0))


def besen():
    p = plinth("377ec0")
    p.lathe((0,0,1.028),[(.725,0),(.737,.126),(.469,.31),(.263,.336),
                          (.243,.617),(.312,.655),(.312,.733)],"459dde",16)
    p.ring((0,0,1.187),.69,.06,IVORY,16)
    p.ring((0,0,1.388),.334,.041,GOLD,12)
    p.ring((0,0,1.725),.316,.064,BRASS,14)
    p.ball((0,0,2.282),.314,"65e5ff",14)
    p.ball((-.137,-.194,2.466),.068,IVORY,8)
    for i,a in enumerate(angles(10)):
        wire = [(radial(a+.22*j)*r+Z*z) for j,(r,z) in enumerate(
            [(.128,1.757),(.383,1.863),(.538,2.082),(.614,2.392),
             (.562,2.651),(.367,2.836),(.085,2.899)])]
        p.path(wire,.042,SILVER if i%2 else TIN,6)
    p.ball((0,0,2.898),(.151,.151,.093),GOLD,10)
    for a in angles(3):
        v = radial(a)
        side = v.cross(Z)
        p.rod(v*.205+Z*1.499,v*.945+Z*1.719,.041,BRASS)
        p.ball(v*.84+Z*1.681,(.33,.16,.098),SILVER,10,(.324,-.292,a))
        for i in range(2):
            pos = v*(.792+i*.088)+Z*(1.723+i*.027)
            p.leaf(pos, pos+side*.429+Z*.145, .087, "b7eeff")


def brause():
    p = plinth("dc7635")
    p.path([(-.649,.034,1.829),(-.936,.126,2.091),(-.819,.372,2.565),
            (-.507,.436,2.717),(.507,.436,2.717),(.819,.372,2.565),
            (.936,.126,2.091),(.649,.034,1.829)],.076,BRASS,9)
    p.rod((-.486,.436,2.719),(.486,.436,2.719),.129,BARK,12)
    p.lathe((0,0,1.081),[(.507,0),(.718,.131),(.841,.375),(.843,.636),
                          (.793,.858),(.546,1.092),(.462,1.123)],"e85633",18)
    p.ring((0,0,1.399),.827,.059,BRASS,18)
    p.ring((0,0,1.927),.795,.037,IVORY,18)
    p.ball((0,0,2.213),(.622,.621,.156),IVORY,16)
    p.ring((0,0,2.19),.586,.055,GOLD,16)
    p.ball((0,0,2.39),(.19,.19,.143),RUBY,12)
    # Lime garnish and striped soda straw.
    p.rod((-.584,-.382,2.039),(-.584,-.452,2.039),.267,LEAF,16)
    p.rod((-.584,-.448,2.039),(-.584,-.478,2.039),.221,"e3ed69",16)
    for a in angles(6):
        p.rod((-.584,-.484,2.039),(-.584+cos(a)*.215,-.484,2.039+sin(a)*.215),.014,IVORY,5)
    points = [V((.552,-.131,2.012)),V((.639,-.389,2.54)),V((.584,-.755,2.685))]
    for a,b in zip(points,points[1:]):
        for i in range(4):
            p.rod(a.lerp(b,i/4),a.lerp(b,(i+1)/4),.088,RUBY if i%2 else IVORY,10)
    p.ball(points[1],.094,RED)
    p.path([(0,-.731,1.661),(0,-.903,1.837),(0,-.992,2.067)],
           [.227,.158,.222],GOLD,12)
    p.rod((0,-.984,2.052),(0,-1.02,2.125),.239,BRASS,14)
    p.rod((0,-1.02,2.125),(0,-1.024,2.137),.191,NAVY,14)
    for x,y,z,r in [(-.044,-1.017,2.345,.121),(.095,-.987,2.555,.071),(-.061,-1.035,2.72,.131)]:
        p.ball((x,y,z),r,"74dcfb",10)
        p.ball((x-r*.42,y-r*.68,z+r*.48),r*.203,IVORY,6)


def ausbau():
    """Clip-on fittings. Barrels are in the rotating turret's local frame."""
    armor = Part("Panzer")
    armor.ring((0,0,.148),1.091,.066,BRASS,16)
    for a in angles(8):
        turn = a+.393
        v = radial(turn)
        armor.box(v*.996+Z*.325,(.197,.34,.47),NAVY,(0,-.31,turn),.047)
        armor.box(v*1.04+Z*.342,(.179,.227,.303),TIN,(0,-.31,turn),.032)
        armor.ball(v*1.129+Z*.349,.071,GOLD,8)
        armor.rod(v*1.052+Z*.182,v*.826+Z*.884,.089,BRASS,9)
        armor.rod(v*.913+Z*.611,v*.837+Z*.857,.118,GOLD,9)
    armor.ring((0,0,.86),.836,.052,IVORY,12)
    # A rotating six-chamber cherry press. The central pip exits at z=1.52.
    drum=Part("Trommel",(0,-.83,.739))
    here=drum.origin
    drum.rod(here+Y*.329,here+Y*.014,.423,IRON,14)
    drum.rod(here+Y*.066,here-Y*.063,.438,GOLD,14)
    drum.rod(here,here-Y*.683,.139,RUBY,12)
    drum.rod(here-Y*.593,here-Y*.691,.167,BRASS,12)
    drum.rod(here-Y*.69,here-Y*.693,.113,NAVY,12)
    for a in angles(6):
        pin=here+V((cos(a),0,sin(a)))*.276
        drum.rod(pin,pin-Y*.589,.115,NAVY,10)
        drum.rod(pin-Y*.086,pin-Y*.136,.13,GOLD,10)
        drum.rod(pin-Y*.486,pin-Y*.62,.131,SILVER,10)
        drum.rod(pin-Y*.62,pin-Y*.623,.085,"181e30",10)
    drum.rod(here-Y*.334,here-Y*.459,.417,RED,14)
    drum.rod(here-Y*.409,here-Y*.46,.424,IVORY,14)
    # A thick flared rim wraps the previous soda spout.
    barrel=Part("Granate",(0,-.93,1.046))
    here=barrel.origin
    barrel.rod(here+Y*.232,here-Y*.476,.331,NAVY,16,.446)
    barrel.rod(here+Y*.08,here-Y*.06,.378,BRASS,16)
    barrel.rod(here-Y*.351,here-Y*.56,.493,GOLD,16)
    barrel.rod(here-Y*.435,here-Y*.502,.506,RED,16)
    barrel.rod(here-Y*.56,here-Y*.58,.377,"172647",16)
    barrel.rod(here-Y*.58,here-Y*.585,.265,"0d1022",16)
    for a in angles(12):
        pin=here+V((cos(a),0,sin(a)))*.401
        barrel.ball(pin-Y*.553,.043,IVORY,7)

    boost=Part("Triebwerk")
    for s in (-1,1):
        pos=V((1.015*s,0.,.32))
        boost.beam(pos,pos-V((.367*s,0,0)),.34,NAVY)
        boost.rod(pos,pos+Z*.784,.188,RED,10)
        boost.rod(pos+Z*.095,pos+Z*.367,.207,IVORY,10)
        for h in [0,.531,.817]:
            boost.ring(pos+Z*h,.184,.042,BRASS,10)
        boost.rod(pos+Z*.817,pos+Z*.987,.185,GOLD,10,.117)
        boost.ball(pos+Z*.991,.137,"77efff",10)
        for i in range(3):
            boost.box(pos+V((s*.19,0,.562+i*.099)),(.258+i*.066,.176,.052),HONEY,bevel=.012)
    boost.ring((0,0,1.01),.833,.047,GOLD,16)
    # A floating gold crown swings clear of the tallest whisk.
    crown=Part("Krone",(0,0,3.23))
    here=crown.origin
    crown.lathe(here,[(.448,0),(.509,.123),(.492,.191)],GOLD,16)
    crown.ring(here,.457,.053,BRASS,16)
    crown.ring(here+Z*.178,.504,.043,IVORY,16)
    for a in angles(8):
        tip=here+radial(a)*.58+Z*.466
        crown.rod(here+radial(a)*.39+Z*.158,tip,.174,GOLD,7,.044,False)
        crown.ball(tip,.087,HONEY,9)
        crown.ball(here+radial(a)*.489+Z*.105,.081,RUBY,8)
        crown.ball(here+radial(a)*.535+Z*.14,.028,IVORY,7)
