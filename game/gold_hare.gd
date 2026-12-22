extends RefCounted
## Small, camera-facing glints that remain visible above tall meadow grass.

static func decorate(body):
	var star=ImmediateMesh.new()
	var light=StandardMaterial3D.new()
	light.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	light.billboard_mode=BaseMaterial3D.BILLBOARD_ENABLED
	light.billboard_keep_scale=true
	light.vertex_color_use_as_albedo=true
	light.cull_mode=BaseMaterial3D.CULL_DISABLED
	star.surface_begin(Mesh.PRIMITIVE_TRIANGLES,light)
	for i in 8:
		star.surface_set_color(Color(1.7,1.5,.75))
		star.surface_add_vertex(Vector3.ZERO)
		star.surface_set_color(Color(1.4,.74,.07))
		for j in [i,i+1]:
			var r=.21 if j%2 else (.72 if j%4==0 else 1.)
			star.surface_add_vertex(Vector3(cos(j*PI*.25),sin(j*PI*.25),0)*r)
	star.surface_end()
	for i in 7:
		var glint=MeshInstance3D.new()
		glint.mesh=star
		glint.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		body.add_child(glint)

static func shimmer(body,time):
	for i in 7:
		var glint=body.get_child(i+1)
		var t=fmod(time*.98+i*.571,1.)
		var angle=time*1.65+i*TAU/7.
		glint.position=Vector3(.66*cos(angle),.28+t*1.32,.66*sin(angle))
		glint.scale=Vector3.ONE*(.002+.13*pow(sin(t*PI),4))

static func reward(arena,at,bonus):
	var label=Label3D.new()
	label.billboard=BaseMaterial3D.BILLBOARD_ENABLED
	label.fixed_size=true
	label.pixel_size=.00135
	label.font_size=38
	label.outline_size=10
	label.outline_modulate=Color("4e251c")
	label.modulate=Color("ffdf54")
	label.text=arena.tr("Goldhase  +%d Marken")%bonus
	label.position=at+Vector3.UP*.65
	label.no_depth_test=true
	arena.add_child(label)
	var tween=label.create_tween()
	tween.tween_property(label,"position:y",at.y+1.6,1.55).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.parallel().tween_property(label,"modulate:a",0.,.55).set_delay(1.)
	tween.parallel().tween_property(label,"outline_modulate:a",0.,.55).set_delay(1.)
	tween.tween_callback(label.queue_free)
	arena.sound.emit("glocke")
