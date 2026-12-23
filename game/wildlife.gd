extends RefCounted
## Only the host chooses new trails. Peers sample them against the shared match
## clock, so a late join needs one short segment per animal, not a replay.

const Woodland=preload("res://woodland.gd")
const River=preload("res://river.gd")
const GoldHare=preload("res://gold_hare.gd")
const Gait=preload("res://gait.gd")
const GOLD_BONUS=25
# On the lawns between the paving and the houses, in view of the bowl.
const GOLD_MEADOWS=[Vector2(-29,-4),Vector2(29,-6),Vector2(-8,-29),Vector2(12,27),Vector2(-10,27)]
const RESPAWN=20.
const EASE=.09
# Beyond this many metres nobody can tell whether a leg moves.
const SIGHT=95.
# Body and head spheres in model space (+Z forward), stride in metres.
const SPECIES={
	"hase":{"stride":1.18,"speed":1.8,"body":Vector4(0,.41,-.09,.43),"head":Vector4(0,.62,.27,.31)},
	"reh":{"stride":1.95,"speed":1.9,"body":Vector4(0,.99,-.11,.69),"head":Vector4(0,1.53,.68,.39)},
	"waschbaer":{"stride":1.04,"speed":1.25,"body":Vector4(0,.46,-.13,.53),"head":Vector4(0,.67,.40,.39)},
	"baer":{"stride":1.5,"speed":1.55,"body":Vector4(0,.87,-.25,.78),"head":Vector4(0,1.1,.84,.64)},
	"fisch":{"stride":.58,"speed":1.15,"body":Vector4(0,0,.09,.3),"head":Vector4(0,0,-.24,.19)}
}
const HABITATS={
	"hase":[Vector2(-28,-4),Vector2(28,-5),Vector2(-34,30),Vector2(2,41),Vector2(-58,-31),Vector2(68,-60),Vector2(-46,62),
		Vector2(-88,6),Vector2(88,-40),Vector2(44,80),Vector2(-60,-93),Vector2(-52,92)],
	"reh":[Vector2(-56,8),Vector2(-34,56),Vector2(60,2),Vector2(-64,-14),Vector2(-44,-70),Vector2(72,74),
		Vector2(28,-88),Vector2(-90,32),Vector2(98,72),Vector2(-94,-65)],
	"waschbaer":[Vector2(12,29),Vector2(-26,-13),Vector2(38,35),Vector2(-52,52),Vector2(63,-16),
		Vector2(87,27),Vector2(-36,91),Vector2(-86,-26),Vector2(66,-93)],
	"baer":[Vector2(-42,74),Vector2(58,94),Vector2(-64,-45),Vector2(36,-76),Vector2(-82,78),Vector2(-30,-92),Vector2(92,-78)],
	"fisch":[Vector2(-20,72),Vector2(-15,77),Vector2(-12,67),Vector2(-8,81),Vector2(-4,73),Vector2(0,65),
		Vector2(3,79),Vector2(7,71),Vector2(10,83),Vector2(13,66),Vector2(17,76),Vector2(21,71)]
}

var arena
var rng=RandomNumberGenerator.new()
var kinds=[]
var homes=[]
var paths=[]
var bodies=[]
var rigs={}
var positions={}
var heads={}
var gold_id=-1
var gold_until=0.

func _init(world):
	arena=world

func setup():
	rng.seed=arena.seed_value+7123
	for kind in HABITATS:
		for home in HABITATS[kind]:
			_add(kind,home)
	gold_id=kinds.size()
	_add("hase",Vector2.ZERO)
	tick()

func _add(kind,home):
	var id=kinds.size()
	kinds.append(kind)
	homes.append(home)
	if kind!="fisch": rigs[id]=Gait.new(kind,id)
	if arena.show_visuals:
		var body=Node3D.new()
		var art=arena.model("goldhase" if id==gold_id else kind)
		body.add_child(art)
		if rigs.has(id): rigs[id].wear(art)
		if id==gold_id: GoldHare.decorate(body)
		body.hide()
		arena.add_child(body)
		bodies.append(body)
	if id==gold_id: paths.append({"return_at":rng.randf_range(30.,55.)})
	else: paths.append(_spawn(id))
	if rigs.has(id): rigs[id].follow(paths[id],arena.age)

