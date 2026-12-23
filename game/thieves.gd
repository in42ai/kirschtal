extends Node3D
## Animate the live model only. Detached pieces still use the original GLB.

enum { RUNNER, SHIELD, GLIDER, HEALER, BOSS, MOLE, LOGGER, SLIME, SMALL, BALLOON, KING }
enum { ORDINARY, SPRINTER, ARMORED, HUNTER, PAVER }
const LEG_ARC=[.59,.36,0.,.48,.33,.62,.47,.54,.49,0.,.37]
# Nodes below Koerper that lag behind it or act on their own.
const EXTRAS={MOLE:["PfoteL","Nase"],LOGGER:["Bart","Schweif","Vogel"],SLIME:["Augen","Haube"],SMALL:["Augen","Haube"],
	BALLOON:["Huelle","Kopf","Quirl","Werkzeug/Kirsche"],KING:["Kopf","Bauch","Kiepe","Wurfarm","Kopf/Kiefer","Wurfarm/Kirsche"]}

var body:Node3D
var arm:Node3D
var left:MeshInstance3D
var right:MeshInstance3D
var hip:float
var phase:float
var clock=0.
var walk=0.
var health=0.
var recoil=0.
var cast=0.
var gear:MeshInstance3D
var bundle:MeshInstance3D
var footfall=0.
var puppet
var flame:MeshInstance3D
var fins=[]
var extra=[]
var rest:PackedVector3Array
var sag=Vector3.ZERO
var sway=Vector3.ZERO
var skill=9.
var armed=true
var toss=0.
var swing=0.
var empty=9.
var temper=0.
var fury=0
var clods=0.
# Parts nested under the body. Not every kind has them.
var head:Node3D
var mimic=preload("res://mimic.gd").new()
var look=0.
var jaw:Node3D
var lid:Node3D
var steam:Node3D
var hat:Node3D
var mood:float
var drag=Vector2.ZERO

func setup(model:Node3D,kind:int,id:int,role:int=ORDINARY):
	add_child(model)
	mimic.setup(model,fmod(id*1.71,TAU))
	body=model.get_node("Koerper")
	arm=model.get_node("Werkzeug")
	arm.reparent(body,false)
	phase=fmod(id*2.39,TAU)
	mood=fmod(id*1.71,TAU)
	head=body.get_node_or_null("Kopf")
	jaw=body.get_node_or_null("Kiefer")
	lid=body.get_node_or_null("Deckel")
	if lid:
		steam=lid.get_node("Dampf")
		steam.hide()
	if kind==GLIDER:
		left=model.get_node("FluegelL")
		right=model.get_node("FluegelR")
		left.reparent(body,false)
		right.reparent(body,false)
	else:
		left=model.get_node("BeinL")
		right=model.get_node("BeinR")
		hip=left.position.y
		if kind==BOSS: scale=Vector3.ONE*1.15
		elif kind==KING: scale=Vector3.ONE*1.17
	for path in EXTRAS.get(kind,[]):
		extra.append(body.get_node(path))
		rest.append(extra[-1].position)
	if role!=ORDINARY:
		_outfit(role,kind)
	elif kind in [RUNNER,SHIELD,HEALER,LOGGER]:
		var cargo=get_parent().model("gepaeck")
		for item in cargo.get_children(): item.owner=null
		if kind==LOGGER:
			bundle=cargo.get_node("Holz")
			bundle.reparent(body,false)
			bundle.position=Vector3(0,.82,-.48)
			bundle.hide()
		if id%4==1 and kind in [RUNNER,SHIELD]:
			gear=cargo.get_node("Melone")
			gear.reparent(head,false)
			gear.position.y=.53
			hat=gear
		elif id%4==2:
			gear=cargo.get_node("Stiefel")
			gear.reparent(left,false)
			gear.position.y=-hip
			var other=gear.duplicate()
			right.add_child(other)
		elif id%4!=0:
			gear=cargo.get_node("Gabel")
			gear.reparent(body,false)
			gear.position=Vector3(-.34,.86,-.38) if kind==LOGGER else Vector3(-.42,.9,-.25)
			gear.rotation.z=.51 if kind==LOGGER else .3
		cargo.free()
	# Drops are flung out of the big one and still ring with it.
	if kind==SMALL: sway=Vector3(4.*(id%2*2-1),11.,0)
	if kind==KING:
		flame=body.get_node("Kopf/Flamme")
		flame.hide()

