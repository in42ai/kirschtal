extends RefCounted
## How hare, deer, raccoon and bear move. p counts strides along the trail, so planted
## feet never slide. Between two trails each animal has time for a small habit.

const Gait=preload("res://gait.gd")
const HOP_HEIGHT=.237
# Middle of the swing of each foot in strides, front left, front right, hind left, hind
# right, and half its length.
const WALK={
	"reh":[.35,.85,.1,.6,.22],
	"waschbaer":[.33,.83,.15,.65,.24],
	"baer":[.29,.79,.1,.6,.2]
}
const RUN={
	"reh":[.32,.4,.72,.78,.33],
	"waschbaer":[.28,.36,.7,.78,.32],
	"baer":[.25,.38,.68,.8,.3]
}

static func hop(phase:float,move:float) -> float:
	return HOP_HEIGHT*maxf(0.,(.61-cos(phase))/1.61)*move

static func pose(rig:Gait,age:float,stride:float,p:float,n:float,move:float):
	var path=rig.path
	var time=age+rig.seed_value
	var flee:bool=path.has("flee")
	rig.pose.fill(Vector3.ZERO)
	# Every few seconds a blink, now and then a double one. Nobody blinks in flight.
	var blink=fposmod(time*.29,1.)
	blink=maxf(_bump(blink,.0,.045),_bump(blink,.06,.1)*float(fposmod(time*.29,3.)<1.))
	rig.pose[Gait.FACE].x=0. if flee else blink
	var left=path.start-age
	if left>0.:
		var time_to_turn=.14 if flee else .45
		var w=1.-left/time_to_turn
		if flee:
			# Frozen for a blink, then off the ground with all feet while turning.
			var jump=sin(PI*clampf(w,0.,1.))
			rig.pose[Gait.FACE].z=.12*jump
			rig.pose[Gait.SHIFT].y=.05*jump*stride
			for i in 4: rig.pose[i].y=.06*jump*stride
		elif w>0.: rig.pivot(w,wrapf(path.heading-path.yaw,-PI,PI),.055*stride)
	var quiet=1.-move
	# Long rests leave room for a habit, which ends before the animal turns away.
	var habit=0.
	if not flee and path.start-rig.since>1.35:
		habit=smoothstep(0.,.4,age-rig.since)*smoothstep(.4,.8,left)
	match rig.kind:
		"hase": _hare(rig,time,p,n,move,quiet,flee,habit)
		"reh": _deer(rig,time,p,n,move,quiet,flee,habit)
		"waschbaer": _raccoon(rig,time,p,n,move,quiet,flee,habit)
		"baer": _bear(rig,time,p,n,move,quiet,flee,habit)
	rig.settle(age)

static func _bump(x:float,from:float,to:float) -> float:
	return sin(PI*clampf((x-from)/(to-from),0.,1.))

# Glances jump from one thing to the next instead of swinging like a pendulum.
static func _glance(time:float,salt:float) -> float:
	var k=floorf(time)
	var a=sin(k*12.99+salt)
	var b=sin((k+1.)*12.99+salt)
	return lerpf(a,b,smoothstep(.0,.22,time-k))

static func _feet(rig:Gait,beats:Array,stride:float,p:float,n:float,lift:float,tilt:float):
	for i in 4:
		var s=Gait.step(p,n,beats[i],beats[4])
		var wide=minf(1.,s.z*2.)
		rig.pose[i]+=Vector3(0,lift*sin(PI*s.y)*wide,s.x*stride)
		# Roll off over the toes, land on the heel.
		rig.pose[Gait.TIP+i].x+=tilt*(.6*smoothstep(.12,.34,-s.x)+sin(TAU*s.y)*wide*(.7 if s.y<.5 else .35))

