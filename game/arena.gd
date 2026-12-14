extends "res://valley.gd"

signal event_sent(data:Array)
signal notice(id:int, text:String)
signal sound(clip:String)
signal shot(a:Vector3,b:Vector3,color:Color)

const Avatar=preload("res://avatar.gd")
const NAMES=["Zimt","Pflaume","Keks","Mohn","Brezel","Waffel","Pistazie","Honig",
	"Kakao","Nuss","Vanille","Karamell","Mandel","Nougat","Milchreis","Zitrone"]
const THIEVES = ["laeufer","sieb","segler","sahne","tante"]
const LIFE = [48,100,52,80,1700]
const SPEED = [2.05,1.35,1.9,1.5,.9]
const ATTACK = [18,9,24,49]
const DELAY = [.54,1.25,.68,3.8]
const DIG = 1.65
const MOUND = 1.42
const CONTACT = 2.45
const START_HP = 600
const BEDROCK_Y = -10.0 # Bottom sample of the voxel field.

var roster={}
var enemies={}
var team=0
var hp=START_HP
var lane=0
var wave=0
var waiting=0
var sent=0
var time_to_spawn=0.
var age=0.
var pit=null
var pit_ready=true
var defeats=0
var helper_clock=0.
var next_thief=0
var ping_at=Vector3.ZERO
var ping_until=0.
var is_host=false
var debris=preload("res://debris.gd").new(self)
var pools
var blood=false:
	set(enabled):
		if enabled==blood: return
		blood=enabled
		if not show_visuals: return
		if enabled:
			pools=preload("res://blood.gd").new(self)
		else:
			pools.dispose()
			pools=null
			birds.burst.clear()
var birds=preload("res://birds.gd").new(self)
var fruit=preload("res://fruit.gd").new(self)
var caves=preload("res://caves.gd").new(self)

func setup(world_seed,side,players,me,host,order=[],joining=false):
	team=side
	is_host=host
	setup_valley(world_seed,joining or players.has(me))
	visible=local_side
	birds.setup()
	for id in players:
		var index=roster.size() if order.is_empty() else order.find(id)
		var spot=Vector3(0,.15,5.6).rotated(Vector3.UP,roster.size()*TAU/players.size())
		_add_player(id,players[id],index,spot)
	if is_host:
		terrain.changed.connect(_support)
		terrain.detached.connect(func(pieces): announce(["soil",pieces,next_uid]))

func _add_player(id,bot,index,spot):
	var body=CharacterBody3D.new()
	body.collision_layer=2
	body.collision_mask=1
	body.floor_snap_length=.45
	body.floor_max_angle=deg_to_rad(52)
	var hit=CollisionShape3D.new()
	hit.shape=CapsuleShape3D.new()
	hit.shape.radius=.34
	hit.shape.height=1.8
	hit.position.y=.9
	body.add_child(hit)
	add_child(body)
	body.position=spot
	var art=null
	if show_visuals:
		art=Avatar.create(self,id,index,NAMES[index]+(tr(" · KI") if bot else ""))
		body.add_child(art)
	roster[id]={"index":index,"body":body,"art":art,"nickname":NAMES[index],"at":spot,"home":spot,"move":Vector3.ZERO,
		"bot":bot,"yaw":0.,"jump":false,"hp":100,"down":0.,"gold":140,"earth":0.,
		"slot":0 if bot else fruit.APPLE,"shooting":false,"until":0.,"trigger":Vector3.ZERO,"tap":Vector3.ZERO,
		"fill":false,"impact":false,"pulse":0,"trace":Vector3.ZERO,"next_seed":0.,"next_edit":0.,"next_egg":0.,"next_hint":0.,
		"cool":0.,"mark":0.,"server_at":spot,"last":0.,"ready":false}

func _place_player(p,at:Vector3):
	p.at=at
	p.body.position=at
	p.body.velocity=Vector3.ZERO
	p.body.reset_physics_interpolation()
	p.server_at=at
	p.jump=false

func _handover(old_id,id,at):
	var p=roster[old_id]
	roster.erase(old_id)
	roster[id]=p
	p.bot=false
	p.ready=false
	_place_player(p,at)
	p.move=Vector3.ZERO
	p.slot=fruit.APPLE
	p.last=age
	for key in ["press_number","jump_number","ack"]: p.erase(key)
	if show_visuals: p.art.get_node("Name").text=p.nickname
	for prop in props.values():
		if prop.owner==old_id: prop.owner=id

