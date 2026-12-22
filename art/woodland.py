"""Kirschtal's long-eared hare, dappled roe deer and masked raccoon."""
from math import cos, sin

from forms import Part, V, Z, angles, INK, IVORY, BARK, LEAF, RUBY

SIDES = ((-1, "L"), (1, "R"))
CREAM = "ffedc5"
ROSE = "fa8984"
GINGER = "ce6936"
SLATE = "71829a"
MASK = "33304a"


def _eye(eyes, s, x, y, z, size):
    p = V((s*x, y, z))
    eyes.ball(p, (size*.84, size*.64, size*1.1), INK, 12, (0,0,s*.44))
    eyes.ball(p + V((.18*s,-.51,.46))*size, size*.31, "ffffff", 8)
    eyes.ball(p + V((-.22*s,-.6,-.19))*size, size*.12, "ffd6ac", 6)


def _leg(name, side, x, shoulder, knee, ankle, widths, coat, sock):
    hip, bend, heel = [(x,y,z) for y,z in (shoulder, knee, ankle)]
    thigh = Part(name+"bein"+side, hip)
    shin = Part(name+"pfote"+side, bend, thigh)
    a,b,c = widths
    thigh.rod(hip, bend, a, coat, 10, end=b)
    shin.ball(bend, b*1.04, sock, 10)
    shin.rod(bend, heel, b, sock, 10, end=c)
    return thigh, shin


def _hare_ear(head, s, side, coat, tip):
    ear = Part("Ohr"+side, (s*.11,-.195,.76), head)
    # One ear is folded outwards at its dark tip.
    rings = []
    for z,x,y,w,d in [(.731,.098,-.191,.046,.048), (.852,.144,-.174,.075,.062),
                      (1.042,.193,-.114,.105,.07), (1.159,.224,-.069,.093,.062),
                      (1.217,.241,-.048,.068,.054), (1.258,.253,-.032,.04,.031),
                      (1.272,.258,-.026,.006,.006)]:
        if s == 1:
            fold = max(z-.965, 0)
            x += .43*fold
            z -= .27*fold
            y -= .66*fold
        rings.append([(s*x+w*cos(a),y+d*sin(a),z) for a in angles(12)])
    ear.strips(rings[:5], coat)
    ear.strips(rings[4:], tip)
    for width,color,dy in [(.064,"ffb18e",-.053),(.042,"ee7875",-.067)]:
        if s == 1:
            ear.ball((.249,-.154+dy,1.008),(width,.033,.191),color,12,(.23,.63,0))
        else:
            ear.ball((-.195,-.11+dy,1.034),(width,.035,.184),color,14,(-.34,-.258,0))


def _crown(head):
    base = V((0,-.319,.802))
    # A velvet cap framed by six raised points with pearl finials.
    head.ball(base+Z*.046,(.083,.083,.061),RUBY,14)
    head.lathe(base,[(.087,0),(.098,.014),(.099,.047)],"dd7412",16)
    head.ring(base+Z*.012,.094,.009,"ffdf58",16)
    head.ring(base+Z*.044,.097,.007,"ffe675",16)
    band, tips, inside = [], [], []
    for i,a in enumerate(angles(12)):
        d = V((sin(a),-cos(a),0))
        band.append(base+d*.098+Z*.042)
        p = base+d*(.105 if i%2 else .126)+Z*(.068 if i%2 else .136)
        tips.append(p)
        inside.append(p-d*.013)
        if i%2 == 0:
            head.ball(p,.017,"ffed93",8)
    head.strips([band,tips,inside,band],"ffcd22",smooth=False,closed=True)
    for i in (-1,0,1):
        direction = V((sin(i*1.047),-cos(i*1.047),0))
        p = base+direction*.108+Z*.06
        head.ball(p,(.026,.018,.032),"fff2a1",8,(0,0,i*1.047))
        head.ball(p+direction*.006,(.021,.018,.026),"e02a52",8,(0,0,i*1.047),smooth=False)
        head.ball(p+direction*.021+Z*.01,.006,IVORY,6)


def _star(body, direction, radius, points):
    # Embossed markings follow the curved back and catch light on their facets.
    axis = V(direction).normalized()
    u = Z.cross(axis).normalized()
    v = axis.cross(u)
    def surface(d,h):
        x,y,z = (axis+d/.25).normalized()
        return V((x*.244,.062+y*.337,.342+z*.248))+axis*h
    rays = [(v*cos(a)-u*sin(a))*radius*(.4 if i%2 else 1.)
            for i,a in enumerate(angles(2*points))]
    rim = [surface(ray,.004) for ray in rays]
    inner = [surface(ray*.8,.008) for ray in rays]
    body.strips([rim,inner],"dc760a",closed=True)
    body.strips([inner,[surface(V(),.018)]],"fff8bd",smooth=False,closed=True,shade=.07)