# The kit is modelled on its wearer, so every piece already sits where it belongs.
func _outfit(role,kind):
	var kit=get_parent().model("ausruestung")
	for item in kit.get_children(): item.owner=null
	match role:
		SPRINTER: fins=[_wear(kit,"FittichL",head),_wear(kit,"FittichR",head)]
		ARMORED:
			_wear(kit,"HelmTante" if kind==BOSS else "Helm",lid if kind==BOSS else head)
			_wear(kit,"PanzerTante" if kind==BOSS else "Panzer",body)
		HUNTER: flame=_wear(kit,"Bombe",body).get_node("Flamme")
		PAVER:
			_wear(kit,"Kiepe",body)
			bundle=_wear(kit,"Erde",body)
	kit.free()

func _wear(kit,item:String,on:Node3D):
	var piece=kit.get_node(item)
	piece.reparent(on,false)
	if on!=body: piece.position-=on.position
	return piece

func scatter(source:Vector3):
	if not gear or not gear.visible: return
	var arena=get_parent()
	var item=puppet.gear if puppet else gear
	var at=arena.to_local(item.global_position)
	var dir=(at-source).normalized()
	dir.y=1.4
	var puff=arena.birds.burst._effect(arena,at)
	arena.birds.burst._toss(puff,gear.mesh,dir*3.1)
	puff.create_tween().tween_callback(puff.queue_free).set_delay(3.2)
	item.hide()
	gear.hide()

func launch(e):
	if puppet: return
	puppet=preload("res://tumble.gd").new()
	get_parent().add_child(puppet)
	puppet.start(self,e)
	hide()

func land(at:Vector3):
	if puppet:
		puppet.queue_free()
		puppet=null
		mimic.take_back()
	position=at
	recoil=1.
	show()

