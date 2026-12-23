extends RefCounted
## The host and spectators can track the flock without any scene nodes.

const RESPAWN=12.
const COUNT=6
# Two of each, with the colour of the feathers they lose.
const KINDS=["dompfaff","blaumeise","kernbeisser"]
const DOWN=[Color("ff6a50"),Color("5fb4ee"),Color("c98a55")]

var arena
var burst=preload("res://burst.gd").new()
var positions={}
var away={}
var alert={}
var flock=[]
var wings={}
var feather:Mesh
var settle=Curve.new()
var steeple:Vector3

func _init(world):
	arena=world
	for point in [Vector2(0,1),Vector2(.85,1),Vector2(1,0)]: settle.add_point(point)

func setup():
	for prop in arena.props.values():
		if prop.kind=="glockenturm":
			steeple=prop.at
			for part in prop.parts.values():
				steeple.y=maxf(steeple.y,(prop.body.transform*part.form.bounds).end.y)
	if arena.show_visuals:
		for i in COUNT:
			var model=arena.model(KINDS[i/2])
			var bird=model.get_node("Koerper")
			model.remove_child(bird)
			bird.owner=null
			model.free()
			for side in 2: bird.move_child(bird.get_node("Fluegel"+"LR"[side]),side)
			arena.add_child(bird)
			flock.append(bird)
	tick(0.)

func _flight(i,a,b):
	var at=Vector3((10.+3.3*i)*sin(a),6.+i*1.12+sin(b)*1.17,-6.-(8.+2.7*i)*cos(a))
	# The outer loops pass over the orchard and the church spire.
	at.y=maxf(at.y,arena.terrain.height_at(at.x,at.z)+minf(4.5+1.5*i,7.5))
	var distance=Vector2(at.x-steeple.x,at.z-steeple.z).length()
	at.y=lerpf(maxf(at.y,steeple.y+1.6),at.y,smoothstep(4.,16.,distance))
	return at

func scare(origin:Vector3,end:Vector3,radius:float):
	for i in positions:
		if alert.has(i): continue
		var point=positions[i]
		if point.distance_to(origin)>radius:
			if origin==end or point.distance_to(Geometry3D.get_closest_point_to_segment(point,origin,end))>3.: continue
		arena.announce(["flutter",i,arena.age])

# Climb sharply with fast wingbeats, then glide back onto the normal orbit.
func _rise(age):
	return 4.5*smoothstep(0.,.85,age)*(1.-smoothstep(1.,3.8,age))

func tick(_dt):
	for i in COUNT:
		if away.has(i):
			if arena.age<away[i]: continue
			away.erase(i)
			if arena.show_visuals: flock[i].show()
		# Opposing circuits with a slower rise and dip. Distinct wing beats
		# and short glides use match time, never the shared gameplay RNG.
		var speed=(1. if i%2==0 else -1.)*(.44-.046*i)
		var a=i*2.39+arena.age*speed
		var b=arena.age*(.69+.043*i)+i
		var since=arena.age-alert[i] if alert.has(i) else 4.
		if since>=3.8: alert.erase(i)
		var at=_flight(i,a,b)+Vector3.UP*_rise(since)
		positions[i]=at
		if not arena.show_visuals: continue
		var bird=flock[i]
		var direction=_flight(i,a+speed*.1,b+.1*(.69+.043*i))+Vector3.UP*_rise(since+.1)-at
		bird.position=at
		_beat(bird,i,b,since,direction.normalized(),speed)

# Wingbeats come in bursts with glides between them. The hands trail the arms, the
# head keeps looking ahead while the body banks into the curve.
func _beat(bird,i:int,b:float,since:float,ahead:Vector3,speed:float):
	var t=arena.age
	var fright=1.-smoothstep(.9,2.2,since)
	var effort=maxf(smoothstep(-.9,.12,sin(b*2.)),fright)
	var beat=t*(16.+i)+i
	if since<1.: beat=since*31.
	var roll=speed*1.05+.13*sin(b*1.7)*(1.-fright)
	bird.basis=Basis.looking_at(ahead,Vector3.UP,true).rotated(ahead,roll)
	bird.rotate_object_local(Vector3.RIGHT,.07*effort*cos(beat)-.1*(1.-effort))
	# Gliding birds hold a shallow V and correct it with their fingertips.
	var arm=.2+effort*(.1+.8*sin(beat))+(1.-effort)*.05*sin(t*3.1+i)
	var hand=effort*(.55*sin(beat-1.15)-.1)+(1.-effort)*(.16+.06*sin(t*5.3+i))
	# Drawn in on the way up, spread on the way down.
	var fold=.3*effort*maxf(0.,cos(beat))+.12*(1.-effort)
	for side in 2:
		var sign=-1. if side==0 else 1.
		var wing=bird.get_child(side)
		wing.rotation=Vector3(.2*effort*cos(beat),sign*fold*.6,sign*arm)
		wing.get_child(0).rotation=Vector3(0,sign*fold,sign*hand)
	var glance=smoothstep(.55,.8,sin(t*.8+i*2.3))*sin(t*1.9+i)*(1.-fright)
	bird.get_node("Kopf").rotation=Vector3(.05*sin(beat)*effort-.06+.25*fright*sin(since*9.),.75*glance+.45*speed,-.65*roll)
	var tail=bird.get_node("Schwanz")
	tail.rotation=Vector3(-.09*effort*cos(beat)+.12*(1.-effort)-.3*fright,-.5*speed+.1*sin(t*2.3+i),.5*roll)
	tail.scale.x=1.+.3*(1.-effort)+.45*fright

func pop(index:int,at:Vector3,blood:bool):
	positions.erase(index)
	alert.erase(index)
	away[index]=arena.age+RESPAWN
	if not arena.show_visuals: return
	var bird=flock[index]
	bird.hide()
	var kind=index/2
	if not wings.has(kind): wings[kind]=burst.fragments([bird.get_child(0),bird.get_child(1)])
	burst.explode(arena,at,wings[kind],true,blood,.5)
	_moult(at,DOWN[kind])

# Down keeps rocking to the ground long after the bang.
func _moult(at:Vector3,color:Color):
	var down=CPUParticles3D.new()
	if not feather:
		var model=arena.model("feder")
		feather=model.get_child(0).mesh
		model.free()
	down.mesh=feather
	down.one_shot=true
	down.explosiveness=.95
	down.amount=14
	down.lifetime=4.2
	down.emission_shape=CPUParticles3D.EMISSION_SHAPE_SPHERE
	down.emission_sphere_radius=.3
	down.direction=Vector3.UP
	down.spread=110.
	down.initial_velocity_min=1.2
	down.initial_velocity_max=3.4
	down.damping_min=1.6
	down.damping_max=2.6
	down.gravity=Vector3.DOWN*2.3
	down.tangential_accel_min=-1.3
	down.tangential_accel_max=1.3
	down.particle_flag_rotate_y=true
	down.angle_max=360.
	down.angular_velocity_min=-170.
	down.angular_velocity_max=170.
	down.scale_amount_min=1.
	down.scale_amount_max=1.8
	down.scale_amount_curve=settle
	down.color_initial_ramp=Gradient.new()
	down.color_initial_ramp.colors=PackedColorArray([color.srgb_to_linear(),Color.WHITE])
	down.position=at
	down.finished.connect(down.queue_free)
	arena.add_child(down)
	down.restart()

func defeat(at:Vector3,kind:int,blood:bool):
	if not arena.show_visuals: return
	burst.defeat(arena,at,kind,blood)
