extends Node3D

const CLOTH = ["20aea1","ef5738","8e5be0","ffb72a"]
const HAIR = ["773627","342039","ffc561","cd5330"]
const TOOLS = ["Kirsche","Spaten","Spaten","Hammer","Hammer","Hammer","Hammer","Kern"]
const Fair=preload("res://fair.gd")
const WAIST=.69
const HIP=.662
const STROKE=.32
const DRAW=.24
# One tool stroke: time, lift of the arm, reach forward. Wind up, strike, bounce, settle.
const DIG=[Vector3.ZERO,Vector3(.2,.42,-.35),Vector3(.45,-.78,1.),Vector3(.66,-.3,.5),Vector3(1.,0.,0.)]
const FILL=[Vector3.ZERO,Vector3(.22,-.5,.35),Vector3(.5,.86,1.),Vector3(.72,.48,.3),Vector3(1.,0.,0.)]
const CHOP=[Vector3.ZERO,Vector3(.28,.8,-.5),Vector3(.47,-.72,1.),Vector3(.6,-.46,.75),Vector3(.7,-.58,.8),Vector3(1.,0.,0.)]
const THROW=[Vector3.ZERO,Vector3(.25,-.5,-.6),Vector3(.5,1.15,1.),Vector3(.7,.8,.5),Vector3(1.,0.,0.)]
const STROKES=[DIG,FILL,CHOP,CHOP,CHOP,CHOP,THROW]

var player
var roster
var on_map=false
var hands
var boots
var clock=0.
var gaze=Vector3.ZERO
var sway=Vector3.ZERO
var support=0.

## Everything that moves on one figure, looked up once.
class Motion:
	var torso
	var hips
	var gear
	var head
	var eyes
	var lids
	var left
	var right
	var shins=[]
	var loose=[]
	var wings
	var hats=[]
	var eyes_at
	var hat_at
	var phase=0.
	var at=Vector3.INF
	var yaw=0.
	var hang=Vector3.ZERO
	var hang_speed=Vector3.ZERO
	var sink=0.
	var sink_speed=0.
	var bank=0.
	var idle=0.
	var glance=Vector2.ZERO
	var air=0.
	var fall=0.
	var face=Vector3.ZERO

	func _init(art):
		torso=art.get_node("Oberkoerper")
		hips=art.get_node("Hose")
		gear=torso.get_node("Werkzeug")
		head=torso.get_node("Kopf")
		eyes=head.get_node("Blick")
		eyes_at=eyes.position
		lids=head.get_node("Lider")
		left=hips.get_node("BeinL")
		right=hips.get_node("BeinR")
		shins=[left.get_node("StiefelL"),right.get_node("StiefelR")]
		# Node, how far it trails, how far it may swing into the body.
		loose=[[head.get_node("Zoepfe"),1.,.12],[torso.get_node("Koerper/Halstuch"),1.5,.0],[torso.get_node("Umhang/UmhangTuch"),1.1,.02]]
		wings=torso.get_node("Biene/BieneFluegel")
		for hat in head.get_children():
			if hat.name.begins_with("Hut") or hat.name in Fair.ITEMS: hats.append(hat)
		hat_at=hats[0].position

static var dyes={}

# Dyed parts keep their weave. All figures of one colour share the material.
static func _tint(mesh,color):
	var own=mesh.mesh.surface_get_material(0)
	var key=own.resource_path+color
	if not dyes.has(key):
		dyes[key]=own.duplicate()
		dyes[key].set_shader_parameter("tint",Color(color))
	mesh.material_override=dyes[key]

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
	var torso=Node3D.new()
	torso.name="Oberkoerper"
	torso.position.y=WAIST
	art.add_child(torso)
	for part in art.get_children():
		if part!=torso and part.name!="Hose": _attach(part,torso)
	var head=torso.get_node("Koerper/Kopf")
	head.owner=null
	head.reparent(torso,false)
	head.position.y-=WAIST
	_tint(head.get_node("Zopf"),HAIR[color])
	_tint(head.get_node("Zoepfe"),HAIR[color])
	for part in [head.get_node("Blick"),head.get_node("Lider")]:
		part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	head.get_node("Lider").hide()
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
	art.set_meta("motion",Motion.new(art))
	dress(art,Vector3i.ZERO,index)
	return art