func animate(e,dt:float,at_bowl:bool):
	if gear and e.lost: gear.hide()
	if bundle: bundle.visible=e.timber if e.kind==LOGGER else e.stage==0
	if e.flight!=Vector3.ZERO:
		if not puppet: launch(e)
		puppet.follow(e.at,dt)
		mimic.panic(dt)
		return
	if e.coating.has(5): return
	clock+=dt
	var delta:Vector3=(e.at-position)*minf(dt*16.,1.)
	position+=delta
	var yaw:float=atan2(-position.x,-position.z) if at_bowl else e.yaw
	var turn=angle_difference(rotation.y,yaw)
	rotation.y+=turn*minf(dt*14.,1.)
	if e.hp<health: recoil=1.
	else: recoil=move_toward(recoil,0.,dt*6.)
	health=e.hp

	var distance=Vector2(delta.x,delta.z).length()
	walk=lerpf(walk,smoothstep(.04,.65,distance/maxf(dt,.001)),minf(dt*14.,1.))
	var strike=_strike(e,at_bowl)
	if e.kind==GLIDER:
		_fly(turn,strike,dt)
		mimic.play(self,e,dt,at_bowl,strike,sin(clock*17.+phase)*.5,turn)
		return
	if e.kind==BALLOON:
		_drift(e,dt,delta,turn,strike)
		mimic.play(self,e,dt,at_bowl,strike,0.,turn)
		return

	# A complete left/right cycle covers four times the foot's forward reach.
	var arc:float=LEG_ARC[e.kind]
	phase+=TAU*distance/(4.*hip*scale.x*sin(arc))
	var step=sin(phase)*walk
	var lift=cos(phase)*walk
	if e.kind!=SLIME and e.kind!=SMALL:
		_leg(left,"_l",-arc*step,lift)
		_leg(right,"_r",arc*step,-lift)
	mimic.play(self,e,dt,at_bowl,strike,step,turn)
	footfall+=distance
	if footfall>.76 and not get_parent().swimming(e.at):
		footfall=0.
		get_parent().raiders.step(e.at)

	var pitch=.02*sin(clock*3.)+.22*strike-.16*recoil
	var roll=.055*step
	var bob=.04*step*step
	var twist=-.09*step
	var spoon=1.12*strike
	var tilt=0.
	var still=1.-walk
	# Heads lead the look and trail the swing.
	var nod=.24*strike-.3*recoil
	var idle=.3*smoothstep(-.25,.25,sin(clock*.83+mood))-.15
	match e.kind:
		RUNNER:
			pitch+=.17*walk
			twist-=.07*step+.3*strike
			spoon-=.47*step
			bob=.075*lift*lift
			nod-=.12*walk
			idle*=still*2.4
			if at_bowl: bob+=.09*absf(sin(clock*6.5+mood))
			_stretch(.05*(lift*lift-step*step)+.022*still*sin(clock*2.7+mood)-.13*recoil+.05*strike)
			for fin in fins:
				fin.rotation.z=signf(fin.position.x)*(.07*sin(clock*3.)+.34*walk*sin(clock*23.+fin.position.x))
			if flame:
				flame.scale=Vector3(1.+.13*sin(clock*23.),1.+.3*cos(clock*19.),1.)
				flame.rotation.z=.2*sin(clock*13.)
		SHIELD:
			# Knees knock, and every hit sends the head below the rim.
			var fear=.011*sin(clock*34.)*still
			pitch+=.095*walk
			roll=roll*.45+fear
			twist=.04*step-.2*strike+fear
			spoon+=.18-.17*step
			bob=.035*lift*lift
			idle*=1.+still
			head.position.y=.95+.035*sin(clock*1.7+mood)-.15*recoil
			nod=.06*sin(clock*1.7+mood)+.1*strike
			_stretch(.03*(lift*lift-step*step)+.02*still*sin(clock*4.3)-.1*recoil)
		HEALER:
			cast=maxf(cast-dt*2.8,1.-smoothstep(0.,.42,e.skill))
			tilt=-.2-.51*cast
			roll+=.045*step
			pitch-=.12*cast
			spoon-=.25*step+.55*cast-.07*still*sin(clock*2.1+mood)
			bob+=.09*cast
			nod-=.26*cast
			idle*=(1.+still)*(1.-cast)
			_stretch(.045*(lift*lift-step*step)+.028*still*sin(clock*2.1+mood)+.09*cast-.1*recoil)
		BOSS:
			var charge=smoothstep(0.,.2,e.rush)*(1.-smoothstep(2.,2.2,e.rush))
			var windup=smoothstep(2.,2.2,e.rush)*(1.-smoothstep(3.55,4.,e.rush))
			roll+=.038*step+.04*windup*sin(clock*35.)
			pitch+=.25*charge-.16*windup
			twist-=.05*step+.16*strike
			spoon+=.42*charge-.66*windup-.27*step
			bob-=.12*windup
			_stretch(.025*(lift*lift-step*step)+.014*sin(clock*2.2)-.09*windup*(1.+.3*sin(clock*35.))+.05*charge-.04*recoil)
			# Pressure lifts the lid long before the whistle blows.
			lid.rotation.x=-.022*absf(step)-.012*absf(sin(clock*1.3))-.05*recoil-.03*charge-windup*(.13+.06*sin(clock*43.))
			lid.rotation.z=.014*sin(clock*2.2)-.4*(roll-drag.y)+.02*windup*sin(clock*51.)
			jaw.rotation.x=.05+.05*sin(clock*2.2)+.3*windup+.2*charge+.24*maxf(0.,strike)+.18*recoil+.1*mimic.face[0]
			mimic.puffed=.09*windup*(1.+.4*sin(clock*35.))
			var blow=maxf(windup,.55*charge)
			steam.visible=blow>.02
			steam.scale=Vector3.ONE*(blow*(1.1+.22*sin(clock*27.))+.01)
			steam.rotation.y=.5*sin(clock*3.1)
		MOLE:
			# Wades through air as if it were soil, one shovel after the other.
			roll+=.08*step
			pitch+=.12*walk
			spoon-=.62*step+.1
			var other=.62*step-.1+1.12*strike
			extra[1].rotation=Vector3(.09*sin(clock*13.)*maxf(0.,sin(clock*1.3+phase)),.1*sin(clock*1.7),0)
			# Snapshots clamp the timer at zero, so guests have to count the dive themselves.
			cast=minf(1.,cast+dt/3.35) if e.stage==1 else 0.
			if e.stage==1:
				var t=cast
				var slope=cos(PI*t)*sqrt(maxf(0.,sin(PI*t)))
				var leap=smoothstep(0.,.03,t)*(1.-smoothstep(.03,.1,t))
				var stroke=sin(clock*19.)
				pitch=.95+.5*slope-1.25*leap
				roll=.2*stroke
				bob+=.3*leap
				spoon=-1.25+.95*stroke-.6*leap
				other=-1.25-.95*stroke-.6*leap
				_churn(e.at,dt,t<.2 or t>.82)
			extra[0].rotation=Vector3(other,-.11*step,0)
		LOGGER:
			roll+=.085*step
			spoon-=.36*step
			pitch+=.14*float(e.timber)
			cast=move_toward(cast,float(e.stage==1),dt*8.)
			var thud=0.
			if cast>0.:
				# Two blows. The trunk gives way under the second, at the end of the timer.
				var t=fposmod(1.23-e.skill,.455)/.455
				var up=smoothstep(0.,.48,t)
				var hit=smoothstep(.54,.69,t)
				var back=1.-smoothstep(.82,1.,t)
				spoon+=cast*(-1.65*up*(1.-hit)+1.15*hit*back)
				pitch+=cast*(-.3*up*(1.-hit)+.42*hit*back)
				bob+=cast*(.05*up*(1.-hit)-.07*hit*back)
				roll+=cast*.12*up*(1.-hit)
				thud=cast*sin(PI*clampf((t-.66)/.34,0.,1.))
			_lag(Vector3(-.3*step,0.,-pitch*.8-.2*walk+.25*recoil),170.,9.,dt)
			extra[0].rotation=Vector3(sag.z+.03*sin(clock*2.1),0,sag.x)
			extra[1].rotation=Vector3(-sag.z*1.6-.12-.35*thud,0,sag.x*1.8)
			extra[2].position.y=rest[2].y+.2*thud+.05*absf(step)
			extra[2].rotation.y=.7*sin(clock*.9+phase)*smoothstep(-.2,.2,sin(clock*2.3))
		SLIME,SMALL:
			_ooze(e,dt,delta,step,strike)
			return
		KING:
			# Belly, basket and head arrive a moment after the boot does.
			roll+=.085*step
			pitch+=.05*walk+.035*sin(clock*1.6)
			bob=.13*(1.-step*step)*walk
			spoon-=.26*step
			var roar=_rage(e,dt)
			var wind=smoothstep(0.,1.,cast)
			var fling=sin(PI*minf(1.,toss*1.35))
			var fetch=smoothstep(.45,.95,empty)*smoothstep(1.7,1.15,empty)
			var tremble=.02*e.stage*sin(clock*31.)
			pitch+=-.2*wind+.36*fling-.34*roar+.045*e.stage
			roll+=-.1*wind+.07*fling+tremble
			spoon+=.25*wind-.5*fling-1.15*roar-.12*e.stage
			_lag(Vector3(-.13*step,-.17*absf(step)*walk+.03*sin(clock*1.6)-.12*recoil-.2*roar,-pitch*.4),115.,7.,dt)
			extra[0].rotation=Vector3(sag.z*.8-.12*wind-.3*roar+.1*e.stage,.16*sin(clock*.7+phase)*(1.-wind)+.22*wind,sag.x)
			extra[1].scale=Vector3(1.-sag.y*.45,1.+sag.y,1.-sag.y*.6)
			extra[1].rotation.z=sag.x*.7
			extra[2].rotation=Vector3(-sag.z*.8-sag.y*.4,0,sag.x*1.2)
			var juggle=0. if armed or e.skill>1. else absf(sin(clock*4.2))
			extra[3].rotation=Vector3(.26*step-maxf(maxf((2.25-.75*swing)*wind,2.55*fetch),1.35*roar)+.85*fling+.12*juggle,-.2*wind,-.35*wind+.35*fetch-.3*roar)
			extra[4].rotation.x=.05+.04*sin(clock*1.6)+.5*roar+.26*wind+.3*fling+.05*e.stage+.14*mimic.face[0]
			extra[5].position.y=rest[5].y+.75*juggle
			flame.visible=e.stage>0
			var blaze=.34+.33*e.stage+.5*roar+.06*sin(clock*17.)
			flame.scale=Vector3(.75+.13*e.stage,blaze,.75+.13*e.stage)
	if e.coating.has(9): pitch-=1.1
	if e.anger>0. and e.anger<2. and walk<.1 and not at_bowl:
		spoon-=.4+.35*sin(clock*29.)
		roll+=.05*sin(clock*29.)
	# Pivot at the hips so leaning doesn't pull the torso off the legs.
	body.rotation=Vector3(pitch,twist,roll)
	body.position=Vector3.UP*(hip+bob)-body.basis.y*hip
	arm.rotation=Vector3(spoon,.11*step,tilt)
	_follow(pitch,roll,nod,idle,dt)