def hase():
    _hare(False)


def goldhase():
    _hare(True)


def _hare(golden):
    coat = "ffb507" if golden else "d58a57"
    tip = "be5815" if golden else "713e39"
    cream = "fff6b8" if golden else CREAM
    body = Part("Koerper", (0,.056,.346))
    body.ball((0,.062,.342),(.244,.337,.248),coat,18)
    body.ball((0,-.149,.322),(.178,.174,.198),cream,16)
    tail = Part("Schwanz", (0,.34,.337))
    tail.ball((0,.414,.393),(.12,.115,.126),cream if golden else IVORY,12)
    head = Part("Kopf", (0,-.148,.48))
    head.ball((0,-.236,.603),(.274,.234,.231),coat,20,power=.91)
    head.ball((0,-.31,.548),(.251,.166,.137),"ffda58" if golden else "eca86d",18)
    head.ball((0,-.426,.628),(.05,.057,.12),cream,14,(-.42,0,0))
    head.ball((0,-.477,.49),(.053,.039,.037),BARK)
    head.box((0,-.505,.476),(.057,.028,.055),IVORY,bevel=.007)
    eyes = Part("Blick", (0,-.443,.641), head)
    if golden:
        _crown(head)
    else:
        for i in range(-1,2):
            x = i*.052
            head.path([(x,-.266,.792),(x-.01,-.246,.837),(x+.038,-.189,.874-abs(i)*.026)],
                      [.045,.034,.003],"eba669",8)
    for s,side in SIDES:
        if golden:
            _star(body,(s*.64,.435,.64),.092,5)
            _star(body,(s*.81,.017,.56),.043,4)
            _star(body,(s*.26,.56,.78),.028,4)
        _hare_ear(head,s,side,coat,tip)
        _eye(eyes,s,.132,-.444,.641,.058)
        head.ball((s*.139,-.386,.726),(.049,.026,.021),cream,10,(-.43,.41*s,.54*s))
        head.ball((s*.198,-.41,.57),(.049,.024,.022),ROSE,10,(0,0,.66*s))
        head.ball((s*.067,-.441,.531),(.112,.097,.073),IVORY,14)
        for i in (-1,1):
            head.path([(s*.138,-.497,.525+i*.012),(s*.232,-.48,.526+i*.033),
                       (s*.31,-.444,.52+i*.046)],[.005,.004,.001],"82544c")
            head.ball((s*(.124+i*.012),-.518,.532-i*.007),.008,"b57055",6)
        x = s*.124
        thigh,paw = _leg("Vorder",side,x,(-.13,.295),(-.109,.145),(-.158,.06),
                         (.066,.051,.041),coat,"ffdd64" if golden else "f4b77a")
        thigh.ball((x,-.121,.255),(.073,.073,.102),coat,10)
        paw.ball((x,-.184,.057),(.069,.096,.057),cream,12)
        x = s*.178
        thigh,paw = _leg("Hinter",side,x,(.176,.308),(.258,.123),(.174,.063),
                         (.092,.064,.054),coat,"ffcf34" if golden else "e69b63")
        thigh.ball((x,.159,.262),(.131,.153,.183),coat,14,(-.37,0,0))
        paw.ball((x,.13,.06),(.091,.184,.06),cream,12)
        for i in (-1,0,1):
            paw.ball((x+i*.043,-.014+.019*abs(i),.053),(.03,.047,.034),IVORY,8)
    head.ball((0,-.529,.562),(.043,.027,.03),"db5b63",12)
    head.ball((-.009,-.553,.574),(.014,.006,.006),"ffc7b4",8)


def _antler(head, s):
    main = [(s*x,y,z) for x,y,z in [(.129,-.62,1.724),(.146,-.601,1.877),
                                     (.227,-.488,2.025),(.241,-.433,2.175)]]
    head.path(main,[.06,.049,.043,.027],"84442b",10)
    head.ball(main[1],(.065,.064,.042),"ac633a",10)
    head.ball(main[-1],.028,"84442b",8)
    for start,x,y,z in [(1,.11,-.676,2.063),(2,.328,-.483,2.122)]:
        tip = V((s*x,y,z))
        head.path([main[start],(V(main[start])+tip)*.5+V((0,-.02,0)),tip],
                  [.043,.033,.023],"84442b",8)
        head.ball(tip,.023,"84442b",8)


