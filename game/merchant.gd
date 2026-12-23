extends Node3D
## The hamster who runs the festival shop. Drawing only: the arena decides at which
## stall he stands, this script gets him there and keeps him busy.
## Every frame asks his clocks for a pose. Arms, head and props follow that pose with a
## short delay, so anything can interrupt him without a jump.

enum {AWAY,RISE,SHOP,MOVE,DUCK}
# He is a head too short for the counter and stands on this crate.
const CRATE=.34
# Where he holds it on the way to another stall.
const CARRIED=Vector3(0,.42,.66)
const LID_SHUT=1.85
const NOTICE=9.
const SPEED=8.5
const RISING=1.
const DUCKING=1.
const PACKING=.6
const GREETING=2.4
const CHEERING=1.7
const WORKDAY=17.
const MOUTH=Vector3(.03,.93,.42)

var arena
var state=AWAY
var clock=0.
var since=0.
var start:Vector3
var goal:Vector3
var goal_yaw=0.
var travel=0.
var carry=0.
var met=false
var alone=0.
var greeting=GREETING
var joy=CHEERING
var attention=0.
var gaze=Vector3.ZERO

var body:Node3D
var head:Node3D
var lid:Node3D
var look:Node3D
var ears:Node3D
var hat:Node3D
var arms:Array[Node3D]=[]
var feet:Array[Node3D]=[]
var coin:Node3D
var apple:Node3D
var rag:Node3D
var crate:Node3D
var body_rest:Vector3
var hat_rest:Vector3
var look_rest:Vector3
var coin_rest:Vector3
var arm_rest:PackedVector3Array=[]
var feet_rest:PackedVector3Array=[]

# What the pose of this frame asks for. Index 0 is the arm at -x, turns are pitch, yaw, roll.
var turn_l:Vector3
var turn_r:Vector3
var reach_l:Vector3
var reach_r:Vector3
var nod:Vector3
var lean:Vector3
var toss=0.
var spin=0.
var eaten=0.
var puff=0.
var shut=0.
var hat_hop=0.
var hat_tip=0.
var holds_coin=false
var holds_apple=false
var holds_rag=false

func setup(world):
	arena=world
	var art=arena.model("haendler")
	add_child(art)
	body=art.get_node("Koerper")
	head=body.get_node("Kopf")
	lid=head.get_node("Lid")
	look=head.get_node("Blick")
	ears=head.get_node("Ohren")
	hat=head.get_node("Hut")
	coin=body.get_node("Marke")
	crate=art.get_node("Kiste")
	for side in ["L","R"]:
		arms.append(body.get_node("Arm"+side))
		feet.append(art.get_node("Fuss"+side))
		arm_rest.append(arms[-1].position)
		feet_rest.append(feet[-1].position)
	rag=arms[0].get_node("Tuch")
	apple=arms[1].get_node("Apfel")
	body_rest=body.position
	hat_rest=hat.position
	look_rest=look.position
	coin_rest=coin.position-arm_rest[0]
	for prop in [coin,apple,rag]: prop.scale=Vector3.ONE*.001
	hide()

func place(at:Vector3,yaw:float):
	if state in [RISE,SHOP,MOVE] and goal.is_equal_approx(at) and is_equal_approx(goal_yaw,yaw): return
	goal=at
	goal_yaw=yaw
	if state in [RISE,SHOP,MOVE]:
		start=position
		travel=Vector2(at.x-start.x,at.z-start.z).length()/SPEED
		since=carry*PACKING
		state=MOVE
	else:
		position=at
		rotation.y=yaw
		carry=0.
		_enter(RISE)
	greeting=GREETING
	joy=CHEERING

func leave():
	if state!=AWAY and state!=DUCK: _enter(DUCK)

func cheer():
	if state==SHOP: joy=0.

func _enter(next:int):
	state=next
	since=0.
	met=false
	attention=0.

static func _during(x:float,from:float,to:float,ease:float)->float:
	return smoothstep(from,from+ease,x)*(1.-smoothstep(to-ease,to,x))

# Height of a hop that lasts while x runs from 0 to 1.
static func _leap(x:float,height:float)->float:
	return height*4.*x*(1.-x) if x>0. and x<1. else 0.

