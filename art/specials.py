"""Fairground defences. Same spindle, base and scale as the four kitchen towers."""

from math import cos, sin, pi, tau

from forms import (Part, angles, radial, V, Y, Z, OAK, HONEY, BARK, WOOD,
                   RED, IVORY, LEAF, GOLD, RUBY, BRASS, TIN, SILVER, NAVY, INK, PINE)
from towers import plinth


def bienenstock():
    p = plinth("589d62")
    p.lathe((0,0,1.08),[(.58,0),(.91,.18),(.89,.29),(.65,.31)],WOOD,12)
    p.ring((0,0,1.31),.883,.055,HONEY,16)
    for i,r in enumerate([.85,.88,.84,.74,.58,.36]):
        z=1.48+i*.224
        p.lathe((0,0,z),[(r-.13,-.144),(r,-.091),(r+.023,.011),(r,.087),
                          (r-.13,.155)],"efa327" if i%2 else "ffd03e",18)
    p.ring((0,.03,2.77),.17,.052,WOOD,12,(pi*.5,0,0))
    p.ring((0,-.874,1.763),.248,.053,BRASS,16,(pi*.5,0,0))
    p.rod((0,-.883,1.763),(0,-.904,1.763),.234,BARK,16)
    p.rod((0,-.901,1.763),(0,-.91,1.763),.169,INK,16)
    p.box((0,-.891,1.524),(.638,.433,.064),OAK,bevel=.034)
    for side in (-1,1):
        for x,y,z in [(side*.67,-.563,1.847),(side*.82,-.14,1.599)]:
            center=V((x,y,z))
            tangent=V((.68,side*.73,0))
            for a in angles(6):
                p.ball(center+(tangent*cos(a)+Z*sin(a))*.13,.097,IVORY,7)
            p.ball(center+V((side*.053,-.061,0)),.101,"ee762a",8)
        p.leaf((side*.547,-.485,1.411),(side*1.,-.773,1.556),.131,PINE)
    swarm=Part("Wache",(0,0,2.39),p)
    for i in [-1,1]:
        c=V((i*.922,0,2.436+.212*i))
        swarm.ball(c,(.136,.20,.134),GOLD,10)
        swarm.ball(c+Y*(.039*i),(.141,.056,.146),INK,10)
        swarm.ball(c-Y*(.136*i),.118,INK,10)
        for side in (-1,1):
            swarm.ball(c+V((side*.126,.026*i,.107)),(.13,.08,.063),SILVER,8,(.1,-.53*side,0))
            swarm.ball(c+V((side*.067,-.225*i,.013)),.027,IVORY,7)


def carriage(p,paint):
    p.lathe((0,0,1.082),[(.63,0),(.731,.18),(.67,.31),(.26,.64)],paint,14)
    p.ring((0,0,1.303),.692,.051,GOLD,14)
    for s in (-1,1):
        p.beam((s*.583,0,1.257),(s*.646,0,2.077),.201,BRASS,.44)
        p.rod((s*.474,0,2.072),(s*.878,0,2.072),.245,paint,14)
        p.rod((s*.869,0,2.072),(s*.93,0,2.072),.146,GOLD,12)
        p.ball((s*.93,0,2.072),(.039,.083,.083),IVORY,8)
    return Part("Rohr",(0,0,2.073),p)