static func _hare(rig:Gait,time:float,p:float,n:float,move:float,quiet:float,flee:bool,habit:float):
	var a=p-floorf(p)
	var height=hop(p*TAU,move)
	var beat=sin(TAU*a)*move
	var gather=pow(maxf(0.,cos(TAU*a)),2.)*move
	rig.height=height
	for i in 4:
		var hind=i>=Gait.HIND_L
		# The forepaws touch down one after the other, then both hind feet overtake them.
		var s=Gait.step(p,n,.55 if hind else (.4 if i==0 else .43),.39 if hind else .42)
		var wide=minf(1.,s.z*1.5)
		var free=smoothstep(0.,.22,s.y)*smoothstep(1.,.78,s.y) if s.y>0. else 0.
		rig.pose[i]=rig.pose[i]+Vector3(0,(height+(.03 if hind else .06))*free*wide-height,s.x*1.18-(.13 if hind else .1)*sin(TAU*s.y)*wide)
		var push=wrapf(a,-.5,.5)
		if s.y>0.: rig.pose[Gait.TIP+i].x=wide*(1.05 if hind else .8)*(1.-smoothstep(0.,.75,s.y))
		elif push>0. and p>.2 or p<=.2: rig.pose[Gait.TIP+i].x=(1.05*smoothstep(0.,.16,push) if hind else .5*smoothstep(-.06,.03,push))*move
	rig.pose[Gait.SHIFT].y+=-.035*gather+.007*sin(time*3.4)*quiet
	rig.pose[Gait.TURN].x=-.34*beat
	rig.pose[Gait.FACE].z+=.13*gather-.13*maxf(0.,sin(TAU*(a-.08)))*move+.02*sin(time*3.4)*quiet
	rig.pose[Gait.FACE].y=sin(time*21.)*smoothstep(-.4,.3,sin(time*1.9))
	var look=_glance(time*1.15,rig.seed_value)*quiet
	rig.pose[Gait.HEAD]=Vector3(-.16*beat-.05*quiet+.03*sin(time*3.4)*quiet,.62*look,-.13*look)
	rig.pose[Gait.GAZE]=Vector3(.011*_glance(time*1.15+.2,rig.seed_value)*quiet,0,0)
	# Ears trail behind each jump, the bent one later and further.
	var back=.75 if flee else .3
	var lag=sin(TAU*(a-.1))*move
	var late=sin(TAU*(a-.2))*move
	var flick=_bump(fposmod(time*.43,1.),0.,.07)
	rig.pose[Gait.EAR_L]=Vector3(-back*move-.32*lag+.1*quiet*_glance(time*.9,3.),.5*_glance(time*.8,1.)*quiet,.1*lag)
	rig.pose[Gait.EAR_R]=Vector3(-back*move-.5*late,.3*_glance(time*.8,2.)*quiet,-.16*late-.3*flick)
	rig.pose[Gait.TAIL]=Vector3(.45*beat+.25*move,.3*sin(time*17.)*flick,0)
	if habit>0.:
		var pick=rig.chance(1.)
		var hips=Vector3(0,.13,-.14)
		if pick<.42:
			# Sit up and scan the valley.
			rig.rear(-.8*habit,hips,.0)
			for i in 2: rig.hold(i,-.75-.12*sin(time*5.+i),.9,habit,.03-.06*i)
			var scan=_glance(time*1.9,5.)
			rig.pose[Gait.HEAD]+=Vector3(-.1,.55*scan,0)*habit
			rig.pose[Gait.EAR_L]+=Vector3(.12,.4*scan,.12)*habit
			rig.pose[Gait.EAR_R]+=Vector3(.35,0,.15)*habit
		elif pick<.78:
			# Wash the face with both paws.
			var rub=sin(time*11.)
			rig.rear(-.62*habit,hips,.0)
			for i in 2: rig.hold(i,-1.72-.24*rub,-.35,habit,(.035-.07*i)+.012*rub,.17)
			rig.pose[Gait.HEAD]=rig.pose[Gait.HEAD].lerp(Vector3(.42+.1*rub,.0,.16*sin(time*2.7)),habit)
			rig.pose[Gait.FACE].x=maxf(rig.pose[Gait.FACE].x,habit)
			rig.pose[Gait.EAR_L].x-=(.35+.08*rub)*habit
			rig.pose[Gait.EAR_R].x-=(.2+.12*rub)*habit
		else:
			# Nibble, and drum with one hind foot.
			rig.rear(.2*habit,hips,.0)
			rig.pose[Gait.HEAD]+=Vector3(.42+.05*sin(time*16.),0,0)*habit
			var drum=maxf(0.,sin(time*24.))*smoothstep(-.4,.0,sin(time*3.))*habit
			rig.pose[Gait.HIND_R].y+=.07*drum
			rig.pose[Gait.TIP+Gait.HIND_R].x+=.22*drum

