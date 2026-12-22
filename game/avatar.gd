extends Node3D

const CLOTH = ["20aea1","ef5738","8e5be0","ffb72a"]
const HAIR = ["773627","342039","ffc561","cd5330"]
const TOOLS = ["Kirsche","Spaten","Spaten","Hammer","Hammer","Hammer","Hammer","Kern"]
const Fair=preload("res://fair.gd")
const WAIST=.69
const HIP=.662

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

# The GLBs are assembled in a common rest pose, with translation-only pivots.
static func _attach(part,pivot):
	part.owner=null
	part.reparent(pivot,false)
	part.position-=pivot.position

static func _gear(arena):
	var gear=arena.model("ernte")
	gear.name="Werkzeug"
	var flash=gear.get_node("Funke")
	flash.hide()
	var light=StandardMaterial3D.new()
	light.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	light.vertex_color_use_as_albedo=true
	flash.material_override=light
	flash.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var right=gear.get_node("HandR")
	for tool in gear.get_children():
		if tool.name in TOOLS or tool.name in Fair.ITEMS:
			tool.hide()
			_attach(tool,right)
			for barrel in tool.get_children(): barrel.set_meta("rest",barrel.position)
	return gear

static func create(arena,id,index,display_name):
	var art=arena.model("spieler")
	art.name="Spieler%s"%id
	var color=(index+floori(index/4.))%4
	_tint(art.get_node("Schuerze"),CLOTH[color])
	_tint(art.get_node("Zopf"),HAIR[color])
	for i in 4: art.get_node("Hut%d"%i).visible=i==index%4
	var torso=Node3D.new()
	torso.name="Oberkoerper"
	torso.position.y=WAIST
	art.add_child(torso)
	for part in art.get_children():
		if part!=torso and part.name!="Hose": _attach(part,torso)
	var gear=_gear(arena)
	gear.rotation.y=PI
	gear.position.y=1.124-torso.position.y
	torso.add_child(gear)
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
	dress(art,Vector3i.ZERO,index)
	return art

static func dress(art,worn,index):
	var torso=art.get_node("Oberkoerper")
	for i in 4: torso.get_node("Hut%d"%i).visible=worn.x==0 and i==index%4
	for i in 4: torso.get_node(Fair.ITEMS[i]).visible=worn[i/2]==i+1
	torso.get_node("Schuerze").visible=worn.y==0
	_weapon(torso.get_node("Werkzeug"),worn.z)

static func _weapon(gear,weapon):
	gear.set_meta("weapon",weapon)
	gear.set_meta("slot",-1)

# Every gun has two independent moving parts. Each pivot is the exit point
# of its own barrel, so changing a model also moves the spark and tracer.
static func fire(p,egg:bool):
	# A map click may aim and shoot in the same tick, before the next render.
	var gear=p.art.get_node("Oberkoerper/Werkzeug")
	if not p.art.visible and p.art.has_meta("hands"):
		gear=p.art.get_meta("hands")
	else:
		p.art.rotation.y=p.yaw+PI
	if gear.get_meta("weapon",0)!=p.worn.z: _weapon(gear,p.worn.z)
	if gear.get_meta("slot",-1)!=0: _select(gear,0)
	var gun=gear.get_meta("gun")
	var barrel=gun.get_node(String(gun.name)+("Ei" if egg else "Lauf"))
	if gear.has_meta("barrel"): _reset_fire(gear)
	gear.set_meta("barrel",barrel)
	gear.set_meta("egg",egg)
	gear.set_meta("kick",1.)
	return p.body.get_parent().to_local(barrel.global_position)

static func _reset_fire(gear):
	if gear.has_meta("barrel"):
		var barrel=gear.get_meta("barrel")
		barrel.position=barrel.get_meta("rest")
		gear.remove_meta("barrel")
	gear.set_meta("kick",0.)
	gear.get_node("Funke").hide()

static func _select(gear,slot):
	_reset_fire(gear)
	gear.set_meta("slot",slot)
	gear.set_meta("stroke",0.)
	var weapon=gear.get_meta("weapon",0)
	var selected=Fair.ITEMS[weapon-1] if slot==0 and weapon else TOOLS[slot]
	for tool in gear.get_node("HandR").get_children():
		tool.visible=tool.name==selected
		if tool.visible and slot==0: gear.set_meta("gun",tool)

static func _fire_pose(gear,dt,kick):
	var flash=gear.get_node("Funke")
	var egg=gear.get_meta("egg",false)
	var barrel=gear.get_meta("barrel")
	if barrel.name=="MinigunLauf": barrel.rotate_z(dt*kick*24.)
	barrel.position=barrel.get_meta("rest")+Vector3.BACK*kick*(.098 if egg else .056)
	flash.visible=kick>(.66 if egg else .51)
	if flash.visible:
		flash.transform=gear.get_node("HandR").transform*barrel.get_parent().transform*barrel.transform
		flash.scale*=kick*(1.39 if egg else 1.)
		flash.material_override.albedo_color=Color(1.7,1.3,1.) if not egg else Color(.8,2.,2.8)
	if kick==0.: gear.remove_meta("barrel")
	gear.set_meta("kick",move_toward(kick,0.,dt*(5. if egg else 13.)))