static func dress(art,worn,index):
	var torso=art.get_node("Oberkoerper")
	var head=torso.get_node("Kopf")
	for i in 4: head.get_node("Hut%d"%i).visible=worn.x==0 and i==index%4
	for i in 4: (head if i<2 else torso).get_node(Fair.ITEMS[i]).visible=worn[i/2]==i+1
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
	gear.set_meta("draw",0.)
	if egg: gear.set_meta("reload",0.)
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
	gear.set_meta("stroke",1.)
	gear.set_meta("held",false)
	gear.set_meta("reload",9.)
	gear.set_meta("draw",1.)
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
	gear.set_meta("kick",move_toward(kick,0.,dt*(4. if egg else 9.)))

# Height and reach of a stroke at one moment, eased between its keys.
static func _key(keys,time):
	for i in range(1,keys.size()):
		if time<=keys[i].x:
			var t=smoothstep(keys[i-1].x,keys[i].x,time)
			return Vector2(lerpf(keys[i-1].y,keys[i].y,t),lerpf(keys[i-1].z,keys[i].z,t))
	return Vector2.ZERO

# A jolt back that dips under the rest pose before it settles.
static func recoil(kick):
	return kick*kick*cos((1.-kick)*PI*1.35)

static func _pose(gear,dt,slot,shooting,stride,paddle,first_person=false,raised=0.):
	if gear.get_meta("slot",-1)!=slot: _select(gear,slot)
	var right=gear.get_node("HandR")
	var left=gear.get_node("HandL")
	# A still picture, as in the shop, shows the finished pose.
	var draw=move_toward(gear.get_meta("draw"),0.,dt/DRAW) if dt>0. else 0.
	gear.set_meta("draw",draw)
	var stroke=gear.get_meta("stroke")
	# Every order starts a new stroke, but a wind-up is never cut short.
	if slot>0 and shooting and not gear.get_meta("held") and stroke>.55: stroke=0. if stroke==1. else .08
	gear.set_meta("held",shooting)
	stroke=move_toward(stroke,1.,dt/STROKE)
	gear.set_meta("stroke",stroke)
	var reach=1. if not first_person else {2:.22,7:.1}.get(slot,.42)
	# The gear faces -Z, so HandR is on the same side as BeinL after its half turn.
	var swing=stride*.42-paddle*.24-draw*draw*.9
	left.rotation=Vector3(reach*(-stride*.65+paddle),-.3-.25*absf(paddle),0.)
	if slot==0:
		var kick=gear.get_meta("kick")
		var egg=gear.get_meta("egg",false)
		var lift=.5 if egg else .17
		var jolt=recoil(kick)
		right.rotation=Vector3(raised+reach*(swing*.28+lift*jolt),0.,jolt*(.09 if egg else .03))
		if gear.has_meta("barrel"): _fire_pose(gear,dt,kick)
		# Push the next egg into the tube and pat it once.
		var reload=gear.get_meta("reload")+dt
		gear.set_meta("reload",reload)
		if reload<1.3:
			var push=smoothstep(.4,.65,reload)*(1.-smoothstep(1.05,1.3,reload))
			left.rotation+=Vector3(.12*push+.13*push*sin(reload*22.),-.75*push,0.)
		return
	var move=_key(STROKES[slot-1],stroke)
	if slot==7:
		var pit=right.get_node(TOOLS[slot])
		pit.visible=stroke<.42 or stroke==1.
	right.rotation=Vector3(reach*(swing+move.x),reach*.3*move.y,reach*(.22 if slot<3 else -.1)*move.y)
	if slot<3: left.rotation+=Vector3(reach*move.x*.55,-.35*absf(move.y),0.)

