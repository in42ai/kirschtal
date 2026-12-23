extends RefCounted
## Cosmetic fragments never affect the collision layer or the match RNG.

const CHIPS = {
	"wood": [Vector3(.34,.055,.07),Color("c48446")],
	"roof": [Vector3(.23,.05,.16),Color("c86041")],
	"stone": [Vector3(.17,.145,.2),Color("af9a83")],
	"leaf": [Vector3(.19,.035,.1),Color("8ab449")],
	"earth": [Vector3(.12,.085,.15),Color("90512f")]
}
static var _chips={}
static var _dust:ParticleProcessMaterial
static var _puff:QuadMesh
static var _creak:AudioStreamWAV
static var _soil:StandardMaterial3D

static func _facet(surface,shade,a,b,c):
	surface.set_color(shade.srgb_to_linear())
	surface.add_vertex(a)
	surface.add_vertex(b)
	surface.add_vertex(c)

# Draw strata and embedded stones in one mesh. Broken undersides are visible
# from inside a tunnel, so they get the same relief as the edges.
static func clod(parent:Node3D,size:Vector3,uid:int):
	var rng=RandomNumberGenerator.new()
	rng.seed=uid
	var sides=rng.randi_range(6,9)
	var surface=SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_smooth_group(-1)
	var lower=[]
	var phase=rng.randf()*TAU
	var top=Vector3(.08,.5,.04)*size
	var bottom=Vector3(-.06,-.5,-.05)*size
	for layer in [[-.35,.34,"794127"],[-.13,.53,"8f5234"],[.09,.49,"a45830"],[.17,.48,"cb8851"],[.36,.42,"945333"]]:
		var ring=[]
		for i in sides:
			var angle=phase+TAU*(i+rng.randf_range(-.17,.17))/sides
			var radius=layer[1]*rng.randf_range(.75,1.09)
			var y=layer[0]+rng.randf_range(-.035,.035)+sin(angle)*.055
			ring.append(Vector3(cos(angle)*radius,y,sin(angle)*radius)*size)
		for i in sides:
			var a=ring[i-1]
			var b=ring[i]
			var c=bottom if lower.is_empty() else lower[i-1]
			var shade=Color(layer[2]).darkened(rng.randf_range(0,.29))
			_facet(surface,shade,a,c,b)
			if not lower.is_empty(): _facet(surface,shade.lightened(.035),c,lower[i],b)
			if rng.randf()<.23:
				var middle=(a+b+c)/3.
				var peak=middle+(b-a).cross(c-a).normalized()*minf(.079,size[size.min_axis_index()]*.085)
				var edge=[middle.lerp(a,.33),middle.lerp(c,.47),middle.lerp(b,.39)]
				var stone=Color("c4a381") if i%2 else Color("71503e")
				for j in 3: _facet(surface,stone.darkened(j*.105),edge[j-1],edge[j],peak)
		lower=ring
	for i in sides:
		_facet(surface,Color("764524").darkened(rng.randf()*.18),lower[i-1],lower[i],top)
	if not _soil:
		_soil=StandardMaterial3D.new()
		_soil.vertex_color_use_as_albedo=true
	var lump=MeshInstance3D.new()
	surface.generate_normals()
	lump.mesh=surface.commit()
	lump.material_override=_soil
	parent.add_child(lump)

static func _splinters(kind:String):
	if not _chips.has(kind):
		var shape=PrismMesh.new()
		shape.size=CHIPS[kind][0]
		shape.material=StandardMaterial3D.new()
		shape.material.albedo_color=CHIPS[kind][1]
		shape.material.vertex_color_use_as_albedo=true
		_chips[kind]=shape
	var bits=CPUParticles3D.new()
	bits.mesh=_chips[kind]
	bits.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bits.emission_shape=CPUParticles3D.EMISSION_SHAPE_BOX
	bits.scale_amount_min=.36
	bits.scale_amount_max=1.22
	bits.particle_flag_align_y=true
	bits.particle_flag_rotate_y=true
	bits.angle_max=360
	bits.angular_velocity_min=-610
	bits.angular_velocity_max=610
	bits.color_initial_ramp=Gradient.new()
	bits.color_initial_ramp.colors=PackedColorArray([Color(.38,.34,.29),Color.WHITE])
	return bits

static func burst(arena:Node3D,at:Vector3,kind:String,size:float):
	var bits=_splinters(kind)
	bits.one_shot=true
	bits.amount=ceili(5+3*size)
	bits.explosiveness=.91
	bits.lifetime=1.3 if kind=="leaf" else .85
	bits.gravity=Vector3.DOWN*(3. if kind=="leaf" else 12.)
	bits.emission_box_extents=Vector3.ONE*size*.18
	bits.spread=76.
	bits.direction=Vector3.UP
	bits.initial_velocity_min=.9
	bits.initial_velocity_max=3.+size*.55
	bits.position=at
	bits.finished.connect(bits.queue_free)
	arena.add_child(bits)
	if kind=="leaf": return
	if not _dust:
		_dust=ParticleProcessMaterial.new()
		_dust.direction=Vector3.UP
		_dust.spread=85.
		_dust.emission_shape=ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		_dust.emission_sphere_radius=.46
		_dust.gravity=Vector3.UP*.32
		_dust.initial_velocity_min=.35
		_dust.initial_velocity_max=1.15
		_dust.scale_min=.7
		_dust.scale_max=1.45
		_dust.color_ramp=GradientTexture1D.new()
		_dust.color_ramp.gradient=Gradient.new()
		_dust.color_ramp.gradient.colors=PackedColorArray([Color("bc956d"),Color("efd3a200")])
		var mist=GradientTexture2D.new()
		mist.fill=GradientTexture2D.FILL_RADIAL
		mist.fill_from=Vector2(.5,.5)
		mist.fill_to=Vector2(.5,1.)
		mist.gradient=Gradient.new()
		mist.gradient.colors=PackedColorArray([Color("ffffff96"),Color("ffffff00")])
		_puff=QuadMesh.new()
		_puff.size=Vector2.ONE*1.52
		_puff.material=StandardMaterial3D.new()
		_puff.material.albedo_texture=mist
		_puff.material.billboard_mode=BaseMaterial3D.BILLBOARD_ENABLED
		_puff.material.billboard_keep_scale=true
		_puff.material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
		_puff.material.vertex_color_use_as_albedo=true
		_puff.material.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	var cloud=GPUParticles3D.new()
	cloud.process_material=_dust
	cloud.draw_pass_1=_puff
	cloud.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	cloud.one_shot=true
	cloud.amount=7
	cloud.lifetime=.68
	cloud.explosiveness=.79
	cloud.local_coords=true
	cloud.scale=Vector3.ONE*clampf(size*.45,.45,1.3)
	bits.add_child(cloud)

