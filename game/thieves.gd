extends Node3D
## Animate the live model only. Detached pieces still use the original GLB.

enum { RUNNER, SHIELD, GLIDER, HEALER, BOSS, MOLE, LOGGER, SLIME, SMALL, BALLOON, KING }
enum { ORDINARY, SPRINTER, ARMORED, HUNTER, PAVER }
const LEG_ARC=[.59,.36,0.,.48,.33,.62,.47,.54,.49,0.,.37]

var body:Node3D
var arm:Node3D
var left:MeshInstance3D
var right:MeshInstance3D
var leg_bounds:AABB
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

func setup(model:Node3D,kind:int,id:int,role:int=ORDINARY):
	add_child(model)
	body=model.get_node("Koerper")
	arm=model.get_node("Werkzeug")
	arm.reparent(body,false)
	phase=fmod(id*2.39,TAU)
	if kind==GLIDER:
		left=model.get_node("FluegelL")
		right=model.get_node("FluegelR")
		left.reparent(body,false)
		right.reparent(body,false)
	else:
		left=model.get_node("BeinL")
		right=model.get_node("BeinR")
		hip=left.position.y
		leg_bounds=left.get_aabb()
		if kind==BOSS: scale=Vector3.ONE*1.15
		elif kind==KING: scale=Vector3.ONE*1.17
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
			gear.reparent(body,false)
			gear.position.y=1.48
		elif id%4==2:
			gear=cargo.get_node("Stiefel")
			gear.reparent(left,false)
			gear.position.y=-hip
			var other=gear.duplicate()
			right.add_child(other)
		elif id%4!=0:
			gear=cargo.get_node("Gabel")
			gear.reparent(body,false)
			gear.position=Vector3(-.34,.86,-.38)
			gear.rotation.z=.51
		cargo.free()
	if kind==KING:
		flame=get_parent().ball(body,Vector3.UP*4.05,.44,Color("ffbb3c99"))
		flame.material_override.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
		flame.hide()

func _outfit(role,kind):
	var a=get_parent()
	var gold=Color("ffb11b")
	match role:
		SPRINTER:
			for side in [-1,1]:
				var fin=a.ball(body,Vector3(.51*side,1.52,-.09),.28,Color("53defa"))
				fin.scale=Vector3(1.,.34,.42)
				a.ball(fin,Vector3(-.055*side,-.43,0),.21,Color("0a97db"))
				fins.append(fin)
		ARMORED:
			var boss=kind==BOSS
			var top=2.48 if boss else 1.48
			var radius=1.27 if boss else .52
			a.ball(body,Vector3.UP*top,radius,gold).scale.y=.39
			for side in [-1,1]:
				var at=Vector3(1.25*side,2.,-.15) if boss else Vector3(.43*side,.9,-.08)
				var guard=a.ball(body,at,radius*.48,gold)
				guard.scale.y=.74
				a.ball(guard,Vector3.BACK*radius*.45,radius*.1,Color("fff1a7"))
			a.ball(body,Vector3(0,top,radius*.96),radius*.18,Color("d12462"))
		HUNTER:
			var bomb=a.ball(body,Vector3(-.54,.99,.28),.34,a.CHERRY)
			a.ball(bomb,Vector3(-.12,.15,.25),.061,a.CREAM)
			a.box(bomb,Vector3(.04,.41,0),Vector3(.064,.22,.064),Color("68422b")).rotation.z=-.42
			flame=a.ball(bomb,Vector3(.09,.54,0),.09,Color("ffbc39"))
			flame.material_override.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
		PAVER:
			bundle=a.box(body,Vector3(0,.92,-.53),Vector3(.91,.8,.44),Color("ac7141"))
			for side in [-1,1]:
				a.box(bundle,Vector3(.3*side,0,0),Vector3(.084,.83,.47),Color("614532"))
			a.ball(bundle,Vector3.UP*.43,.46,Color("74b634")).scale=Vector3(1.1,.42,.65)
			var shovel=a.box(body,Vector3(-.51,1.1,.22),Vector3(.07,.96,.07),Color("71482b"))
			shovel.rotation.z=.24
			a.ball(shovel,Vector3.UP*.58,.18,Color("d0ecff")).scale=Vector3(1.,1.24,.23)
			a.box(shovel,Vector3.UP*.46,Vector3(.35,.2,.08),Color("9fb9c9"))
			a.box(shovel,Vector3.UP*.41,Vector3(.085,.29,.12),Color("677995"))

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
	position=at
	show()