static func animate(p,dt,age):
	var art=p.art
	var m=art.get_meta("motion")
	var at=p.body.position
	# Smooth the difference between physics ticks and network interpolation.
	if m.at==Vector3.INF:
		m.at=at
		m.yaw=art.rotation.y
	var step=m.at.lerp(at,minf(dt*14.,1.))-m.at
	m.at+=step
	var velocity=step.rotated(Vector3.UP,-art.rotation.y)/maxf(dt,.001)
	var travel=Vector2(velocity.x,velocity.z).limit_length(7.5)
	m.phase+=travel.length()*dt*1.94
	var phase=m.phase
	var swim=art.rotation.x/1.1
	var fallen=p.down>0
	# Off the ground only when rising or falling faster than any slope allows.
	if absf(velocity.y)>1.8+travel.length()*.9:
		m.air=move_toward(m.air,1.,dt*9.)
		m.fall=minf(m.fall,velocity.y)
	else: m.air=move_toward(m.air,0.,dt*(2.6 if m.fall==0. else 14.))
	var jump=m.air*(1.-swim)
	var ground=1.-swim-jump
	var stride=sin(phase)*ground
	var stroke=age*6.+p.index
	var pace=travel.length()/7.5
	# Landing presses the figure into its knees, a take-off stretches it.
	if velocity.y>-1.8 and m.fall<0.:
		m.sink_speed+=clampf(-m.fall-1.5,0.,10.)*.24
		m.fall=0.
	var tick=minf(dt,.034)
	m.sink_speed+=(-m.sink*210.-m.sink_speed*17.)*tick
	m.sink=clampf(m.sink+m.sink_speed*tick,-.03,.14)
	if absf(m.sink)+absf(m.sink_speed)<.002: m.sink=0.
	var squat=acos(clampf(1.-maxf(0.,m.sink)/.5,-1.,1.))
	var kick=travel.y*.092*stride+.52*jump+.36*sin(stroke*2.)*swim
	var spread=travel.x*.067*stride
	m.left.rotation=Vector3(kick-squat,0.,-spread)
	m.right.rotation=Vector3(-kick-squat,0.,spread)
	# The knee folds while a foot swings through and gives under a landing.
	var fold=cos(phase)*ground*pace
	m.shins[0].rotation.x=maxf(0.,-fold)*1.35+.12*pace*ground+squat*1.8+jump*1.15+swim*(.22+.2*sin(stroke*2.+1.))
	m.shins[1].rotation.x=maxf(0.,fold)*1.35+.12*pace*ground+squat*1.8+jump*(.95-.75*clampf(-velocity.y*.15,0.,1.))+swim*(.22-.2*sin(stroke*2.+1.))
	var lift=fold*.05
	m.left.position.y=HIP+maxf(0.,-lift)
	m.right.position.y=HIP+maxf(0.,lift)
	if not art.visible: return
	_flutter(m,art,velocity,dt,swim,age)
	var bob=.045*pace*absf(stride)-m.sink
	m.hips.position.y=bob
	m.hips.rotation.y=-stride*travel.y*.012
	var sway=stride*pace
	var breath=sin(age*2.3+p.index)
	var torso=m.torso
	torso.position.y=WAIST+bob+.007*breath
	torso.rotation=Vector3(travel.y*.027*(1.-swim)+m.sink*1.6,stride*travel.y*.026,swim*.16*sin(stroke)-sway*.07-m.bank)
	_pose(m.gear,dt,p.slot,p.shooting,kick,swim*(.57+.65*sin(stroke)),false,swim*.7)
	if p.slot>0:
		# Back, hips and knees work along with every stroke.
		var move=_key(STROKES[p.slot-1],m.gear.get_meta("stroke"))
		var effort=.17 if p.slot!=2 else -.13
		torso.rotation+=Vector3(move.y*effort,(move.x*.16-move.y*.12),0.)
		torso.position.y-=.035*absf(move.y)
		m.hips.position.y-=.035*absf(move.y)
	m.gear.position.y=1.124-WAIST+.005*breath
	var arm=m.gear.get_node("HandL")
	if jump>0.: arm.rotation+=Vector3((.35+.5*clampf(-velocity.y*.12,0.,1.))*jump,.7*jump,0.)
	var busy=fallen or p.shooting or pace>.03 or jump+swim>.05 or m.gear.has_meta("barrel") or m.gear.get_meta("stroke")<1.
	m.idle=0. if busy else m.idle+dt
	_face(m,p,dt,age,swim,fallen)
	if m.idle>4.: _quirk(m,p.index,m.idle-4.)
	if fallen: _knocked_out(m,arm,age+p.index)
	art.get_node("Name").global_position=p.body.global_position+Vector3.UP*(.83 if fallen else 2.27)

