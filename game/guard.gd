extends RefCounted
## Only the host chooses a target and applies collisions. Both cameras share the
## same resting pose, including when a guest takes over a bot's place.
enum { WATCH, CHASE, RETURN, NAP }
const HOME=Vector3(-.88,0,-.18)
const DURATION=10.
var arena
var at=HOME
var yaw=0.
var phase=WATCH
var rage=0.
var ends=0.
var bark_at=-20.
var cheer_at=-20.
var rest_y=0.
var next_hit={}

# Only the drawing side below. Nothing here feeds back into the game.
const CYCLE=42.
const SNACK=7.4
const PAW=Vector3(-.16,-.205,.7)
const REACH=Vector3(.62,.0,.06)
const OFFER=Vector3(.12,-.06,.7)
const FLING=Vector3(.2,.5,.42)
const BRACE=Vector3(.3,-.1,.6)
const HURRAY=Vector3(.42,.62,.12)
const MOUTH=Vector3(0,.16,.6)
var body
var head
var runner
var trunk
var face
var wild
var treat
var stone
var bubble
var arms=[]
var feet=[]
var paws=[]
var arm_pose=[Quaternion(),Quaternion()]
var after=0. # Runs on when the match clock has stopped.
var ending=0 # 1 for the winners' ceremony, -1 for the broken bowl.
var was_active=false
var turned_at=-20. # Left the chair or fell back into it.
var gallop=0.
var brake=0.
var pace=0.
var sink=0. # How far the head hangs, smoothed.
var tilt=0.
var yaw_seen=0.
var last_at=HOME

func _init(world):
	arena=world

func tick(dt):
	var now=arena.age
	if phase==NAP:
		if now>=ends: phase=WATCH
		return
	if phase==CHASE and now>=ends:
		phase=RETURN
		next_hit.clear()
	if phase==RETURN:
		_move(HOME,dt)
		if at.distance_to(HOME)<.32:
			at=HOME
			phase=NAP
			ends=now+5.
		return
	if phase==WATCH and arena.enemies.is_empty(): return
	var target=null
	var nearest=INF
	for e in arena.enemies.values():
		var d=at.distance_squared_to(e.at)
		if d<nearest and (phase==WATCH or not arena.airborne(e.kind)):
			target=e
			nearest=d
	if phase==WATCH:
		rage=minf(100.,rage+dt*(6. if nearest<144 else 1.))
		if rage>=100. or (nearest<81. and now-bark_at>=3.):
			arena.announce(["woof"])
		if rage>=100.:
			phase=CHASE
			ends=now+DURATION
			rage=0.
		return
	if not target:
		var turn=(DURATION+now-ends)*1.95
		_move(HOME+Vector3(sin(turn)*4.8,0.,cos(turn)*4.8),dt)
		return
	_move(target.at,dt)
	for uid in arena.enemies.keys():
		if not arena.enemies.has(uid) or next_hit.get(uid,0.)>now: continue
		var e=arena.enemies[uid]
		if arena.airborne(e.kind) or at.distance_squared_to(e.at)>3.4: continue
		next_hit[uid]=now+1.15
		arena.launch(uid,at,10.)
		arena._hit(uid,75+arena.wave*10,at)
		if now-bark_at>.85: arena.announce(["woof"])

func _move(goal,dt):
	var delta=goal-at
	if delta.x*delta.x+delta.z*delta.z>.01: yaw=atan2(delta.x,delta.z)
	var next=at.move_toward(Vector3(goal.x,at.y,goal.z),dt*12.)
	var floor_y=arena.terrain.height_at(next.x,next.z)
	if arena.bridge_at(next) and maxf(goal.y,at.y)>arena.Map.BRIDGE.y-2.: floor_y=maxf(floor_y,arena.Map.BRIDGE.y)
	if arena.terrain.voxels.in_water(next.x,next.z): floor_y=maxf(floor_y,arena.Water.LEVEL-.37)
	next.y=move_toward(at.y,maxf(floor_y,-3.),dt*17.)
	at=next

