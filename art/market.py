"""Orchard market, watermill and the guild balconies."""
from math import cos, sin, pi
from random import Random

from forms import (Part, angles, V, BARK, IVORY, GOLD, BRASS, OAK, HONEY, WOOD,
                   PINE, LEAF, RED, RUBY)
from village import (side, window, tiled_roof, threshold, STONE, FRAME, WALNUT, SIDES,
                     CREAM, JADE, CLAY, cottage)


def markt():
    p = Part("Markt")
    rng = Random(21)
    for s in (-1,1):
        for t in (-1,1):
            p.section("S_"+("N" if t>0 else "S")+("E" if s>0 else "W"))
            x,y = s*1.537,t*.749
            p.box((x,y,1.155),(.123,.127,2.31),WOOD)
            p.box((x,y,.179),(.218,.218,.358),FRAME,bevel=.047)
            p.beam((x,y,1.91),(x-s*.626,y,2.291),.095,OAK)
        p.section("Roof")
        p.box((s*1.532,0,2.273),(.143,1.919,.108),WALNUT)
        p.box((0,s*.77,2.289),(3.534,.149,.158),FRAME)
        p.section("Counter")
        p.box((0,s*.77,.756),(3.318,.153,.104),WOOD)
        p.section("Roof")
        p.beam((s*1.537,0,2.27),(s*1.537,0,2.866),.151,WOOD)
        for t in (-1,1):
            p.beam((s*1.537,0,3.005),(s*1.537,t*1.06,2.158),.107,WALNUT)
    p.rod((-1.958,0,3.057),(1.958,0,3.057),.078,FRAME)
    for s in (-1,1):
        p.ball((s*1.947,0,3.057),.102,GOLD)
    for i in range(13):
        x = (i-6)*.295
        color = RED if i%2==0 else IVORY
        p.section("Roof")
        for sign in (-1,1):
            # Gently sagging fabric with scalloped valances.
            p.strips([[(x-.1475,y*sign,z),(x+.1475,y*sign,z),
                       (x+.1475,y*sign,z-sign*.044),(x-.1475,y*sign,z-sign*.044)]
                      for y,z in [(0,3.123),(.376,2.776),(.781,2.501),(1.155,2.331)]],
                     color)
            p.box((x,sign*1.147,2.223),(.295,.093,.239),color)
            p.rod((x,sign*1.108,2.122),(x,sign*1.193,2.122),.147,color,10)
        p.section("Counter")
        p.box((x*.833,-.793,.448),(.237,.081,.778),WALNUT if i%2 else WOOD)
    p.box((0,-.806,.136),(3.251,.11,.14),FRAME)
    p.box((0,-.18,.867),(3.571,1.617,.142),OAK,bevel=.037)
    p.box((0,.584,1.342),(3.099,.309,.087),WOOD)
    for x in (-1.326,1.326):
        p.beam((x,.526,.914),(x,.602,1.332),.117,BARK)
    for i in range(7):
        x = (i-3)*.417
        p.lathe((x,.542,1.385),[(.138,0),(.147,.186),(.123,.24)],RUBY,9)
        p.rod((x,.542,1.62),(x,.542,1.696),.151,IVORY if i%2 else JADE,9)
        p.box((x,.397,1.503),(.122,.026,.076),IVORY)
    for crate in range(3):
        x = (crate-1)*1.096
        p.box((x,-.341,1.012),(.995,.936,.172),WALNUT)
        for s in (-1,1):
            p.box((x+s*.478,-.341,1.16),(.055,.939,.167),OAK)
            p.box((x,-.341+s*.435,1.171),(.965,.054,.143),WOOD)
        for row in range(4):
            for i in range(5):
                px = x+(i-2)*.178+rng.uniform(-.031,.031)
                y = -.336+(row-1.5)*.177+rng.uniform(-.027,.027)
                z = 1.243-.023*abs(i-2)+rng.uniform(-.036,.051)
                p.ball((px,y,z),rng.uniform(.09,.124),rng.choice([RED,RUBY,"d71928"]),8,shade=.43)
                if i%2==0:
                    p.rod((px,y,z+.065),(px+.031,y,z+.212),.009,PINE,4)
                    p.leaf((px+.031,y,z+.21),(px-.123,y+.026,z+.164),.047,LEAF)
    p.box((0,-.853,.51),(.977,.079,.623),FRAME,bevel=.042)
    p.box((0,-.903,.51),(.871,.038,.527),IVORY)
    for s in (-1,1):
        p.ball((s*.128,-.946,.443),(.131,.048,.125),RED)
        p.rod((s*.128,-.956,.476),(0,-.952,.697),.018,PINE,6)
        p.leaf((0,-.961,.706),(s*.261,-.953,.63),.071,LEAF)