# Braids, scarf, cape and hat follow a damped spring behind the body.
static func _flutter(m,art,velocity,dt,swim,age):
	var tick=minf(dt,.034)
	var turn=angle_difference(m.yaw,art.rotation.y)/maxf(dt,.001)
	m.yaw=art.rotation.y
	m.bank=lerpf(m.bank,clampf(turn*velocity.z*.006,-.2,.2),minf(1.,dt*8.))
	var target=Vector3(-velocity.x*.055-clampf(turn*.05,-.3,.3),clampf(-velocity.y*.05,-.1,.32),-velocity.z*.085).limit_length(.75)*(1.-.6*swim)
	m.hang_speed+=((target-m.hang)*95.-m.hang_speed*8.5)*tick
	m.hang+=m.hang_speed*tick
	var lean=(m.torso.rotation.x+m.head.rotation.x)*(1.-swim)
	var gust=.02*sin(age*2.1)+.012*sin(age*5.3)
	for i in 3:
		var part=m.loose[i]
		var body=part[0]
		if not body.is_visible_in_tree(): continue
		var back=minf(m.hang.z*part[1]+lean,part[2])
		body.basis=Basis(Vector3.RIGHT,Vector3(-m.hang.x*part[1]-gust,1.-maxf(0.,m.hang.y),-back+gust*.5),Vector3.BACK)
	if m.wings.is_visible_in_tree():
		var beat=clampf(velocity.length()*.2,.08,1.)
		m.wings.scale=Vector3(1.-.3*beat*(.5+.5*sin(age*46.)),1.,1.+beat*sin(age*46.))
	for hat in m.hats:
		if not hat.visible: continue
		hat.position=m.hat_at+Vector3.UP*clampf(m.hang.y*.22+m.sink*.35,-.004,.075)
		hat.rotation=Vector3(clampf(-m.hang_speed.z*.02,-.09,.09),0.,clampf(m.hang.x*.16,-.1,.1))

# The eyes jump to something new and the head follows. Blinks come at uneven intervals.
static func _face(m,p,dt,age,swim,fallen):
	var beat=floorf(age*.62+p.index*.37)
	var want=Vector2(sin(beat*12.99+p.index),sin(beat*78.2+p.index*3.)*.6)
	if m.idle<1.: want*=.25
	m.glance=m.glance.lerp(want,minf(1.,dt*16.))
	m.eyes.position=m.eyes_at+Vector3(m.glance.x*.0125,m.glance.y*.009,0.)
	var follow=minf(1.,dt*4.)
	m.face=m.face.lerp(Vector3(-m.glance.y*.1-m.torso.rotation.x*.7-swim*.62,m.glance.x*(.3 if m.idle>1. else .1),
		-m.torso.rotation.z*.6+(.05*sin(beat*3.7) if m.idle>1. else 0.)),follow)
	m.head.rotation=m.face-Vector3.UP*m.torso.rotation.y*.5
	var time=fposmod(age+p.index*1.37,3.3+.7*sin(beat*5.1))
	var lid=sin(clampf(time/.17,0.,1.)*PI)
	if int(beat)%3==0: lid=maxf(lid,sin(clampf((time-.24)/.15,0.,1.)*PI))
	_blink(m,1. if fallen else lid)

static func _blink(m,amount):
	m.lids.visible=amount>.08
	m.eyes.visible=amount<.85  # Their highlights stand out further than the lids.
	if m.lids.visible: m.lids.scale.y=amount

# Every few seconds a waiting figure finds something to do.
static func _quirk(m,index,time):
	var turn=floori(time/7.)
	var t=time-turn*7.
	if t>3.2: return
	var w=smoothstep(0.,.45,t)*(1.-smoothstep(2.6,3.2,t))
	var left=m.gear.get_node("HandL")
	var right=m.gear.get_node("HandR")
	match (index+turn)%4:
		0: # Set the hat straight.
			left.rotation=left.rotation.lerp(Vector3(1.95+.05*sin(t*13.),-.18,0.),w)
			m.head.rotation.x+=w*.12
			for hat in m.hats: hat.rotation.z+=w*.09*sin(t*6.5)
		1: # Tap a boot and admire the tool.
			m.left.rotation.x=-w*.16
			m.shins[0].rotation.x=w*(.16-.24*maxf(0.,sin(t*11.)))
			m.head.rotation+=Vector3(.16,.42,-.1)*w*Vector3(1.,-1.,1.)
			m.eyes.position.x=lerpf(m.eyes.position.x,m.eyes_at.x-.012,w)
			right.rotation=Vector3(.12*w,.2*w*sin(t*2.6),.22*w*sin(t*2.6))
		2: # A long stretch and a yawn.
			var reach=w*smoothstep(.3,1.3,t)
			left.rotation=left.rotation.lerp(Vector3(2.35,.35,0.),reach)
			right.rotation=Vector3(.75*reach,-.25*reach,0.)
			m.torso.rotation.x-=.14*reach
			m.torso.position.y+=.025*reach
			m.head.rotation.x-=.24*reach
			if reach>.55: _blink(m,1.)
		3: # Rock on both heels and hum.
			m.torso.rotation.z+=w*.075*sin(t*5.)
			m.head.rotation.z+=w*.16*sin(t*5.-.6)
			m.torso.position.y+=w*.012*absf(sin(t*5.))
			left.rotation.x+=w*.2*sin(t*5.-.4)