def _spot(body, s, t, a, r):
    # Project the markings onto the ellipsoid, keeping them flush with the coat.
    k = (1-t*t)**.5
    axis = V((s*cos(a)*k,t,sin(a)*k))
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    def surface(n):
        x,y,z = n.normalized()
        return (x*.319,.093+y*.622,.985+z*.365)
    rim = []
    for b in angles(10):
        d = r*(cos(b)*u+sin(b)*v)
        rim.append(surface(axis+V((d.x/.318,d.y/.621,d.z/.364))))
    body.strips([rim,[surface(axis)]],IVORY,closed=True,shade=.04)


def reh():
    body = Part("Koerper", (0,.093,.985))
    body.ball((0,.093,.985),(.318,.621,.364),GINGER,30)
    body.ball((0,.043,.835),(.25,.493,.234),"ffc884",18)
    body.ball((0,-.38,1.202),(.235,.238,.435),GINGER,16,(.51,0,0))
    body.ball((0,-.502,1.19),(.17,.18,.39),CREAM,16,(.45,0,0))
    body.ball((0,.591,.992),(.234,.142,.25),CREAM,14)
    tail = Part("Schwanz", (0,.652,1.065))
    tail.ball((0,.74,1.145),(.091,.102,.164),IVORY,12,(-.82,0,0))
    tail.ball((0,.716,1.188),(.088,.064,.134),"a44d32",12,(-.82,0,0))
    head = Part("Kopf", (0,-.546,1.393))
    head.ball((0,-.642,1.536),(.341,.304,.31),GINGER,20)
    head.ball((0,-.721,1.448),(.32,.277,.189),"ec9754",18)
    head.ball((0,-.904,1.415),(.191,.21,.132),CREAM,16)
    head.ball((0,-.877,1.505),(.132,.176,.136),"e98848",14)
    head.ball((0,-1.067,1.492),(.11,.08,.074),INK,14,power=.82)
    head.ball((-.03,-1.131,1.53),(.035,.013,.012),"b3a5b2",8)
    head.ball((0,-.906,1.673),(.049,.031,.067),CREAM,10,(-.47,0,0))
    eyes = Part("Blick", (0,-.895,1.56), head)
    for s,side in SIDES:
        _antler(head,s)
        ear = Part("Ohr"+side, (s*.23,-.546,1.667), head)
        ear.ball((s*.392,-.51,1.778),(.126,.079,.26),GINGER,14,(-.15,.99*s,0))
        ear.ball((s*.405,-.558,1.791),(.097,.05,.192),CREAM,14,(-.15,.99*s,0))
        ear.ball((s*.393,-.582,1.781),(.069,.041,.161),"e57868",12,(-.15,.99*s,0))
        head.ball((s*.212,-.872,1.547),(.112,.073,.126),"ffcc86",14,(0,.09*s,.64*s))
        _eye(eyes,s,.214,-.914,1.56,.075)
        eyes.rod((s*.249,-.923,1.593),(s*.319,-.908,1.636),.017,INK,7,end=.004)
        head.ball((s*.205,-.84,1.7),(.069,.035,.023),BARK,10,(-.39,.24*s,.68*s))
        for i in range(3):
            head.ball((s*(.235+.025*i),-.921+.03*i,1.458-.022*(i%2)),.013,IVORY,8)
        head.path([(0,-1.112,1.414),(s*.054,-1.105,1.388),(s*.102,-1.08,1.402)],
                  [.007,.01,.004],BARK)
        # A double row of cream spots follows the curve of each flank.
        for t,a,r in [(-.56,.54,.035),(-.3,.81,.04),(-.16,.41,.048),(.052,.83,.058),
                      (.132,.32,.045),(.313,.61,.039),(.44,.9,.047),(.51,.28,.061),
                      (.73,.6,.046),(.802,.16,.031),(.082,1.237,.038),(.59,1.26,.032)]:
            _spot(body,s,t,a,r)
        for name,y,knee in [("Vorder",-.244,-.289),("Hinter",.433,.524)]:
            x = s*.181
            thigh,hoof = _leg(name,side,x,(y,.884),(knee,.433),(y,.107),
                              (.102,.065,.044),GINGER,"a94e31")
            thigh.ball((x,y,.844),(.124,.164,.243),GINGER,14)
            hoof.rod((x,y,.102),(x,y+(knee-y)*.34,.213),.047,CREAM,10,end=.057)
            hoof.ball((x,y-.025,.069),(.078,.114,.069),"412732",12,power=.7)
            for dx in (-.03,.03):
                hoof.ball((x+dx,y-.096,.057),(.042,.063,.055),"573338",10,power=.78)


