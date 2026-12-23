extends RefCounted
## Small stars that remain visible above tall meadow grass.

const STAR=preload("res://models/funkel.glb")
static var glow

static func star():
	var glint=STAR.instantiate().get_child(0)
	glint.owner=null
	var root=glint.get_parent()
	root.remove_child(glint)
	root.free()
	if glow==null:
		glow=glint.mesh.surface_get_material(0).duplicate()
		glow.set_shader_parameter("tint",Color(1.35,1.2,1.))
	glint.material_override=glow
	glint.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return glint

static func decorate(body):
	for i in 7: body.add_child(star())

static func shimmer(body,time):
	for i in 7:
		var glint=body.get_child(i+1)
		var t=fmod(time*.98+i*.571,1.)
		var angle=time*1.65+i*TAU/7.
		glint.position=Vector3(.66*cos(angle),.28+t*1.32,.66*sin(angle))
		glint.scale=Vector3.ONE*(.002+.12*pow(sin(t*PI),4))
		glint.rotation.y=angle*1.5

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
	arena.sound.emit("treffer")