# Lying on one side: limp legs, and an arm that waves for help now and then.
static func _knocked_out(m,arm,age):
	var call_=smoothstep(.2,.9,sin(age*1.1))
	m.left.rotation.x=-.5+.05*sin(age*1.6)
	m.right.rotation.x=-.12
	m.shins[0].rotation.x=.95
	m.shins[1].rotation.x=.4
	m.torso.rotation.x=.16+.02*sin(age*1.6)
	m.head.rotation=Vector3(.1-.2*call_,0.,-.25*call_)
	arm.rotation=Vector3(.3+1.5*call_,.5-.35*sin(age*9.)*call_,0.)
	if call_>.5: _blink(m,.45)
	for hat in m.hats:  # Pushed off the ear it lies on.
		hat.position=m.hat_at+Vector3(.09,.07,0.)
		hat.rotation.z=-.42

func setup(arena,p):
	player=p
	roster=arena.roster
	hands=_gear(arena)
	p.art.set_meta("hands",hands)
	add_child(hands)
	hands.scale=Vector3.ONE*.245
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
	var motion=player.art.get_meta("motion")
	# In first person the camera sits forward of the hips.
	boots.visible=player.art.rotation.x<.3
	boots.global_transform=player.art.global_transform.translated_local(Vector3(0,0,-.8))
	for i in 2:
		var side=["BeinL","BeinR"][i]
		var leg=player.art.get_node("Hose/"+side)
		var boot=boots.get_node(side)
		boot.position.y=leg.position.y
		boot.rotation=Vector3(-.44+leg.rotation.x*.65,0.,leg.rotation.z*.65)
		boot.get_child(0).rotation.x=motion.shins[i].rotation.x*.5
	var stride=boots.get_node("BeinL").rotation.x+.44
	var side_step=boots.get_node("BeinL").rotation.z
	var paddle=player.art.rotation.x*(.52+.59*sin(clock*6.))
	if hands.get_meta("weapon",0)!=player.worn.z: _weapon(hands,player.worn.z)
	_pose(hands,dt,slot,shooting,stride,paddle,true)
	# The hands arrive a moment after the eyes.
	var facing=global_basis.get_euler()
	var turn=Vector3(angle_difference(gaze.x,facing.x),angle_difference(gaze.y,facing.y),0.)/maxf(dt,.001)
	gaze=facing
	sway=sway.lerp((turn*.011).limit_length(.045),minf(1.,dt*11.))
	var bob=sin(clock*2.3)*.0022+absf(stride)*.011
	var place=Vector3(.049+stride*.014+side_step*.016+sway.y,bob-.066-sway.x*.8-motion.sink*.45,-.086)
	var tilt=Vector3(sway.x*.9,-sway.y*1.6,stride*.063+side_step*.09+sway.y*1.3)
	var draw=hands.get_meta("draw")
	place.y-=draw*draw*.11
	tilt.x-=draw*draw*.5
	var left=hands.get_node("HandL")
	var guard=1. if slot==0 and paddle==0. else 0.
	support=lerpf(support,guard,minf(1.,dt*10.)) if dt>0. else guard
	if slot==0:
		var jolt=recoil(hands.get_meta("kick"))
		place+=Vector3(.006,-.028+jolt*.003,-.021+jolt*(.032 if hands.get_meta("egg",false) else .014))
		tilt.y+=.157
	else:
		var move=_key(STROKES[slot-1],hands.get_meta("stroke"))
		var lift=move.x*{2:.5,7:.2}.get(slot,1.)
		# Upward strokes stay low, or the end of the sleeve comes into view.
		var low=.075*maxf(0.,move.y) if slot in [2,7] else 0.
		place+=Vector3(-.035*maxf(0.,move.y),.045*lift-low,-.05*move.y+low*.9)
		tilt.x+=.3*lift
	_steady(left,support)
	hands.position=place
	hands.rotation=tilt

# With a gun the left glove carries the egg tube, otherwise it stays low.
func _steady(left,weight):
	var free=left.rotation
	var reload=hands.get_meta("reload")
	var push=smoothstep(.35,.6,reload)*(1.-smoothstep(1.05,1.3,reload))
	var grip=Quaternion.from_euler(Vector3(.55,-.95,.45))
	var fist=Vector3(.17,-.33,-.78)+Vector3(-.06,-.1,.24)*push+Vector3(0,.03,-.05)*push*sin(reload*20.)
	left.quaternion=Quaternion.from_euler(free).slerp(grip,weight)
	left.position=Vector3(-.67,-.29,0.).lerp(fist-grip*Vector3(-.09,-.167,-.47),weight)
