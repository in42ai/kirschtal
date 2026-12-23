extends RefCounted
## Only the host lights fuses, including those touched by the blast from a
## neighbouring barrel. Each charge is removed before detonating.

enum {SPARK,CLOUD,HOOP}
static var _forms=[]
static var _swelling:Curve
static var _fading:Curve

var fuses={}
var arena

func _init(world):
	arena=world

func ignite(uid:int):
	if fuses.has(uid): return
	fuses[uid]=arena.age+.21
	arena.announce(["fuse",uid])

func spark(p):
	if not arena.show_visuals: return
	var flame=arena.ball(p.art,Vector3(.244,1.29,-.025),.06,Color("fff0a0"))
	flame.name="Funke"
	flame.material_override.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	flame.create_tween().tween_property(flame,"scale",Vector3.ONE*1.7,.21)
	var bits=_bits(flame,SPARK,24,.32,Color("ffd43a"),Color("ff5a1e"))
	bits.explosiveness=0.
	bits.spread=75.
	bits.initial_velocity_min=1.5
	bits.initial_velocity_max=3.6
	bits.gravity=Vector3.DOWN*7.
	bits.particle_flag_align_y=true
	# The keg holds its breath.
	var swell=p.art.create_tween()
	swell.tween_property(p.art,"scale",Vector3(1.13,.93,1.13),.12)
	swell.tween_property(p.art,"scale",Vector3(1.05,1.14,1.05),.09)

# Cherry powder: a flash, pink clouds, burning crumbs and the hoops of the keg.
func boom(at:Vector3):
	var root=Node3D.new()
	arena.add_child(root)
	root.position=at+Vector3.UP*.6
	var flash=arena.ball(root,Vector3.ZERO,.5,Color("fff3b0"))
	flash.material_override.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	flash.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var tween=flash.create_tween()
	tween.tween_property(flash,"scale",Vector3.ONE*3.8,.07)
	tween.tween_property(flash,"scale",Vector3.ONE*.01,.13)
	for layer in [[20,.95,"ff3d5e","b81040",1.05,10.],[16,.7,"ffd257","ff7a2a",.75,8.5],[18,1.5,"fff0e4","f58fa0",.85,12.]]:
		var cloud=_bits(root,CLOUD,layer[0],layer[1],Color(layer[2]),Color(layer[3]))
		cloud.emission_sphere_radius=.6
		cloud.spread=88.
		cloud.initial_velocity_min=layer[5]*.2
		cloud.initial_velocity_max=layer[5]
		cloud.damping_min=9.
		cloud.damping_max=17.
		cloud.gravity=Vector3.UP*.7
		cloud.scale_amount_min=layer[4]*.4
		cloud.scale_amount_max=layer[4]
		cloud.scale_amount_curve=_swelling
	var crumbs=_bits(root,SPARK,46,.95,Color("ffe36a"),Color("ff3a5a"))
	crumbs.spread=80.
	crumbs.initial_velocity_min=4.
	crumbs.initial_velocity_max=11.
	crumbs.gravity=Vector3.DOWN*13.
	crumbs.particle_flag_align_y=true
	var hoops=_bits(root,HOOP,4,1.5,Color("3a4f96"),Color("5a70c0"))
	hoops.spread=38.
	hoops.initial_velocity_min=5.
	hoops.initial_velocity_max=8.
	hoops.gravity=Vector3.DOWN*12.
	hoops.particle_flag_rotate_y=true
	hoops.angular_velocity_min=-500.
	hoops.angular_velocity_max=500.
	root.create_tween().tween_callback(root.queue_free).set_delay(1.8)

static func _bits(parent:Node3D,form:int,amount:int,lifetime:float,light:Color,deep:Color):
	if _forms.is_empty(): _prepare()
	var bits=CPUParticles3D.new()
	bits.mesh=_forms[form]
	bits.amount=amount
	bits.lifetime=lifetime
	bits.one_shot=true
	bits.explosiveness=.96
	bits.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bits.emission_shape=CPUParticles3D.EMISSION_SHAPE_SPHERE
	bits.emission_sphere_radius=.05
	bits.direction=Vector3.UP
	bits.initial_velocity_min=1.
	bits.scale_amount_min=.6
	bits.scale_amount_max=1.4
	bits.scale_amount_curve=_fading
	bits.color_initial_ramp=Gradient.new()
	bits.color_initial_ramp.colors=PackedColorArray([light.srgb_to_linear(),deep.srgb_to_linear()])
	parent.add_child(bits)
	return bits

static func _prepare():
	var spark=SphereMesh.new()
	spark.radius=.02
	spark.height=.2
	spark.radial_segments=5
	spark.rings=2
	var cloud=SphereMesh.new()
	cloud.radial_segments=12
	cloud.rings=6
	var hoop=TorusMesh.new()
	hoop.inner_radius=.36
	hoop.outer_radius=.43
	hoop.rings=14
	hoop.ring_segments=5
	_forms=[spark,cloud,hoop]
	for form in _forms:
		form.material=StandardMaterial3D.new()
		form.material.vertex_color_use_as_albedo=true
		form.material.roughness=.85
	spark.material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	_swelling=Curve.new()
	for point in [Vector2(0,.25),Vector2(.18,1),Vector2(.5,.85),Vector2(1,0)]: _swelling.add_point(point)
	_fading=Curve.new()
	for point in [Vector2(0,1),Vector2(.6,.9),Vector2(1,0)]: _fading.add_point(point)

func tick():
	for uid in fuses.keys():
		if fuses[uid]>arena.age: continue
		fuses.erase(uid)
		if not arena.props.has(uid): continue
		var at=arena.props[uid].at
		arena.announce(["erase",uid])
		arena.wildlife.scare(at,at,15.)
		for id in arena.enemies.keys():
			var distance=arena.enemies[id].at.distance_to(at)
			if distance>=5.: continue
			arena.launch(id,at,11.-distance)
			arena._hit(id,roundi(154.-distance*24.),at)
		arena._crater(at,1.9)
		arena.debris.disturb(at,2.)
