extends RefCounted

const WINDUP=.12
# art/towers.py and art/specials.py, converted to Y up and +Z forward. The same scale applies
# to the model and its launch point, including on a headless host.
const MUZZLES=[
	Vector3(0,1.83,1.05), # Mill hub
	Vector3(0,2.45,0),    # Jam bubble
	Vector3(0,2.99,0),    # Whisk tip
	Vector3(0,2.137,1.024), # Kettle spout
	Vector3(0,1.763,.91), # Hive entrance
	Vector3(0,2.073,1.065), # Frost nozzle
	Vector3(0,2.073,1.11), # Pepper nozzle
	Vector3(0,2.035,.36), # Glove cuff
	Vector3(0,2.131,.812), # Fan axle
	Vector3(0,2.381,-.424), # Sling
]

# Rebuild from the current tier, also used for previews and late joins.
static func evolve(arena,p):
	p.art.scale=Vector3.ONE*[1.,1.16,1.18,1.22,1.26][p.level-1]
	if not arena.show_visuals: return
	for child in p.art.get_children(): child.free()
	p.erase("shot_time")
	p.art.add_child(arena.model(p.kind))
	p.rotor=p.art.find_child("Rotor",true,false)
	arena.weather.illuminate(p)
	if p.level<2: return
	var parts=arena.model("ausbau")
	_mount(parts,"Panzer",p.art)
	if p.level>=4: _mount(parts,"Triebwerk",p.art)
	if p.level==5: _mount(parts,"Krone",p.art)
	if p.branch==1 and p.base==0:
		p.rotor.get_node("Muehlrad").hide()
		_mount(parts,"Trommel",p.rotor)
	if p.branch==1 and p.base==3:
		_mount(parts,"Granate",p.rotor)
	parts.free()

static func _mount(parts,name,parent):
	var part=parts.get_node(name)
	part.owner=null
	part.reparent(parent,false)

static func _yaw(tower,aim:Vector3) -> float:
	var direction=aim-tower.at
	return atan2(direction.x,direction.z)

static func muzzle(tower,aim:Vector3) -> Vector3:
	var tip=MUZZLES[tower.tower]
	if tower.branch==1:
		if tower.base==0: tip.z=1.52
		if tower.base==3: tip.z=1.51
	return tower.at+tip.rotated(Vector3.UP,_yaw(tower,aim))*tower.art.scale.x

static func fire(tower,aim:Vector3):
	tower.aim_from=tower.rotor.rotation.y
	tower.aim_to=_yaw(tower,aim)
	tower.shot_time=0.

static func idle(tower,dt,age):
	var rotor=tower.rotor
	var kick=0.
	var loaded=1.
	var bob=.06*sin(2.24*age+tower.at.x)
	if tower.has("shot_time"):
		tower.shot_time+=dt
		if tower.tower!=2: # The whisk keeps spinning on its vertical axis.
			var turn=smoothstep(0.,WINDUP,tower.shot_time)
			rotor.rotation.y=lerp_angle(tower.aim_from,tower.aim_to,turn)
		# A quick kick, then a slower return before the next shot.
		var t=tower.shot_time-WINDUP
		kick=smoothstep(0.,.05,t)-smoothstep(.05,.25,t)
		bob*=smoothstep(0.,.12,absf(t))
		if t>=0.: loaded=smoothstep(.15,.25,t)
		if t>=.25: tower.erase("shot_time")
	if tower.level==5:
		var crown=tower.art.get_node("Krone")
		crown.rotate_y(dt*(1.9+5.*kick))
		crown.position.y=3.23+.085*sin(3.*age)+.16*kick
	match tower.tower:
		0:
			if tower.branch==1:
				var drum=rotor.get_node("Trommel")
				drum.rotate_z(dt*(1.+17.*kick))
				drum.position.z=.83-.13*kick
			else:
				rotor.get_node("Muehlrad").rotate_z(dt*(2.6+10.*kick))
			rotor.rotation.x=-.1*kick
		1:
			rotor.rotation.z=.025*sin(age*4.+tower.at.x)+.14*kick
			rotor.scale.y=1.-.12*kick
		2:
			rotor.rotate_y(dt*(3.8+22.*kick))
			rotor.position.y=1.091-.18*kick
		3:
			rotor.rotation.x=-.27*kick
			if tower.branch==1:
				rotor.get_node("Granate").position.z=.93-.16*kick
		4:
			var bees=rotor.get_node("Wache")
			bees.rotate_y(dt*(2.5+5.*kick))
			bees.position.y=1.299+.08*sin(age*7.)
			rotor.scale.x=1.+.08*kick
		5,6:
			var barrel=rotor.get_node("Rohr")
			barrel.position.z=-.29*kick
			barrel.rotation.x=bob-.11*kick
		7:
			rotor.get_node("Feder").scale.z=1.+1.8*kick
			var glove=rotor.get_node("Faust")
			glove.position.z=.36+.846*kick
			glove.scale=Vector3.ONE*maxf(.001,loaded)
		8:
			rotor.get_node("Fluegel").rotate_z(dt*(4.+29.*kick))
			rotor.rotation.x=-.11*kick
		9:
			var sling=rotor.get_node("Schleuder")
			sling.rotation.x=2.76*kick
			sling.get_node("Frucht").scale=Vector3.ONE*maxf(.001,loaded)