func announce(data):
	# Terrain edits may immediately cause another event. Send the cause first.
	event_sent.emit(data)
	apply_event(data)

func apply_event(data):
	if birds.burst.remains and data[0] in ["fracture","smash","erase","wake"]:
		var removed=props[data[1]]
		birds.burst.remains.disturb(removed.at+Vector3.UP*removed.extent.y,removed.extent.length()+1.)
	match data[0]:
		"add_player": _add_player(data[1],data[2],data[3],data[4])
		"handover": _handover(data[1],data[2],data[3])
		"bot":
			var p=roster[data[1]]
			p.bot=true
			p.ready=true
			p.trigger=Vector3.ZERO
			p.tap=Vector3.ZERO
			p.slot=0
			if show_visuals: p.art.get_node("Name").text=p.nickname+tr(" · KI")
		"chip":
			var p=props[data[1]]
			for key in data[2]: p.parts[key].hp-=data[3]
			if show_visuals: debris.Dust.burst(self,data[4],"wood" if p.kind in Structure.TREES else "stone",.55)
			if local_side: sound.emit("plopp")
		"fracture":
			if data[1]==bridge_id:
				for key in data[2]:
					if key[0]=="K": bridge_sections&=~(1<<int(key.substr(2)))
			debris.fracture(data[1],data[2],data[3],data[4])
			if local_side: sound.emit("krach")
		"smash":
			caves.braces.erase(data[1])
			debris.smash(data[1],data[2],data[3])
			if local_side: sound.emit("krach")
		"land": debris.land(data[1],data[2],data[3])
		"wake": debris.wake(data[1])
		"soil":
			debris.soil(data[1],data[2])
			if local_side: sound.emit("krach")
		"creak":
			if show_visuals: caves.cracks[data[1]]=caves.Dust.warning(self,data[1],caves.DELAY)
		"stable": caves.end_warning(data[1])
		"collapse":
			caves.end_warning(data[1])
			terrain.collapse(data[1],data[2])
			dirt_revision+=1
		"brace":
			caves.place(data[1],data[2],data[3])
			if local_side: sound.emit("bau")
		"earth":
			terrain.edit(data[1],data[2],data[3])
			dirt_revision+=1
			if local_side: sound.emit("erde")
		"put":
			put(data[1],data[2],0.,data[3],data[4])
			if local_side: sound.emit("bau")
		"erase":
			var p=props[data[1]]
			if p.kind=="schutt" and show_visuals:
				debris.Dust.burst(self,p.body.position,"wood" if p.piece.material=="log" else p.piece.material,1.4)
			erase(data[1])
			if local_side: sound.emit("krach")
		"boost":
			var p=props[data[1]]
			p.level=2
			p.maxhp+=120
			p.hp=p.maxhp
			p.art.scale=Vector3.ONE*1.16
			if show_visuals: ball(p.art,Vector3(0,3.2,0),.21,HONEY)
			if local_side: sound.emit("bau")
		"arrive":
			var node=Node3D.new()
			add_child(node)
			var kind=data[2]
			node.position=data[3]
			if show_visuals:
				node.add_child(model(THIEVES[kind]))
				if kind==4: node.scale=Vector3.ONE*1.15
			enemies[data[1]]={"node":node,"at":data[3],"kind":kind,"hp":data[4],"full":data[4],
				"slow":0.,"anger":0.,"cool":0.,"skill":6.,"rush":0.,"yaw":0.,"target":Vector3.ZERO,
				"leg":node.find_child("BeinL",true,false),"other":node.find_child("BeinR",true,false),
				"wing":node.find_child("FluegelL",true,false),"wing2":node.find_child("FluegelR",true,false)}
		"egg": fruit.spawn(data[1],data[2],data[3])
		"splat": fruit.splat(data[1],data[2])
		"pop":
			birds.pop(data[1],data[2],blood)
			if pools: pools.spill(data[2],.5)
			if local_side: sound.emit("glocke")
		"defeat":
			var e=enemies[data[1]]
			birds.defeat(e.at,e.kind,blood)
			if pools: pools.spill(e.at,5. if e.kind==4 else 1.)
			e.node.queue_free()
			enemies.erase(data[1])
			defeats+=1
		"ping":
			ping_at=data[1]
			ping_until=age+5
			if show_visuals:
				var beacon=box(self,ping_at+Vector3.UP*2,Vector3(.14,4,.14),SKY)
				ball(beacon,Vector3.UP*2,.4,SKY)
				get_tree().create_timer(5.).timeout.connect(beacon.queue_free)
			if local_side: sound.emit("glocke")
		"roll":
			if local_side: sound.emit("kauen")
			pit_ready=false
			var start=Vector3(-.88,1.47,.56)
			var root=Node3D.new()
			add_child(root)
			root.position=start
			if show_visuals:
				ball(root,Vector3.ZERO,.76,Color("9b502c"))
				ball(root,Vector3(.49,0,0),.29,Color("df9658"))
			pit={"body":root,"start":start,"end":data[1]+Vector3.UP*.76,
				"velocity":Vector3(data[1].x,0,data[1].z).normalized()*6,"time":0.,"at":start,"hit":{}}
		"stop":
			if pit!=null: pit.body.queue_free()
			pit=null
		"warning":
			if local_side: sound.emit(data[1])
			_burst(data[2]+Vector3.UP*1.8,1.6,CHERRY)
		"blast":
			if birds.burst.remains: birds.burst.remains.blast(data[1],data[2])
			_burst(data[1],data[2],HONEY)
			if local_side: sound.emit("krach")