func animate(dt:float,customer):
	if state==AWAY: return
	clock+=dt
	since+=dt
	turn_l=Vector3(.12,0,0)
	turn_r=turn_l
	reach_l=Vector3.ZERO
	reach_r=Vector3.ZERO
	nod=Vector3.ZERO
	lean=Vector3.ZERO
	toss=0.
	spin=0.
	eaten=0.
	puff=0.
	shut=0.
	hat_hop=0.
	hat_tip=1.
	holds_coin=false
	holds_apple=false
	holds_rag=false
	var lift=CRATE
	var squash=1.
	var narrow=1.
	var box=1.
	var step=0.
	match state:
		RISE:
			# The crate drops in, then he shoots out of it.
			box=minf(1.,since/.16)*(1.+.22*sin(minf(since/.34,1.)*PI*2.)*(1.-minf(since/.34,1.)))
			var up=clampf((since-.22)/.24,0.,1.)
			lift=lerpf(-1.55,CRATE,1.-(1.-up)*(1.-up))+_leap((since-.42)/.3,.24)
			narrow=lerpf(.72,1.,smoothstep(.34,.5,since))
			squash=1.+.22*_during(since,.2,.55,.12)-.2*_during(since,.68,.88,.08)+.06*_during(since,.84,1.,.07)
			hat_hop=.3*_during(since,.44,.84,.18)
			var ta=_during(since,.36,.95,.12)
			turn_l=Vector3(-1.5*ta,-.9*ta,0)
			turn_r=Vector3(-1.5*ta,.9*ta,0)
			nod.x=-.2*ta
			if since>=RISING: _enter(SHOP)
		SHOP:
			squash=1.+.014*sin(clock*2.7)
			_attend(dt,customer)
			if joy<CHEERING:
				joy+=dt
				var a=(joy-.12)/.42
				var b=(joy-.62)/.36
				lift+=_leap(a,.42)+_leap(b,.24)
				squash+=-.2*_during(joy,0.,.16,.07)+.1*(_during(a,0.,1.,.4)+_during(b,0.,1.,.4))-.16*(_during(joy,.53,.65,.05)+_during(joy,.97,1.12,.06))
				_cheer()
			elif greeting<GREETING:
				greeting+=dt
				lift+=_leap((greeting-.1)/.3,.16)
				squash+=-.1*_during(greeting,0.,.14,.05)-.12*_during(greeting,.39,.52,.05)
				_greet()
			elif attention>.5: _serve(fmod(clock,8.))
			else: _work(fmod(clock,WORKDAY))
		MOVE:
			var arrive=PACKING+travel
			var x:float
			if since<PACKING:
				x=since/PACKING
				carry=x
			else:
				x=clampf((since-arrive)/PACKING,0.,1.)
				carry=1.-x
			lift=CRATE*(1.-smoothstep(.3,.6,carry))+_leap((x-.2)/.6,.5)
			squash=1.-.2*_during(x,0.,.24,.1)+.12*_during(x,.24,.7,.2)-.2*_during(x,.78,1.,.09)
			var way=clampf((since-PACKING)/maxf(travel,.001),0.,1.)
			var pos=start.lerp(goal,way)
			position.x=pos.x
			position.z=pos.z
			# Over a hole there is no ground, he keeps his height and runs on.
			var ground=arena.terrain.height_at(pos.x,pos.z) if way>0. and way<1. else pos.y
			if is_finite(ground): position.y=lerpf(position.y,ground,1.-exp(-dt*16.))
			var ahead=atan2(goal.x-start.x,goal.z-start.z) if travel>.05 else goal_yaw
			rotation.y=lerp_angle(rotation.y,goal_yaw if way>=1. else ahead,1.-exp(-dt*11.))
			step=smoothstep(0.,.1,way)*(1.-smoothstep(.97,1.,way))
			_haul(step)
			lift+=.07*absf(sin(clock*15.))*step
			squash+=.05*sin(clock*30.+.8)*step
			if since>=arrive+PACKING:
				position=goal
				rotation.y=goal_yaw
				_enter(SHOP)
		DUCK:
			# He is gone before his hat has noticed.
			var down=clampf((since-.16)/.2,0.,1.)
			carry=move_toward(carry,0.,dt*5.)
			lift=lerpf(CRATE*(1.-smoothstep(.3,.6,carry)),-1.6,down*down)+_leap(since/.18,.1)
			narrow=1.-.3*smoothstep(.12,.24,since)
			squash=1.+.18*_during(since,.08,.4,.08)
			var fall=clampf((since-.5)/.22,0.,1.)
			box=1.-smoothstep(.84,.98,since)
			hat_hop=maxf(0.,CRATE*box-lift-1.3*fall*fall)*float(since>.16)
			hat_tip=1.-fall
			turn_l=Vector3(-1.7,-.5,0)
			turn_r=Vector3(-1.7,.5,0)
			nod.x=-.15
			narrow*=maxf(box,.001)
			if since>=DUCKING:
				state=AWAY
				hide()
				return
	_apply(dt,lift,squash,narrow,box,step)
	show()

