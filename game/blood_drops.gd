extends RefCounted
## One draw per explosion. The terrain is sampled once, then the GPU plays
## the same parabolas while the fluid gets the melt at each point of contact.

const GRAVITY=17.
const STEP=1./15.
# Start and end of melting, in seconds since landing.
const SMALL_MELT=Vector2(.16,1.6)
const LARGE_MELT=Vector2(.68,2.7)
var shape=SphereMesh.new()
var pending={}
var elapsed=0.
var arena
var drips=[]
var red=StandardMaterial3D.new()

func _init(world):
	arena=world
	red.albedo_color=Color("c8102d")
	red.roughness=.23
	shape.radius=1.
	shape.height=2.
	shape.radial_segments=7
	shape.rings=3

func burst(puff:Node3D,voxels,amount:float,rng:RandomNumberGenerator)->float:
	var count=512 if amount<1. else 1024
	var scale=pow(amount*1024./count,1./3.)
	var velocities=PackedVector3Array()
	velocities.resize(count)
	for i in count:
		var azimuth=rng.randf()*TAU
		var speed=rng.randf_range(.35,4.2)*minf(scale,1.3)
		velocities[i]=Vector3(cos(azimuth)*speed,rng.randf_range(-2.6,6.6),sin(azimuth)*speed)
	var hits:PackedVector4Array=voxels.ballistic_hits(puff.position,velocities,GRAVITY)
	var mm=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.use_custom_data=true
	mm.mesh=shape
	mm.instance_count=count
	var bounds=AABB(Vector3.ZERO,Vector3.ZERO)
	var lifetime=1.5
	var available=mini(18,144-drips.size())
	for i in count:
		var hit=hits[i]
		var v=velocities[i]
		var size=(i%32)/31.
		var volume=amount*(.36+1.28*size)/count
		if i<96 and available>0 and hit.w>.12:
			var wall=_intercept(puff.position,v,hit.w,volume,size)
			if wall>0.:
				hit.w=-1.-wall
				available-=1
		var normal=Vector3(hit.x,hit.y,hit.z)
		var basis=Basis(Quaternion(Vector3.UP,normal)) if normal!=Vector3.ZERO else Basis.IDENTITY
		var local=v*basis
		mm.set_instance_transform(i,Transform3D(basis,Vector3.ZERO))
		mm.set_instance_custom_data(i,Color(local.x,local.y,local.z,hit.w))
		if hit.w<0.: continue
		var offset=v*hit.w-Vector3.UP*(.5*GRAVITY*hit.w*hit.w)
		bounds=bounds.expand(offset)
		# The shader flattens each piece around this same midpoint. Larger
		# lumps carry more liquid and take longer to melt.
		var timing=SMALL_MELT.lerp(LARGE_MELT,size)
		var middle=hit.w+(timing.x+timing.y)*.5
		lifetime=maxf(lifetime,hit.w+timing.y)
		var step=ceili((elapsed+middle)/STEP)
		if not pending.has(step): pending[step]=PackedVector4Array()
		var at=puff.position+offset
		pending[step].append(Vector4(at.x,at.y,at.z,volume))

	var art=MultiMeshInstance3D.new()
	art.multimesh=mm
	# Include the apex and the silhouette of the widest melted drops.
	bounds.end+=Vector3.UP*(.5*6.6*6.6/GRAVITY)
	art.custom_aabb=bounds.grow(.35)
	var mat=ShaderMaterial.new()
	mat.shader=preload("res://blood_drops.gdshader")
	mat.set_shader_parameter("gravity",GRAVITY)
	mat.set_shader_parameter("scale_factor",scale)
	mat.set_shader_parameter("small_melt",SMALL_MELT)
	mat.set_shader_parameter("large_melt",LARGE_MELT)
	art.material_override=mat
	puff.add_child(art)
	art.create_tween().tween_method(func(t): mat.set_shader_parameter("age",t),0.,lifetime,lifetime)
	return lifetime

# Only sample a bounded set of trajectories against actual destructible
# geometry. The remaining drops still use a single native terrain batch.
func _intercept(origin:Vector3,v:Vector3,flight:float,volume:float,size:float)->float:
	var space=arena.get_world_3d().direct_space_state
	var ray=PhysicsRayQueryParameters3D.create(arena.to_global(origin),Vector3.ZERO,1)
	var step=minf(flight,.93)/3.
	for j in 3:
		var t=(j+1)*step
		ray.to=arena.to_global(origin+v*t-Vector3.UP*(.5*GRAVITY*t*t))
		var hit=space.intersect_ray(ray)
		if not hit:
			ray.from=ray.to
			continue
		var body=hit.collider
		var prop=arena.props.get(body.get_meta("uid",-1))
		if not prop or absf(hit.normal.y)>.48: break
		if not prop.has("parts") and prop.kind!="zaun": break
		# Newly added bodies may still be at the physics frame's old transform.
		var contact=arena.to_local(hit.position)
		if contact.distance_to(prop.at)>prop.extent.length()+1.: break
		if contact.y<arena.terrain.floor_at(contact.x,contact.y+.2,contact.z)+.32: break
		var impact=step*(j+ray.from.distance_to(hit.position)/ray.from.distance_to(ray.to))
		var support=body.shape_owner_get_owner(body.shape_find_owner(hit.shape))
		var art=MeshInstance3D.new()
		art.mesh=shape
		art.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		art.material_override=red
		art.position=contact+hit.normal*.035
		art.basis=Basis.looking_at(hit.normal)
		art.hide()
		arena.add_child(art)
		drips.append({"art":art,"support":support,"body":body,"start":art.position,
			"phase":-impact,"stick":.75+size*.83,"volume":volume,"radius":.079+.052*size})
		return impact
	return -1.

func _drain(dt:float,liquid):
	for i in range(drips.size()-1,-1,-1):
		var drop=drips[i]
		var art=drop.art
		drop.phase+=dt*(1.+arena.weather.rain if drop.phase>0. and drop.phase<drop.stick else 1.)
		if drop.phase<0.: continue
		art.show()
		if drop.phase<drop.stick and (not is_instance_valid(drop.support) or drop.support.get_parent()!=drop.body):
			drop.stick=drop.phase
		var fall=maxf(0.,drop.phase-drop.stick)
		var stretch=smoothstep(0.,drop.stick,drop.phase)
		art.position.y=drop.start.y-.23*stretch-.5*GRAVITY*fall*fall
		art.scale=Vector3(1.-stretch*.49,1.+stretch*1.45,.38).lerp(Vector3(.57,.84,.57),smoothstep(0.,.09,fall))*drop.radius
		var at:Vector3=art.position
		var floor_y=arena.terrain.floor_at(at.x,drop.start.y+.2,at.z)
		if at.y>floor_y+.04 and at.y> -11.: continue
		if is_finite(floor_y): liquid.melt(Vector3(at.x,floor_y,at.z),drop.volume)
		art.queue_free()
		drips.remove_at(i)

func clear():
	for drop in drips: drop.art.queue_free()
	drips.clear()

# The visual budget may retire older bursts early. Their liquid still arrives.
func tick(dt:float,liquid):
	if not drips.is_empty(): _drain(dt,liquid)
	if pending.is_empty():
		elapsed=0.
		return
	var before=floori(elapsed/STEP)
	elapsed+=dt
	for step in range(before+1,floori(elapsed/STEP)+1):
		if not pending.has(step): continue
		for drop in pending[step]:
			liquid.melt(Vector3(drop.x,drop.y,drop.z),drop.w)
		pending.erase(step)