func _burst(at,r,color):
	if not show_visuals: return
	var puff=ball(self,at,.13,Color(color,.64))
	var t=create_tween().set_parallel()
	t.tween_property(puff,"scale",Vector3.ONE*r*7,.28)
	t.tween_property(puff.material_override,"albedo_color:a",0.,.32)
	t.chain().tween_callback(puff.queue_free)

func flash(a,b,color):
	if is_host: shot.emit(a,b,color)
	if local_side: sound.emit("plopp")
	if not show_visuals: return
	var size=a.distance_to(b)
	if size<.01: return
	var line=box(self,(a+b)*.5,Vector3(.11,.11,size),color)
	line.quaternion=Quaternion(Vector3.BACK,(b-a)/size)
	line.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var t=create_tween()
	t.tween_property(line,"scale",Vector3(.05,.05,1),.16)
	t.tween_callback(line.queue_free)

func _support(center,radius):
	for uid in props.keys():
		if not props.has(uid): continue
		var p=props[uid]
		if p.at.distance_to(center)>radius+p.extent.length()+1: continue
		if uid==bridge_id:
			for x in [-9,9]:
				if terrain.floor_at(x,9.7,-30)<8:
					_break_parts(uid,p.parts.keys(),center)
					break
		elif p.has("parts"):
			var gone=[]
			for key in p.parts:
				var part=p.parts[key]
				if not part.has("foot"): continue
				var f=part.foot
				if terrain.floor_at(f.x,f.y+.7,f.z)<f.y-.6: gone.append(key)
			if not gone.is_empty(): _break_parts(uid,gone,center)
		elif p.kind=="stuetze":
			if not caves.valid(uid): _damage(uid,100,center)
		elif p.kind=="schutt":
			if terrain.floor_at(p.at.x,p.at.y+.65,p.at.z)<p.at.y-.4:
				announce(["wake",uid])
		elif terrain.floor_at(p.at.x,p.at.y+.8,p.at.z)<p.at.y-.7:
			_damage(uid,p.hp,center)
	caves.inspect(center,radius)

func prepare(number):
	wave=number
	lane=(number-1)%3
	waiting=0
	time_to_spawn=0.
	sent=0
	pit_ready=true
	for p in roster.values():
		p.ready=false
		if is_host and number>1: p.gold+=55

func begin():
	waiting=(12+wave*3)+ceili((roster.size()-1)*(2.1+wave*.48))

func gate_count():
	return mini(3,1+floori((wave-1)/3.)+floori(roster.size()/6.))

func _spawn():
	var gate=ENTRY[(lane+sent%gate_count())%3]
	var pos=ground(gate.x,gate.y)
	var kind=0
	if sent%4==2 and wave>=2: kind=1
	if sent%6==4 and wave>=4: kind=2
	if sent%8==5 and wave>=5: kind=3
	if wave==9 and sent==4: kind=4
	if kind==2: pos.y+=4
	var life=roundi(LIFE[kind]*(1.+.13*(wave-1))*(1.+(roster.size()-1)*.095))
	announce(["arrive",next_thief,kind,pos,life])
	next_thief+=1
	waiting-=1
	sent+=1

func swimming(at:Vector3):
	return at.y<Water.LEVEL-.68 and terrain.voxels.in_water(at.x,at.z)