func _stretch(amount:float):
	body.scale=Vector3(1.-.5*amount,1.+amount,1.-.5*amount)

func _follow(pitch:float,roll:float,nod:float,idle:float,dt:float):
	look=lerpf(look,mimic.attention*.7 if mimic.watched else idle,minf(dt*7.,1.))
	drag=drag.lerp(Vector2(pitch,roll),minf(dt*8.,1.))
	if not head: return
	var late=drag-Vector2(pitch,roll)
	# Keep the eyes on the road, whatever the hips are doing.
	head.rotation=Vector3(nod-.2*mimic.face[0]+.8*late.x-.35*drag.x,look,1.3*late.y-.5*drag.y)
	if hat: hat.rotation=Vector3(.7*late.x-.2*recoil,0.,1.5*late.y+.06)

func _leg(leg:Node3D,side:String,angle:float,lift:float):
	# Roll from heel to toe. The leg moving forward hangs from the hip instead.
	leg.rotation.x=angle
	var stand=mimic.stride(leg,side,angle,lift)
	leg.position.y=lerpf(stand,maxf(stand,hip+.03),maxf(0.,lift))

func _strike(e,at_bowl:bool) -> float:
	if e.rush>0. and not at_bowl: return 0.
	var digging=e.anger>=2. and walk<.1
	var period=1.1 if at_bowl else (.55 if digging else 1.2)
	var swing:float=e.cool
	var windup=smoothstep(0.,.18,swing)*(1.-smoothstep(.18,.48,swing))
	return smoothstep(period-.28,period,swing)-.34*windup