func _setup():
	body=arena.knoedel.get_node("Hund")
	rest_y=body.position.y
	head=body.get_node("Kopf")
	runner=arena.model("laufhund")
	arena.add_child(runner)
	runner.position=HOME
	trunk=runner.get_node("Rumpf")
	var copy=head.duplicate()
	copy.name="Kopf"
	copy.position=Vector3(0,.74,.5)
	runner.add_child(copy)
	var scowl=runner.get_node("Brauen")
	runner.remove_child(scowl)
	copy.add_child(scowl)
	scowl.position=Vector3.ZERO
	face=Face.new(head)
	wild=Face.new(copy)
	for side in ["L","R"]:
		arms.append(body.get_node("Arm"+side))
		feet.append(body.get_node("Pfote"+side))
		for leg in ["Vorne","Hinten"]: paws.append(trunk.get_node(leg+side))
	var bits=arena.model("naschen")
	arena.knoedel.add_child(bits)
	treat=bits.get_node("Kirsche")
	stone=bits.get_node("Kern")
	bubble=bits.get_node("Blase")

func render(dt):
	if not body: _setup()
	var t=arena.age+after
	var active=phase==CHASE or phase==RETURN
	if active!=was_active:
		was_active=active
		turned_at=t
		if active: runner.position=HOME+Vector3(0,.55,.18)
	runner.visible=active
	body.visible=not active
	# The bark has two syllables, like its sound.
	var woof=_pulse(t-bark_at)+.8*_pulse(t-bark_at-.31)
	var cheer=t-cheer_at if t-cheer_at<1.44 else -1.
	if active: _charge(dt,t,woof,cheer)
	else: _sit(dt,t,woof,cheer)

static func _pulse(x):
	return smoothstep(0.,.045,x)*(1.-smoothstep(.07,.25,x))

static func _span(x,a,b,soft=.25):
	return smoothstep(a,a+soft,x)*(1.-smoothstep(b-soft,b,x))

# --- in the chair -------------------------------------------------------------