static func _deer(rig:Gait,time:float,p:float,n:float,move:float,quiet:float,flee:bool,habit:float):
	_feet(rig,RUN.reh if flee else WALK.reh,1.95,p,n,.3 if flee else .2,0.)
	var look=_glance(time*.55,rig.seed_value)*quiet
	var breath=sin(time*2.2)
	var ear=_bump(fposmod(time*.37,1.),0.,.05)
	rig.pose[Gait.FACE].z+=.01*breath
	rig.pose[Gait.GAZE]=Vector3(.008*look,0,0)
	if flee:
		# High bounds, white flag up.
		var beat=sin(TAU*(p-.12))*move
		rig.pose[Gait.SHIFT].y+=(.09-.155*cos(TAU*(p-.07)))*move
		rig.pose[Gait.TURN].x=-.25*beat
		rig.pose[Gait.FACE].z+=.05*cos(TAU*(p-.05))*move
		rig.pose[Gait.NECK].x=.24*sin(TAU*(p-.2))*move+.12*move
		rig.pose[Gait.HEAD].x=.12*sin(TAU*(p-.3))*move
		rig.pose[Gait.EAR_L]=Vector3(-.5-.25*sin(TAU*(p-.3)),0,.35)*move
		rig.pose[Gait.EAR_R]=Vector3(-.5-.25*sin(TAU*(p-.34)),0,-.35)*move
		rig.pose[Gait.TAIL]=Vector3(1.75+.3*sin(TAU*(p-.25)),.35*sin(TAU*p*2.),0)*move
		return
	var pace=cos(2.*TAU*(p-.06))*move
	var sway=sin(TAU*p)*move
	rig.pose[Gait.SHIFT]+=Vector3(.016*sway,-.012*move+.018*pace,0)
	rig.pose[Gait.TURN]=Vector3(.014*sin(2.*TAU*p)*move,.035*sway,.028*sin(TAU*(p-.1))*move)
	# The neck reaches forward with every step, the head stays level.
	var nod=sin(2.*TAU*(p-.17))*move
	rig.pose[Gait.NECK]=Vector3(.055*nod+.015*breath*quiet,.3*look,0)
	rig.pose[Gait.HEAD]=Vector3(-.03*nod,.75*look,-.1*look)
	rig.pose[Gait.EAR_L]=Vector3(-.06*nod,.55*_glance(time*.7,4.),.08*nod+.4*ear)
	rig.pose[Gait.EAR_R]=Vector3(-.06*nod,.55*_glance(time*.6,9.),-.08*nod)
	rig.pose[Gait.TAIL]=Vector3(.12*nod+.5*ear,.45*sin(time*15.)*_bump(fposmod(time*.23,1.),.0,.16)+.1*sway,0)
	if habit<=0.: return
	var pick=rig.chance(2.)
	if pick<.5:
		# Graze with the forelegs apart, tearing at the grass.
		var tear=_bump(fposmod(time*1.4,1.),.0,.3)
		rig.rear(.17*habit,Vector3(0,.95,-.43),.03*habit)
		rig.pose[Gait.FRONT_L]+=Vector3(-.03,0,.13)*habit
		rig.pose[Gait.FRONT_R]+=Vector3(.03,0,-.09)*habit
		rig.pose[Gait.NECK]=rig.pose[Gait.NECK].lerp(Vector3(1.78-.07*tear,.12*sin(time*.9),0),habit)
		rig.pose[Gait.HEAD]=rig.pose[Gait.HEAD].lerp(Vector3(1.02-.2*tear,.12*sin(time*.9),.1*sin(time*9.)),habit)
		rig.pose[Gait.EAR_L]+=Vector3(.1,.0,.25)*habit
		rig.pose[Gait.FACE].x=maxf(rig.pose[Gait.FACE].x,.35*habit)
	elif pick<.75:
		# One hoof in the air, all ears.
		rig.hold(Gait.FRONT_L,-.75+.05*sin(time*3.),1.55,habit)
		rig.pose[Gait.NECK].x-=.14*habit
		rig.pose[Gait.HEAD]=rig.pose[Gait.HEAD].lerp(Vector3(.08,.35*look,0),habit)
		rig.pose[Gait.EAR_L]=rig.pose[Gait.EAR_L].lerp(Vector3(.1,.5,.2),habit)
		rig.pose[Gait.EAR_R]=rig.pose[Gait.EAR_R].lerp(Vector3(.1,-.5,-.2),habit)
	else:
		# Turn round and lick the flank.
		var lick=sin(time*8.)
		rig.pose[Gait.TURN].y+=.1*habit
		rig.pose[Gait.NECK]=rig.pose[Gait.NECK].lerp(Vector3(.35,1.35,.0),habit)
		rig.pose[Gait.HEAD]=rig.pose[Gait.HEAD].lerp(Vector3(.45+.09*lick,2.35,.12*lick),habit)
		rig.pose[Gait.FACE].x=maxf(rig.pose[Gait.FACE].x,.55*habit)

