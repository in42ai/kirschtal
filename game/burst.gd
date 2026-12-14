extends RefCounted
## Local effects only. A simultaneous wave wipe must not flood the physics world.

const MAX_BURSTS=12
const FIREWORKS=["ff278a","ffb31d","fff668","2bffff","6f50ff","38ff76"]
const DROPS=["a10835","ef0b35","ff304b"]
const YOLK=["ff8214","ffad07","ffe62b","ffe880"]
const SHELL=["eaae77","fff0ce","ffffff"]
var pieces={}
var effects:Node3D
var remains
var bounce=PhysicsMaterial.new()
var cherry=StandardMaterial3D.new()
var drop=SphereMesh.new()
var streak=SphereMesh.new()
var shard=PrismMesh.new()
var shell:ArrayMesh
var shrink=Curve.new()

func _init():
	bounce.bounce=.46
	cherry.albedo_color=Color(DROPS[1])
	cherry.roughness=.28
	shrink.add_point(Vector2(0,1))
	shrink.add_point(Vector2(.55,.77))
	shrink.add_point(Vector2(1,0))
	for shape in [drop,streak,shard]:
		shape.material=StandardMaterial3D.new()
		shape.material.roughness=.28
		shape.material.vertex_color_use_as_albedo=true
	for shape in [drop,streak]:
		shape.radial_segments=7
		shape.rings=3
	drop.radius=.095
	drop.height=.22
	streak.material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	streak.radius=.052
	streak.height=.49
	shard.size=Vector3(.19,.24,.046)

func defeat(arena,at:Vector3,kind:int,blood:bool):
	if not pieces.has(kind):
		var model=arena.model(arena.THIEVES[kind])
		pieces[kind]=[]
		for part in model.get_children():
			if part.name!="Koerper": pieces[kind].append(part.mesh)
		model.free()
	explode(arena,at+Vector3.UP*(1.9 if kind==4 else .95),pieces[kind],false,blood)

func clear():
	if remains:
		remains.hide()
		remains.queue_free()
		remains=null
	if effects:
		effects.hide()
		effects.queue_free()
		effects=null

func _effect(arena,at:Vector3):
	if not effects:
		effects=Node3D.new()
		arena.add_child(effects)
	if effects.get_child_count()>=MAX_BURSTS: effects.get_child(0).free()
	var puff=Node3D.new()
	effects.add_child(puff)
	puff.position=at
	puff.create_tween().tween_callback(puff.queue_free).set_delay(3.2)
	return puff

func explode(arena,at:Vector3,fragments:Array,bird:bool,blood:bool):
	var puff=_effect(arena,at)
	var rng=RandomNumberGenerator.new()
	rng.seed=hash(at)
	if blood and not remains:
		remains=preload("res://remains.gd").new()
		arena.add_child(remains)
	for i in fragments.size():
		var spin=(i+rng.randf_range(-.12,.12))*TAU/fragments.size()
		var velocity=Vector3(cos(spin),0,sin(spin))*rng.randf_range(1.7,4.3)
		var origin=at+velocity.normalized()*.45
		velocity.y=rng.randf_range(1.,5.4)
		if blood: remains.toss(fragments[i],origin,velocity)
		else: _toss(puff,fragments[i],velocity)
	if blood:
		for i in 5:
			var velocity=Vector3.RIGHT.rotated(Vector3.UP,rng.randf()*TAU)*rng.randf_range(1.7,4.3)
			velocity.y=rng.randf_range(1.,5.4)
			_toss(puff,drop,velocity)
	if bird: _spray(puff,streak,FIREWORKS,94,7.8,180.)
	elif not blood: _spray(puff,streak,FIREWORKS,24,4.1,98.)
	if blood: _spray(puff,drop,DROPS,78,7.8,180. if bird else 98.)

func egg(arena,at:Vector3):
	if not shell: shell=_cracked_shell()
	var puff=_effect(arena,at)
	var side=Vector3.RIGHT.rotated(Vector3.UP,at.x+at.z)
	for s in [-1,1]:
		_toss(puff,shell,side*(3.7*s)+Vector3.UP*(5.2+s))
	_spray(puff,drop,YOLK,96,10.,89.)
	_spray(puff,shard,SHELL,42,8.5,92.)

func _cracked_shell():
	var surface=SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_smooth_group(-1)
	# Curved bowl with alternating high and low points around the broken rim.
	for i in 16:
		var a=Vector3.RIGHT.rotated(Vector3.UP,i*TAU/16.)
		var b=Vector3.RIGHT.rotated(Vector3.UP,(i+1)*TAU/16.)
		var p=a*.38+Vector3.UP*(.33 if i%2 else .16)
		var q=b*.38+Vector3.UP*(.16 if i%2 else .33)
		a*=.26
		b*=.26
		for v in [Vector3.DOWN*.125,a,b,a,p,q,a,q,b]: surface.add_vertex(v)
	surface.generate_normals()
	var material=StandardMaterial3D.new()
	material.cull_mode=BaseMaterial3D.CULL_DISABLED
	material.albedo_color=Color(SHELL[1])
	surface.set_material(material)
	return surface.commit()

func _toss(parent,mesh:Mesh,velocity:Vector3):
	var body=RigidBody3D.new()
	body.collision_layer=0
	body.collision_mask=1
	body.physics_material_override=bounce
	body.linear_velocity=velocity
	body.angular_velocity=velocity.cross(Vector3.UP)*3.
	var art=MeshInstance3D.new()
	art.mesh=mesh
	if mesh==drop: art.material_override=cherry
	var bounds=mesh.get_aabb()
	art.position=-bounds.get_center()
	body.add_child(art)
	var hit=CollisionShape3D.new()
	hit.shape=BoxShape3D.new()
	hit.shape.size=bounds.size
	body.add_child(hit)
	parent.add_child(body)
	var tween=art.create_tween()
	tween.tween_interval(2.6)
	tween.tween_property(art,"scale",Vector3.ONE*.01,.5)
	tween.parallel().tween_property(art,"position",Vector3.ZERO,.5)

func _spray(parent,mesh,palette,count,speed,spread):
	var bits=CPUParticles3D.new()
	bits.one_shot=true
	bits.explosiveness=.97
	bits.amount=count
	bits.lifetime=1.15
	bits.mesh=mesh
	bits.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bits.particle_flag_align_y=true
	bits.direction=Vector3.UP
	bits.spread=spread
	bits.gravity=Vector3.DOWN*(5. if mesh==streak else 13.)
	bits.initial_velocity_min=2.2
	bits.initial_velocity_max=speed
	bits.scale_amount_min=.5
	bits.scale_amount_max=1.55
	bits.scale_amount_curve=shrink
	var gradient=Gradient.new()
	gradient.interpolation_mode=Gradient.GRADIENT_INTERPOLATE_CONSTANT
	gradient.set_color(0,Color(palette[0]).srgb_to_linear())
	for i in range(1,palette.size()):
		gradient.add_point(float(i)/palette.size(),Color(palette[i]).srgb_to_linear())
	bits.color_initial_ramp=gradient
	bits.finished.connect(bits.queue_free)
	parent.add_child(bits)