func _attend(dt:float,customer):
	var near=false
	if customer!=null:
		var way:Vector3=customer-position
		var distance=Vector2(way.x,way.z).length()
		near=distance<NOTICE
		if near:
			gaze.y=clampf(wrapf(atan2(way.x,way.z)-rotation.y,-PI,PI),-1.5,1.5)
			gaze.x=clampf(-atan2(way.y,maxf(distance,.6)),-.45,.45)
	attention=move_toward(attention,float(near),dt*3.)
	alone=0. if near else alone+dt
	if near and not met:
		met=true
		greeting=0.
	elif alone>5.: met=false
	# The belly turns a little, the head does the rest.
	nod+=Vector3(gaze.x,gaze.y*.62,0)*attention
	lean.y+=gaze.y*.38*attention

func _greet():
	var on=_during(greeting,.08,GREETING,.22)
	var wave=sin(greeting*13.)
	turn_r=Vector3(-1.35-.1*wave,.8+.42*wave,0)*on
	reach_r=Vector3(.03,.05,0)*on
	turn_l=Vector3(.2,-.25,0)*on
	nod+=Vector3(-.08,0,.1*sin(greeting*6.5))*on
	lean+=Vector3(.04,0,.05*wave)*on
	hat_hop=.24*_leap((greeting-.34)/.36,1.)
	shut=_during(greeting,1.2,2.1,.12)

func _cheer():
	var on=_during(joy,.1,CHEERING,.2)
	var wave=sin(joy*21.)
	turn_l=Vector3(-1.45,-.75+.2*wave,0)*on
	turn_r=Vector3(-1.45,.75+.2*wave,0)*on
	reach_l=Vector3(-.03,.06,0)*on
	reach_r=Vector3(.03,.06,0)*on
	nod+=Vector3(-.16,0,.1*wave)*on
	hat_hop=.3*_leap((joy-.2)/.46,1.)+.15*_leap((joy-.7)/.36,1.)
	shut=_during(joy,.16,1.45,.1)
	puff=.05*on

# Look at this, and at this, and it was never cheaper.
func _serve(t:float):
	var offer=_during(t,.2,3.4,.4)
	var sweep=_during(t,3.5,5.9,.35)
	var rub=_during(t,5.9,8.,.3)
	holds_apple=t<3.3
	var side=smoothstep(3.7,5.2,t)
	turn_r=Vector3(-.42-.1*sin(t*3.),-.15,0)*offer+Vector3(-.1,.5,0)*sweep
	reach_r=Vector3(-.03,.05,.12)*offer
	turn_l=Vector3(.25,-.2,0)*offer+Vector3(-.45+.12*sin(side*PI),lerpf(.55,-1.,side),0)*sweep
	nod+=Vector3(.05,0,.14*sin(t*2.4))*offer+Vector3(.02,-.25*sin(side*PI*2.),-.1)*sweep
	lean+=Vector3(.13,0,0)*offer+Vector3(.05,-.12+.24*side,0)*sweep
	# Rubs his paws while the other one thinks about it.
	var slide=sin(t*15.)
	turn_l+=Vector3(-.3+.1*slide,.62,0)*rub
	turn_r+=Vector3(-.3-.1*slide,-.62,0)*rub
	reach_l+=Vector3(.03,.02,.13+.03*slide)*rub
	reach_r+=Vector3(-.03,.02,.13-.03*slide)*rub
	nod+=Vector3(.06,0,.05*sin(t*7.))*rub

func _work(t:float):
	if t<7.6:
		# Counting the takings: one, two, three, and into the cheek with it.
		holds_coin=t<6.1
		var beat=fmod(t-.4,1.35)
		if t>.4 and t<4.45:
			var fly=(beat-.22)/.8
			toss=_leap(fly,.5+.09*floorf((t-.4)/1.35))
			spin=TAU*2.*clampf(fly,0.,1.)
			turn_l=Vector3(.18*_during(beat,0.,.24,.1)-.38*_during(beat,.16,.5,.12)+.14*_during(beat,.98,1.2,.06),.1,0)
			nod+=Vector3(-.55*toss+.1,-.32,.03)
		elif t<7.6:
			# Nobody is looking?
			var check=_during(t,4.45,5.6,.12)
			nod+=Vector3(.05,.75*sin((t-4.45)*5.4),0)*check
			eaten=smoothstep(5.55,6.,t)
			var lift=_during(t,5.4,6.7,.25)
			turn_l=Vector3(-1.,.5,0)*lift
			reach_l=Vector3(.06,.04,.05)*lift
			nod+=Vector3(-.12*lift,-.1*lift,0)
			var chew=_during(t,6.,7.5,.2)
			puff=chew*(.05+.03*sin(t*17.))
			shut=chew*float(t>6.3)
	elif t<14.2:
		# Every apple gets its shine. This one is never sold.
		holds_apple=t<13.9
		holds_rag=t<12.
		var rub=_during(t,7.7,11.9,.35)
		var admire=_during(t,11.8,14.,.35)
		var round_l=t*11.
		turn_r=Vector3(-.3,-.5,0)*rub+Vector3(-.78,.42,0)*admire
		reach_r=Vector3(-.04,.02,.12)*rub+Vector3(.02,.04,.08)*admire
		turn_l=Vector3(-.42+.13*sin(round_l),.8+.13*cos(round_l),0)*rub+Vector3(.15,-.1,0)*admire
		reach_l=Vector3(.13,.07,.17)*rub
		nod+=Vector3(.2,.12,.06*sin(t*5.5))*rub+Vector3(-.02,.42,.2)*admire
		lean+=Vector3(.05,0,.025*sin(round_l))*rub
	else:
		# Up on his toes: is anybody coming?
		var peek=_during(t,14.5,16.8,.3)
		nod+=Vector3(-.1,.8*sin((t-14.5)*2.7),0)*peek
		reach_l=Vector3(0,.03,.02)*peek
		reach_r=reach_l
		turn_l=Vector3(-.15,.25,0)*peek
		turn_r=Vector3(-.15,-.25,0)*peek
		lean.x=.07*peek
		puff=-.02*peek