static func _raccoon(rig:Gait,time:float,p:float,n:float,move:float,quiet:float,flee:bool,habit:float):
	_feet(rig,RUN.waschbaer if flee else WALK.waschbaer,1.04,p,n,.11 if flee else .075,.75)
	var look=_glance(time*.8,rig.seed_value)*quiet
	var breath=sin(time*2.7)
	rig.pose[Gait.FACE].z+=.018*breath*quiet
	rig.pose[Gait.GAZE]=Vector3(.012*_glance(time*.8+.25,rig.seed_value)*quiet,0,0)
	if flee:
		# Gallop with a round back, the tail streams behind.
		var beat=sin(TAU*(p-.1))*move
		var gather=cos(TAU*(p-.02))*move
		rig.pose[Gait.SHIFT].y+=.035*move-.05*gather
		rig.pose[Gait.TURN].x=-.24*beat
		rig.pose[Gait.FACE].z+=.13*gather
		rig.pose[Gait.HEAD].x=.17*sin(TAU*(p-.25))*move-.1*move
		rig.pose[Gait.EAR_L].x=(-.55-.2*beat)*move
		rig.pose[Gait.EAR_R].x=(-.55-.2*beat)*move
		rig.pose[Gait.TAIL]=Vector3(-.55-.4*sin(TAU*(p-.28)),.2*sin(TAU*(p-.3)),0)*move
		return
	# Hips and shoulders roll against each other, the belly swings along.
	var roll=sin(TAU*(p+.08))*move
	var late=sin(TAU*(p-.08))*move
	rig.pose[Gait.SHIFT]+=Vector3(.028*roll,.014*cos(2.*TAU*p)*move,0)
	rig.pose[Gait.TURN]=Vector3(.03*sin(2.*TAU*p)*move,.13*cos(TAU*p)*move*minf(1.,p*3.)*minf(1.,(n-p)*3.),-.15*roll)
	rig.pose[Gait.HEAD]=Vector3(.07*sin(2.*TAU*(p-.1))*move+.02*breath*quiet,.55*look-.1*cos(TAU*p)*move,.09*late-.1*look)
	rig.pose[Gait.EAR_L].z=.1*late+.35*_bump(fposmod(time*.41,1.),0.,.06)
	rig.pose[Gait.EAR_R].z=.1*late-.35*_bump(fposmod(time*.33,1.),.4,.46)
	rig.pose[Gait.TAIL]=Vector3(.1*breath*quiet+.09*sin(2.*TAU*(p-.2))*move,.34*sin(TAU*(p-.2))*move+.26*sin(time*1.7)*quiet,.12*late)
	if habit<=0.: return
	var pick=rig.chance(3.)
	var hips=Vector3(0,.2,-.26)
	if pick<.6:
		# Everything has to be washed before it is eaten.
		var rub=sin(time*13.)
		var taste=smoothstep(1.35,1.1,rig.path.start-time+rig.seed_value)
		rig.rear(-.66*habit,hips,.03*habit)
		for i in 2:
			var s=1.-2.*i
			rig.hold(i,-1.18-.2*taste+.13*rub*s*(1.-taste),-.35,habit,.1*s,.13+.05*taste)
		for i in [2,3]:
			rig.pose[i].z+=.1*habit
			rig.pose[Gait.TIP+i].x=-.35*habit
		rig.pose[Gait.HEAD]=rig.pose[Gait.HEAD].lerp(Vector3(.3+.1*taste+.05*sin(time*19.)*taste,.0,.12*sin(time*2.1)),habit)
		rig.pose[Gait.FACE].x=maxf(rig.pose[Gait.FACE].x,(.25+.75*taste)*habit)
		rig.pose[Gait.TAIL].x-=.45*habit
		rig.pose[Gait.FACE].y=habit
		rig.cherry_spin=Vector3(.5*rub,time*3.,.3)
	elif pick<.82:
		# Follow a scent.
		var sniff=sin(time*17.)
		rig.rear(.16*habit,hips,.0)
		rig.pose[Gait.HEAD]=rig.pose[Gait.HEAD].lerp(Vector3(.5+.04*sniff,.4*sin(time*2.6),0),habit)
	else:
		# Sit and scratch the belly.
		var rub=sin(time*15.)
		rig.rear(-.7*habit,hips,.03*habit)
		rig.hold(0,-.62+.2*rub,.5,habit,.1)
		rig.hold(1,-.5,.3,habit,-.01)
		for i in [2,3]:
			rig.pose[i].z+=.1*habit
			rig.pose[Gait.TIP+i].x=-.35*habit
		rig.pose[Gait.HEAD]=rig.pose[Gait.HEAD].lerp(Vector3(-.12,.2,.22+.03*rub),habit)
		rig.pose[Gait.FACE].x=maxf(rig.pose[Gait.FACE].x,.6*habit)
		rig.pose[Gait.TAIL].x-=.45*habit

