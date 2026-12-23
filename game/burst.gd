extends RefCounted
## Local effects only. A simultaneous wave wipe must not flood the physics world.

const MAX_BURSTS=12
const FIREWORKS=["ff278a","ffb31d","fff668","2bffff","6f50ff","38ff76"]
const YOLK=["ff8214","ffad07","ffe62b","ffe880"]
const SHELL=["eaae77","fff0ce","ffffff"]
const ANIMAL_PARTS={
	"hase":["HinterbeinL","HinterbeinR","Kopf/OhrR"],
	"reh":["VorderbeinL","HinterbeinR","Schwanz"],
	"waschbaer":["VorderbeinR","HinterbeinL","Schwanz"],
	"baer":["VorderbeinL","HinterbeinR","VorderbeinR","HinterbeinL"],
	"fisch":["FlosseL","FlosseR","Schwanz"]
}
var pieces={}
var joints={}
var effects:Node3D
var remains
var bounce=PhysicsMaterial.new()
var drop=SphereMesh.new()
var streak=SphereMesh.new()
var shard=PrismMesh.new()
var shell:ArrayMesh
var shrink=Curve.new()

func _init():
	bounce.bounce=.46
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

func defeat(arena,at:Vector3,kind:int,blood:bool,thrown=false):
	if not pieces.has(kind):
		var model=arena.model(arena.THIEVES[kind])
		pieces[kind]=fragments(model.get_children())
		model.free()
	var height=1.9 if arena.big_enemy(kind) else (.42 if kind==8 else .95)
	var amount=5. if arena.big_enemy(kind) else (.35 if kind==8 else 1.)
	explode(arena,at+Vector3.UP*height,[] if thrown else pieces[kind],false,blood,amount)

func shed(arena,kind:int,at:Vector3,blood:bool):
	var puff=null
	if not blood:
		puff=_effect(arena,at)
		puff.create_tween().tween_callback(puff.queue_free).set_delay(3.2)
	var rng=RandomNumberGenerator.new()
	rng.seed=hash(at)
	_parts(arena,puff,at,pieces[kind],blood,rng)

func animal(arena,at:Vector3,kind:String,model:Node3D,blood:bool):
	if not pieces.has(kind):
		var parts=[]
		var layout="hase" if kind=="goldhase" else kind
		for path in ANIMAL_PARTS[layout]: parts.append(model.get_node(path))
		pieces[kind]=fragments(parts)
	explode(arena,at,pieces[kind],false,blood,1.6 if kind=="baer" else (.5 if kind=="fisch" else .85))

func fragments(parts:Array):
	var meshes=[]
	for part:MeshInstance3D in parts:
		if part.name=="Koerper": continue
		var mesh=part.mesh
		# Keep the animated paw attached to the leg in its rest pose.
		if part.get_child_count():
			var paw=part.get_child(0)
			var surface=SurfaceTool.new()
			surface.create_from(mesh,0)
			surface.append_from(paw.mesh,0,Transform3D(Basis.IDENTITY,paw.position))
			surface.set_material(mesh.surface_get_material(0))
			mesh=surface.commit()
		match part.name:
			"FluegelL","FlosseL": joints[mesh]=Vector3.RIGHT
			"FluegelR","FlosseR": joints[mesh]=Vector3.LEFT
			"Schwanz": joints[mesh]=Vector3.BACK
			"OhrR": joints[mesh]=Vector3.DOWN
			"Werkzeug": pass
			_: joints[mesh]=Vector3.UP
		meshes.append(mesh)
	return meshes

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
	return puff

func explode(arena,at:Vector3,fragments:Array,bird:bool,blood:bool,amount:float):
	var puff=_effect(arena,at)
	var rng=RandomNumberGenerator.new()
	rng.seed=hash(at)
	_parts(arena,puff,at,fragments,blood,rng)
	var duration=3.2
	if blood:
		duration=maxf(duration,arena.pools.drops.burst(puff,arena.terrain.voxels,amount,rng))
	puff.create_tween().tween_callback(puff.queue_free).set_delay(duration)
	if bird: _spray(puff,streak,FIREWORKS,94,7.8,180.)
	elif not blood: _spray(puff,streak,FIREWORKS,24,4.1,98.)

func _parts(arena,puff,at,fragments,blood,rng):
	if blood and not remains:
		remains=preload("res://remains.gd").new()
		arena.add_child(remains)
	for i in fragments.size():
		var spin=(i+rng.randf_range(-.12,.12))*TAU/fragments.size()
		var velocity=Vector3(cos(spin),0,sin(spin))*rng.randf_range(1.7,4.3)
		var origin=at+velocity.normalized()*.45
		velocity.y=rng.randf_range(1.,5.4)
		if blood: remains.toss(fragments[i],origin,velocity,joints.get(fragments[i],Vector3.ZERO))
		else: _toss(puff,fragments[i],velocity)

func egg(arena,at:Vector3):
	if not shell: shell=_cracked_shell()
	var puff=_effect(arena,at)
	puff.create_tween().tween_callback(puff.queue_free).set_delay(3.2)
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
	# Bird wings are thinner than one step of their fall.
	body.continuous_cd=true
	body.linear_velocity=velocity
	body.angular_velocity=velocity.cross(Vector3.UP)*3.
	var art=MeshInstance3D.new()
	art.mesh=mesh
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
