"""Berry-picking brown bear and the fan-tailed, golden lake carp."""

from math import cos, sin

from forms import Part, V, angles, rgb, LEAF, GOLD, IVORY, INK


FUR = "995134"
RUSSET = "b66439"
SHADE = "653433"
PAW = "482633"
OAT = "ffcc86"
SIDES = ((-1, "L"), (1, "R"))


def _bear_leg(s, side, front):
    pair = "Vorder" if front else "Hinter"
    x, y = (.419*s, -.425) if front else (.406*s, .565)
    leg = Part(pair+"bein"+side, (x, y, .83))
    paw = Part(pair+"pfote"+side, (x, y, .235), leg)
    rings, paint = [], []
    for z,dy,w,d,tone in [(.162,0,.108,.122,PAW),(.254,0,.187,.192,PAW),
                           (.427,.026,.214,.218,SHADE),(.525,.023,.228,.255,FUR),
                           (.756,0,.259,.305,FUR),(.962,0,.225,.264,FUR),
                           (1.11,0,.135,.156,FUR),(1.151,0,.044,.051,FUR)]:
        rings.append([(x+w*cos(a),y+dy+d*sin(a),z) for a in angles(16)])
        paint.extend([rgb(tone)]*16)
    leg.strips(rings,paint)
    paw.ball((x,y,.217), (.191,.194,.19), PAW, 12)
    paw.ball((x,y-.068,.138), (.226,.286,.138), PAW, 16, power=.79)
    for dx in (-1,0,1):
        toe = y-.272+abs(dx)*.038
        paw.ball((x+dx*.127,toe,.117), (.09,.115,.1), "5c3032", 10)
        paw.path([(x+dx*.127,toe-.055,.153), (x+dx*.127,toe-.119,.131),
                  (x+dx*.133,toe-.151,.083)], [.036,.031,.006], IVORY)


def _bear_head():
    head = Part("Kopf", (0,-.644,1.161))
    head.ball((0,-.847,1.203), (.577,.493,.5), RUSSET, 24, power=.88)
    head.ball((0,-.976,1.095), (.588,.411,.345), "bf713f", 20)
    head.ball((0,-1.284,.983), (.304,.167,.144), SHADE, 16)
    head.ball((0,-1.406,.981), (.152,.071,.047), "ff8080", 12)
    head.ball((0,-1.301,1.107), (.362,.264,.216), OAT, 20, power=.9)
    eyes = Part("Blick", (0,-1.293,1.275), head)
    for s, side in SIDES:
        ear = Part("Ohr"+side, (s*.381,-.72,1.499), head)
        ear.ball((s*.449,-.739,1.593), (.2,.14,.208), SHADE, 16)
        ear.ball((s*.449,-.808,1.593), (.18,.107,.177), RUSSET, 16)
        ear.ball((s*.452,-.853,1.595), (.125,.076,.124), "733834", 14)
        ear.ball((s*.451,-.875,1.574), (.082,.061,.084), "eb9174", 12)
        # A tufted cheek, caramel eyebrows and two catchlights in each eye.
        for i in range(2):
            head.ball((s*.5,-.898,1.185-i*.112),(.155,.137,.072), RUSSET, 10,
                      (.24,-s*.2,-s*.52))
        head.ball((s*.374,-1.265,1.139),(.102,.035,.041),"ed8368",12,(0,.07*s,.56*s))
        head.ball((s*.288,-1.228,1.427),(.098,.055,.046),OAT,12,(0,.16*s,.5*s))
        eyes.ball((s*.294,-1.293,1.275),(.085,.057,.105),SHADE,14,(0,0,.37*s))
        eyes.ball((s*.29,-1.312,1.277),(.074,.056,.091),INK,14)
        eyes.ball((s*.274,-1.357,1.313),.027,IVORY,10)
        eyes.ball((s*.317,-1.358,1.252),.012,OAT,8)
        head.path([(s*x,y,z) for x,y,z in [(0,-1.563,1.105),(.041,-1.553,1.065),
                   (.106,-1.539,1.053),(.159,-1.527,1.074),(.187,-1.516,1.101)]],
                  [.011,.014,.013,.012,.007], SHADE, 7)
        for x,y,z in [(.214,-1.513,1.122),(.259,-1.482,1.105),(.248,-1.49,1.153)]:
            head.ball((s*x,y,z),.014,"c67a46",8)
    head.ball((0,-1.495,1.207), (.191,.127,.115), INK, 18, power=.8)
    head.ball((-.047,-1.594,1.275), (.06,.016,.018), "a097a7", 10, (-.38,0,0))
    head.path([(0,-1.581,1.17),(0,-1.574,1.093)],.014,INK)
    for i in (-1,0,1):
        head.path([(i*.11,-.885,1.64),(i*.11+.047,-.787,1.711),
                   (i*.112+.09,-.689,1.765-abs(i)*.047)], [.082,.067,.006], RUSSET, 8)