func _can_cross(a:Vector2,b:Vector2,kind:String):
	var fish=kind=="fisch"
	if maxf(absf(b.x),absf(b.y))>arena.Terrain.HALF_SIZE-2: return false
	if not fish:
		if Geometry2D.get_closest_point_to_segment(Vector2.ZERO,a,b).length_squared()<49.: return false
		var margin=SPECIES[kind].body.w
		for p in arena.props.values():
			var center=Vector2(p.at.x,p.at.z)
			if center.distance_squared_to(a)>400.: continue
			var near=Geometry2D.get_closest_point_to_segment(center,a,b)
			var delta=(near-center).abs()
			if delta.x<p.extent.x+margin and delta.y<p.extent.z+margin: return false
	var steps=maxi(1,ceili(a.distance_to(b)*2.))
	var last=arena.terrain.height_at(a.x,a.y)
	for step in steps+1:
		var at=a.lerp(b,float(step)/steps)
		var floor_y=arena.terrain.height_at(at.x,at.y)
		if arena.terrain.voxels.in_water(at.x,at.y)!=fish: return false
		if fish:
			if floor_y>arena.Water.LEVEL-1.: return false
		elif absf(floor_y-last)>.32 or floor_y<arena.Water.LEVEL+.25: return false
		last=floor_y
	return true

func _spawn(id):
	if id==gold_id:
		homes[id]=GOLD_MEADOWS[rng.randi_range(0,GOLD_MEADOWS.size()-1)]
		gold_until=arena.age+22.
	for attempt in 14:
		var at=homes[id]+Vector2.RIGHT.rotated(rng.randf()*TAU)*rng.randf_range(0.,2.+.55*attempt)
		if _can_cross(at,at,kinds[id]):
			return _trail(id,at,rng.randf()*TAU)
	return {"return_at":arena.age+3.}

func _trail(id,at:Vector2,yaw:float):
	var kind=kinds[id]
	var stats=SPECIES[kind]
	var fish=kind=="fisch"
	var start=arena.age+rng.randf_range(.45,.75 if fish else 3.2)
	var pace=stats.speed*rng.randf_range(.82,1.23)
	for attempt in 10:
		var heading=yaw+rng.randf_range(-1.,1.)*(1.1 if attempt<3 else PI)
		var distance=stats.stride*rng.randi_range(2,7 if fish else 4)
		var goal=at+Vector2(sin(heading),cos(heading))*distance
		# A startled animal may have run beyond its usual patch. Let it walk back.
		if goal.distance_to(homes[id])>maxf(12.,at.distance_to(homes[id])): continue
		if not _can_cross(at,goal,kind): continue
		return {"origin":at,"goal":goal,"yaw":yaw,"heading":heading,"start":start,"end":start+distance/pace}
	if not _can_cross(at,at,kind): return {"return_at":arena.age+3.}
	return {"origin":at,"goal":at,"yaw":yaw,"heading":yaw,"start":start,"end":start+1.}

func _facing(path):
	var turn=.14 if path.has("flee") else .45
	return lerp_angle(path.yaw,path.heading,smoothstep(path.start-turn,path.start,arena.age))

# The muzzle, the passing projectile and the impact can each startle nearby
# animals. Finish a dash before reacting again, even under continuous fire.
func scare(origin:Vector3,end:Vector3,radius=10.):
	if not arena.is_host: return
	for id in positions:
		var path=paths[id]
		if path.has("flee"): continue
		var point=positions[id]
		var threat=origin
		if point.distance_squared_to(origin)>radius*radius:
			if origin==end: continue
			threat=Geometry3D.get_closest_point_to_segment(point,origin,end)
			if point.distance_squared_to(threat)>9.:
				if point.distance_squared_to(end)>36.: continue
				threat=end
		var at=path.origin.lerp(path.goal,_progress(path))
		var away=at-Vector2(threat.x,threat.z)
		if away.length_squared()<.04: away=at-Vector2(origin.x,origin.z)
		var escape=_escape(id,at,atan2(away.x,away.y),_facing(path))
		if escape: arena.announce(["roam",id,escape])
	arena.birds.scare(origin,end,radius)

func _escape(id,at,heading,yaw):
	var kind=kinds[id]
	var stats=SPECIES[kind]
	var distance=stats.stride*roundf((5. if kind=="fisch" else 8.)/stats.stride)
	var side=1. if rng.randf()<.5 else -1.
	var start=arena.age+.14
	for scale in [1.,.5,.25]:
		for offset in [0.,.65,-.65,1.37,-1.37]:
			var angle=heading+side*offset
			var goal=at+Vector2(sin(angle),cos(angle))*distance*scale
			if not _can_cross(at,goal,kind): continue
			var speed=stats.speed*(2.9 if kind=="reh" else 2.45)
			return {"origin":at,"goal":goal,"yaw":yaw,"heading":angle,
				"start":start,"end":start+distance*scale/speed,"flee":true}
	return null

func follow(id,path):
	paths[id]=path
	if rigs.has(id): rigs[id].follow(path,arena.age)
	if path.has("return_at"):
		positions.erase(id)
		heads.erase(id)
		if arena.show_visuals: bodies[id].hide()