func walk(p,dt):
	var body=p.body
	var move=Vector3.ZERO if p.down>0 else p.move
	var wet=swimming(body.position)
	var speed=4.5 if wet else 7.5
	body.velocity.x=move.x*speed
	body.velocity.z=move.z*speed
	if wet:
		var buoyancy=clampf((Water.LEVEL-1.23-body.position.y)*5.,-3.,3.4)
		var vertical=move.y*3.6 if move.y!=0 else buoyancy
		body.velocity.y=move_toward(body.velocity.y,vertical,dt*29.)
		if p.jump and body.position.y>Water.LEVEL-1.45: body.velocity.y=6.4
	elif body.is_on_floor():
		body.velocity.y=7 if p.jump and p.down<=0 else -.1
	else: body.velocity.y-=20*dt
	p.jump=false
	body.move_and_slide()
	var pos=body.position
	if pos.y<BEDROCK_Y:
		if is_host:
			# The original spawn ring can be excavated. Stay within the protected
			# 2.6 m of lawn on either side of the bowl, in this arena's coordinates.
			var spot=ground((p.index%8-3.5)*.3,2.0 if p.index<8 else -2.0)
			_place_player(p,spot+Vector3.UP*.15)
			return
		# Stop client prediction at the bottom until the host's next snapshot.
		pos.y=BEDROCK_Y
		body.velocity=Vector3.ZERO
	pos.x=clampf(pos.x,-62,62)
	pos.z=clampf(pos.z,-62,62)
	body.position=pos
	p.at=pos

func can_build(id,slot,at,brush=0.):
	var p=roster[id]
	if absf(at.x)>61 or absf(at.z)>61: return "Am Kartenrand"
	if at.distance_to(p.at)>45: return "Zu weit entfernt"
	var floor_y=terrain.floor_at(at.x,at.y+.7,at.z)
	if slot!=1 and (not is_finite(floor_y) or absf(floor_y-at.y)>.68): return "Boden anvisieren"
	if slot==7: return "" if pit_ready and pit==null else "Kern schon verbraucht"
	if at.length()<4.25: return "Festplatz freihalten"
	for gate in ENTRY:
		if Vector2(at.x,at.z).distance_to(gate)<3.6: return "Zugang freihalten"
	if slot==1: return "" if terrain.preview_edit(at,brush if brush else DIG,false)>0 else "Keine Erde"
	if slot==2:
		var vol=terrain.preview_edit(at,brush if brush else MOUND,true)
		if vol<=0: return "Kein Halt"
		if vol>p.earth+.001: return "Erst mehr Erde ausheben"
	else:
		if at.y<Water.LEVEL and terrain.voxels.in_water(at.x,at.z): return "Fundament unter Wasser"
		if p.gold<COST[slot-3]: return "Zu wenige Festmarken"
		for d in [Vector3.LEFT,Vector3.RIGHT,Vector3.BACK,Vector3.FORWARD]:
			if absf(terrain.floor_at(at.x+d.x,at.y+1,at.z+d.z)-at.y)>.6: return "Zu steil"
	for q in roster.values():
		if q.at.distance_to(at)<2.: return "Hier steht jemand"
	for e in enemies.values():
		if e.at.distance_to(at)<2.: return "Weg besetzt"
	for obj in props.values():
		if obj.has("parts"):
			if obj.at.distance_squared_to(at)>225.: continue
			var point=obj.body.transform.affine_inverse()*at
			for part in obj.parts.values():
				var b=part.form.bounds
				var delta=(point-b.get_center()).abs()-b.size*.5
				if delta.x<1.38 and delta.z<1.38 and delta.y<2.: return "Platz belegt"
		else:
			var delta=(obj.at+Vector3.UP*obj.extent.y-at).abs()-obj.extent
			if delta.x<1.38 and delta.z<1.38 and delta.y<2.: return "Platz belegt"
	return ""

func tower_at(at):
	var nearest=-1
	var best=1.6*1.6
	for uid in props:
		var obj=props[uid]
		if obj.tower<0: continue
		var offset=at-obj.at
		var d=offset.x*offset.x+offset.z*offset.z
		if d<best and offset.y>=-.2 and offset.y<=3.7:
			best=d
			nearest=uid
	return nearest

func sculpt(p,at,radius,add):
	var amount=terrain.preview_edit(at,radius,add)
	if amount>0:
		announce(["earth",at,radius,add])
		p.earth=maxf(0,p.earth+(-amount if add else amount))