static func _pose(gear,dt,slot,shooting,stride,paddle,first_person=false):
	if gear.get_meta("slot",-1)!=slot: _select(gear,slot)
	var right=gear.get_node("HandR")
	var stroke=move_toward(gear.get_meta("stroke",0.),1. if shooting else 0.,dt*(12. if shooting else 7.))
	gear.set_meta("stroke",stroke)
	var reach=.28 if first_person else 1.
	# The gear faces -Z, so HandR is on the same side as BeinL after its half turn.
	gear.get_node("HandL").rotation.x=reach*(-stride*.65+paddle+stroke*.16)
	var swing=stride*.42-paddle*.24
	if slot==0:
		var kick=gear.get_meta("kick")
		var lift=.43 if gear.get_meta("egg",false) else .16
		right.rotation=Vector3(reach*(swing*.28+lift*kick),0.,kick*.045)
		if gear.has_meta("barrel"): _fire_pose(gear,dt,kick)
		return
	if slot==7:
		swing+=.84*stroke
		right.get_node(TOOLS[slot]).visible=stroke==0.
	else:
		# Lift before chopping down. Turn the shovel up to toss soil back.
		swing+=.24*sin(stroke*PI)+(.66 if slot==2 else -.65)*stroke*stroke
	right.rotation=Vector3(reach*swing,reach*.23*stroke if slot<7 else 0.,0.)

static func animate(p,dt,age):
	var art=p.art
	var at=p.body.position
	# Smooth the difference between physics ticks and network interpolation.
	var previous=art.get_meta("previous",at)
	var step=previous.lerp(at,minf(dt*14.,1.))-previous
	art.set_meta("previous",previous+step)
	var velocity=step.rotated(Vector3.UP,-art.rotation.y)/maxf(dt,.001)
	var travel=Vector2(velocity.x,velocity.z).limit_length(7.5)
	var phase=art.get_meta("phase",0.)+travel.length()*dt*1.94
	art.set_meta("phase",phase)
	var swim=art.rotation.x/1.1
	var jump=clampf(absf(velocity.y)*.18,0.,1.)*(1.-swim)
	var ground=1.-swim-jump
	var stride=sin(phase)*ground
	var stroke=age*6.+p.index
	var kick=travel.y*.092*stride+.46*jump+.36*sin(stroke*2.)*swim
	var spread=travel.x*.067*stride
	var left=art.get_node("Hose/BeinL")
	var right=art.get_node("Hose/BeinR")
	left.rotation=Vector3(kick,0.,-spread)
	right.rotation=Vector3(-kick,0.,spread)
	var lift=cos(phase)*travel.length()*.011*ground
	left.position.y=HIP+maxf(0.,-lift)
	right.position.y=HIP+maxf(0.,lift)
	if not art.visible: return
	var sway=stride*travel.length()/7.5
	var torso=art.get_node("Oberkoerper")
	torso.position.y=WAIST+.016*sin(age*3.+p.index)+.55*absf(lift)
	torso.rotation=Vector3(travel.y*.021*(1.-swim),stride*travel.y*.021,swim*.16*sin(stroke)-sway*.09)
	_pose(torso.get_node("Werkzeug"),dt,p.slot,p.shooting,kick,swim*(.57+.65*sin(stroke)))
	art.get_node("Name").global_position=p.body.global_position+Vector3.UP*(.83 if p.down>0 else 2.27)

func setup(arena,p):
	player=p
	roster=arena.roster
	hands=_gear(arena)
	p.art.set_meta("hands",hands)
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
	if overhead!=on_map:
		_reset_fire(hands if overhead else player.art.get_node("Oberkoerper/Werkzeug"))
	_names(overhead)
	visible=not overhead and player.down<=0
	if not visible: return
	clock+=dt
	# In first person the camera sits forward of the hips.
	boots.visible=player.art.rotation.x<.3
	boots.global_transform=player.art.global_transform.translated_local(Vector3(0,0,-.8))
	for side in ["BeinL","BeinR"]:
		var leg=player.art.get_node("Hose/"+side)
		var boot=boots.get_node(side)
		boot.position.y=leg.position.y
		boot.rotation=Vector3(-.44+leg.rotation.x*.65,0.,leg.rotation.z*.65)
	var stride=boots.get_node("BeinL").rotation.x+.44
	var sway=boots.get_node("BeinL").rotation.z
	var paddle=player.art.rotation.x*(.52+.59*sin(clock*6.))
	if hands.get_meta("weapon",0)!=player.worn.z: _weapon(hands,player.worn.z)
	_pose(hands,dt,slot,shooting,stride,paddle,true)
	var bob=sin(clock*2.7)*.0018+absf(stride)*.009
	var kick=hands.get_meta("kick")*.011 if slot==0 else 0.
	hands.position=Vector3(.049+stride*.012+sway*.016,bob-.066,kick-.086)
	if slot==0: hands.position+=Vector3(.006,-.028,-.021)
	hands.rotation.y=.157 if slot==0 else 0.
	hands.rotation.z=stride*.063+sway*.09
