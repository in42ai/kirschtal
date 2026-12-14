extends Node3D
## The lake and brook share a surface. The host and guests derive its outline from the same soil.
const LEVEL=-1.
var mask:ImageTexture
var bank=[]
var fish=[]
var world

func setup(arena):
	world=arena
	name="Mühlbach"
	var plane=MeshInstance3D.new()
	plane.mesh=PlaneMesh.new()
	plane.mesh.size=Vector2(128,128)
	plane.position.y=LEVEL
	plane.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(plane)
	var mat=ShaderMaterial.new()
	mat.shader=preload("res://water.gdshader")
	mask=ImageTexture.create_from_image(_image())
	mat.set_shader_parameter("water_mask",mask)
	world.terrain.set_water_mask(mask)
	plane.material_override=mat
	world.terrain.changed.connect(_reshape)
	world.terrain.restored.connect(_refresh_bank)
	_waterfall()
	var rng=RandomNumberGenerator.new()
	rng.seed=world.seed_value+5
	for i in 560:
		var x=rng.randf_range(9.,62.)
		var z=rng.randf_range(19.,48.)
		var depth=LEVEL-world.terrain.height_at(x,z)
		if depth<.04 or depth>1.75 or not world.terrain.voxels.in_water(x,z): continue
		var lily=depth>.29
		if lily and rng.randf()>.35: continue
		var plant=world.model("seerose" if lily else "schilf")
		add_child(plant)
		plant.position=Vector3(x,LEVEL,z)
		plant.rotation.y=rng.randf()*TAU
		plant.scale=Vector3.ONE*rng.randf_range(.8,1.14)
		bank.append(plant)
	for i in 12:
		var minnow=Node3D.new()
		add_child(minnow)
		var gold=Color("efa642") if i%2 else Color("de6034")
		world.ball(minnow,Vector3.ZERO,.14,gold).scale=Vector3(.58,.8,1.8)
		world.ball(minnow,Vector3(0,-.045,.04),.1,world.CREAM).scale=Vector3(.73,.65,1.9)
		for side in [-1,1]:
			world.ball(minnow,Vector3(side*.054,.02,.14),.023,Color("19304a"))
			var fin=world.ball(minnow,Vector3(0,side*.05,-.27),.07,gold)
			fin.scale=Vector3(.24,.62,1.7)
			fin.rotation.x=side*.51
		fish.append(minnow)

func _waterfall():
	var spring=world.model("quelle")
	add_child(spring)
	spring.position=Vector3(64,0,31)
	var fall=MeshInstance3D.new()
	fall.mesh=QuadMesh.new()
	fall.mesh.size=Vector2(3.2,7.53)
	fall.mesh.subdivide_depth=25
	fall.mesh.subdivide_width=18
	fall.position=Vector3(63.92,2.585,32)
	fall.rotation.y=-PI*.5
	fall.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fall.material_override=ShaderMaterial.new()
	fall.material_override.shader=preload("res://waterfall.gdshader")
	add_child(fall)
	var spray=CPUParticles3D.new()
	spray.position=Vector3(63.,-.91,32.)
	spray.amount=110
	spray.lifetime=.85
	spray.preprocess=1.
	spray.emission_shape=CPUParticles3D.EMISSION_SHAPE_BOX
	spray.emission_box_extents=Vector3(.34,.1,1.65)
	spray.direction=Vector3(-.6,1.,0.)
	spray.spread=38.
	spray.gravity=Vector3.DOWN*10.
	spray.initial_velocity_min=1.
	spray.initial_velocity_max=4.
	spray.scale_amount_min=.45
	spray.scale_amount_max=1.5
	var foam=SphereMesh.new()
	foam.radius=.16
	foam.height=.32
	foam.rings=4
	foam.radial_segments=7
	foam.material=world.material(Color(.84,1.,1.,.61))
	spray.mesh=foam
	spray.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(spray)

func _image():
	return Image.create_from_data(256,256,false,Image.FORMAT_R8,world.terrain.voxels.water_mask())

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

func swim(time):
	for i in fish.size():
		var f=fish[i]
		var phase=time*.29+i*.42
		var radius=4.2+float(i%5)*.8
		f.position=Vector3(26+radius*sin(phase),-3.1+sin(time*.8+i)*.37,33+radius*.7*cos(phase))
		f.rotation.y=atan2(cos(phase),-.7*sin(phase))+.17*sin(time*8+i)
		f.visible=world.terrain.voxels.in_water(f.position.x,f.position.z) and world.terrain.height_at(f.position.x,f.position.z)<f.position.y-.15