func _haul(step:float):
	# Both paws on the crate, the feet run ahead of the rest.
	turn_l=Vector3(-.12,.12,0)*carry
	turn_r=Vector3(-.12,-.12,0)*carry
	reach_l=Vector3(0,-.02,.03)*carry
	reach_r=reach_l
	lean=Vector3(-.12*step,0,.1*sin(clock*15.)*step)
	nod=Vector3(-.06,.1*sin(clock*3.1),-.13*sin(clock*15.-.5))*step
	hat_hop=.05*absf(sin(clock*15.-.9))*step

func _apply(dt:float,lift:float,squash:float,narrow:float,box:float,step:float):
	var follow=1.-exp(-dt*15.)
	var wide=narrow/sqrt(squash)
	body.position=body_rest+Vector3.UP*lift
	body.scale=Vector3(wide,squash,wide)
	body.rotation=body.rotation.lerp(lean,follow)
	head.rotation=head.rotation.lerp(nod,follow*.8)
	# A full cheek goes sideways.
	head.scale=Vector3(1.+puff,1.-puff*.4,1.+puff*.3)
	var blink=fmod(clock*.29,1.)
	lid.rotation.x=lerpf(lid.rotation.x,LID_SHUT*maxf(shut,1.-absf(blink-.03)/.03),1.-exp(-dt*32.))
	look.position=look_rest+Vector3(clampf((nod.y-head.rotation.y)*.03,-.012,.012),0,0)
	var twitch=_during(fmod(clock,3.7),.0,.34,.06)*sin(clock*42.)
	ears.rotation=Vector3(.12*twitch-.25*step,0,.05*twitch)
	hat.position=hat_rest+Vector3.UP*hat_hop/squash
	var tip=minf(hat_hop,.35)*hat_tip
	hat.rotation=Vector3(-.5*tip,0,-.6*tip)
	arms[0].rotation=arms[0].rotation.lerp(turn_l,follow)
	arms[1].rotation=arms[1].rotation.lerp(turn_r,follow)
	arms[0].position=arms[0].position.lerp(arm_rest[0]+reach_l,follow)
	arms[1].position=arms[1].position.lerp(arm_rest[1]+reach_r,follow)
	var palm=arms[0].transform*coin_rest
	coin.position=(palm+Vector3.UP*toss).lerp(MOUTH,eaten)
	coin.rotation=Vector3(spin,.5,0)
	_offer(coin,holds_coin,dt)
	_offer(apple,holds_apple,dt)
	_offer(rag,holds_rag,dt)
	for i in 2:
		var stride=sin(clock*15.+PI*i)*step
		# In the air the feet dangle, on the run they whirl.
		feet[i].position=feet_rest[i]+Vector3(0,lift+.07*maxf(0.,cos(clock*15.+PI*i))*step,.13*stride)
		feet[i].rotation.x=-.9*stride
		feet[i].scale=Vector3(narrow,1.,narrow)
	var held=smoothstep(.15,.8,carry)
	crate.position=Vector3(0,CARRIED.y+.05*sin(clock*30.)*step,CARRIED.z)*held+Vector3.UP*.45*sin(held*PI)
	crate.scale=Vector3.ONE*maxf(box,.001)

func _offer(prop:Node3D,wanted:bool,dt:float):
	var size=move_toward(prop.scale.x,1. if wanted else .001,dt*6.)
	prop.scale=Vector3.ONE*size
	prop.visible=size>.01