def eis():
    sky="4293dc"
    frost="86edff"
    p=plinth(sky)
    q=carriage(p,sky)
    q.lathe((0,.844,2.073),[(.27,0),(.51,.21),(.605,.74),(.477,1.32),(.46,1.75),
                           (.526,1.85)],sky,10,(pi*.5,0,0),False)
    for y,r,tint in [(.565,.543,TIN),(.242,.60,IVORY),(-.273,.54,TIN),(-.904,.51,SILVER)]:
        q.ring((0,y,2.073),r,.067,tint,16,(pi*.5,0,0))
    for i,a in enumerate(angles(8)):
        v=V((cos(a),0,sin(a)))
        q.rod(V((0,-.283,2.073))+v*.52,V((0,-1.052,2.073))+v*.465,.064,frost,6)
    q.rod((0,-1.006,2.073),(0,-1.041,2.073),.408,NAVY,14)
    q.rod((0,-1.041,2.073),(0,-1.065,2.073),.274,frost,12)
    for s in (-1,0,1):
        q.lathe((s*.258,.323,2.366),[(.104,0),(.213,.373),(.134,.56),
                                      (.014,.829-.162*abs(s))],frost if s else SILVER,5,
                (-.24,s*.391,0),False)
    for s in (-1,1):
        q.ball((s*.18,-.247,2.583),(.192,.194,.085),SILVER,10)


def chili():
    p=plinth("f3531c")
    q=carriage(p,"b4242e")
    q.lathe((0,.895,2.073),[(.263,0),(.46,.129),(.588,.396),(.615,.88),
                           (.488,1.291),(.294,1.701),(.352,1.974)],"fc3828",16,(pi*.5,0,0))
    q.ring((0,-.877,2.073),.32,.058,BRASS,14,(pi*.5,0,0))
    q.ring((0,-1.076,2.073),.323,.051,GOLD,14,(pi*.5,0,0))
    q.rod((0,-1.079,2.073),(0,-1.10,2.073),.252,RUBY,14)
    q.rod((0,-1.10,2.073),(0,-1.11,2.073),.163,"ffb214",14)
    q.path([(0,.843,2.073),(0,1.028,2.26),(.034,.931,2.608),(.15,.644,2.794)], [.18,.126,.092,.057],PINE,9)
    for a in angles(6):
        v=V((cos(a),0,sin(a)))
        q.leaf((0,1.002,2.18),V((0,.321,2.073))+v*.677,.197,LEAF)
    # Fire crest and a glowering face behind the barrel.
    for i in (-1,0,1):
        q.path([(i*.198,-.054,2.434),(i*.222,-.119,2.728),(i*.25,.113,2.873),
                (i*.307,.247,3.126-.151*abs(i))],[.109,.185,.092,.012],GOLD if not i else "ff7621",9)
    for s in (-1,1):
        c=V((s*.249,-.48,2.447))
        q.ball(c,(.186,.108,.18),IVORY,12)
        q.ball(c+V((-.041*s,-.104,0)),(.057,.025,.076),INK,8)
        q.rod((s*.083,-.59,2.572),(s*.421,-.489,2.69),.048,BARK,7)
        q.ball((s*.421,-.249,2.457),.054,IVORY,8)


def box():
    p=plinth("344f9e")
    carriage_p=V((0,.45,2.035))
    p.lathe((0,0,1.085),[(.49,0),(.649,.11),(.534,.443),(.44,.55)],NAVY,12)
    p.ring((0,0,1.448),.54,.079,IVORY,12)
    p.box((0,.405,2.007),(1.116,.617,1.057),NAVY,bevel=.124)
    p.box((0,.703,2.075),(.815,.11,.696),RUBY,bevel=.103)
    p.ring(carriage_p-Y*.335,.495,.061,BRASS,14,(pi*.5,0,0))
    for s in (-1,1):
        p.rod((s*.495,.423,2.068),(s*.7,.423,2.068),.174,GOLD,10)
        p.ball((s*.704,.423,2.068),.112,IVORY,8)
    spring=Part("Feder",(0,.11,2.035),p)
    spring.path([(.253*cos(tau*i/9),.11-i*.011,2.035+.253*sin(tau*i/9))
                 for i in range(46)],.048,SILVER,6)
    q=Part("Faust",(0,-.36,2.035),p)
    q.rod((0,-.277,2.035),(0,-.561,2.035),.417,RED,12)
    q.rod((0,-.307,2.035),(0,-.488,2.035),.429,IVORY,12)
    q.ball((0,-.807,2.095),(.549,.505,.465),"ed2335",16,power=.72)
    q.ball((.44,-.68,1.839),(.231,.366,.244),RUBY,12,(-.133,0,.131))
    q.ball((-.202,-1.195,2.382),(.162,.057,.058),"ff8581",10,(.58,0,0))
    for i in (-1,0,1):
        q.box((i*.185,-.723,1.629),(.046,.28,.036),RUBY,bevel=.009)
    p.ball((0,.457,2.593),(.228,.233,.152),GOLD,12)
    p.ring((0,.457,2.583),.212,.031,BRASS,12)


