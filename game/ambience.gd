extends Node3D
## Petals, pollen and butterflies. They live entirely in their shaders and know nothing of the match.
const BUTTERFLIES=54
const MOTES=420
var skins=[]

func setup(arena):
	name="Sommerluft"
	var rng=RandomNumberGenerator.new()
	rng.seed=arena.seed_value+61
	var spots=[]
	for patch in arena.grass.values():
		for i in range(1,patch.size()):
			spots.append(patch[i].get_instance_transform(rng.randi()%patch[i].instance_count).origin)
	var wings=_swarm(_wings(),BUTTERFLIES,preload("res://butterfly.gdshader"))
	for i in BUTTERFLIES:
		var at=spots[rng.randi()%spots.size()] if not spots.is_empty() else Vector3.ZERO
		# Prefer company near the picnic.
		for j in 3:
			var other=spots[rng.randi()%spots.size()] if not spots.is_empty() else Vector3.ZERO
			if other.length()<at.length(): at=other
		wings.set_instance_transform(i,Transform3D(Basis(),at+Vector3.UP*.5))
		wings.set_instance_custom_data(i,Color(rng.randf(),rng.randf(),rng.randf(),rng.randf()))
	var petal=PlaneMesh.new()
	petal.size=Vector2(.07,.05)
	petal.subdivide_width=1
	var motes=_swarm(petal,MOTES,preload("res://petals.gdshader"))
	for i in MOTES:
		motes.set_instance_transform(i,Transform3D())
		motes.set_instance_custom_data(i,Color(rng.randf(),rng.randf(),rng.randf(),rng.randf()))

## 1 on a mild day, 0 when everything small stays at home.
func calm(amount:float):
	for skin in skins: skin.set_shader_parameter("calm",amount)

func _swarm(mesh:Mesh,count:int,shader:Shader):
	var mm=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.use_custom_data=true
	mm.mesh=mesh
	mm.instance_count=count
	var skin=ShaderMaterial.new()
	skin.shader=shader
	skins.append(skin)
	var node=MultiMeshInstance3D.new()
	node.multimesh=mm
	node.material_override=skin
	node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb=AABB(Vector3(-120,-12,-120),Vector3(240,70,240))
	add_child(node)
	return mm

# Four rounded wings and a body, facing +Z. UV.x is the distance from the body, UV.y marks spots and rims.
func _wings()->ArrayMesh:
	var st=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side in [-1.,1.]:
		for wing in [[Vector2(.012,.01),Vector2(.05,.085),Vector2(.105,.09),Vector2(.118,.05),Vector2(.07,.0)],
				[Vector2(.012,-.005),Vector2(.07,.0),Vector2(.088,-.045),Vector2(.055,-.085),Vector2(.02,-.055)]]:
			var middle=Vector2.ZERO
			for q in wing: middle+=q/5.
			for i in 5:
				for q in [[middle,.35],[wing[i],1.],[wing[(i+1)%5],1.]]:
					st.set_uv(Vector2(q[0].x*8.5,q[1]))
					st.add_vertex(Vector3(q[0].x*side,0.,q[0].y))
	for i in 3:
		var a=i*TAU/3.
		var b=(i+1)*TAU/3.
		for q in [Vector3(0,0,.05),Vector3(cos(a)*.008,sin(a)*.008,0),Vector3(cos(b)*.008,sin(b)*.008,0),
				Vector3(0,0,-.06),Vector3(cos(b)*.008,sin(b)*.008,0),Vector3(cos(a)*.008,sin(a)*.008,0)]:
			st.set_uv(Vector2(0.,1.))
			st.add_vertex(q)
	return st.commit()