def _raccoon_tail():
    tail = Part("Schwanz", (0,.512,.472))
    # Adjacent stripes meet on identical cross sections along the S curve.
    points = [V((0,y,z)) for y,z in [(.441,.433),(.621,.494),(.764,.579),(.889,.703),
                                     (.966,.836),(1.029,.962),(1.122,1.061),(1.228,1.093),
                                     (1.327,1.089),(1.398,1.073)]]
    rings = []
    for i,r in enumerate([.088,.118,.15,.167,.178,.169,.145,.116,.07,.009]):
        normal = points[min(i+1,len(points)-1)] - points[max(i-1,0)]
        side = V((0,normal.z,-normal.y)).normalized()
        rings.append([points[i]+r*(V((cos(a),0,0))+side*sin(a)) for a in angles(14)])
    for i in range(7):
        tail.strips(rings[i:i+2], SLATE if i%2 == 0 else MASK, closed=True)
    tail.strips(rings[7:], MASK)


def waschbaer():
    body = Part("Koerper", (0,.105,.435))
    body.ball((0,.106,.445),(.303,.497,.303),SLATE,20)
    body.ball((0,-.162,.421),(.265,.257,.231),"d3d9d4",16)
    _raccoon_tail()
    head = Part("Kopf", (0,-.205,.531))
    head.ball((0,-.333,.655),(.362,.315,.292),SLATE,20,power=.92)
    head.ball((0,-.392,.589),(.38,.281,.18),"eee9da",20)
    head.ball((0,-.607,.571),(.154,.161,.1),IVORY,14)
    head.ball((0,-.724,.616),(.09,.068,.054),INK,14,power=.8)
    head.ball((-.019,-.781,.636),(.027,.009,.012),"b0a7b0",8)
    head.ball((0,-.586,.73),(.059,.069,.151),"b9c3cf",14,(-.49,0,0))
    eyes = Part("Blick", (0,-.65,.686), head)
    for s,side in SIDES:
        ear = Part("Ohr"+side, (s*.239,-.292,.801), head)
        ear.path([(s*.239,-.292,.801),(s*.302,-.265,.927),(s*.368,-.241,1.041),
                  (s*.379,-.243,1.058)],[.124,.122,.041,.013],MASK,12)
        ear.ball((s*.303,-.347,.923),(.09,.061,.126),IVORY,12,(-.18,.53*s,0))
        ear.ball((s*.303,-.38,.923),(.058,.041,.093),"ce7a74",12,(-.18,.53*s,0))
        for i in range(2):
            head.path([(s*.303,-.403,.617-i*.071),(s*.378,-.383,.611-i*.067),
                       (s*(.455-.03*i),-.324,.624-i*.104)],[.079,.054,.003],"eee9da",8)
        head.ball((s*.182,-.552,.746),(.179,.077,.093),IVORY,16,(0,.23*s,.49*s))
        head.ball((s*.191,-.572,.68),(.183,.082,.11),MASK,16,(0,.29*s,.59*s))
        head.ball((s*.326,-.477,.638),(.12,.054,.072),MASK,12,(0,.28*s,.77*s))
        _eye(eyes,s,.166,-.665,.686,.071)
        head.path([(0,-.768,.56),(s*.038,-.757,.534),(s*.077,-.742,.55)],
                  [.006,.009,.004],MASK)
        for i in range(2):
            head.path([(s*.102,-.709,.556-.027*i),(s*.19,-.738,.568-.036*i),
                       (s*.262,-.734,.582-.051*i)],[.005,.004,.001],MASK)
        for name,y,knee in [("Vorder",-.165,-.126),("Hinter",.353,.411)]:
            x = s*.187
            thigh,paw = _leg(name,side,x,(y,.37),(knee,.186),(y,.061),
                             (.089,.067,.053),SLATE,MASK)
            thigh.ball((x,y,.32),(.102,.121,.133),SLATE,12)
            paw.ball((x,y-.041,.06),(.074,.115,.06),MASK,12)
            for i in (-1,0,1):
                paw.ball((x+i*.041,y-.134+.014*abs(i),.046),(.028,.046,.039),INK,8)
    for i in range(-1,2):
        x = i*.055
        head.path([(x,-.352,.9),(x+.024,-.311,.956),
                   (x+.072,-.23,.993-.039*abs(i))],[.053,.042,.003],"8594a8",8)
    head.rod((-.112,-.392,.939),(-.045,-.345,.949),.01,BARK,6)
    head.leaf((-.113,-.392,.939),(-.275,-.397,1.045),.068,LEAF)
    head.leaf((-.109,-.392,.939),(-.084,-.382,1.053),.041,"9ebe3e")