func _sit(dt,t,woof,cheer):
	runner.position=HOME+Vector3.UP*.42
	runner.rotation.y=0.
	var target=null
	var best=24.*24.
	for e in arena.enemies.values():
		var d=e.at.distance_squared_to(HOME)
		if d<best:
			target=e.at-HOME
			best=d
	var spent=phase==NAP
	# Thieves have to come close before he interrupts his meal.
	var alarmed=target!=null and best<100.
	var idle=fmod(t,CYCLE)
	var calm=cheer<0. and not spent and not alarmed and ending==0
	var snack=-1.
	if calm:
		if target!=null: snack=fmod(t,SNACK+2.4)
		elif idle>2.6 and idle<2.6+SNACK: snack=idle-2.6
		elif idle>18. and idle<18.+SNACK: snack=idle-18.
		if snack>SNACK: snack=-1.
	var bored=calm and target==null
	var yawn=_span(idle,11.4,14.,.7) if bored else 0.
	var itch=_span(idle,14.8,17.2,.3) if bored else 0.
	var doze=smoothstep(26.4,29.,idle)*(1.-smoothstep(CYCLE-.5,CYCLE,idle)) if bored else 0.
	# Rising anger shows before he takes off.
	var fury=smoothstep(88.,100.,rage) if phase==WATCH and ending==0 else 0.

	var look=.42*sin(t*.55)*smoothstep(-.3,.3,sin(t*.31+.4))
	var nod=.03*sin(t*1.3)
	var lean=.05*sin(t*.8)
	var lid=.12
	var jaw=0.
	var tongue=0.
	var perk=0.
	var chew=0.
	var squash=0.
	var hop=0.
	var arm_l=Quaternion()
	var arm_r=Quaternion()
	var kick=0.
	if target!=null:
		look=clampf(atan2(target.x,target.z),-1.21,1.21)
		lid=-.8 if alarmed else 0.
		perk=1. if alarmed else .2
		nod+=.05 if alarmed else 0.
	treat.visible=snack>.95 and snack<2.72
	stone.visible=snack>5.24 and snack<6.5
	if snack>=0.:
		var grab=_span(snack,.35,1.5,.4)
		var hold=_span(snack,1.25,2.1,.3)
		var toss=_span(snack,1.9,2.5,.13)
		var gape=_span(snack,1.95,2.78,.12)
		var puff=_span(snack,4.85,5.26,.16)
		var spit=_span(snack,5.22,5.62,.07)
		chew=_span(snack,2.76,4.75,.2)
		look=lerpf(look,.95,_span(snack,.0,1.45,.35))
		look=lerpf(look,0.,_span(snack,1.4,4.9,.3))
		look=lerpf(look,-.35,_span(snack,4.8,5.9,.25))
		nod+=.13*grab+.1*hold-.66*gape+.06*chew*sin(snack*17.)-.3*puff+.42*spit
		lid=lerpf(lid,-.7,maxf(gape,spit))
		lid=lerpf(lid,.85,maxf(chew,puff*.7))
		jaw=gape*.95+chew*(.26+.24*sin(snack*17.))+spit*.32
		# A contented lick to finish.
		tongue=.95*_span(snack,6.15,7.2,.22)
		jaw+=.22*tongue
		lean+=.17*tongue*sin(snack*7.)
		squash=.09*_span(snack,2.7,2.95,.08)+.03*chew*maxf(0.,sin(snack*17.))-.03*puff+.05*spit
		arm_r=arm_r.slerp(_aim(REACH+Vector3(0,.05*sin(snack*26.),.06*sin(snack*19.))*_span(snack,.85,1.3,.1)),grab)
		arm_r=arm_r.slerp(_aim(OFFER),hold).slerp(_aim(FLING),toss)
	if yawn>0.:
		nod-=.42*yawn
		jaw=yawn*1.15
		lid=yawn
		tongue=.4*yawn
		squash-=.045*yawn
		arm_l=arm_l.slerp(_mirror(_aim(HURRAY)),yawn*.8)
		arm_r=arm_r.slerp(_aim(HURRAY),yawn*.8)
	if itch>0.:
		kick=itch*(.85+.15*sin(t*31.))
		lean-=.34*itch
		nod+=.24*itch
		look=lerpf(look,.38,itch)
		lid=lerpf(lid,.95,itch)
		tongue=.7*itch
		jaw=.3*itch
	var breath=sin(t*2.2)
	var depth=.013
	bubble.visible=false
	if doze>0.:
		# Slowly sinks sideways, then catches himself with a start.
		var slide=fmod(idle-26.4,5.6)/5.6
		var jerk=_span(slide,.93,1.,.025)
		breath=sin(slide*TAU*2.)
		depth=lerpf(depth,.034,doze)
		look=lerpf(look,.0,doze)
		nod=lerpf(nod,.2+.3*slide-.42*jerk,doze)
		lean=lerpf(lean,.05+.3*slide*slide*(1.-jerk),doze)
		lid=lerpf(lid,1.-1.5*jerk,doze)
		jaw=doze*(.16+.13*breath)
		perk=lerpf(perk,-.5+1.5*jerk,doze)
		var swell=maxf(0.,-breath)*float(slide<.9)*doze
		if swell>.03:
			bubble.visible=true
			bubble.transform=arena.knoedel.global_transform.affine_inverse()*head.global_transform*Transform3D(Basis().scaled(Vector3.ONE*(.25+1.25*swell)),Vector3(-.09,.4,.78))
	elif fmod(t,4.1)<.14 or fmod(t,9.7)<.12: lid=1.
	if spent:
		var gasp=sin(t*14.)
		breath=gasp
		depth=.03
		look=.12*sin(t*1.3)
		nod=-.2+.05*gasp
		jaw=.72+.16*gasp
		tongue=1.+.08*gasp
		lid=.45
		perk=-.9
		lean=.1*sin(t*.9)
	if fury>0.:
		lean+=.03*fury*sin(t*61.)
		nod+=.17*fury
		lid=lerpf(lid,.25,fury)
		jaw=.12*fury*(1.+sin(t*47.))
		perk=fury
		kick=.16*fury*maxf(0.,sin(t*19.))
	if cheer>=0.:
		# Two happy hops: crouch, fly, land.
		var u=fmod(cheer,.72)
		var fly=clampf((u-.16)/.42,0.,1.)
		hop=4.*fly*(1.-fly)
		squash=.13*_span(u,0.,.2,.08)-.09*hop+.15*_span(u,.56,.74,.06)
		arm_l=arm_l.slerp(_mirror(_aim(HURRAY)),.35+.65*hop)
		arm_r=arm_r.slerp(_aim(HURRAY),.35+.65*hop)
		look=.2*sin(cheer*TAU/.72)
		nod=-.32*hop
		lid=.9
		jaw=.35+.5*hop
		tongue=.75
		perk=1.
	if ending<0:
		# Fright, disbelief, then the long look at the empty place.
		var grief=smoothstep(.7,1.9,after)
		var sob=grief*maxf(0.,sin(after*2.6))**3
		look=lerpf(.75,lerpf(.85,.32,smoothstep(3.,4.2,after)),grief)
		nod=lerpf(-.22,.3+.07*sob*sin(after*24.),grief)
		lean=-.1*grief
		lid=lerpf(-1.,.3+.3*sob,grief)
		jaw=lerpf(.8,.1+.12*sob*(1.+sin(after*24.)),grief)
		tongue=0.
		perk=lerpf(1.,-1.5,grief)
		squash=lerpf(-.07,.05-.035*sob,grief)
	elif ending>0:
		arm_r=_aim(Vector3(.4,.52+.14*sin(after*8.7),.34))
		if cheer<0.:
			lid=.15
			jaw=.38+.08*sin(after*9.)
			tongue=.7
			nod=-.16

	# Fell back into the chair: a heavy landing that wobbles out.
	var plop=t-turned_at
	if plop<1.1: squash+=.24*exp(-4.6*plop)*cos(plop*17.)
	# He rears up out of the seat, then the second syllable drops him back into it.
	squash-=.085*woof
	nod-=.33*woof
	jaw=maxf(jaw,woof*1.05)
	tongue=maxf(tongue,.5*minf(1.,woof))
	arm_l=arm_l.slerp(_mirror(_aim(BRACE)),minf(1.,woof))
	arm_r=arm_r.slerp(_aim(BRACE),minf(1.,woof))
	lid=lerpf(lid,-.6,minf(1.,woof))

	body.position.y=rest_y+.34*hop
	body.rotation.x=.15*woof+.06*fury
	body.rotation.z=(.09*sin(cheer*TAU/1.44) if cheer>=0. else 0.)+.015*sin(t*61.)*fury
	var swell=depth*breath
	body.scale=Vector3(1.+swell*.6+squash*.55,1.+swell*.35-squash,1.+swell+squash*.55)
	var quick=minf(dt*(24. if woof>0. else 13.),1.)
	arm_pose[0]=arm_pose[0].slerp(arm_l,quick)
	arm_pose[1]=arm_pose[1].slerp(arm_r,quick)
	for i in 2:
		arms[i].quaternion=arm_pose[i]
		var side=i*2-1
		var foot=feet[i]
		foot.rotation.x=-.75*hop-.5*woof-.06*sin(t*1.7+i)-(1.3*kick if i==1 else .1*kick)
		foot.rotation.y=side*.09*sin(t*1.1+i*1.4)
		foot.rotation.z=.5*kick if i==1 and itch>0. else 0.
	sink=lerpf(sink,nod,minf(dt*(17. if snack>=0. or cheer>=0. or woof>0. else 9.),1.))
	tilt=lerpf(tilt,lean,minf(dt*8.,1.))
	yaw_seen=lerp_angle(yaw_seen,look,minf(dt*6.,1.))
	face.pose(dt,Vector3(sink,yaw_seen,tilt),body.position.y-.2*squash)
	face.mood(dt,look-yaw_seen,lid,jaw,tongue,perk,.035*sin(t*52.)*doze*maxf(0.,breath)+.05*chew*sin(snack*8.5))
	if snack>=0.: _snack_props(snack)