func animate(e,dt:float,at_bowl:bool):
	if gear and e.lost: gear.hide()
	if bundle: bundle.visible=e.timber if e.kind==LOGGER else e.stage==0
	if e.flight!=Vector3.ZERO:
		if not puppet: launch(e)
		puppet.follow(e.at,dt)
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
		_fly(turn,strike)
		return
	if e.kind==BALLOON:
		body.position.y=.124*sin(clock*2.7+phase)
		body.rotation.z=.069*cos(clock*2.14+phase)-clampf(turn,-.23,.23)
		arm.rotation.x=.21*sin(clock*4.)+.91*strike-.55*float(e.skill>4.65)
		for bag in [left,right]:
			bag.position.y=hip+body.position.y
			bag.rotation.x=.34*sin(clock*4.+bag.position.x*2.)
			bag.rotation.z=-body.rotation.z*1.5
		return

	# A complete left/right cycle covers four times the foot's forward reach.
	var arc:float=LEG_ARC[e.kind]
	phase+=TAU*distance/(4.*hip*scale.x*sin(arc))
	var step=sin(phase)*walk
	var lift=cos(phase)*walk
	_leg(left,-arc*step,lift)
	_leg(right,arc*step,-lift)
	footfall+=distance
	if footfall>.76 and not get_parent().swimming(e.at):
		footfall=0.
		get_parent().raiders.step(e.at)

	var pitch=.02*sin(clock*3.)+.22*strike-.16*recoil
	var roll=.055*step
	var bob=.04*step*step
	var spoon=1.12*strike
	var tilt=0.
	match e.kind:
		RUNNER:
			pitch+=.17*walk
			spoon-=.47*step
			bob*=1.6
			for fin in fins:
				fin.rotation.z=signf(fin.position.x)*(.58+.27*step)
			if flame: flame.scale=Vector3.ONE*(1.+.32*cos(clock*19.))
		SHIELD:
			pitch+=.095*walk
			roll*=.45
			spoon+=.18-.17*step
		HEALER:
			cast=maxf(cast-dt*2.8,1.-smoothstep(0.,.42,e.skill))
			tilt=-.2-.51*cast
			spoon-=.25*step+.55*cast
			bob+=.09*cast
		BOSS:
			var charge=smoothstep(0.,.2,e.rush)*(1.-smoothstep(2.,2.2,e.rush))
			var windup=smoothstep(2.,2.2,e.rush)*(1.-smoothstep(3.55,4.,e.rush))
			roll+=.038*step+.04*windup*sin(clock*35.)
			pitch+=.25*charge-.16*windup
			spoon+=.42*charge-.66*windup-.27*step
			bob-=.12*windup
		MOLE:
			pitch+=.23*walk
			roll+=.064*sin(clock*22.)*walk
			spoon-=.6*step+.32
			if e.stage==1:
				spoon-=.42+.2*sin(clock*28.)
				pitch+=.65
		LOGGER:
			roll+=.085*step
			spoon-=.36*step
			if e.stage==1:
				spoon+=1.38*sin(clock*11.)
				pitch+=.17+.12*sin(clock*11.)
		SLIME,SMALL:
			var leap=absf(step)
			var stretch=.82+.29*leap+.11*sin(clock*5.+phase)*(1.-walk)
			body.scale=Vector3(1./sqrt(stretch),stretch,1./sqrt(stretch))
			bob+=.36*leap-.11*(1.-leap)
			roll+=.16*step
			spoon-=.4*step
		KING:
			roll+=.07*step
			pitch+=.063*walk
			spoon-=.32*step
			if e.stage>=1: spoon-=.26
			if e.stage>=2:
				roll+=.043*sin(clock*16.)
				pitch+=.21
			flame.visible=e.stage>0
			flame.scale=Vector3.ONE*(.93+.24*e.stage+.08*sin(clock*15.))
	if e.coating.has(9): pitch-=1.1
	if e.anger>0. and e.anger<2. and walk<.1 and not at_bowl:
		spoon-=.4+.35*sin(clock*29.)
		roll+=.05*sin(clock*29.)
	# Pivot at the hips so leaning doesn't pull the torso off the legs.
	body.rotation=Vector3(pitch,-.09*step,roll)
	body.position=Vector3.UP*(hip+bob)-body.basis.y*hip
	arm.rotation=Vector3(spoon,.11*step,tilt)

func _leg(leg:Node3D,angle:float,lift:float):
	# Roll from heel to toe, lifting only the foot moving forward.
	leg.rotation.x=angle
	var bounds=Transform3D(leg.basis,Vector3.ZERO)*leg_bounds
	leg.position.y=-bounds.position.y+.095*maxf(0.,lift)

func _strike(e,at_bowl:bool) -> float:
	if e.rush>0. and not at_bowl: return 0.
	var digging=e.anger>=2. and walk<.1
	var period=1.1 if at_bowl else (.55 if digging else 1.2)
	var swing:float=e.cool
	var windup=smoothstep(0.,.18,swing)*(1.-smoothstep(.18,.48,swing))
	return smoothstep(period-.28,period,swing)-.34*windup

func _fly(turn:float,strike:float):
	var beat=clock*17.+phase
	var flap=.61*sin(beat)*smoothstep(-1.,-.3,sin(clock*2.6+phase))-.14
	left.rotation.z=-flap
	right.rotation.z=flap
	body.rotation=Vector3(.19*walk+.32*strike-.15*recoil,0.,.09*sin(beat*.25)-clampf(turn,-.38,.38))
	body.position.y=.12*sin(beat*.25)-.03*cos(beat)-.38*strike
	arm.rotation.x=.16*sin(beat*.5)+1.2*strike