func _return_time(id):
	return arena.age+(rng.randf_range(110.,165.) if id==gold_id else RESPAWN)

func hit(id,shooter=null):
	var winner=-1
	if id==gold_id and shooter!=null:
		shooter.gold+=GOLD_BONUS
		winner=shooter.index
	arena.announce(["hunt",id,positions[id],_return_time(id),winner])

func pop(id,at,until,winner):
	follow(id,{"return_at":until})
	if arena.show_visuals:
		var kind="goldhase" if id==gold_id else kinds[id]
		arena.birds.burst.animal(arena,at,kind,bodies[id].get_child(0),arena.blood)
		var local=arena.roster.get(arena.multiplayer.get_unique_id())
		if local and local.index==winner: GoldHare.reward(arena,at,GOLD_BONUS)

# Ease into each stride and slow to a stop without sliding on planted feet.
func _progress(path):
	var t=clampf((arena.age-path.start)/(path.end-path.start),0.,1.)
	if t<EASE: return t*t/(2.*EASE*(1.-EASE))
	if t>1.-EASE: return 1.-(1.-t)*(1.-t)/(2.*EASE*(1.-EASE))
	return (t-EASE*.5)/(1.-EASE)

# When a new tower or crater interrupts a trail, turn before walking through it.
func recheck():
	for id in positions.keys():
		var path=paths[id]
		var at=path.origin.lerp(path.goal,_progress(path))
		if not _can_cross(at,path.goal,kinds[id]):
			arena.announce(["roam",id,_trail(id,at,path.heading)])

func tick():
	for id in paths.size():
		var path=paths[id]
		if arena.is_host:
			if path.has("return_at"):
				if arena.age<path.return_at: continue
				arena.announce(["roam",id,_spawn(id)])
			elif id==gold_id and arena.age>=gold_until:
				arena.announce(["roam",id,{"return_at":_return_time(id)}])
			elif arena.age>=path.end:
				arena.announce(["roam",id,_trail(id,path.goal,path.heading)])
			path=paths[id]
		if path.has("return_at"):
			if positions.has(id): follow(id,path)
			continue
		_sample(id,path)

func _sample(id,path):
	var kind=kinds[id]
	var stats=SPECIES[kind]
	var t=_progress(path)
	var yaw=_facing(path)
	var xz=path.origin.lerp(path.goal,t)
	var fish=kind=="fisch"
	var floor_y=arena.terrain.height_at(xz.x,xz.y)
	var y=arena.Water.LEVEL-.57+.14*sin(arena.age*1.6+id) if fish else floor_y
	# A shovel can cut a new channel or fill in the lake under a moving animal.
	if arena.is_host and (arena.terrain.voxels.in_water(xz.x,xz.y)!=fish or (fish and floor_y>y-.29) or y< -9.):
		arena.announce(["roam",id,{"return_at":arena.age+3.}])
		return
	var length=path.origin.distance_to(path.goal)
	var strides=length/stats.stride
	var phase=TAU*t*strides
	var move=smoothstep(0.,EASE*.5,minf(t,1.-t)) if length>0. else 0.
	var axes=Basis(Vector3.UP,yaw)
	if not fish:
		# Follow the slope between the front and rear feet, also on the host.
		var step=axes.z*stats.body.w
		var front=arena.terrain.height_at(xz.x+step.x,xz.y+step.z)
		var rear=arena.terrain.height_at(xz.x-step.x,xz.y-step.z)
		var pitch=clampf(atan2(rear-front,2.*stats.body.w),-.5,.5)
		axes*=Basis(Vector3.RIGHT,pitch)
	var at=Vector3(xz.x,y,xz.y)
	if kind=="hase": at+=axes.y*Woodland.hop(phase,move)
	positions[id]=at+axes.y*stats.body.y+axes.z*stats.body.z
	var head=Vector3(stats.head.x,stats.head.y,stats.head.z)
	if not fish:
		# Grazing, sitting or rearing up takes the head along, for the host as well.
		Woodland.pose(rigs[id],arena.age,stats.stride,t*strides,strides,move)
		head+=rigs[id].head_offset(head)
	heads[id]=at+axes*head
	if not arena.show_visuals: return
	var body=bodies[id]
	body.show()
	body.position=Vector3(xz.x,y,xz.y)
	body.basis=axes
	if id==gold_id: GoldHare.shimmer(body,arena.age)
	if fish:
		River.animate(body.get_child(0),phase,move,arena.age+id)
		return
	var eye=arena.get_viewport().get_camera_3d()
	if eye and eye.global_position.distance_squared_to(body.global_position)>SIGHT*SIGHT: return
	rigs[id].apply()
