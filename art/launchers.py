"""Fairground fruit guns. The two moving barrels pivot at their own muzzles."""
from math import cos, sin, pi
from forms import (Part, angles, V, Y, Z, HONEY, BARK, GOLD, BRASS, IVORY,
                   LEAF, PINE, RED, SILVER, IRON, INK, NAVY)

FRONT = (pi/2,0,0)
LIME = "a2db3c"
SUGAR = "fff5ac"
TEAL = "18beb0"


def badge(gun, name, at):
    """The backplate faces the owner when aiming down the sights."""
    x,y,z = at
    gun.rod(at+Y*.018,at-Y*.018,.132,BRASS,20)
    gun.rod(at,at-Y*.021,.119,NAVY,20)
    gun.ring(at-Y*.017,.128,.012,GOLD,20,FRONT)
    c = at-Y*.027
    if name=="Kirsche":
        for s in (-1,1):
            cherry = c+V((s*.042,0,-.026))
            gun.rod(cherry,c+V((.02,0,.074)),.008,LIME,7)
            gun.ball(cherry,(.046,.026,.046),RED,14)
            gun.ball(cherry+V((-.013,-.024,.016)),.009,IVORY,8)
        gun.leaf(c+V((.02,0,.074)),c+V((-.058,0,.041)),.024,LIME)
    elif name=="Minigun":
        for s in (-1,1):
            gun.ball(c+V((s*.024,0,-.012)),(.057,.025,.064),LIME,12,(0,s*.14,0))
            gun.ball(c+V((s*.024,-.009,-.012)),(.047,.021,.051),IVORY,12)
            gun.ball(c+V((s*.017,-.029,-.011)),(.008,.003,.016),BARK,8,(0,-s*.2,0))
        gun.leaf(c+Z*.046,c+V((.062,0,.084)),.023,LEAF)
    elif name=="Melone":
        for dy,r,color in [(0,.096,LIME),(.009,.085,IVORY),(.018,.074,RED)]:
            center = c+V((0,-dy,.035))
            gun.add([center]+[center+V((cos(t*pi/14)*r,0,-sin(t*pi/14)*r))
                               for t in range(15)],[(0,i+1,i) for i in range(1,15)],color)
        for i in (-1,0,1):
            gun.ball(c+V((i*.038,-.019,.001+.012*abs(i))),(.007,.005,.012),INK,8)
    elif name=="Zitrone":
        gun.ball(c,(.096,.019,.096),GOLD,16)
        gun.ball(c-Y*.007,(.083,.019,.083),SUGAR,16)
        for a in angles(8):
            v=V((cos(a),0,sin(a)))
            gun.ball(c+v*.046-Y*.021,(.034,.009,.014),"ffc326",10,(0,-a,0))
    else:
        gun.ball(c,(.074,.024,.064),"ff3d61",14)
        gun.ball(c-Z*.035,(.05,.021,.052),"ff3d61",12)
        for s in (-1,1):
            gun.leaf(c+V((0,-.021,.046)),c+V((s*.068,-.018,.079)),.023,LIME)
        for i in range(-1,2):
            gun.ball(c+V((i*.038,-.024,.011)),(.005,.007,.01),GOLD,8)
        for s in (-1,1):
            gun.ball(c+V((s*.019,-.023,-.031)),(.005,.007,.01),GOLD,8)


def pipe(gun, center, r, color):
    gun.rod(center-Y*.31,center-Y*.025,.87*r,color,16)
    gun.rod(center-Y*.076,center-Y*.016,r,BRASS,16)
    gun.ring(center-Y*.069,r,.011,GOLD,16,FRONT)
    gun.ring(center-Y*.012,.848*r,.019,GOLD,16,FRONT)
    gun.rod(center-Y*.034,center-Y*.01,.766*r,INK,16)
    gun.ring(center-Y*.008,.591*r,.007,IRON,14,FRONT)


