extends Node3D
## The lake and brook share a surface. The host and guests derive its outline from the same soil.
const LEVEL=-1.
var mask:ImageTexture
var skin=ShaderMaterial.new()
var bank=[]
var world

func setup(arena):
	world=arena
	name="Mühlbach"
	var plane=MeshInstance3D.new()
	plane.mesh=PlaneMesh.new()
	plane.mesh.size=Vector2.ONE*arena.Terrain.SIZE
	plane.position.y=LEVEL
	plane.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(plane)
	skin.shader=preload("res://water.gdshader")
	mask=ImageTexture.create_from_image(_image())
	skin.set_shader_parameter("map_size",arena.Terrain.SIZE)
	skin.set_shader_parameter("water_mask",mask)
	skin.set_shader_parameter("cascade",arena.Map.SPRING+Vector2.LEFT)
	world.terrain.set_water_mask(mask)
	plane.material_override=skin
	world.terrain.changed.connect(_reshape)
	world.terrain.restored.connect(_refresh_bank)
	_waterfall()
	var rng=RandomNumberGenerator.new()
	rng.seed=world.seed_value+5
	for i in 4500:
		var x=rng.randf_range(-32.,arena.Terrain.HALF_SIZE-2.)
		var z=rng.randf_range(6.,91.)
		var depth=LEVEL-world.terrain.height_at(x,z)
		if depth<.04 or depth>1.75 or not world.terrain.voxels.in_water(x,z): continue
		var lily=depth>.29
		if lily and rng.randf()>.35: continue
		var plant=world.model("seerose" if lily else "schilf")
		add_child(plant)
		plant.position=Vector3(x,LEVEL,z)
		plant.rotation.y=rng.randf()*TAU
		plant.scale=Vector3.ONE*rng.randf_range(.8,1.14)
		# Every ninth lily has a tenant.
		if lily and bank.size()%9: plant.get_node("Frosch").hide()
		bank.append(plant)

func _waterfall():
	var spring=world.model("quelle")
	add_child(spring)
	spring.position=Vector3(world.Map.SPRING.x,0,world.Map.SPRING.y-1.)
	var fall=MeshInstance3D.new()
	fall.mesh=QuadMesh.new()
	fall.mesh.size=Vector2(3.2,7.53)
	fall.mesh.subdivide_depth=25
	fall.mesh.subdivide_width=18
	fall.position=spring.position+Vector3(-.08,2.585,1)
	fall.rotation.y=-PI*.5
	fall.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fall.material_override=ShaderMaterial.new()
	fall.material_override.shader=preload("res://waterfall.gdshader")
	add_child(fall)
	# Drops leap off the pool, a slow mist hangs above them.
	add_child(_spray(spring.position+Vector3(-1.,-.91,1.),70,.8,Vector2(1.6,4.2),-10.,Vector2(.12,.34),.75))
	add_child(_spray(spring.position+Vector3(-1.2,-.6,1.),16,3.2,Vector2(.25,.7),.05,Vector2(1.6,3.2),.2))

func _spray(at:Vector3,amount:int,life:float,speed:Vector2,gravity:float,size:Vector2,opacity:float):
	var spray=CPUParticles3D.new()
	spray.position=at
	spray.amount=amount
	spray.lifetime=life
	spray.preprocess=life
	spray.emission_shape=CPUParticles3D.EMISSION_SHAPE_BOX
	spray.emission_box_extents=Vector3(.34,.1,1.65)
	spray.direction=Vector3(-.6,1.,0.)
	spray.spread=38.
	spray.gravity=Vector3.UP*gravity
	spray.initial_velocity_min=speed.x
	spray.initial_velocity_max=speed.y
	spray.scale_amount_min=size.x
	spray.scale_amount_max=size.y
	var fade=Gradient.new()
	fade.colors=[Color(1,1,1,0),Color(1,1,1,1),Color(1,1,1,0)]
	fade.offsets=[0.,.25,1.]
	spray.color_ramp=fade
	var puff=GradientTexture2D.new()
	puff.width=64
	puff.height=64
	puff.fill=GradientTexture2D.FILL_RADIAL
	puff.fill_from=Vector2(.5,.5)
	puff.fill_to=Vector2(.5,0.)
	puff.gradient=Gradient.new()
	puff.gradient.colors=[Color(1,1,1,1),Color(1,1,1,.6),Color(1,1,1,0)]
	puff.gradient.offsets=[0.,.45,1.]
	var mist=world.material(Color(.88,.97,1.,opacity))
	mist.albedo_texture=puff
	mist.vertex_color_use_as_albedo=true
	mist.billboard_mode=BaseMaterial3D.BILLBOARD_PARTICLES
	mist.disable_receive_shadows=true
	spray.mesh=QuadMesh.new()
	spray.mesh.material=mist
	spray.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return spray

func _image():
	var side=world.Terrain.SIZE*2
	return Image.create_from_data(side,side,false,Image.FORMAT_R8,world.terrain.voxels.water_mask())

func _refresh_bank():
	mask.update(_image())
	for plant in bank:
		plant.visible=world.terrain.voxels.in_water(plant.position.x,plant.position.z)

func _reshape(center:Vector3,radius:float):
	if absf(LEVEL-center.y)>radius+1.: return
	_refresh_bank()
	for i in range(bank.size()-1,-1,-1):
		var pos=bank[i].position
		if pos.distance_to(center)<radius+.5:
			bank[i].queue_free()
			bank.remove_at(i)
