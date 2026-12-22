extends Node3D
## The lake and brook share a surface. The host and guests derive its outline from the same soil.
const LEVEL=-1.
var mask:ImageTexture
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
	var mat=ShaderMaterial.new()
	mat.shader=preload("res://water.gdshader")
	mask=ImageTexture.create_from_image(_image())
	mat.set_shader_parameter("map_size",arena.Terrain.SIZE)
	mat.set_shader_parameter("water_mask",mask)
	world.terrain.set_water_mask(mask)
	plane.material_override=mat
	world.terrain.changed.connect(_reshape)
	world.terrain.restored.connect(_refresh_bank)
	_waterfall()
	var rng=RandomNumberGenerator.new()
	rng.seed=world.seed_value+5
	for i in (arena.Terrain.HALF_SIZE-11)*11:
		var x=rng.randf_range(9.,arena.Terrain.HALF_SIZE-2.)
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

func _waterfall():
	var spring=world.model("quelle")
	add_child(spring)
	spring.position=Vector3(world.Terrain.HALF_SIZE,0,31)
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
	var spray=CPUParticles3D.new()
	spray.position=spring.position+Vector3(-1.,-.91,1.)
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
