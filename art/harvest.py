"""Orchard tools and gloves, seen in the direction of +Y."""
from math import cos, sin, pi
from random import Random

from forms import (Part, angles, radial, V, Y, Z, OAK, HONEY, BARK, WOOD,
                   INK, RED, IVORY, LEAF, GOLD, RUBY, BRASS, TIN, SILVER, NAVY)

TEAL = "259a92"
FRONT = (pi/2,0,0)


def bowlingei():
    p = Part("Schale")
    # Keep the contact point centred as the egg rolls.
    p.ball((0,0,0),(.5,.5,.58),IVORY,24)
    rng = Random(485)
    for i in range(56):
        t = rng.uniform(-1.3,1.3)
        v = radial(rng.random()*2*pi)*cos(t)+Z*sin(t)
        r = rng.uniform(.009,.042)
        p.ball(v*V((.493,.493,.573)),(r,r,.017),[OAK,BRASS,WOOD][i%3],6,
               v.to_track_quat('Z','Y'))
    for x,z in [(-.137,.278),(.137,.278),(0,.064)]:
        v = V((x,-.38,z)).normalized()
        at = v*V((.5,.5,.58))
        rot = v.to_track_quat('Z','Y')
        p.ring(at,.071,.021,HONEY,12,rot)
        p.ball(at,(.068,.068,.011),INK,12,rot)


def hand(s):
    p = Part("HandL" if s<0 else "HandR",(s*.269,0,-.116))
    wrist = V((s*.371,.366,-.309))
    elbow = V((s*.424,.159,-.336))
    p.ball(p.origin,(.128,.14,.153),IVORY)
    p.rod(p.origin,elbow,.114,IVORY,10,.122)
    p.ball(elbow,.126,TEAL,12)
    p.rod(elbow,wrist,.122,TEAL,10,.086)
    p.rod(elbow.lerp(wrist,.46),elbow.lerp(wrist,.78),.128,NAVY,12,.111)
    p.rod(elbow.lerp(wrist,.69),elbow.lerp(wrist,.83),.124,GOLD,12,.112)
    p.rod(elbow.lerp(wrist,.83),wrist,.112,BARK,12,.101)
    p.ball((s*.356,.445,-.287),(.121,.12,.099),WOOD,14,power=.73)
    for j in range(4):
        p.ball((s*(.298+.039*j),.511,-.277),(.032,.068,.076),
               OAK,10,(.25,0,0),power=.8)
    p.ball((s*.272,.426,-.239),(.057,.079,.047),HONEY,10,(.37,s*.2,0))
    p.ball((s*.393,.419,-.196),(.049,.051,.011),BARK)
    p.ball((s*.393,.419,-.189),(.033,.035,.01),GOLD)


def ernte():
    hand(-1)
    hand(1)
    picker = Part("Pfluecker")
    start = V((.352,.468,-.278))
    from fair import weapons
    weapons(start)
    def stick(p):
        p.rod(start+V((-.061,-.12,-.231)),start+V((.065,.11,.271)),.033,WOOD,10)
        p.rod((.386,.53,-.147),(.415,.578,-.011),.046,BRASS,10)
    stick(picker)
    center = V((.415,.578,-.022))
    for a in angles(6):
        vec = radial(a)
        picker.path([center+vec*.032,center+vec*.117+Z*.069,
                     center+vec*.128+Z*.166,center+vec*.103+Z*.218],.013,TIN,6)
        picker.ball(center+vec*.103+Z*.218,.018,GOLD,8)
    picker.ring(center+Z*.127,.122,.022,RED,12)
    picker.leaf(center+Z*.004,center+V((-.177,-.073,.093)),.048,LEAF)
    shovel = Part("Spaten")
    stick(shovel)
    shovel.strips([[(.415,.578,-.045)]]+
                  [[(.415+x*w,.579+y,.024+z) for x,y in
                    [(-1,.014),(0,-.022),(1,.014),(1,.031),(0,-.001),(-1,.031)]]
                   for z,w in [(0,.13),(.136,.117),(.227,.017)]],TIN,False)
    shovel.box((.415,.59,.022),(.284,.071,.043),SILVER,bevel=.012)
    shovel.rod((.414,.543,.017),(.413,.555,.178),.019,SILVER,8,.004)
    mallet = Part("Hammer")
    stick(mallet)
    mallet.rod((.241,.59,.046),(.592,.59,.046),.11,OAK,12)
    for x in [.269,.569]:
        mallet.rod((x-.017,.59,.046),(x+.017,.59,.046),.119,BRASS,12)
        mallet.ball((x,.471,.046),.013,GOLD,8)
    mallet.ring((.417,.486,.044),.061,.012,IVORY,12,FRONT)
    pit = Part("Kern")
    pit.ball((.359,.515,-.091),(.169,.171,.189),WOOD,16)
    for a in angles(8):
        pit.path([V((.359,.515,-.091))+radial(a)*.169*cos(t)+Z*.189*sin(t)
                  for t in (-1.4,-.9,-.45,0,.45,.9,1.4)],.009,OAK)
    pit.leaf((.368,.507,.088),(.229,.409,.166),.055,LEAF)
    # A hand-cranked cider mill with a pinwheel of apple slices.
    press = Part("Presse")
    press.path([(.359,.476,-.402),(.359,.48,-.205),(.341,.62,-.165)],.059,TEAL,10)
    press.ball((.332,.688,-.168),(.226,.246,.197),RED,16,power=.78)
    press.ring((.332,.721,-.168),.218,.023,GOLD,20,FRONT)
    press.ring((.332,.587,-.168),.215,.024,RUBY,20,FRONT)
    cut = V((.332,.91,-.168))
    press.ring(cut,.142,.017,RED,16,FRONT)
    press.ball(cut,(.14,.033,.14),IVORY,16)
    for a in angles(5):
        direction = V((cos(a),0,sin(a)))
        press.ball(cut+Y*.03+direction*.069,(.033,.013,.017),BARK,8,(0,-a,0))
    press.lathe((.352,.56,-.05),[(.092,0),(.139,.061),(.144,.096)],BRASS,14)
    press.ring((.352,.56,.046),.139,.014,GOLD)
    for x,y,z in [(.4,.543,.089),(.293,.561,.074),(.354,.534,.175)]:
        press.ball((x,y,z),(.078,.078,.073),RED,12,power=.8)
        press.rod((x,y,z+.055),(x+.011,y,z+.112),.009,BARK)
        press.leaf((x,y,z+.081),(x-.068,y-.055,z+.107),.031,LEAF)
    pivot = V((.332,.418,-.171))
    wheel = Part("Wirbel",pivot,press)
    wheel.ring(pivot,.154,.018,GOLD,18,FRONT)
    for i,a in enumerate(angles(6)):
        v = V((cos(a),0,sin(a)))
        rot = (0,-a,0)
        wheel.ball(pivot+v*.132,(.107,.046,.069),RED if i%2 else "91cb34",12,rot)
        wheel.ball(pivot+v*.127-Y*.021,(.096,.036,.059),IVORY,12,rot)
        wheel.ball(pivot+v*.151-Y*.055,(.029,.009,.014),BARK,8,rot)
    wheel.ball(pivot-Y*.034,(.074,.039,.074),TEAL,12)
    wheel.ring(pivot-Y*.051,.063,.011,GOLD,12,FRONT)
    wheel.ball(pivot-Y*.068,.029,GOLD)