static func projectile(arena,kind:int) -> Node3D:
	var shot=_instance(arena,"shot_"+arena.TOWERS[kind],kind,_build)
	arena.add_child(shot)
	return shot

# Share the meshes and materials across both a volley and the group it hits.
static func _instance(arena,key,kind,builder) -> Node3D:
	if not arena.cached_models.has(key):
		var model=Node3D.new()
		model.name=key
		builder.call(model,arena,kind)
		for part in model.find_children("*","GeometryInstance3D",true,false):
			part.owner=model
			part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var scene=PackedScene.new()
		scene.pack(model)
		arena.cached_models[key]=scene
		model.free()
	return arena.cached_models[key].instantiate()

static func _build(shot,arena,kind):
	match kind:
		0: # A toasted cherry pit with a golden seam.
			arena.ball(shot,Vector3.ZERO,.17,Color("d37526")).scale=Vector3(.88,1.4,1.)
			arena.ball(shot,Vector3.ZERO,.19,arena.HONEY).scale=Vector3(.26,1.34,1.)
		1: # A cluster of glossy jam drops.
			arena.ball(shot,Vector3.ZERO,.27,Color("e71978"))
			arena.ball(shot,Vector3(.19,.13,0),.14,Color("ff5486"))
			arena.ball(shot,Vector3(-.25,-.11,.1),.093,Color("ff5486"))
			arena.ball(shot,Vector3(-.09,.18,.17),.058,arena.CREAM)
		2: # A ball of whipped air between two silver loops.
			arena.ball(shot,Vector3.ZERO,.19,Color("2ecaff"))
			var ring=TorusMesh.new()
			ring.inner_radius=.246
			ring.outer_radius=.302
			ring.rings=16
			ring.ring_segments=6
			for side in [-1,1]:
				arena.shape(shot,ring,Vector3.ZERO,Color("e0f6ff")).rotation.z=side*PI*.25
		3: # A fizzy orange with a striped straw.
			arena.ball(shot,Vector3.ZERO,.34,Color("fa5127"))
			arena.ball(shot,Vector3.ZERO,.36,arena.HONEY).scale.y=.24
			arena.ball(shot,Vector3.UP*.32,.13,arena.CREAM).scale.y=.5
			for i in 3:
				arena.box(shot,Vector3.UP*(.4+i*.06),Vector3(.1,.06,.1),arena.CHERRY if i%2==0 else arena.CREAM)
		4:
			for i in 3:
				var bee=arena.ball(shot,Vector3.ZERO,.156,arena.HONEY)
				bee.scale.z=1.4
				for side in [-1,1]:
					arena.ball(bee,Vector3(0,0,.063*side),.149,Color("301f34")).scale.z=.25
					arena.ball(bee,Vector3(.14*side,.093,0),.124,Color("e0f6ff")).scale=Vector3(1.,.28,.6)
					arena.ball(bee,Vector3(.064*side,.045,.138),.034,Color("211536"))
		5:
			arena.ball(shot,Vector3.ZERO,.25,Color("64dcff"))
			for i in 6:
				var angle=i*TAU/6.
				var crystal=arena.box(shot,Vector3(.24,0,0).rotated(Vector3.BACK,angle),
					Vector3(.407,.12,.12),Color("e6ffff"))
				crystal.rotation.z=angle
				crystal.rotation.x=PI*.25
		6:
			arena.ball(shot,Vector3.ZERO,.232,Color("fa3015")).scale.z=1.43
			arena.ball(shot,Vector3(0.,-.051,.25),.139,Color("ff4121")).scale.z=1.68
			arena.ball(shot,Vector3(0.,-.11,.432),.069,Color("ff7e1a")).scale.z=1.41
			arena.ball(shot,Vector3(0.,0.,-.284),.171,Color("85bb29")).scale.z=.46
			arena.box(shot,Vector3(0.,.074,-.39),Vector3(.08,.08,.23),Color("567e29")).rotation.x=.65
		7,9:
			# Reuse the actual launched model, including its painted details.
			var tower=arena.model(arena.TOWERS[kind])
			var part=MeshInstance3D.new()
			part.mesh=tower.find_child("Faust" if kind==7 else "Frucht",true,false).mesh
			shot.add_child(part)
			tower.free()
		8:
			for i in 4:
				var ring=TorusMesh.new()
				ring.inner_radius=.25+i*.12
				ring.outer_radius=ring.inner_radius+.054
				ring.rings=18
				ring.ring_segments=5
				var gust=arena.shape(shot,ring,Vector3(0,0,.61-i*.38),Color("b8ffef",.79))
				gust.rotation.x=PI*.5
				gust.material_override.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	for part in shot.get_children():
		if part.material_override: part.material_override.roughness=.32
	_trail(shot,arena.COLORS[kind])