# The cherry goes up and comes back.
func _snack_props(s):
	var paw=body.transform*arms[1].transform*PAW
	if s<1.98:
		treat.position=paw
		treat.rotation=Vector3(.3,0.,-.2)
	else:
		var u=(s-1.98)/.74
		treat.position=paw.lerp(body.transform*head.transform*MOUTH,u)+Vector3.UP*(4.*u*(1.-u)*.95)
		treat.rotation=Vector3(u*9.,0.,u*5.)
	var f=(s-5.24)/.62
	var out=Vector3(-1.32,1.42,.72).lerp(Vector3(-2.35,.05,2.5),f)
	if f<1.: out.y+=1.9*f*(1.-f)
	else:
		# Bounces once in the grass.
		var g=(f-1.)/.6
		out=Vector3(-2.35-.35*g,.05+.8*maxf(0.,g*(1.-g)),2.5+.6*g)
	stone.position=out
	stone.rotation=Vector3(f*14.,f*5.,0.)

static func _aim(where):
	return Quaternion(PAW.normalized(),where.normalized())

static func _mirror(q):
	return Quaternion(q.x,-q.y,-q.z,q.w)

# --- the furry cannonball -------------------------------------------------------

func _charge(dt,t,woof,cheer):
	var since=t-turned_at
	# Legs spin on the spot first, then he shoots off after his own position.
	var windup=1.-smoothstep(.16,.42,since)
	var moved=at.distance_to(last_at)
	last_at=at
	if dt>0.: pace=lerpf(pace,clampf(moved/dt/12.,0.,1.),minf(1.,dt*9.))
	var turn=angle_difference(runner.rotation.y,yaw)
	var skid=clampf(absf(turn)*1.1-.7,0.,1.)
	if phase==RETURN: skid=maxf(skid,1.-smoothstep(1.2,3.4,at.distance_to(HOME)))
	brake=lerpf(brake,skid*(1.-windup),minf(1.,dt*11.))
	gallop+=dt*(13.5+17.*windup)*lerpf(.75,1.,pace)
	var c=cos(gallop)
	var run=(1.-brake)*(1.-.75*windup)
	var hop=0.
	if cheer>=0.: hop=sin(cheer*TAU/1.44)**2
	var air=.34*maxf(0.,c)*run
	var goal=at+Vector3.UP*(air+.3*woof+.32*hop+.1*windup)
	runner.position=runner.position.lerp(goal,minf(1.,dt*lerpf(24.,2.5,windup)))
	runner.rotation.y=lerp_angle(runner.rotation.y,yaw,minf(1.,dt*13.))
	runner.rotation.z=lerpf(runner.rotation.z,clampf(-turn*.55,-.42,.42),minf(1.,dt*10.))
	var stretch=.13*c*run-.17*windup-.07*brake
	runner.scale=Vector3(1.-stretch*.45,1.-stretch*.5-.1*windup,1.+stretch)
	trunk.rotation.x=.17*sin(gallop)*run-.3*brake+.12*windup-.14*woof
	for i in 4:
		var front=i%2==0
		var late=.3*float(i>1)
		var swing=(-1.15 if front else 1.15)*cos(gallop-late-(0. if front else .45))
		paws[i].rotation.x=lerpf(swing,-.95 if front else -.8,brake)
	var tail=trunk.get_node("Schwanz")
	tail.rotation=Vector3(.3*sin(gallop-.9),(.8+.4*hop)*sin(t*25.),0.)
	var cloth=runner.get_node("Umhang")
	cloth.rotation=Vector3(-.12+.2*sin(gallop-1.2)*run+.85*brake+.7*windup,.12*sin(gallop*.5)-turn*.35,0.)
	cloth.scale.z=1.-.35*maxf(brake,windup)
	sink=lerpf(sink,-.1-.2*woof-.13*sin(gallop-.5)*run+.2*brake+.16*windup-.19*hop,minf(1.,dt*16.))
	tilt=.07*sin(gallop*.5)
	yaw_seen=lerpf(yaw_seen,clampf(turn*.6,-.6,.6),minf(1.,dt*10.))
	wild.root.position.y=.74+.09*sin(gallop-.4)*run-.06*windup+.1*brake
	wild.pose(dt,Vector3(sink,yaw_seen,tilt),runner.position.y*1.3+.12*sin(gallop))
	wild.mood(dt,0.,lerpf(-.35,-1.,brake),.36+.15*c+.6*woof,.55+.45*pace,-.6-.5*pace,.07*sin(gallop*2.),.6*pace)
	bubble.visible=false
	treat.visible=false
	stone.visible=false

