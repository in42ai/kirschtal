"""Festival costumes, hand weapons and the buried cherry treasury."""
from math import sin, cos, pi
from forms import (Part, angles, radial, Z, V, BARK, GOLD, BRASS, OAK, HONEY, RED,
                   RUBY, NAVY, INK, IVORY, LEAF, TIN, SILVER)

TEAL="12cbb3"


def outfits():
    crown=Part("Krone")
    crown.lathe((0,0,1.56),[(.367,0),(.342,.13),(.36,.17)],GOLD,20)
    crown.ball((0,0,1.69),(.334,.334,.208),RUBY,16)
    crown.ring((0,0,1.569),.354,.037,IVORY,24)
    for a in angles(10):
        v=radial(a)
        crown.rod(v*.332+Z*1.695,v*.368+Z*1.9,.093,GOLD,6,.021)
        crown.ball(v*.368+Z*1.9,.04,GOLD)
        crown.ball(v*.35+Z*1.659,.045,TEAL,8,power=.66)
    crown.ball((0,0,1.92),.072,GOLD)
    hood=Part("Fuchs")
    hood.ball((0,0,1.615),(.405,.371,.211),"eb5724",18)
    hood.ball((0,-.32,1.604),(.123,.091,.088),IVORY)
    hood.ball((0,-.406,1.619),(.046,.032,.031),INK)
    for s in (-1,1):
        hood.ball((.187*s,-.308,1.649),(.031,.023,.047),INK)
        hood.rod((s*.19,0,1.716),(s*.307,0,1.989),.14,"eb5724",6,.013)
        hood.rod((s*.203,-.092,1.759),(s*.292,-.031,1.938),.061,"ffac83",5,.01)
        hood.ball((s*.354,0,1.477),(.075,.111,.169),IVORY)
    cape=Part("Umhang")
    cape.lathe((0,0,.61),[(.331,0),(.332,.11),(.271,.44),(.307,.51)],NAVY,16)
    cape.box((0,.268,.768),(.78,.087,.87),RUBY,(-.23,0,0),.04)
    cape.box((0,.365,.373),(.790,.094,.053),GOLD,(-.23,0,0),.016)
    for s in (-1,1):
        cape.ball((s*.279,-.044,1.096),(.147,.202,.093),GOLD,12)
        cape.beam((s*.26,-.148,1.079),(0,-.327,.984),.041,GOLD)
    for a in angles(5):
        cape.rod((0,-.352,.868),(.103*sin(a),-.352,.868+.103*cos(a)),.044,GOLD,5,.004)
    cape.ball((0,-.361,.868),.041,TEAL)
    bee=Part("Biene")
    bee.ball((0,0,.852),(.359,.291,.299),GOLD,16)
    for h in (.727,.883,1.017):
        bee.lathe((0,0,h),[(.347-.83*(h-.831)**2,0),(.35-.88*(h-.804)**2,.056)],INK,16)
    for s in (-1,1):
        bee.ball((s*.293,.306,1.049),(.156,.051,.306),"c2faff",12,(0,s*.69,0))
        bee.ball((s*.251,.324,.856),(.125,.042,.237),"83dfe1",12,(0,s*1.61,0))


def weapons(start):
    for name in ("Lutscher","Axt"):
        tool=Part(name)
        tool.rod(start+V((-.061,-.12,-.231)),(.415,.578,.132),.039,IVORY if name=="Lutscher" else BARK)
        tool.rod((.391,.53,-.115),(.409,.571,.019),.048,GOLD)
        if name=="Lutscher":
            c=V((.415,.578,.146))
            tool.rod(c+V((0,-.037,0)),c+V((0,.037,0)),.194,RED,22)
            for s in (-1,1):
                pts=[c+V((.005*i*cos(i*.36),s*.041,.005*i*sin(i*.36))) for i in range(1,38)]
                tool.path(pts,.02,IVORY,6)
            tool.ring(c,.189,.026,RUBY,24,(pi/2,0,0))
            tool.leaf((.409,.584,-.05),(.265,.579,.01),.05,TEAL)
        else:
            tool.rod((.415,.578,.022),(.415,.578,.29),.055,BRASS,8,.039)
            for s in (-1,1):
                for i in range(6):
                    a=i/5-.5
                    edge=(.415+s*(.247-.21*a*a),.578,.156+a*.344)
                    tool.beam((.415,.578,.156+a*.10),edge,.065,TIN,.049)
                    tool.ball(edge,(.036,.045,.056),SILVER)
            tool.ball((.415,.578,.158),.081,GOLD,10)
            tool.ball((.415,.508,.158),.047,TEAL,8)


def schatz():
    base=Part("Truhe")
    base.box((0,0,.28),(.93,.678,.536),BARK,bevel=.043)
    lid=Part("Deckel",(0,.341,.544))
    lid.box((0,0,.639),(.933,.683,.197),RUBY,bevel=.043)
    for s in (-1,1):
        for j in range(3):
            base.box((0,s*.339,.119+j*.145),(.914,.024,.13),OAK,bevel=.012)
        for obj,h,z in [(base,.518,.28),(lid,.207,.641)]:
            obj.box((s*.327,0,z),(.078,.726,h),GOLD,bevel=.018)
            for side in (-1,1):
                obj.ball((s*.327,.373*side,z),.023,BRASS,8)
    base.box((0,-.375,.454),(.177,.059,.168),GOLD,bevel=.018)
    base.ball((0,-.409,.469),(.035,.013,.047),BARK)
    for i in range(24):
        base.rod((.37*sin(i*3),.24*cos(i*7),.53),(.37*sin(i*3),.24*cos(i*7),.563+.019*(i%3)),.091,GOLD if i%2 else HONEY,10)
    for s in (-1,1):
        lid.ball((s*.06,0,.731),.058,RED)
        lid.rod((s*.06,0,.774),(0,.109,.774),.012,LEAF)