# Terrain layers alternate floor / ceiling. Follow a continuous section of roof
# so warning lines can't run across an opening or jump to an upper storey.
static func _roof(terrain,at:Vector3):
	var layers=terrain.layers_at(at.x,at.z)
	for i in range(1,layers.size()-1,2):
		if layers[i]-.01<=at.y and at.y<=layers[i+1]+.01:
			return Vector2(layers[i],layers[i+1])
	return Vector2.INF

static func warning(arena:Node3D,at:Vector3,seconds:float):
	var heights=_roof(arena.terrain,at)
	if not heights.is_finite(): return
	var cracks=MultiMeshInstance3D.new()
	cracks.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mm=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.mesh=BoxMesh.new()
	mm.mesh.material=arena.material(Color("391e15"))
	mm.instance_count=2*(5*6+3*4)
	var rng=RandomNumberGenerator.new()
	rng.seed=hash(at)
	var tips=[]
	var angles=[]
	for i in 5:
		tips.append(Vector3(at.x,(heights.x+heights.y)*.5,at.z))
		angles.append(i*TAU/5.+rng.randf_range(-.42,.42))
	var count=0
	for step in 6:
		if step==2:
			for i in [0,2,4]:
				tips.append(tips[i])
				angles.append(angles[i]+rng.randf_range(.85,1.3)*(-1 if i==2 else 1))
		for i in tips.size():
			var a=tips[i]
			if not a.is_finite(): continue
			var angle=angles[i]+rng.randf_range(-.6,.6)
			var b=a+Vector3(cos(angle),0,sin(angle))*rng.randf_range(.24,.45)
			var e=_roof(arena.terrain,b)
			if not e.is_finite():
				tips[i]=Vector3.INF
				continue
			var h=_roof(arena.terrain,a)
			for j in 2:
				var d=Vector3(b.x-a.x,e[j]-h[j],b.z-a.z)
				var width=(.017+.023*(5-step))*(1. if i<5 else .61)
				var basis=Basis.looking_at(d)*Basis.from_scale(Vector3(width,.06,d.length()+.07))
				var center=Vector3(a.x,h[j]+(.02 if j else -.02),a.z)+d*.5
				mm.set_instance_transform(count,Transform3D(basis,center))
				count+=1
			b.y=(e.x+e.y)*.5
			tips[i]=b
	mm.visible_instance_count=0
	cracks.multimesh=mm
	arena.add_child(cracks)
	var grit=_splinters("earth")
	grit.position=Vector3(at.x,heights.x-.08,at.z)
	grit.amount=22
	grit.emission_box_extents=Vector3(.9,.08,.9)
	grit.direction=Vector3.DOWN
	grit.scale_amount_max=.66
	grit.lifetime=.77
	cracks.add_child(grit)
	var t=cracks.create_tween()
	t.tween_property(mm,"visible_instance_count",count,seconds*.72)
	t.tween_property(mm.mesh.material,"albedo_color",Color("d6682a"),seconds*.28)
	t.tween_callback(cracks.queue_free)
	if not _creak: _creak=_synth()
	var sound=AudioStreamPlayer3D.new()
	sound.bus="Effects"
	sound.stream=_creak
	sound.position=at
	sound.unit_size=18.
	sound.max_db=-14.
	sound.pitch_scale=rng.randf_range(.9,1.1)
	cracks.add_child(sound)
	sound.play()
	return cracks

# Filtered rumble with individual sharp, resonating grains of gravel.
static func _synth():
	var rng=RandomNumberGenerator.new()
	rng.seed=81733
	var raw=PackedByteArray()
	raw.resize(32000)
	var low=0.
	var snap=0.
	var phase=0.
	var pitch=0.
	for i in 16000:
		var noise=rng.randf_range(-1.,1.)
		low=lerpf(low,noise,.055)
		if rng.randf()<.003:
			snap=rng.randf_range(.22,1.)
			pitch=rng.randf_range(.048,.29)
		snap*=.994
		phase+=pitch
		var level=minf(1.,minf(i*.002,(16000-i)*.0004))
		var sample=low*(1.4+snap)+snap*(noise*.31+sin(phase)*.24)
		raw.encode_s16(i*2,roundi(clampf(level*sample,-1.,1.)*32000))
	var clip=AudioStreamWAV.new()
	clip.format=AudioStreamWAV.FORMAT_16_BITS
	clip.mix_rate=16000
	clip.data=raw
	return clip
