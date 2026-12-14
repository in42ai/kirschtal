"""Mossy limestone spring, facing west at the eastern edge of the mill pond."""
from math import cos, sin
from random import Random

from forms import Part, V, Z, angles, radial, PINE, LEAF, BARK


def quelle():
    p = Part("Quelle")
    rng = Random(122)
    limestone = ["827570","756963","938778","968a77","706766","8e7c68"]
    moss = ["697c3b","779241","516634","8aa847","586d37"]

    def stone(x, z, low, high, rx, rz, color, cap=False):
        # z is the Godot depth here. Keep the shot-clear strip beneath the lip.
        rings = []
        shape = [(cos(a)*rng.uniform(.91,1.08),sin(a)*rng.uniform(.934,1.09))
                 for a in angles(10)]
        lean = rng.uniform(-.29,.29)
        for t, scale in [(0,.72),(.126,1),(.829,.95),(1,.72)]:
            edge = []
            for dx,dz in shape:
                u = x + rx*scale*dx + t*.18
                v = z + rz*scale*dz + t*lean
                h = low + (high-low)*t + rng.uniform(-.048,.048)
                if h>-.2:
                    u = max(u,.037)
                if -.89 < v < 2.89 and h<6.56:
                    u = max(u,.241)
                edge.append(V((u,-v,h)))
            rings.append(edge)
        p.strips(rings,color,False,shade=.45)
        if cap:
            top = rings[-1]
            middle = sum(top,V())/len(top)
            lower = [a.lerp(b,.6)+V((-.041,0,-.076)) for a,b in zip(rings[-2],top)]
            p.strips([lower,[pt+Z*.124 for pt in top],
                      [pt.lerp(middle,.462)+Z*.261 for pt in top]],
                     rng.choice(moss),False,shade=.49)
            for i in [3,4,5,6]:
                tip = lower[i] + Z*.108
                p.ball(tip,(.233,.312,rng.uniform(.15,.43)),rng.choice(moss),6,smooth=False)
        return rings[-1]

    # Backfill along the entire pond bed. Two recessed banks flank the cascade.
    p.box((4.111,0,-4.167),(7.576,31.356,14.666),"615b52")
    p.box((4.786,-.876,3.376),(7.619,22.938,5.576),"655755")
    p.box((1.977,-1,5.998),(3.924,3.945,.632),"675952",bevel=.083)
    p.box((4.287,-1,6.298),(8.738,3.248,.104),"459d9c")
    for j in range(7):
        stone(7.716,-2.445+j*1.126,5.477,rng.uniform(6.451,7.625),
              1.362,1.14,rng.choice(limestone),True)
    for j in range(14):
        z = -15+j*2.319
        stone(1.122,z,-11.44,-.946,1.952,2.139,rng.choice(limestone))
        stone(1.883,z,-2.014,3.822,1.993,1.92,rng.choice(limestone),True)
        stone(.044,z,-2.848,-.343,1.324,1.539,rng.choice(limestone))
    for sign in (-1,1):
        for i in range(6):
            z = 1+sign*(3.627+i*2.33)
            top = [9.56,11.86,10.48,9.047,7.406,5.52][i]+rng.uniform(-.49,.464)
            stone(4.036,z,2.461,top,3.288,2.101,rng.choice(limestone),True)
            stone(1.791,z,2.614,top*.791,1.764,1.824,rng.choice(limestone),True)
            for j in range(3):
                base = V((rng.uniform(.862,1.375),-z+rng.uniform(-.724,.724),top*.788))
                for a in angles(8):
                    p.leaf(base,base+radial(a)*.577+Z*rng.uniform(.248,.95),
                           rng.uniform(.092,.205),rng.choice([PINE,LEAF,"95ae49"]))
                p.path([base,base-V((.521,.099,.053)),base-V((.806,.136,.413)),
                        base-V((.793,.112,1.307))],[.109,.115,.084,.013],rng.choice(moss),5)
            if i in (0,1,2,4,5):
                trunk = V((rng.uniform(3.094,4.958),-z,top-.428))
                height = min(rng.uniform(3.51,5.594),14.953-top)
                p.rod(trunk,trunk+Z*height*.831,.144,BARK,7,.057,False)
                for k in range(5):
                    root = trunk+Z*height*(.237+k*.14)
                    w = height*(.239-.03*k)
                    edge = [root+radial(a+k*.39)*w*rng.uniform(.84,1.218)
                            +Z*(.267 if n%2 else -.234) for n,a in enumerate(angles(14))]
                    p.strips([[root],edge,[root+Z*height*.296]],rng.choice(
                        ["275342","214837","2a6245","305843"]),False,shade=.51)
    for i in range(6):
        x = .117+rng.uniform(.123,.244)
        p.ball((x,1.293-i*.872,5.765),(.159,.523,.378),"5f6650",8,smooth=False)

    for vertex in p.points:
        if vertex.z>-.24 and abs(vertex.y+1)<1.725 and vertex.z<6.229:
            vertex.x = max(vertex.x,.033)
