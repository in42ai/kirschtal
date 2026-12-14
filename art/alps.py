"""A continuous, inward-facing panorama in metres. +Y follows the gorge north."""
from math import cos, floor, pi, sin, tau
from random import Random

from forms import Part, V, Z, rgb


def ramp(lo, hi, x):
    t = min(1, max(0, (x-lo)/(hi-lo)))
    return t*t*(3-2*t)


def lerp(a, b, t):
    return a+(b-a)*t


def direction(a):
    return V((sin(a),cos(a),0))


def profile(n, rng):
    """A closed, piecewise linear field on the azimuth."""
    heights = [rng.uniform(-1,1) for i in range(n)]
    def at(a):
        u = a*n/tau
        i = floor(u)
        return lerp(heights[i%n],heights[(i+1)%n],u-i)
    return at


def apron(a, t):
    # The grass skirt starts under the square edge of the playable valley.
    v = direction(a)
    d = 63.34/max(abs(v.x),abs(v.y))
    x, y = (v*d)[:2]
    north = ramp(11,28,y)*9+ramp(33,64,y)*18
    pasture = 3 + 2*ramp(-13,-49,y) + 8*ramp(18,56,x)
    h = north + pasture*ramp(55,23,y) - 13*ramp(11,3,abs(x))*ramp(22,51,y)
    # Run the skirt beneath the brook and its source rocks on the east edge.
    h -= 16*ramp(18,9,abs(y+31))*ramp(52,63,x)
    z = lerp(h-8,25+5*cos(a)+6*sin(3*a)-7*ramp(0,1,-v.y),t)
    return v*lerp(d,94,t) + Z*(z + 2*sin(17*a)*t)


def meadow(a, t):
    v = direction(a)
    foot = apron(a,1)
    ridge = 32 + 11*cos(a) + 5*sin(6*a) + 4*sin(11*a+.6) + 5*sin(4*a+2)
    ridge += 4*sin(17*a) + 2*sin(23*a+.81) - 11*ramp(.45,0,abs(sin(a)))
    width = 25 + sin(7*a)*5
    return v*(94+t*width) + Z*lerp(foot.z,ridge,t)


def hills(p, rng):
    n = 192
    pts, faces, colors = [], [], []
    for row in range(10):
        for i in range(n):
            a = tau*i/n
            v = apron(a,row/4) if row<4 else meadow(a,(row-4)/5)
            if row:
                v.z += rng.uniform(-.72,.72)
            pts.append(v)
            hue = lerp(V(rgb("99b95b")),V(rgb("32635e")),min(1,row/7))
            hue *= 1 + .21*sin(a*12) + .11*sin(23*a+row) + rng.uniform(-.065,.065)
            colors.append(hue)
            if row:
                j,k = row*n+i,row*n+(i+1)%n
                faces.extend([(j-n,k-n,j),(k-n,k,j)])
    p.add(pts,faces,colors,True,0)
    # Dense silhouettes on the crests, with clearings opening towards the valley.
    for i in range(1210):
        a = rng.uniform(0,tau)
        t = rng.uniform(.033,1)
        if sin(11*a+t) + .7*sin(23*a+t*.5) < -.95 and rng.random()<.814:
            continue
        base = meadow(a,t)-Z*.658
        size = rng.uniform(3.92,10.64)*(1-.39*t)
        r = size*rng.uniform(.135,.219)
        across = direction(a+pi/2)
        silhouette = [(-.039,0),(.039,0),(.039,.198),(1,.114),(.487,.462),(.839,.381),
                      (.281,.739),(.494,.689),(0,1),(-.492,.639),(-.243,.713),
                      (-.8,.371),(-.414,.475),(-.969,.126),(-.039,.212)]
        shadow = V(rgb(rng.choice(["113c34","133c30","215747","1a493e"])))
        bright = V(rgb(rng.choice(["336456","487448","2a5a55","48845c"])))
        pts = [base+across*x*r+Z*z*size for x,z in silhouette]
        pts.append(base-direction(a)*.35*r+Z*.465*size)
        colors = [lerp(shadow,bright,z*.67-x*.245) for x,z in silhouette]+[bright]
        p.add(pts,[(j,(j+1)%15,15) for j in range(15)],colors,True,0)