func act(id,slot,at):
	if not roster.has(id) or not at.is_finite() or slot<0 or slot>12: return
	var p=roster[id]
	if p.down>0 or p.cool>0: return
	p.cool=.16
	if slot>=1 and slot<=7:
		var reason=can_build(id,slot,at)
		if reason:
			notice.emit(id,reason)
			return
	if slot==12:
		caves.brace(id,at)
	elif slot==1 or slot==2:
		var add=slot==2
		sculpt(p,at,MOUND if add else DIG,add)
		p.cool=.23
	elif slot>=3 and slot<=6:
		p.gold-=COST[slot-3]
		announce(["put",TOWERS[slot-3],at,id,next_uid])
	elif slot==7:
		if at.length()>2.: announce(["roll",at])
	elif slot==8:
		if p.mark>0 or at.length()>95: return
		p.mark=1.2
		announce(["ping",at])
	elif slot==9:
		for q in roster.values():
			if q.down>0 and q.at.distance_to(p.at)<3:
				q.down=0.
				q.hp=65
				return
		if p.at.length()<5 and hp<START_HP and p.gold>=20:
			p.gold-=20
			hp=mini(START_HP,hp+80)
		else: notice.emit(id,"Nah am Napf für 20 Marken reparieren")
	elif slot==10 or slot==11:
		if at.distance_to(p.at)>45: return
		var uid=tower_at(at)
		if uid<0: return
		var obj=props[uid]
		if obj.owner!=id:
			notice.emit(id,"Gehört einem Mitspieler")
			return
		var price=COST[obj.tower]
		if slot==11:
			p.gold+=floori(price*.6*obj.level)
			announce(["erase",uid])
		elif obj.level==1 and p.gold>=price:
			p.gold-=price
			announce(["boost",uid])
		else: notice.emit(id,"Schon verbessert oder zu wenige Marken")
	else:
		p.cool=.36
		if at.distance_to(p.at)>20.: return
		for uid in enemies.keys():
			var e=enemies[uid]
			if (e.at+Vector3.UP).distance_to(at)<2.05:
				_hit(uid,40,p.at)
				flash(p.at+Vector3.UP*1.2,at,HONEY)
				return
		var target=-1
		var best=.4
		for uid in props:
			var obj=props[uid]
			if obj.tower>=0 and obj.owner!=id: continue
			var d=(obj.at+Vector3.UP*obj.extent.y-at).abs()-obj.extent
			var distance=maxf(d.x,maxf(d.y,d.z))
			if obj.has("parts"):
				if distance>5.: continue
				var point=obj.body.transform.affine_inverse()*at
				var key=Structure.nearest(obj,at)
				var bounds=obj.parts[key].form.bounds
				distance=point.distance_to(point.clamp(bounds.position,bounds.end))
			if distance<best:
				best=distance
				target=uid
		if target>=0: _damage(target,40,at)

func _break_parts(uid,gone,at):
	var p=props[uid]
	if uid==bridge_id:
		# Either bank can carry the remaining stones up to a gap. A severed
		# middle span loses both bearings, as does the arch without its key.
		var carried=[]
		if "K_8" not in gone:
			for side in [range(17),range(16,-1,-1)]:
				for index in side:
					var stone="K_%d"%index
					if not p.parts.has(stone) or stone in gone: break
					carried.append(index)
		for key in p.parts:
			if key not in gone and int(key.split("_")[1]) not in carried: gone.append(key)
	else:
		gone.append_array(Structure.unsupported(p.parts,gone))
	announce(["fracture",uid,gone,next_uid,at])
	debris.disturb(p.at,p.extent.length()+2.)

func _damage(uid,amount,at,radius=0.):
	var p=props[uid]
	if p.has("parts"):
		var keys=[]
		if radius>0:
			var point=p.body.transform.affine_inverse()*at
			for key in p.parts:
				var b=p.parts[key].form.bounds
				if point.distance_to(point.clamp(b.position,b.end))<=radius: keys.append(key)
		else: keys.append(Structure.nearest(p,at))
		if keys.is_empty(): return
		announce(["chip",uid,keys,amount,at])
		var gone=[]
		for key in keys:
			if p.parts[key].hp<=0: gone.append(key)
		if not gone.is_empty(): _break_parts(uid,gone,at)
		return
	p.hp-=amount
	if p.hp>0: return
	if p.kind=="schutt":
		announce(["erase",uid])
		debris.disturb(p.at,p.extent.length()+1.)
		return
	var top=caves.braces.get(uid)
	announce(["smash",uid,next_uid,at])
	debris.disturb(p.at,p.extent.length()+1.)
	if top!=null: caves.inspect(top,3.)

func _hit(uid,amount,source):
	var e=enemies[uid]
	var dir=Vector3(sin(e.yaw),0,cos(e.yaw))
	if e.kind==1 and dir.dot(e.at.direction_to(source))>.3: amount*=.28
	e.hp-=amount
	if e.hp<=0: announce(["defeat",uid])