def ventilator():
    p=plinth("1ea99d")
    teal="179f99"
    p.lathe((0,0,1.073),[(.546,0),(.605,.143),(.426,.345),(.264,.862)],teal,14)
    p.ring((0,0,1.302),.54,.056,GOLD,14)
    p.rod((0,.537,2.131),(0,-.378,2.131),.331,teal,16)
    p.ball((0,.543,2.131),(.345,.231,.346),BRASS,12)
    for y in [.012,.152,.338]:
        p.ring((0,y,2.131),.339,.031,NAVY,16,(pi*.5,0,0))
    for y in [-.154,-.599]:
        p.ring((0,y,2.131),.964,.066,teal,24,(pi*.5,0,0))
    for a in angles(8):
        v=V((cos(a),0,sin(a)))
        q=V((0,-.154,2.131))+v*.965
        p.rod(q,q-Y*.439,.042,GOLD,6)
        p.rod(q,V((0,.104,2.131))+v*.291,.029,TIN,6)
    blades=Part("Fluegel",(0,-.36,2.131),p)
    for i,a in enumerate(angles(5)):
        v=V((cos(a),0,sin(a)))
        blades.ball(blades.origin+v*.49,(.427,.069,.214),IVORY if i%2==0 else "97eecc",12,
                    (.384,-a-.39,0))
    blades.ball((0,-.573,2.131),(.268,.187,.268),GOLD,14)
    blades.ball((0,-.734,2.131),(.152,.078,.152),RED,10)
    p.ring((0,-.625,2.131),.788,.022,BRASS,20,(pi*.5,0,0))


def banane():
    p=plinth("7aaa29")
    p.lathe((0,0,1.096),[(.572,0),(.685,.192),(.542,.399),(.245,.682)],OAK,14)
    for a in angles(7):
        p.leaf(Z*1.651,radial(a)*.872+Z*1.197,.242,LEAF)
    for s in (-1,1):
        p.path([(0,0,1.371),(s*.372,0,1.806),(s*.762,0,2.081),(s*.855,0,2.816)],
               [.261,.199,.158,.138],WOOD,9)
        for h in range(3):
            p.ring((s*.849,0,2.678-h*.079),.145,.043,GOLD,10)
        p.ball((s*.855,0,2.818),.164,BARK,10)
        p.leaf((s*.855,0,2.851),(s*1.151,.249,3.022),.125,LEAF)
    pouch=Part("Schleuder",(0,0,2.582),p)
    for s in (-1,1):
        pouch.rod((s*.846,0,2.603),(s*.117,.66,2.302),.045,NAVY,7)
    pouch.ball((0,.635,2.314),(.279,.131,.253),BARK,10)
    fruit=Part("Frucht",(0,.424,2.381),pouch)
    for i,offset in enumerate([-.083,.038,.157]):
        path=[(-.459,.31+offset,2.613),(-.279,.376+offset,2.405),(0,.421+offset,2.318),
              (.278,.376+offset,2.385),(.436,.31+offset,2.594)]
        fruit.path(path,[.07,.121,.137,.112,.066],"ffd236" if i%2 else "ffeb45",9)
        fruit.rod(path[-1],(.475,.288+offset,2.685),.062,BARK,7)
        fruit.ball(path[0],.065,BRASS,7)