def baer():
    torso = Part("Koerper", (0,0,.907))
    # High shoulders, sloping saddle, broad rump.
    rings = []
    for y,z,w,h in [(-.792,1.05,.153,.17),(-.668,.989,.423,.433),
                    (-.43,.994,.566,.556),(-.218,.99,.602,.623),
                    (.063,.929,.62,.586),(.432,.916,.633,.565),
                    (.685,.907,.596,.526),(.927,.92,.432,.409),
                    (1.092,.965,.221,.243),(1.142,.992,.048,.045)]:
        rings.append([(w*cos(a),y,z-h*sin(a)) for a in angles(20)])
    torso.strips(rings,FUR,shade=.42)
    torso.ball((0,1.125,1.08),(.156,.151,.163),RUSSET,12)
    for s,side in SIDES:
        # The pale crescent peeks out just below the muzzle.
        torso.path([(0,-.675,.628),(s*.158,-.712,.735),(s*.339,-.65,.91),
                    (s*.452,-.523,1.104)], [.037,.083,.113,.028], OAT, 10)
        for i in range(3):
            x = s*(.135+i*.155)
            z = 1.55-i*i*.042
            torso.path([(x,-.441,z-.14),(x,-.323,z),(x+s*.083,-.071,z+.07)],
                       [.158,.138,.009], RUSSET, 9)
        _bear_leg(s,side,True)
        _bear_leg(s,side,False)
    # A sprig caught in the shoulder fur reads from the overhead camera.
    torso.path([(-.27,-.23,1.56),(-.35,-.113,1.562),(-.422,.071,1.476)],.017,LEAF)
    for x,y,z in [(-.506,-.043,1.505),(-.402,.039,1.492),(-.498,.097,1.446)]:
        torso.ball((x,y,z),.079,"574094",12)
        torso.ball((x-.043,y-.015,z+.056),.018,"cab3ff",8)
    torso.leaf((-.346,-.133,1.579),(-.594,-.195,1.593),.087,"8abe42")
    torso.leaf((-.346,-.133,1.579),(-.218,.089,1.595),.103,LEAF)
    _bear_head()


def fisch():
    body = Part("Koerper")
    shell, paint = [], []
    # Curved vermilion bars wrap over the spine and fade to an ivory belly.
    for y,w,h,top in [(-.511,.044,.048,"ff9c24"),(-.459,.137,.126,"ffab26"),
                      (-.339,.201,.19,"ffb523"),(-.219,.225,.224,"ffba24"),
                      (-.165,.222,.223,"f83816"),(-.073,.208,.216,"f93516"),
                      (-.046,.201,.209,"ffbd17"),(.042,.172,.181,"ffbb13"),
                      (.067,.161,.169,"ed331b"),(.151,.123,.123,"ee3919"),
                      (.177,.11,.11,"ff9a10"),(.258,.071,.076,"ffa823")]:
        ring = []
        for a in angles(20):
            depth = sin(a)
            ring.append((w*cos(a),y+.061*depth,-h*depth))
            paint.append(rgb(IVORY if depth>.72 else "ffd24c" if depth>.48 else top))
        shell.append(ring)
    body.strips(shell,paint,shade=.11)
    body.ball((0,-.502,.006),(.082,.043,.049),"943045",12)
    body.ball((0,-.51,-.029),(.068,.043,.024),"ff8053",12)
    body.ball((0,-.51,.028),(.084,.047,.028),"ff9144",12)
    for s,side in SIDES:
        body.ball((s*.159,-.392,.047),(.083,.083,.091),IVORY,14)
        body.ball((s*.183,-.429,.064),(.061,.062,.071),INK,14)
        body.ball((s*.205,-.474,.096),.02,IVORY,8)
        body.ball((s*.193,-.326,-.047),(.02,.049,.026),"ff6552",10,(0,0,-s*.44))
        for i,(y,w,h) in enumerate([(-.269,.215,.213),(-.126,.217,.221),(.012,.183,.194),(.123,.14,.143)]):
            for j in range(2):
                a = -.32-j*.47
                body.ball((s*w*cos(a),y+.061*sin(a),-h*sin(a)),(.009,.028-j*.006,.023-j*.004),
                          IVORY if i%2 else "fff067",10,(0,s*a,s*(i*.21-.18)))
        fin = Part("Flosse"+side, (s*.193,-.172,-.027))
        for i in range(4):
            fin.path([fin.origin,(s*(.298-.023*i),-.144+.028*i,-.058-i*.018),
                      (s*(.411-.048*i),-.139+.059*i,-.087-i*.033)],
                     [.045,.053,.019],["ff4a24",GOLD,"ff8815","ff5220"][i],9)
    crest = Part("Kamm",(0,-.142,.167))
    for i in range(6):
        h = .327-.025*i
        y = -.176+.052*i
        crest.path([(0,y,h-.187),(0,y+.031,h-.069),(0,y+.09,h)],
                   [.043,.045,.009],"fa531d" if i%2==0 else "ff8125",8)
    tail = Part("Schwanz",(0,.215,0))
    tail.ball((0,.24,0),(.077,.095,.086),"ff9221",12)
    for s in (-1,1):
        for i in range(4):
            end = V((0,.479+.042*i,s*(.021+.075*i)))
            mid = end.lerp(tail.origin,.42)
            mid.y-=.036
            tail.path([tail.origin,mid,end.lerp(mid,.31),end], [.056,.074,.061,.012],
                      ["ff5433","ff8a17",GOLD,"f53c30"][i],9)
