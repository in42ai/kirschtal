extends Node3D
## Animate the live model only. Detached pieces still use the original GLB.

enum { RUNNER, SHIELD, GLIDER, HEALER, BOSS, MOLE, LOGGER, SLIME, SMALL, BALLOON, KING }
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

func setup(model:Node3D,kind:int,id:int):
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
	if kind in [RUNNER,SHIELD,HEALER,LOGGER]:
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
	if bundle: bundle.visible=e.timber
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