func _crater(at,radius):
	announce(["blast",at,radius])
	if Vector2(at.x,at.z).length()<=radius+2.6: return
	for gate in ENTRY:
		if gate.distance_to(Vector2(at.x,at.z))<radius+2: return
	announce(["earth",at,radius,false])
	for id in props.keys():
		if not props.has(id): continue
		var p=props[id]
		if p.has("parts"):
			if p.at.distance_to(at)<radius+14: _damage(id,100,at,radius)
		elif p.at.distance_to(at)<radius+1: _damage(id,75,at)

func _fire(dt):
	for key in props.keys():
		if not props.has(key): continue
		var tower=props[key]
		var t=tower.tower
		if t<0: continue
		tower.cool-=dt
		if tower.cool>0: continue
		var best=REACH[t]*REACH[t]
		var target=-1
		for uid in enemies:
			var e=enemies[uid]
			if (t==2)!=(e.kind==2): continue
			var d=tower.at.distance_squared_to(e.at)
			if d<=best:
				best=d
				target=uid
		if target<0:
			tower.cool=.13
			continue
		var at=enemies[target].at
		tower.cool=DELAY[t]*(.76 if tower.level==2 else 1.)
		var damage=ATTACK[t]*(1.55 if tower.level==2 else 1.)
		var origin=tower.at+Vector3.UP*2.15
		flash(origin,at+Vector3.UP,COLORS[t])
		if tower.rotor: tower.rotor.rotation.y=atan2(at.x-origin.x,at.z-origin.z)
		if t==3: _crater(at,2.25)
		if t==0:
			_hit(target,damage,origin)
		else:
			for uid in enemies.keys():
				var e=enemies[uid]
				if (t==2)!=(e.kind==2) or e.at.distance_squared_to(at)>16: continue
				if t==1: e.slow=2.4
				_hit(uid,damage,origin)

func _breach(e,step,dt):
	if e.anger==0: announce(["warning","loeffel",e.at])
	e.anger+=dt
	if e.anger<2 or e.cool>0: return
	e.cool=.55
	if step.w>0:
		var uid=blocks[int(step.w)-1]
		if props.has(uid): _damage(uid,55,Vector3(step.x,step.y+.8,step.z))
		return
	var dest=Vector3(step.x,step.y,step.z)
	# Cut a tread on the uphill side. The bottom of the sphere is the new
	# walking surface, so a steep step can only get smaller with each scoop.
	var cut=dest
	if dest.y>e.at.y+.88:
		cut.y=e.at.y+2.05
	elif dest.y<e.at.y-.88:
		cut=e.at+Vector3.UP*.95
	else:
		cut=e.at.lerp(dest,.5)+Vector3.UP*1.48
	if terrain.preview_edit(cut,1.65,false)>0:
		announce(["earth",cut,1.65,false])

func _walk_floor(at):
	var floor_y=terrain.floor_at(at.x,at.y+1.,at.z)
	if at.y>=8. and bridge_at(at):
		floor_y=maxf(9.,floor_y)
	return floor_y

# Earlier arrivals claim their space first. Waiting in line never starts a breach.
var _claims={}
var _claims_time=-1.

func _crowded(at,next):
	if _claims_time!=age:
		_claims_time=age
		_claims.clear()
	var cell=Vector2i(roundi(next.x),roundi(next.z))
	for x in range(cell.x-1,cell.x+2):
		for z in range(cell.y-1,cell.y+2):
			var other=_claims.get(Vector2i(x,z))
			if other==null: continue
			var distance=other.distance_squared_to(next)
			if distance<.56 and distance<=other.distance_squared_to(at):
				_claims[Vector2i(roundi(at.x),roundi(at.z))]=at
				return true
	_claims[cell]=next
	return false