def ridges(p, rng, far):
    # Hand-shaped massifs and saddles, then progressively finer fluting.
    knots = ([(0,91),(6,108),(10,102),(15,123),(18,116),(21,117),(26,88),(34,79),
              (43,111),(54,87),(63,105),(70,91),(75,96),(84,72),(94,98),(98,96),
              (111,71),(124,68),(134,85),(142,60),(156,76),(168,71),(177,79),
              (184,60),(191,63),(199,58),(207,77),(216,65),(225,89),(246,72),
              (263,94),(272,79),(281,104),(287,107),(299,77),(312,86),(322,114),
              (331,84),(339,96),(345,118),(351,107),(360,91)]
             if far else
             [(0,44),(4,57),(13,56),(26,73),(31,79),(37,59),(50,69),(59,62),
              (72,51),(81,61),(93,39),(103,64),(108,59),(112,65),(131,39),
              (142,54),(156,40),(165,52),(177,38),(190,46),(211,36),(222,59),
              (236,43),(249,63),(261,49),(274,65),(288,48),(300,70),(305,68),
              (311,76),(330,51),(337,61),(348,50),(354,54),(360,44)])
    broad, cuts, spurs, teeth, chips = (profile(n,rng) for n in (15,49,92,196,379))
    sun = V((-.78,-.32,.59)).normalized()
    n = 482 if far else 344
    cols = []
    for i in range(n):
        a = tau*i/n
        degrees = i*360/n
        j = next(index for index,(u,_) in enumerate(knots) if u>degrees)
        u0,z0 = knots[j-1]
        u1,z1 = knots[j]
        crest = lerp(z0,z1,(degrees-u0)/(u1-u0))
        crest += 6*cuts(a) + 4.3*spurs(a) + 2.8*teeth(a) + 1.8*chips(a)
        distance = (211 if far else 159) + 8*broad(a) + 3*cuts(a)
        snowline = (92 if far else 74) - 23*ramp(.1,1,-cos(a))
        snowline += 8*cuts(a+.13) + 6*teeth(a) + 4*chips(a)
        # Each rib twists towards its own foot, breaking up vertical stripes.
        col = []
        for t in (0,.29,.47,.594,.703,.794,.871,.941,1):
            arg = a+(.127*broad(a)+.031*sin(9*a))*(1-t)
            relief = 9*spurs(a) + 5*teeth(a+t*.011) + 2*chips(a)
            r = lerp(163 if far else 105,distance,t)
            r += (relief+rng.uniform(-1.28,1.28))*sin(pi*t)
            z = lerp(8,crest,t) + (5*cuts(a+.046*t) + rng.uniform(-2.2,2.2))*sin(pi*t)
            col.append((direction(arg)*r+Z*z, snowline))
        cols.append(col)
    for i,c in enumerate(cols):
        d = cols[(i+1)%n]
        for j in range(1,len(c)):
            tl,tr,bl,br = c[j],d[j],c[j-1],d[j-1]
            pairs = [(bl,br,tl),(tl,br,tr)] if rng.random()<.5 else [(bl,br,tr),(tl,bl,tr)]
            for tri in pairs:
                pts = [pt for pt,h in tri]
                norm = (pts[1]-pts[0]).cross(pts[2]-pts[0]).normalized()
                bright = ramp(-.43,.71,sun.dot(norm))
                altitude = sum(v.z for v in pts)/3
                snow = sum(v.z-s for v,s in tri)/3
                if snow + 17*(norm.z-.507) > 0:
                    dark, light = "b3cde4","fff6e2"
                elif altitude<39 and not far:
                    dark, light = "19394b","4c7b66"
                elif far:
                    dark, light = "364268","9eacbd"
                else:
                    dark, light = "203853","767f91"
                color = lerp(V(rgb(dark)),V(rgb(light)),bright)
                color *= rng.uniform(.885,1.054)
                p.add(pts,[(0,1,2)],[color]*3,True,.078)


def alpen():
    rng = Random(4731)
    landscape = Part("Alpen")
    hills(landscape,rng)
    ridges(landscape,rng,False)
    ridges(landscape,rng,True)
