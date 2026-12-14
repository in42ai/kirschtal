"""Orchard and alpine trees. Both crowns fit in a single mesh with the trunk."""

from math import tau
from random import Random

from forms import Part, V, Z, angles, radial, BARK, LEAF, PINE, RED, RUBY


def kirsche():
    rng = Random(95744)
    p = Part("Kirsche")
    p.section("Trunk")
    trunk = [V(v) for v in [(0,0,0),(0,0,.53),(.031,.01,1.121),(-.21,.09,1.926),
                             (-.249,.121,2.351),(-.157,.054,2.979),(.314,.133,3.966)]]
    p.path(trunk,[.448,.314,.273,.241,.194,.163,.077],BARK,9)
    for i,a in enumerate(angles(6)):
        v = radial(a)
        p.path([Z*.504+v*.061,v*.371+Z*.107,v*.738+Z*.032],
               [.147,.111,.032], BARK if i%2 else "794524",5)
    for j in range(8):
        p.section(f"A_{j%2+1}_{j//4}")
        s = 1 if j%2==0 else -1
        a = j*2.39
        v, side = radial(a), radial(a+tau*.25)
        end = v*rng.uniform(1.34,1.834)+ Z*(3.429+s*.394+rng.uniform(-.135,.135))
        branch = [trunk[j%2+2], v*.663+Z*(2.236+.184*s), end-v*.463-Z*.747, end]
        p.path(branch,[.193,.148,.104,.051],BARK if j%3 else "82432a")
        fork = end-v*.127+side*.72-Z*.202
        p.path([branch[1],fork-side*.237-Z*.471,fork],[.082,.064,.034],BARK,5)
        for k,pos in enumerate((end, fork, end-v*.69+Z*.257)):
            hue = ("4d8c38","709a32","8cb036","487733","618d31")[(j+k)%5]
            r = rng.uniform(.739,.863)
            p.ball(pos,(r,r*.991,r*rng.uniform(.78,.952)),hue,
                   8,(.161*s,.151,a),smooth=False,shade=.66)
            for i in range(6):
                a2 = a + i*1.047
                l = radial(a2)
                pt = pos + l*r*.746 + Z*r*rng.uniform(-.23,.7)
                p.leaf(pt.lerp(pos,.4),pt + l*.387 + Z*rng.uniform(-.177,.164),.164,
                       rng.choice(["8cad34","679739","68952c","afc949"]))
        for i in range(8):
            pos = end if i%2 else fork
            delta = rng.uniform(-.81,.81)
            stem = pos + radial(a+delta)*.739 + Z*rng.uniform(-.32,.361)
            if i>=6:
                stem = pos + radial(a+delta)*.466 + Z*rng.uniform(.717,.912)
                p.leaf(stem-v*.186-Z*.251,stem+side*.066,.097,"84b343")
            p.leaf(stem,stem+side*.317+v*.171-Z*.049,.101,LEAF)
            for s in (-1,1):
                center = stem + v*.121+side*s*.096 - Z*rng.uniform(.196,.274)
                p.rod(stem,center,.016,PINE,3)
                p.ball(center,rng.uniform(.111,.148),rng.choice([RED,RUBY,"ff382b"]),6,shade=.48)
    p.section("A_2_2")
    p.ball((-.085,.073,4.14),(1.226,1.169,.966),"7eaa36",10,smooth=False,shade=.547)
    for i, a in enumerate(angles(11)):
        v = radial(a)
        pt = v*rng.uniform(.529,1.054)+Z*(4.843+rng.uniform(-.343,.014))
        p.ball(pt,(.39,.362,.309),rng.choice(["6ba13b","98b73a","8dad31"]),7,smooth=False)
        p.leaf(pt,pt+v*.278+Z*.367,.162,"adc843")
        if i%2:
            p.ball(pt+v*.301+Z*.137,.134,RED,6)
            p.ball(pt+v*.389,.146,RUBY,6)


def tanne():
    p = Part("Tanne")
    rng = Random(6212)
    p.section("Trunk")
    p.rod((0,0,0),(.143,-.097,6.51),.258,BARK,8,.054,False)
    for a in angles(5):
        p.rod(Z*.45,radial(a)*.475+Z*.055,.138,"724124",5,.064,False)
    # Drooping skirts alternate long and short boughs, growing denser towards the tip.
    for i in range(7):
        p.section(f"A_{1 if i<3 else 2}_{i}")
        root = V((i*.024,-i*.016,1.422+.731*i))
        R = 1.496-i*.153
        crown = root + Z*(1.344 if i<6 else 1.192)
        inner, outer, tips = [], [], []
        count = 10-i//2
        for j,a in enumerate(angles(count*2)):
            v = radial(a+i*.482)
            r = R*rng.uniform(.86,1.188) * (.637 if j%2 else 1)
            offset = Z*rng.uniform(-.132,.123)
            tip = root + v*r + offset + Z*(.18 if j%2 else -.175)
            tips.append(tip)
            outer.append(root+v*r*.653+offset+Z*(.301 if j%2 else .381))
            inner.append(root+v*r*.247+offset+Z*.84)
            if j%2==0:
                p.leaf(root+v*r*.199+Z*.566,tip-Z*.15,.097*R,"235342")
        color = ("1e5041","296245","2b674b","266248","35724d","387950","47885b")[i]
        p.strips([[root],tips,outer,inner,[crown]],color,False,shade=.62)
