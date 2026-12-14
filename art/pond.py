"""Marsh plants and waterside trees. The lily pads meet the water at zero."""
from math import sin, tau
from random import Random

from forms import Part, V, Z, angles, radial, BARK, IVORY, GOLD, PINE


def weide():
    p = Part("Weide")
    rng = Random(21)
    p.section("Trunk")
    p.path([(0,0,0),(0,0,.53),(.248,.18,1.3),(.088,.144,2.067),
            (-.273,-.174,3.456),(-.444,.076,4.647)],
            [.598,.435,.399,.336,.226,.139],"634331",9)
    for a in angles(8):
        v = radial(a)
        p.path([v*.232+Z*.694,v*.483+Z*.22,v*1.127+Z*.042],[.262,.18,.039],BARK,6)
    for i,a in enumerate(angles(9)):
        p.section(f"A_{1 if i<4 else 2}_{i//2}")
        v = radial(a)
        side = radial(a+tau/4)
        top = v*rng.uniform(1.335,1.843)+Z*rng.uniform(4.09,4.713)
        p.path([Z*(2.122+i*.123), v*.675+Z*3.179, top-v*.544-Z*.057,
                top+v*.763-Z*.241],[.224,.168,.132,.066],"654b36",7)
        p.ball(top,(1.187,1.075,1.069),rng.choice(["6f953c","578a49","7ea044"]),
               10,rot=(0,.35,a),smooth=False,shade=.61)
        for j in range(7):
            strand = v*rng.uniform(.458,1.037)+side*rng.uniform(-.779,.779)
            start = top+strand*.565+Z*.281
            length = rng.uniform(2.086,3.784)
            width = rng.uniform(.14,.308)
            tint = rng.choice(["52944a","80aa43","6e9a43","8eae49","527c49"])
            points = [start, top+strand+Z*.078,
                      top+strand*1.219-Z*(length*.329),
                      top+strand*1.088-Z*(length*.704),
                      top+strand*1.032-Z*length]
            p.path(points,[width*.8,width*1.181,width,width*.483,.019],tint,5)
            for k,src in enumerate(points[1:4]):
                s = 1 if k%2 else -1
                p.leaf(src,src+v*(width*1.598)+side*s*.279-Z*.74,
                       width*.54,"9abb4d" if j%2 else "87ad48")
    p.section("A_2_5")
    p.ball((0,0,5.064),(1.967,1.832,1.156),"85ac43",12,smooth=False,shade=.687)
    for a in angles(8):
        p.ball(radial(a)*1.153+Z*5.427,(.749,.688,.622),
               rng.choice(["9abf4a","7faa4c"]),8,smooth=False,shade=.48)


def birke():
    p = Part("Birke")
    rng = Random(177)
    p.section("Trunk")
    base = [V((0,0,0)),V((0,0,.7)),V((.141,0,2.634)),V((.202,.27,4.03)),
            V((.024,.329,5.012)),V((-.23,.389,6.593))]
    radii = [.253,.167,.142,.135,.091,.044]
    p.path(base,radii,"fff0dd",8)
    for i,(l,r) in enumerate(zip(base,base[1:])):
        for j in range(5):
            a = rng.uniform(0,tau)
            u = rng.uniform(.073,.93)
            mark = l.lerp(r,u)+radial(a)*(radii[i]*(1-u)+radii[i+1]*u)*.931
            p.ball(mark,(.036,rng.uniform(.047,.128),rng.uniform(.021,.069)),
                   "42373c",6,(.127,0,a))
    for j in range(12):
        p.section(f"A_{1 if j<6 else 2}_{j%3}")
        v = radial(j*2.39)
        end = v*rng.uniform(.834,1.413)*(1-.038*j)+Z*(3.28+j*.285)
        start = base[1].lerp(base[-2],.247+j*.062)
        p.path([start, start.lerp(end,.344), end],
               [.081,.042,.023],"57403a" if j%2 else "dbc8ab",5)
        for i in [0,1]:
            pt = end + v*i*.523 - Z*.234*i
            r = rng.uniform(.667,.861)-i*.189
            tint = rng.choice(["7da93a","b8be42","a4b83a","bad35a","8db747"])
            p.ball(pt,(r,r*.876,r*1.15),tint,8,rot=(0,(-1+2*i)*.219,2.39*j),
                   smooth=False,shade=.51)
            for a in angles(5):
                d = radial(a+j)
                p.leaf(pt+d*r*.458,pt+d*(r+.108)-Z*rng.uniform(.249,.623),
                       rng.uniform(.141,.227),tint)
    p.section("A_2_3")
    p.ball(base[-1],(.804,.781,.912),"afbd3c",9,smooth=False)


def schilf():
    p = Part("Schilf")
    rng = Random(515)
    for i in range(22):
        v = radial(i*2.39)
        stem = v*rng.uniform(.057,.321)
        tip = stem+v*rng.uniform(.084,.308)+Z*rng.uniform(.381,.856)
        p.path([stem-Z*.307,stem+Z*.179,tip-v*.053-Z*.254,tip],
               [.026,.054,.032,.003],rng.choice(["809c3a","719634","a5ba4a","638537"]),4)
        if i%5==0:
            end = stem+v*.134 + Z*rng.uniform(.658,.927)
            p.rod(stem-Z*.294,end,.018,"738339",5)
            p.rod(end-Z*.013,end+Z*.25,.042,BARK,7)
            p.ball(end+Z*.254,(.043,.043,.039),"b2753c",6)
            p.rod(end+Z*.253,end+Z*.356,.011,"906131",5)


def seerose():
    p = Part("Seerose")
    for x,y,z,r,angle,tint in [(0,0,.016,.312,.411,"3b895a"),(-.292,.162,.01,.151,2.305,PINE),
                              (.331,-.171,.009,.184,-1.815,"60a64f")]:
        o = V((x,y,z))
        rim = [o+radial(angle+i*.366)*r+Z*(.01+.006*sin(i*1.328)) for i in range(17)]
        p.strips([[o],rim,[o-Z*.011]],tint,smooth=False)
        for i in range(0,17,3):
            p.rod(o+Z*.004,o.lerp(rim[i],.866)+Z*.004,.004,"9ac65a",4)
    for k in range(2):
        for a in angles(9):
            v = radial(a+.343*k)
            side = v.cross(Z)
            points = [Z*.037, v*.099+Z*.046+side*.046,
                      v*(.177-.059*k)+Z*(.112+k*.055), v*.099+Z*.046-side*.046,
                      v*.104+Z*(.084+k*.019), v*.106+Z*.041]
            p.add(points,[(i,(i+1)%4,4) for i in range(4)]+[((i+1)%4,i,5) for i in range(4)],
                  IVORY if k else "ffb5c3",shade=.096)
    p.ball((0,0,.091),(.055,.055,.041),GOLD)