static func animate_projectile(shot,kind,origin,end,t,age):
	if kind<4:
		shot.rotation.x=t*TAU
		return
	var dir=origin.direction_to(end)
	shot.rotation=Vector3(-asin(dir.y),atan2(dir.x,dir.z),0)
	match kind:
		4:
			for i in 3:
				var bee=shot.get_child(i)
				var angle=i*TAU/3.+t*9.
				var spread=.09+.46*sin(t*PI)
				bee.position=Vector3(cos(angle)*spread,sin(angle)*spread,.2*sin(t*15.+i))
				for side in [-1,1]:
					bee.get_child(1 if side<0 else 4).rotation.z=side*sin(age*63.)*.94
		5,6: shot.rotate_object_local(Vector3.BACK,t*TAU*1.5)
		8: shot.scale=Vector3.ONE*(.45+1.25*t)
		9: shot.rotate_object_local(Vector3.RIGHT,t*TAU*2.)

static func peels(arena,at):
	for i in 3:
		var peel=Node3D.new()
		arena.add_child(peel)
		var point=at+Vector3.RIGHT.rotated(Vector3.UP,i*TAU/3.)*(.6+.44*i)
		var ground=arena._walk_floor(point)
		if not is_finite(ground):
			peel.free()
			continue
		peel.position=Vector3(point.x,ground+.061,point.z)
		for j in 3:
			var dir=Vector3.RIGHT.rotated(Vector3.UP,j*TAU/3.+i)
			var leaf=arena.ball(peel,dir*.218,.118,Color("ffdb24"))
			leaf.scale=Vector3(2.12,.43,1.)
			leaf.rotation.y=j*TAU/3.+i
			arena.ball(peel,dir*.432+Vector3.UP*.04,.051,Color("875030"))
		arena.box(peel,Vector3.UP*.142,Vector3(.11,.37,.11),Color("fff167")).rotation.z=.39
		var tween=peel.create_tween()
		tween.tween_property(peel,"scale",Vector3.ONE*.01,.45).set_delay(.91)
		tween.tween_callback(peel.queue_free)

static func coat(arena,e,kind,remaining):
	if kind==9: return
	var key="Frost" if kind==5 else "Glut"
	var effect=e.node.get_node_or_null(key)
	if remaining<=0.:
		if effect:
			e.node.remove_child(effect)
			effect.queue_free()
		return
	if not effect:
		effect=_instance(arena,key,kind,_build_coat)
		e.node.add_child(effect)
	effect.scale=Vector3.ONE*((1.5 if arena.big_enemy(e.kind) else 1.)*smoothstep(0.,.18,remaining))
	if kind==6:
		for i in 7:
			var flame=effect.get_child(i)
			var pulse=arena.age*17.+i*2.7+e.uid
			flame.scale.y=1.+.41*sin(pulse)
			flame.rotation.z=.23*sin(pulse*.7)

