extends Node3D

const CLOTH = ["20aea1","ef5738","8e5be0","ffb72a"]
const HAIR = ["773627","342039","ffc561","cd5330"]
const TOOLS = ["Pfluecker","Spaten","Spaten","Hammer","Hammer","Hammer","Hammer","Kern","Presse","Ei"]

var player
var roster
var on_map=false
var hands
var boots
var clock=0.

static func _tint(mesh,color):
	var cloth=StandardMaterial3D.new()
	cloth.vertex_color_use_as_albedo=true
	cloth.albedo_color=Color(color)
	mesh.material_override=cloth

static func _gear(arena):
	var gear=arena.model("ernte")
	gear.name="Werkzeug"
	var egg=arena.model("bowlingei")
	egg.name="Ei"
	egg.scale=Vector3.ONE*.351
	egg.position=Vector3(.357,-.088,-.494)
	gear.add_child(egg)
	for tool in TOOLS: gear.get_node(tool).hide()
	return gear

static func create(arena,id,index,display_name):
	var art=arena.model("spieler")
	art.name="Spieler%s"%id
	var color=(index+floori(index/4.))%4
	_tint(art.get_node("Schuerze"),CLOTH[color])
	_tint(art.get_node("Zopf"),HAIR[color])
	for i in 4: art.get_node("Hut%d"%i).visible=i==index%4
	var gear=_gear(arena)
	gear.rotation.y=PI
	gear.position.y=1.124
	art.add_child(gear)
	var label=Label3D.new()
	label.name="Name"
	label.text=display_name
	label.billboard=BaseMaterial3D.BILLBOARD_ENABLED
	label.fixed_size=true
	label.pixel_size=.00115
	label.font_size=32
	label.outline_size=9
	label.outline_modulate=Color("2e1832")
	label.modulate=Color("fff4d6")
	label.position.y=2.27
	art.add_child(label)
	return art

static func _pose(gear,dt,slot,shooting,stride):
	if gear.get_meta("tool","")!=TOOLS[slot]:
		gear.set_meta("tool",TOOLS[slot])
		for tool in TOOLS: gear.get_node(tool).visible=tool==TOOLS[slot]
	gear.get_node("HandL").rotation.x=stride*.42
	var right=gear.get_node("HandR")
	var roll=slot==9 and shooting
	right.rotation.x=move_toward(right.rotation.x,.46 if roll else 0.,dt*5.)
	if slot==9: gear.get_node("Ei").visible=not roll and right.rotation.x==0.
	if slot==8:
		gear.get_node("Presse/Wirbel").rotate_z(dt*(17. if shooting else .87))

static func animate(p,dt,age):
	var art=p.art
	var at=p.body.position
	# Smooth the difference between physics ticks and network interpolation.
	var previous=art.get_meta("previous",at)
	art.set_meta("previous",previous.lerp(at,minf(dt*14.,1.)))
	var delta=at-previous
	var speed=clampf(Vector2(delta.x,delta.z).length()*3.5,0.,1.)
	var stride=sin(age*12.+p.home.z)*.61*speed
	art.get_node("Hose/BeinL").rotation.x=stride
	art.get_node("Hose/BeinR").rotation.x=-stride
	if not art.visible: return
	var gear=art.get_node("Werkzeug")
	gear.rotation.x=.034*absf(stride)
	_pose(gear,dt,p.slot,p.shooting,stride)
	art.get_node("Name").global_position=p.body.global_position+Vector3.UP*(.83 if p.down>0 else 2.27)

func setup(arena,p):
	player=p
	roster=arena.roster
	hands=_gear(arena)
	add_child(hands)
	hands.scale=Vector3.ONE*.245
	hands.get_node("HandL").position.x-=.4
	boots=p.art.get_node("Hose").duplicate()
	boots.mesh=null
	add_child(boots)
	boots.top_level=true
	for part in find_children("*","MeshInstance3D",true,false):
		part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func _names(overhead):
	var camera=get_parent()
	var pointer=get_viewport().get_mouse_position()
	var height=get_viewport().get_visible_rect().size.y
	var pixels=height*.5/tan(deg_to_rad(camera.fov*.5))
	var focused=player.art
	var nearest=INF
	var occupied=[]
	for p in roster.values():
		var label=p.art.get_node("Name")
		if overhead!=on_map:
			label.pixel_size=.00074 if overhead else .00115
			label.offset.y=53. if overhead else 0.
		# On the map show just the player under the cursor or the local player.
		if overhead:
			var at=p.body.global_position+Vector3.UP
			var distance=camera.unproject_position(at).distance_to(pointer)
			var radius=height*.8/camera.global_position.distance_to(at)
			if distance<nearest and distance<maxf(14.,radius):
				nearest=distance
				focused=p.art
			label.hide()
			continue
		if p.art==player.art or camera.is_position_behind(label.global_position): continue
		var size=Vector2(label.get_aabb().size.x,label.font_size*label.pixel_size)*pixels+Vector2(7,4)
		var rect=Rect2(camera.unproject_position(label.global_position)-size*.5,size)
		var clear=true
		for used in occupied:
			if used.intersects(rect):
				clear=false
				break
		label.visible=clear
		if clear: occupied.append(rect)
	if overhead: focused.get_node("Name").show()
	on_map=overhead

func update(dt,slot,overhead,shooting):
	_names(overhead)
	visible=not overhead and player.down<=0
	if not visible: return
	clock+=dt
	# In first person the camera sits forward of the hips.
	boots.visible=player.art.rotation.x<.3
	boots.global_transform=player.art.global_transform.translated_local(Vector3(0,0,-.8))
	for side in ["BeinL","BeinR"]:
		boots.get_node(side).rotation.x=-.44+player.art.get_node("Hose/"+side).rotation.x*.65
	var stride=player.art.get_node("Hose/BeinL").rotation.x
	_pose(hands,dt,slot,shooting,stride*.25)
	var bob=sin(clock*2.7)*.0018+absf(stride)*.004
	var kick=sin(clock*67.)*.003 if slot==8 and shooting else 0.
	hands.position=Vector3(.049+stride*.005,bob-.066,kick-.086)
	hands.rotation.z=stride*.024