func _fly(turn:float,strike:float,dt:float):
	# A few hasty beats, then a glide on crooked wings.
	var beat=clock*17.+phase
	var effort=smoothstep(-1.,-.3,sin(clock*2.6+phase))
	var flap=.61*sin(beat)*effort-.14
	left.rotation=Vector3(.24*cos(beat)*effort,-.13*strike,-flap)
	right.rotation=Vector3(.24*cos(beat)*effort,.13*strike,flap)
	var pitch=.19*walk+.32*strike-.15*recoil+.05*sin(clock*2.6+phase)
	var roll=.09*sin(beat*.25)-clampf(turn,-.38,.38)
	mimic.kick(.5*sin(beat*.62),.5*cos(beat*.47))
	body.rotation=Vector3(pitch,0.,roll)
	body.position.y=.12*sin(beat*.25)-.05*cos(beat)*effort-.38*strike
	_stretch(-.035*cos(beat)*effort+.06*strike-.1*recoil)
	arm.rotation.x=.16*sin(beat*.5)+1.2*strike
	# On the lookout for the bowl far below.
	_follow(pitch,roll,.2+.2*strike-.35*recoil,.9*smoothstep(-.4,.4,sin(clock*.9+mood))-.45,dt)

# A damped spring that everything soft hangs on.
func _lag(target:Vector3,stiff:float,damp:float,dt:float):
	dt=minf(dt,.034)
	sway+=((target-sag)*stiff-sway*damp)*dt
	sag+=sway*dt

func _churn(at:Vector3,dt:float,open:bool):
	clods-=dt
	if clods>0. or not open: return
	clods=.045
	get_parent().raiders.fling(at+Vector3.UP*.3,1.)

# Jelly leaps, lands flat and shears after its own momentum. The foot of the
# column stays put, the top arrives late, eyes and lid later still.
func _ooze(e,dt:float,delta:Vector3,step:float,strike:float):
	var small=.62 if e.kind==SMALL else 1.
	var leap=absf(step)
	var speed=delta.rotated(Vector3.UP,-rotation.y)/maxf(dt,.001)
	var target=Vector3(-.07*speed.x,.3*leap-.2*walk*(1.-leap)+.3*strike-.34*recoil,-.09*speed.z+.42*strike-.3*recoil)
	target.y+=.05*sin(clock*3.1+phase)*(1.-walk)
	target.x+=.05*sin(clock*2.2+phase)*(1.-walk)+.1*step
	if e.coating.has(9): target.z-=.6
	if e.anger>0. and e.anger<2. and walk<.1: target.x+=.12*sin(clock*24.)
	_lag(target,190.,6.5,dt)
	var tall=clampf(1.+sag.y,.55,1.6)
	var wide=1./sqrt(tall)
	var hop=.3*leap*small
	body.basis=Basis(Vector3(wide,0,0),Vector3(sag.x*.6,tall,sag.z*.6),Vector3(0,0,wide))
	body.position.y=hop
	var tug=(sway*.035).limit_length(.16)
	extra[0].position=rest[0]-Vector3(tug.x,tug.y,0)*small
	extra[0].rotation.z=tug.x*1.4
	extra[1].position.y=rest[1].y-tug.y*.5*small
	extra[1].rotation=Vector3(tug.z*3.2,0,-tug.x*3.2)
	arm.rotation=Vector3(1.2*strike-.5*step-tug.y*4.,0,.35*leap)
	# The puddles let go of the ground last and are pulled into drops.
	for foot in [left,right]:
		var pull=leap*(.45+.35*step*signf(foot.position.x))
		foot.basis=Basis.from_scale(Vector3(1.-.25*pull+.16*(1.-leap)*walk,1.+pull,1.-.25*pull+.16*(1.-leap)*walk))
		foot.position.y=hip*foot.scale.y+hop*.55