static func _bear(rig:Gait,time:float,p:float,n:float,move:float,quiet:float,flee:bool,habit:float):
	_feet(rig,RUN.baer if flee else WALK.baer,1.5,p,n,.2 if flee else .13,.6)
	var breath=sin(time*1.7)
	var jaw=.06+.03*breath
	# A hiccup shakes him from belly to ears.
	var hiccup=_bump(fposmod(time*.17,1.),.5,.535)*quiet
	rig.pose[Gait.FACE].x=maxf(rig.pose[Gait.FACE].x,.12+.1*sin(time*.8))*(1.-.8*hiccup) if not flee else -.25
	rig.pose[Gait.GAZE]=Vector3(.012*sin(time*.9)*quiet,0,0)
	if flee:
		var beat=sin(TAU*(p-.1))*move
		rig.pose[Gait.SHIFT].y+=(.03-.08*cos(TAU*(p-.05)))*move
		rig.pose[Gait.TURN]=Vector3(-.16*beat,0,.04*sin(TAU*p)*move)
		rig.pose[Gait.FACE].z+=.07*cos(TAU*(p-.02))*move
		rig.pose[Gait.HEAD]=Vector3(.16*sin(TAU*(p-.25))*move,0,.05*beat)
		rig.pose[Gait.EAR_L].x=-.4*move-.25*beat
		rig.pose[Gait.EAR_R].x=-.4*move-.25*beat
		rig.pose[Gait.TAIL].x=.4*beat
		rig.pose[Gait.FACE].y=.2+.16*sin(TAU*(p-.3))*move
		return
	# He falls from one shoulder onto the other. Head and ears arrive late.
	var weight=sin(TAU*(p+.02))*move
	var late=sin(TAU*(p-.1))*move
	var tread=cos(2.*TAU*(p-.04))*move
	rig.pose[Gait.SHIFT]+=Vector3(.05*weight,.028*tread-.012*move+.012*breath*quiet+.05*hiccup,0)
	rig.pose[Gait.TURN]=Vector3(.022*sin(2.*TAU*p)*move,.05*sin(TAU*(p+.25))*move*minf(1.,p*3.)*minf(1.,(n-p)*3.),-.085*weight)
	rig.pose[Gait.FACE].z+=.02*breath*quiet-.022*tread+.05*hiccup
	rig.pose[Gait.HEAD]=Vector3(.06*sin(2.*TAU*(p-.16))*move+.05*move-.22*hiccup+.03*breath*quiet,
		.2*_glance(time*.45,rig.seed_value)*quiet-.09*late,.09*late+.07*sin(time*.95)*quiet)
	rig.pose[Gait.EAR_L]=Vector3(-.3*hiccup,0,.13*late+.4*_bump(fposmod(time*.31,1.),0.,.06))
	rig.pose[Gait.EAR_R]=Vector3(-.3*hiccup,0,.13*late-.4*_bump(fposmod(time*.27,1.),.5,.56))
	rig.pose[Gait.TAIL].y=.35*late+.3*sin(time*9.)*_bump(fposmod(time*.2,1.),.1,.25)
	if habit>0.:
		var pick=rig.chance(4.)
		var hips=Vector3(0,.7,-.6)
		if pick<.55:
			# Sit down like a sack, legs out, and rub the belly or the back.
			var rub=sin(time*7.)
			var scratch=pick<.25
			rig.rear(-.52*habit,hips,.3*habit)
			for i in [2,3]:
				rig.pose[i]+=Vector3((-.07 if i==2 else .07),.05,.34)*habit
				rig.pose[Gait.TIP+i].x=-.75*habit
			if scratch:
				# A tree would be better, but the air has to do.
				rig.pose[Gait.TURN].z+=.17*rub*habit
				rig.pose[Gait.SHIFT]+=Vector3(.09*rub,.035*cos(time*14.),0)*habit
				for i in 2: rig.hold(i,-.65-.1*rub*(1.-2.*i),.5,habit)
			else:
				rig.hold(0,-.62+.12*rub,.45,habit,.16+.05*cos(time*7.))
				rig.hold(1,-.5,.45,habit,-.04)
			rig.pose[Gait.HEAD]=rig.pose[Gait.HEAD].lerp(Vector3(-.12+.05*rub,.0,.2*sin(time*1.6)),habit)
			rig.pose[Gait.FACE].x=maxf(rig.pose[Gait.FACE].x,.62*habit)
			jaw+=.12*habit
		elif pick<.78:
			# A yawn that takes the whole bear.
			rig.rear(-.05*habit,hips,.0)
			rig.pose[Gait.HEAD]=rig.pose[Gait.HEAD].lerp(Vector3(-.34,.1,.1),habit)
			rig.pose[Gait.FACE].x=maxf(rig.pose[Gait.FACE].x,habit)
			rig.pose[Gait.EAR_L].x-=.4*habit
			rig.pose[Gait.EAR_R].x-=.4*habit
			jaw+=.55*habit
		else:
			# Nose to the ground, there might be more honey.
			var sniff=sin(time*15.)
			rig.rear(.07*habit,hips,.0)
			rig.pose[Gait.HEAD]=rig.pose[Gait.HEAD].lerp(Vector3(.42+.03*sniff,.3*sin(time*1.9),0),habit)
	rig.pose[Gait.FACE].y=jaw+.2*hiccup