## Everything that moves in one head. Loose skin trails behind on a spring.
class Face:
	var root
	var eyes
	var lids
	var jaw
	var tongue
	var jowls
	var ears
	var trail=Vector3.ZERO # pitch, yaw, height
	var speed=Vector3.ZERO
	var lid=0.
	var open=0.
	var lick=0.
	var perk=0.
	var gaze=0.

	func _init(node):
		root=node
		eyes=[node.get_node("AugeL"),node.get_node("AugeR")]
		lids=node.get_node("Lider")
		jaw=node.get_node("Kiefer")
		tongue=jaw.get_node("Zunge")
		jowls=node.get_node("Lefzen")
		ears=[node.get_node("OhrL"),node.get_node("OhrR")]

	func pose(dt,turn:Vector3,height:float):
		root.rotation=turn
		var goal=Vector3(turn.x,turn.y,height)
		if dt>.2:
			trail=goal
			speed=Vector3.ZERO
			return
		var step=minf(dt,.033)
		speed+=((goal-trail)*230.-speed*15.)*step
		trail+=speed*step

	func mood(dt,side,lid_goal,jaw_goal,tongue_goal,perk_goal,flutter=0.,wind=0.):
		var fast=minf(dt*24.,1.)
		lid=lerpf(lid,lid_goal,fast)
		open=lerpf(open,jaw_goal,fast)
		lick=lerpf(lick,tongue_goal,minf(dt*14.,1.))
		perk=lerpf(perk,perk_goal,minf(dt*7.,1.))
		gaze=lerpf(gaze,clampf(side,-.5,.5),minf(dt*15.,1.))
		var pitch=clampf(trail.x-root.rotation.x,-.6,.6)
		var sway=clampf(angle_difference(root.rotation.y,trail.y),-.6,.6)
		var drop=clampf(-.045*speed.z,-.3,.3)
		lids.rotation.x=lid*(1.02 if lid>0. else .42)
		for eye in eyes: eye.rotation.y=gaze
		jaw.rotation.x=.52*open-.3*drop
		tongue.scale=Vector3(lerpf(.8,1.,lick),lerpf(.35,1.,lick),lerpf(.4,1.,lick))
		tongue.rotation=Vector3(-.5*drop-.35*wind,sway*.6,0.)
		jowls.rotation=Vector3(-.55*pitch-.28*wind-.1*open,sway*.35,sway*.75+flutter)
		jowls.scale=Vector3(1.+.12*wind+.05*open,clampf(1.-.1*open+1.3*drop-.12*wind+.4*absf(flutter),.6,1.35),1.)
		for i in 2:
			var s=i*2-1
			ears[i].rotation=Vector3(1.1*pitch-.75*wind,.5*sway,s*(.3*perk-1.9*drop+.25*wind+.4*sway*s))

static func bark():
	var clip=AudioStreamWAV.new()
	clip.format=AudioStreamWAV.FORMAT_16_BITS
	clip.mix_rate=22050
	var bytes=PackedByteArray()
	bytes.resize(26000)
	var phase_angle=0.
	for i in 13000:
		var t=i/22050.
		var part=t if t<.31 else t-.31
		var envelope=smoothstep(.0,.014,part)*(1.-smoothstep(.065,.236,part))
		phase_angle+=TAU*(106.+(47. if t<.31 else 26.)*sin(minf(PI,part*21.))+7.*sin(t*167.))/22050.
		var sample=sin(phase_angle)+.65*sin(2.*phase_angle)+.52*sin(4.*phase_angle+.8*sin(t*107.))
		bytes.encode_s16(i*2,roundi(tanh(sample*1.6)*envelope*22000.))
	clip.data=bytes
	return clip