# The bag leads, the basket swings below it and the ballast below that.
func _drift(e,dt:float,delta:Vector3,turn:float,strike:float):
	var speed=delta.rotated(Vector3.UP,-rotation.y)/maxf(dt,.001)
	_hold(e,dt)
	var load=smoothstep(0.,1.,cast)
	var drop=sin(PI*minf(1.,toss*1.35))
	var dip=smoothstep(.4,.85,empty)*smoothstep(1.6,1.1,empty)
	_lag(Vector3(clampf(-turn,-.3,.3)+.075*cos(clock*1.7+phase)-.05*speed.x,.1*sin(clock*2.1+phase),
		.055*speed.z+.05*sin(clock*1.3+phase)-.12*load+.2*drop-.2*recoil),16.,1.7,dt)
	body.rotation=Vector3(sag.z,0,sag.x)
	body.position=Vector3.UP*(2.1+sag.y+.12*drop)-body.basis.y*2.1
	var puff=.018*sin(clock*3.7+phase)+.05*drop
	extra[0].rotation=Vector3(-sag.z*.75,.09*sin(clock*.8+phase),-sag.x*.75)
	extra[0].scale=Vector3(1.-puff,1.+puff,1.-puff)
	extra[1].rotation=Vector3(.2+.25*load+.06*sin(clock*2.6),.45*sin(clock*.9+phase)*(1.-load),.1*sin(clock*1.9))
	extra[2].rotation.z=clock*(11.+9.*load)
	arm.rotation=Vector3(.12*sin(clock*2.6)+.91*strike-(1.75-.65*swing)*load+.8*drop+1.*dip,-.7*dip,.25*load)
	# Still small while it passes the wicker, full size above the rim.
	extra[3].scale=Vector3.ONE*maxf(.01,smoothstep(1.05,1.4,empty))
	for bag in [left,right]:
		var side=signf(bag.position.x)
		bag.position=body.transform*Vector3(.491*side,hip,0)
		bag.rotation=Vector3(-sag.z*1.3+sway.z*.25+.1*sin(clock*2.3+side),0,-sag.x*1.3+sway.x*.25+.06*side)

# skill counts down to a throw and then jumps back up. While no tower is in
# reach it only makes small jumps. The arm starts forward just before zero, so
# that release() catches it overhead.
func _hold(e,dt:float):
	if e.skill>skill+.2: armed=e.skill>1.5
	skill=e.skill
	empty+=dt
	extra[-1].visible=empty>1.05
	toss=move_toward(toss,0.,dt*2.2)
	cast=move_toward(cast,float(armed and toss<=0. and e.skill<1.05),dt*(1.5 if toss<=0. else 9.))
	swing=move_toward(swing,float(toss>0. or armed and e.skill<.13),dt*8.)

# Returns where the flying bomb takes over. A furious king throws several at
# once, all but the first hop straight out of his basket.
func release() -> Vector3:
	toss=1.
	var bomb=extra[-1]
	if not bomb.visible: return extra[2].to_global(Vector3.UP*.9)
	empty=0.
	bomb.hide()
	return bomb.global_position

func _rage(e,dt:float):
	_hold(e,dt)
	if e.stage>fury:
		fury=e.stage
		temper=1.5
		get_parent().raiders.shock(e.at)
	temper=move_toward(temper,0.,dt)
	return smoothstep(1.5,1.3,temper)*smoothstep(0.,.5,temper)