def launcher(name, grip, shell, trim):
    gun=Part(name,grip)
    base=V((grip.x,.55,-.037))
    gun.rod(grip+V((0,-.045,-.125)),base,.066,NAVY,12,.079)
    gun.rod(grip+V((0,-.045,-.13)),grip+V((0,-.038,-.091)),.077,GOLD,12)
    gun.ball(base,(.17,.23,.17),shell,20)
    for offset in (-.087,.087):
        gun.ring(base+Y*offset,.158,.014,trim,20,FRONT)
    badge(gun,name,base-Y*.198+Z*.009)
    for side in (-1,1):
        knob = base+V((side*.162,.014,0))
        gun.ball(knob,(.021,.064,.063),BRASS,12)
        gun.ball(knob+V((side*.01,0,0)),(.021,.044,.043),GOLD,12)
        gun.ball(knob+V((side*.028,0,0)),(.009,.025,.024),trim,8)
    # A short, wide underslung tube with a speckled shell stamp.
    egg=V((grip.x,.998,-.207))
    gun.rod(egg-Y*.402,egg-Y*.145,.111,NAVY,14)
    gun.ring(egg-Y*.156,.113,.015,trim,16,FRONT)
    gun.box(egg+V((0,-.213,.109)),(.133,.182,.056),BRASS,bevel=.014)
    for s in (-1,1):
        at=egg+V((s*.11,-.228,0))
        gun.ball(at,(.009,.035,.048),IVORY,10)
        gun.ball(at+V((s*.009,0,-.011)),.008,BRASS,6)
    lower=Part(name+"Ei",egg,gun)
    pipe(lower,egg,.115,SILVER)
    # The upper muzzle is also the spindle of the minigun.
    mouth=V((grip.x,1.04,.025))
    upper=Part(name+"Lauf",mouth,gun)
    gun.rod(mouth-Y*.42,mouth-Y*.257,.121,IRON,16)
    gun.ring(mouth-Y*.264,.118,.016,GOLD,18,FRONT)
    if name=="Minigun":
        for a in angles(5):
            pipe(upper,mouth+V((.076*cos(a),0,.076*sin(a))),.043,NAVY)
        for y in (.16,.103):
            upper.ring(mouth-Y*y,.117,.012,LIME,16,FRONT)
        upper.rod(mouth-Y*.26,mouth,.031,LIME)
    elif name=="Melone":
        for s in (-1,1):
            pipe(upper,mouth+V((.081*s,0,0)),.079,PINE)
        upper.box(mouth-Y*.181,(.344,.063,.17),LEAF,bevel=.029)
        for i in range(-2,3):
            upper.box(mouth+V((i*.062,-.181,.085)),(.021,.051,.011),LIME,bevel=.004)
    else:
        pipe(upper,mouth,.117 if name=="Zitrone" else .105,shell)
        if name=="Zitrone":
            for j in range(4):
                upper.ring(mouth-Y*(.106+j*.04),.115,.012,SUGAR,16,FRONT)
        elif name=="Erdbeere":
            upper.ball(mouth-Y*.151,(.126,.15,.126),shell,16)
            for a in angles(9):
                v=V((cos(a),0,sin(a)))
                upper.ball(mouth-Y*.144+v*.125,(.012,.021,.012),SUGAR,8)
                upper.leaf(mouth-Y*.245+v*.089,mouth-Y*.175+v*.14,.033,LIME)
        else:
            for j in range(3):
                upper.ring(mouth-Y*(.111+j*.045),.092,.009,trim,16,FRONT)
    # Loaded fruit, little stalks and a single folded leaf act as a front sight.
    c=base+Z*.15
    gun.ring(c,.091,.012,GOLD,16)
    if name=="Kirsche":
        for s in (-1,1):
            at=c+V((s*.047,0,.018))
            gun.ball(at,.058,RED,14)
            gun.ball(at+V((-.014,-.046,.031)),.011,IVORY,8)
            gun.rod(at+Z*.045,c+V((.019,.03,.113)),.008,PINE)
    elif name=="Erdbeere":
        gun.ball(c+Z*.016,(.079,.074,.071),shell,14)
        for a in angles(9):
            gun.ball(c+V((.073*cos(a),.068*sin(a),.041)),.008,SUGAR,6)
    else:
        gun.ball(c+Z*.019,(.098,.091,.079),shell,14,power=.85)
        if name=="Melone":
            for x in (-.043,0,.043):
                gun.path([c+V((x,.092*sin(t),.019+.082*cos(t)-.25*abs(x)))
                          for t in (-1.6,-1.2,-.8,-.4,0,.4,.8,1.2,1.6)],.009,PINE)
        gun.rod(c+Z*.079,c+V((.019,.03,.113)),.009,BARK)
    gun.leaf(c+V((.019,.03,.108)),c+V((.117,.02,.128)),.039,LIME)
    gun.leaf(c+V((.02,.024,.101)),c+V((-.048,.074,.142)),.025,LEAF)


def weapons(grip):
    launcher("Kirsche",grip,RED,IVORY)
    launcher("Minigun",grip,"85c837",GOLD)
    launcher("Melone",grip,"4ac65c",RED)
    launcher("Zitrone",grip,"ffd322",TEAL)
    launcher("Erdbeere",grip,"f1376b",LIME)
    # One low-poly star of light per character, shared by every gun and barrel.
    flash=Part("Funke")
    flash.rod((0,0,0),(0,.39,0),.096,GOLD,9,.008)
    flash.ball((0,.109,0),(.116,.139,.118),IVORY,12)
    for i,a in enumerate(angles(8)):
        v=V((cos(a),0,sin(a)))
        flash.rod(Y*.085,Y*(.167 if i%2 else .21)+v*(.202 if i%2 else .26),.061,
                  HONEY if i%2 else GOLD,6,.006)