static func _build_coat(effect,arena,kind):
	if kind==5:
		var ice=arena.box(effect,Vector3.UP*1.03,Vector3(1.7,2.06,1.66),Color("49d5ff",.52))
		ice.material_override.roughness=.16
		for side in [-1,1]:
			for other in [-1,1]:
				arena.box(effect,Vector3(side*.824,1.03,other*.808),Vector3(.058,2.06,.058),Color("d9ffff"))
			arena.box(effect,Vector3(side*.38,1.37,.841),Vector3(.09,.64,.04),Color("f1ffff")).rotation.z=-.42
			arena.box(effect,Vector3(0.,2.05,.81*side),Vector3(1.69,.06,.06),Color("d9ffff"))
			arena.box(effect,Vector3(side*.827,2.05,0.),Vector3(.06,.06,1.69),Color("d9ffff"))
		return
	var tip=_flame()
	for i in 7:
		var flame=MeshInstance3D.new()
		flame.mesh=tip
		flame.rotation.y=i*TAU/7.
		flame.position=Vector3.RIGHT.rotated(Vector3.UP,flame.rotation.y)*.57+Vector3.UP*.86
		effect.add_child(flame)
	var fire=CPUParticles3D.new()
	fire.mesh=SphereMesh.new()
	fire.mesh.radial_segments=7
	fire.mesh.rings=3
	fire.mesh.radius=.094
	fire.mesh.height=.253
	fire.mesh.material=StandardMaterial3D.new()
	fire.mesh.material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	fire.mesh.material.vertex_color_use_as_albedo=true
	fire.color_ramp=Gradient.new()
	fire.color_ramp.colors=PackedColorArray([Color("ffe42a"),Color("ff511e"),Color("d7222a")])
	fire.color_ramp.offsets=PackedFloat32Array([0.,.41,1.])
	fire.gravity=Vector3.UP*2.
	fire.position.y=.54
	fire.emission_shape=CPUParticles3D.EMISSION_SHAPE_SPHERE_SURFACE
	fire.emission_sphere_radius=.67
	fire.amount=16
	fire.lifetime=.69
	fire.initial_velocity_min=1.55
	fire.initial_velocity_max=2.86
	fire.direction=Vector3.UP
	fire.spread=13
	fire.scale_amount_curve=Curve.new()
	fire.scale_amount_curve.add_point(Vector2(0,1.18))
	fire.scale_amount_curve.add_point(Vector2(1,.04))
	fire.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	effect.add_child(fire)

static func _flame():
	# Rings with a shifting centre give the tongue of fire a curling tip.
	var centres=[Vector3(0,-.48,0),Vector3(0,-.29,0),Vector3(.04,-.11,0),
		Vector3(-.05,.17,0),Vector3(.076,.48,0)]
	var radii=[0.,.212,.18,.091,0.]
	var colors=["ffff88","ffca21","ff7c15","ff3712","dd1a17"]
	var surface=SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 7:
		var a=Vector3.RIGHT.rotated(Vector3.UP,i*TAU/7.)
		var b=Vector3.RIGHT.rotated(Vector3.UP,(i+1)*TAU/7.)
		for ring in 4:
			for j in [0,1,2,2,1,3]:
				var k=ring+(j>>1)
				surface.set_color(Color(colors[k]).srgb_to_linear())
				surface.add_vertex(centres[k]+radii[k]*(a if j%2==0 else b))
	var paint=StandardMaterial3D.new()
	paint.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.vertex_color_use_as_albedo=true
	paint.cull_mode=BaseMaterial3D.CULL_DISABLED
	surface.set_material(paint)
	return surface.commit()

static func _trail(shot,color):
	var sparks=CPUParticles3D.new()
	sparks.mesh=SphereMesh.new()
	sparks.mesh.radial_segments=7
	sparks.mesh.rings=3
	sparks.mesh.material=StandardMaterial3D.new()
	sparks.mesh.material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	sparks.mesh.material.albedo_color=color
	sparks.gravity=Vector3.ZERO
	sparks.amount=8
	sparks.lifetime=.1
	sparks.scale_amount_min=.15
	sparks.scale_amount_max=.23
	sparks.scale_amount_curve=Curve.new()
	sparks.scale_amount_curve.add_point(Vector2(0,1))
	sparks.scale_amount_curve.add_point(Vector2(1,0))
	shot.add_child(sparks)