def millwheel():
    p = Part("Rad",(4.061,0,.91))
    p.section("W_E_Rad")
    center = p.origin
    p.rod((3.21,0,.91),(4.844,0,.91),.236,WALNUT,14)
    p.rod((4.796,0,.91),(4.883,0,.91),.236,BRASS,12)
    p.rod((4.872,0,.91),(4.927,0,.91),.129,FRAME,8)
    for sign in (-1,1):
        hub = center+V((sign*.414,0,0))
        p.ring(hub,2.235,.153,WALNUT,24,(0,pi/2,0),8)
        p.ring(hub,2.49,.117,WOOD,24,(0,pi/2,0),8)
        p.ring(hub,1.166,.084,FRAME,16,(0,pi/2,0))
        p.rod(hub-V((.127,0,0)),hub+V((.127,0,0)),.379,FRAME,12)
        p.ring(hub+V((sign*.134,0,0)),.316,.064,BRASS,12,(0,pi/2,0))
        for a in angles(12):
            d = V((0,cos(a),sin(a)))
            p.beam(hub,hub+d*2.589,.185,WOOD)
            p.rod(hub+d*2.218,hub+d*2.218+V((sign*.21,0,0)),.075,BRASS,8)
    for i,a in enumerate(angles(24)):
        d = V((0,cos(a),sin(a)))
        p.box(center+d*2.437,(1.075,.535,.137),OAK if i%2 else WOOD,(a,0,0),.023)
        p.box(center+d*2.162,(.876,.088,.649),WALNUT,(a,0,0))


def muhlhaus():
    p = Part("Muehlenhaus")
    w,d = 3.346,2.828
    rng = Random(369)
    p.shell((0,0,1.182),(2*w-.138,2*d-.145,2.365),STONE[0])
    p.shell((0,0,3.681),(2*w,2*d,2.685),"e8c19a")
    p.shell((0,0,4.237),(2*w+.061,2*d+.04,1.545),IVORY)
    for i,a in enumerate(angles(4)):
        p.section(SIDES[i])
        with side(p,a):
            width,depth = (w,d) if i%2==0 else (d,w)
            for row in range(6):
                n = 7+int(row%2)
                for k in range(n):
                    x = width*((2*k+1)/n-1)
                    p.box((x,-depth+.073,.199+row*.379),
                          (2*width/n-.014,.311,.374),rng.choice(STONE),bevel=.039)
            for h in (2.31,3.44,4.976):
                p.box((0,-depth,h),(2*width+.217,.238,.186),FRAME)
            for j in range(5):
                x = (j-2)*(width-.122)/2
                p.box((x,-depth-.039,3.76),(.16,.199,2.825),BARK)
                if j<4:
                    p.beam((x,-depth-.069,2.305),
                           (x+width*.451,-depth-.07,3.429),.132,WALNUT)
            if i==0:
                threshold(p,-1.34,-depth-.055)
            if i!=1:
                for s in (-1,1):
                    window(p,s*width*.632,-depth-.074,4.173,JADE,rng,True)
                window(p,1.379,-depth-.087,1.28,WALNUT,rng,i==0)
            else:
                p.box((0,-depth-.154,.964),(1.314,.243,1.729),FRAME)
                p.ring((0,-depth-.34,.91),.461,.085,BRASS,12,(pi/2,0,0))
    tiled_roof(p,w,d,5.044,7.316,rng)
    for s in (0,pi):
        p.section("D_GiebelS" if s==0 else "D_GiebelN")
        with side(p,s):
            window(p,0,-d,5.817,"a24236",rng,False)
            p.rod((0,-d,6.476),(0,-d-.872,6.476),.084,FRAME)
            p.path([(0,-d-.772,6.476),(0,-d-.772,5.878),
                    (.074,-d-.764,5.731)],.032,WOOD)
            p.box((0,-d-.772,5.571),(.582,.478,.421),HONEY,bevel=.12)
            for x in (-.164,.164):
                p.box((x,-d-.771,5.565),(.069,.474,.441),WALNUT)
    # Toasted grain bags under the awning.
    p.section("S")
    for i in range(3):
        x,y = 1.842+.424*i,-d-.382-.14*(i%2)
        p.ball((x,y,.404),(.293,.327,.408),CREAM,10,power=.757)
        p.rod((x,y,.737),(x,y,.945),.088,HONEY,9,.163)
        p.ring((x,y,.819),.119,.031,FRAME,10)
    p.box((1.838,-d-.376,2.349),(2.968,1.148,.123),WALNUT,(.284,0,0))
    for j in range(8):
        p.box((.57+j*.366,-d-.377,2.446),(.354,1.173,.093),CLAY[j%6],(.284,0,0))
    millwheel()


def hausblau():
    cottage(False,"blau")


def hausrosa():
    cottage(False,"rosa")