func _march(e,dt):
	var at=e.at
	e.slow-=dt
	e.cool-=dt
	e.skill-=dt
	var speed=SPEED[e.kind]*(.45 if e.slow>0 else 1.)
	if e.kind!=2:
		var y=_walk_floor(at)
		if is_finite(y) and at.y>y+.45:
			e.at.y=move_toward(at.y,y,dt*11.)
			return
		if is_finite(y): at.y=y
		if routes.on_road(at): speed*=1.2
		if swimming(at): speed*=.72
	if e.kind==3 and e.skill<=0:
		e.skill=2.5
		for ally in enemies.values():
			if ally!=e and ally.at.distance_to(at)<5:
				ally.hp=minf(ally.full,ally.hp+15)
				flash(at+Vector3.UP,ally.at+Vector3.UP,MINT)
	if e.kind==4:
		if e.skill<=0:
			e.skill=12
			e.rush=4
			announce(["warning","pfiff",at])
		if e.rush>0:
			e.rush-=dt
			if e.rush>2: return
			speed*=3.
			if e.cool<=0 and at.length()>6:
				_crater(at,1.7)
				e.cool=.85
	if at.length()<CONTACT or (e.kind==2 and Vector2(at.x,at.z).length()<2.4):
		if _crowded(at,at):
			e.at=at.rotated(Vector3.UP,dt*.85)
		if e.cool<=0:
			hp=maxi(0,hp-(35 if e.kind==4 else 6))
			e.cool=1.1
		return
	for p in roster.values():
		if p.down<=0 and at.distance_squared_to(p.at)<3.2 and e.cool<=0:
			p.hp-=14
			if p.hp<=0: p.down=9.
			e.cool=1.2
			break
	var dest=Vector3.ZERO
	if e.kind==2:
		dest.y=4
		at=at.move_toward(dest,dt*speed)
		at.y=terrain.height_at(at.x,at.z)+4
	else:
		var step=routes.step(at)
		dest=Vector3(step.x,step.y,step.z)
		var flat=Vector3(dest.x,at.y,dest.z)
		if step.w!=0:
			flat=Vector3(roundf(at.x),at.y,roundf(at.z))
			if flat.distance_squared_to(at)<.007:
				e.at=at
				_crowded(at,at)
				_breach(e,step,dt)
				return
		var next=at.move_toward(flat,dt*speed)
		var y=_walk_floor(next)
		if is_finite(y):
			at=next
			at.y=move_toward(at.y,y,dt*9)
	if at.length()>CONTACT+1. and _crowded(e.at,at): return
	if dest.distance_squared_to(at)>.001: e.yaw=atan2(dest.x-at.x,dest.z-at.z)
	e.at=at

func _roll(dt):
	if pit==null: return
	pit.time+=dt
	if pit.time>9:
		announce(["stop"])
		return
	if pit.time<=1:
		pit.at=pit.start.lerp(pit.end,pit.time)+Vector3.UP*8*sin(pit.time*PI)
	else:
		var a=pit.at
		var y=terrain.height_at(a.x,a.z)
		var floor_y=y+.76
		if a.y>8 and bridge_at(a): floor_y=9.76
		if a.y<=floor_y+.2:
			var dx=terrain.height_at(a.x-.35,a.z)-terrain.height_at(a.x+.35,a.z)
			var dz=terrain.height_at(a.x,a.z-.35)-terrain.height_at(a.x,a.z+.35)
			pit.velocity+=Vector3(dx,0,dz).limit_length(.8)*dt*27
			pit.velocity.y=0
			a.y=floor_y
		else: pit.velocity.y-=18*dt
		pit.velocity=pit.velocity.limit_length(15)
		pit.at=a+pit.velocity*dt
		for id in enemies.keys():
			if not pit.hit.has(id) and enemies[id].at.distance_to(a)<2:
				pit.hit[id]=true
				_hit(id,200,a)

func _on_route(spot):
	# A tower must leave the entire current route clear, including the walkers' radius.
	for gate in ENTRY:
		for point in routes.path(ground(gate.x,gate.y)):
			var d=(point-spot).abs()
			if d.x<=1.35 and d.z<=1.35 and d.y<2.6: return true
	return false

func _helper(id):
	var p=roster[id]
	if p.down>0: return
	var target=ping_at if age<ping_until else Vector3.ZERO
	for other in roster.values():
		if other.down>0: target=other.at
	var in_range=p.at.distance_to(target)<3.
	p.move=Vector3.ZERO if in_range else Vector3(target.x-p.at.x,0,target.z-p.at.z).normalized()
	if p.move!=Vector3.ZERO: p.yaw=atan2(-p.move.x,-p.move.z)
	if in_range and (target!=Vector3.ZERO or hp<START_HP-60): act(id,9,p.at)
	if p.cool>0: return
	for enemy in enemies.values():
		if enemy.at.distance_to(p.at)<14:
			p.yaw=atan2(p.at.x-enemy.at.x,p.at.z-enemy.at.z)
			act(id,0,enemy.at+Vector3.UP)
			return
	for obj in props.values():
		if obj.owner==id and obj.level==1 and p.gold>=COST[obj.tower]:
			act(id,10,obj.at)
			return
	var slot=3+((wave+absi(id))%4 if wave>=4 else absi(id)%2)
	if p.gold<COST[slot-3]: return
	for j in 10:
		var offset=Vector3(0,0,-random.randf_range(6,15)).rotated(Vector3.UP,random.randf_range(-1.85,.35))
		var spot=ground(offset.x,offset.z)
		if can_build(id,slot,spot)=="" and not _on_route(spot):
			act(id,slot,spot)
			break

func tick(dt):
	age+=dt
	birds.tick(dt)
	if pools: pools.tick(dt)
	if routes_dirty and Time.get_ticks_msec()-last_rebuild>=90: rebuild()
	if not is_host:
		fruit.tick(dt)
		debris.tick(dt)
		return
	terrain.begin_batch()
	caves.tick()
	debris.tick(dt)
	helper_clock-=dt
	for id in roster:
		var p=roster[id]
		p.cool-=dt
		p.mark-=dt
		if p.down>0:
			p.down-=dt
			if p.down<=0:
				p.hp=80
				_place_player(p,p.home)
		if p.bot and helper_clock<=0: _helper(id)
		fruit.fire(id,p)
		walk(p,dt)
	fruit.tick(dt)
	if helper_clock<=0: helper_clock=.5
	if waiting>0:
		time_to_spawn-=dt
		if time_to_spawn<=0 and enemies.size()<150:
			_spawn()
			time_to_spawn=clampf(65./(waiting+sent),.38,3.4)
	for e in enemies.values(): _march(e,dt)
	_fire(dt)
	_roll(dt)
	terrain.end_batch()

func finale(won):
	if not show_visuals: return
	var dish=knoedel.find_child("Schale",true,false)
	if won:
		var spoon=Node3D.new()
		knoedel.add_child(spoon)
		spoon.position=Vector3(.94,1.,.04)
		spoon.rotation.z=-.31
		var gold=Color("f9bb23")
		box(spoon,Vector3(0,.61,0),Vector3(.11,1.22,.09),gold)
		ball(spoon,Vector3(0,1.47,0),.32,gold).scale=Vector3(.9,1.3,.32)
		create_tween().tween_property(spoon,"position:y",1.58,.65).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	else:
		dish.hide()
		for i in 18:
			var dir=Vector3(cos(i*2.4),0,sin(i*2.4))
			var piece=ball(self,dish.position+Vector3.UP,.115,CHERRY if i%2 else CREAM)
			var end=dish.position+dir*(1.+i*.11)
			var t=create_tween()
			t.tween_property(piece,"position",end+Vector3.UP*(1.4+.22*(i%4)),.27).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
			t.tween_property(piece,"position",end+Vector3.UP*.1,.55).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
		var head=knoedel.find_child("Kopf",true,false)
		create_tween().tween_property(head,"rotation",Vector3(.43,.88,.18),.65)

func render(dt,me):
	if not show_visuals: return
	if water: water.swim(age)
	if is_instance_valid(wheel) and terrain.voxels.in_water(47,30.5): wheel.rotate_x(dt*.47)
	if knoedel:
		var head=knoedel.find_child("Kopf",true,false)
		if head: head.rotation.x=.06*sin(age*4.)+.055*sin(age*8.)
	for id in roster:
		var p=roster[id]
		if not is_host and id!=me: p.body.position=p.body.position.lerp(p.server_at,minf(dt*14,1))
		p.art.rotation.y=p.yaw+PI
		p.art.rotation.x=lerpf(p.art.rotation.x,1.1 if swimming(p.at) else 0.,minf(dt*5.,1.))
		p.art.position.y=sin(p.art.rotation.x)*1.03
		p.art.rotation.z=1.45 if p.down>0 else 0.
		Avatar.animate(p,dt,age)
	for e in enemies.values():
		var n=e.node
		n.position=n.position.lerp(e.at,minf(dt*16,1.))
		n.rotation.y=lerp_angle(n.rotation.y,e.yaw,minf(dt*14,1.))
		var stride=sin(age*9+e.at.z)
		if e.leg: e.leg.rotation.x=stride*.5
		if e.other: e.other.rotation.x=-stride*.5
		if e.wing: e.wing.rotation.z=sin(age*17)*.55
		if e.wing2: e.wing2.rotation.z=-sin(age*17)*.55
		n.scale.y=1+.09*sin(age*12) if e.anger>0 and e.anger<2 else 1.
	if pit!=null:
		pit.body.position=pit.at
		pit.body.rotate_x(dt*6)
