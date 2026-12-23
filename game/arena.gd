extends "res://valley.gd"

signal event_sent(data:Array)
signal notice(id:int, text:String)
signal sound(clip:String)
signal shot(a:Vector3,b:Vector3,color:Color)

const Avatar=preload("res://avatar.gd")
const Thieves=preload("res://thieves.gd")
const Waves=preload("res://waves.gd")
const TowerArt=preload("res://tower_art.gd")
const NAMES=["Zimt","Pflaume","Keks","Mohn","Brezel","Waffel","Pistazie","Honig",
	"Kakao","Nuss","Vanille","Karamell","Mandel","Nougat","Milchreis","Zitrone"]
const THIEVES = ["laeufer","sieb","segler","sahne","tante","maulwurf","holzfaeller","schleim","tropf","ballon","riese"]
const LIFE = [48,100,52,80,1700,56,95,58,14,53,790]
const SPEED = [2.05,1.35,1.9,1.5,.9,1.78,1.43,1.65,2.28,1.58,.88]
const SHOT_SPEED = [32.,18.,28.,17.,13.,26.,21.,37.,24.,16.]
const SHOT_ARC = [.07,.26,.12,.32,.115,.045,.18,.04,.05,.33]
const DIG = 1.65
## Thieves run along the country roads and slow down between the houses.
const RUN = 2.
const MOUND = 1.42
const CONTACT = 2.45
const START_HP = 600
# Tokens for each player: before every wave, and spread over the thieves in it.
const ALLOWANCE = 30
const BOUNTY = 25
const FIRST_GLIDER = Waves.FIRST_GLIDER
const BOTTOM = -24.0 # Lowest sample of the voxel field, some metres inside the bedrock.

var cleared=0
var guard=preload("res://guard.gd").new(self)
var fair=preload("res://fair.gd").new(self)
var total_damage=0.
var tower_results={}
var roster={}
var enemies={}
var raiders=preload("res://raiders.gd").new(self)
var log_bridges=[]
var projectiles=[]
var team=0
var hp=START_HP
var bowl_limit=START_HP
var lane=0
var wave=0
var waiting=0
var sent=0
var time_to_spawn=0.
var age=0.
var pit=null
var pit_ready=true
var defeats=0
var bounty=0.
var purse=0.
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
var wildlife=preload("res://wildlife.gd").new(self)
var powder=preload("res://powder.gd").new(self)
var beavers=preload("res://beavers.gd").new(self)
var fruit=preload("res://fruit.gd").new(self)
var caves=preload("res://caves.gd").new(self)
var village=preload("res://village.gd").new(self)

func setup(world_seed,side,players,me,host,order=[],joining=false):
	team=side
	is_host=host
	setup_valley(world_seed,joining or players.has(me))
	visible=local_side
	birds.setup()
	wildlife.setup()
	fair.setup()
	weather.setup()
	beavers.setup()
	village.setup()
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
		"owned":0,"worn":Vector3i.ZERO,"next_bonus":5*(1+cleared/5),"perks":[0,0,0,0,0,0],
		"stats":_personal_stats(),"slot":0,"shooting":false,"until":0.,"trigger":Vector3.ZERO,"tap":Vector3.ZERO,
		"alt":false,"aim_distance":0.,"impact":false,"pulse":0,"trace":Vector3.ZERO,"next_seed":0.,"next_edit":0.,"next_egg":0.,
		"cool":0.,"mark":0.,"server_at":spot,"last":0.,"ready":false}

func _personal_stats():
	return {"joined":age,"kills":0,"damage":0.,"dug":0.,"tower":"","tower_damage":0.}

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
	p.stats=_personal_stats()
	p.ready=false
	_place_player(p,at)
	p.move=Vector3.ZERO
	p.slot=0
	p.alt=false
	p.tap=Vector3.ZERO
	p.trigger=Vector3.ZERO
	p.last=age
	for key in ["press_number","jump_number","ack"]: p.erase(key)
	if show_visuals: p.art.get_node("Name").text=p.nickname
	for uid in props:
		if props[uid].owner==old_id:
			props[uid].owner=id
			if tower_results.has(uid):
				tower_results[uid].inherited=tower_results[uid].damage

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
			p.alt=false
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
			if local_side and data.size()==4: sound.emit("erde")
		"rebuild":
			village.rebuild(data[1])
			if local_side: sound.emit("bau")
		"put":
			put(data[1],data[2],0.,data[3],data[4])
			if local_side: sound.emit("bau")
		"fuse":
			var p=props[data[1]]
			p.hp=0
			powder.spark(p)
		"erase":
			var p=props[data[1]]
			if p.kind in GARDEN_HP and show_visuals:
				var chips="leaf" if p.kind in ["pilze","kuerbis"] else "wood"
				debris.Dust.burst(self,p.at+Vector3.UP*p.extent.y,chips,p.extent.length())
				if p.kind=="pulverfass": powder.boom(p.at)
			if p.kind=="schutt" and show_visuals:
				debris.Dust.burst(self,p.body.position,"wood" if p.piece.material=="log" else p.piece.material,1.4)
			erase(data[1])
			if local_side: sound.emit("krach")
		"boost":
			var p=props[data[1]]
			Towers.advance(p,data[2] if p.level==2 else 0)
			TowerArt.evolve(self,p)
			if tower_results.has(data[1]):
				var record=tower_results[data[1]]
				record.kind=p.kind
				record.branch=p.branch
			if local_side: sound.emit("bau")
		"repair_tower":
			var p=props[data[1]]
			p.hp=p.maxhp
			if local_side: sound.emit("bau")
		"shoot":
			var tower=props[data[1]]
			var kind=tower.tower
			var aim=data[3]
			var origin=TowerArt.muzzle(tower,aim)
			var distance=origin.distance_to(aim+Vector3.UP)
			projectiles.append({"tower":data[1],"kind":kind,"target":data[2],"aim":aim,"origin":origin,
				"launch":data[4]+TowerArt.WINDUP,"duration":maxf(.19,distance/SHOT_SPEED[kind]),
				"arc":distance*SHOT_ARC[kind],"damage":Towers.damage(tower),"level":tower.level})
			if show_visuals: TowerArt.fire(tower,aim)
		"coating":
			enemies[data[1]].coating[data[2]]=data[3]
		"arrive":
			var node=Thieves.new() if show_visuals else Node3D.new()
			add_child(node)
			var kind=data[2]
			var role=data[6] if data.size()>6 else Thieves.ORDINARY
			node.position=data[3]
			if show_visuals: node.setup(model(THIEVES[kind]),kind,data[1],role)
			enemies[data[1]]={"node":node,"at":data[3],"kind":kind,"hp":data[4],"full":data[4],
				"wave":data[5] if data.size()>5 else wave,"role":role,
				"uid":data[1],"bounty":bounty,"flight":Vector3.ZERO,"landing":0.,"stage":0,"timber":false,"lost":false,"coating":{},
				"slow":0.,"anger":0.,"cool":0.,"skill":6.,"rush":0.,"yaw":0.,"target":Vector3.ZERO}
		"launch":
			var e=enemies[data[1]]
			e.flight=data[2]
			e.landing=age+1.6
			if show_visuals: e.node.launch(e)
		"grounded":
			var e=enemies[data[1]]
			e.flight=Vector3.ZERO
			e.at=data[2]
			if show_visuals: e.node.land(e.at)
		"raider_stage":
			enemies[data[1]].stage=data[2]
		"timber": enemies[data[1]].timber=data[2]
		"scatter":
			var e=enemies[data[1]]
			e.lost=true
			if show_visuals: e.node.scatter(data[2])
		"cherry_bomb": raiders.drop(data[1])
		"lay_logs": place_logs(data[1],data[2])
		"drop_logs":
			raiders.decks[data[1]].queue_free()
			raiders.decks.remove_at(data[1])
			log_bridges.remove_at(data[1])
			raiders.rebuild()
		"egg": fruit.spawn(data[1],data[2],data[3],data[4])
		"splat": fruit.splat(data[1],data[2])
		"roam": wildlife.follow(data[1],data[2])
		"hunt":
			wildlife.pop(data[1],data[2],data[3],data[4])
			if local_side: sound.emit("plopp")
		"flutter": birds.alert[data[1]]=data[2]
		"pop":
			birds.pop(data[1],data[2],blood)
			if local_side: sound.emit("treffer")
		"defeat":
			var e=enemies[data[1]]
			if show_visuals and e.node.puppet:
				birds.burst.defeat(self,e.at,e.kind,blood,true)
				e.node.puppet.finish()
			else: birds.defeat(e.at,e.kind,blood)
			e.node.queue_free()
			enemies.erase(data[1])
			if e.kind!=Thieves.SMALL: defeats+=1
			if is_host: raiders.split(e)
		"woof":
			guard.bark_at=age
			if local_side: sound.emit("bellen")
		"treasure": fair.uncover(data[1],data[2])
		"outfit": fair.equip(roster[data[1]],data[2])
		"bonus": fair.bonus(roster[data[1]],data[2])
		"ping":
			ping_at=data[1]
			ping_until=age+5
			if show_visuals:
				_beacon(ping_at)
			if local_side: sound.emit("glocke")
		"roll":
			if local_side: sound.emit("kauen")
			pit_ready=false
			var start=Vector3(-.88,1.47,.56)
			var root=Node3D.new()
			add_child(root)
			root.position=start
			if show_visuals:
				var stone=model("riesenkern")
				root.add_child(stone)
				stone.scale=Vector3.ONE*4.7
			pit={"body":root,"start":start,"owner":data[2] if data.size()>2 else 0,"end":data[1]+Vector3.UP*.76,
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

func _beacon(at):
	# The bell pops out of the meadow, rings itself quiet and sinks away again.
	var post=model("ruf")
	add_child(post)
	post.position=at
	post.scale=Vector3(1.3,.01,1.3)
	var bell=post.get_node("Glocke")
	var ring=post.get_node("Ring")
	var t=post.create_tween().set_parallel()
	t.tween_property(post,"scale",Vector3.ONE,.55).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	t.tween_method(func(s):
		bell.rotation.x=.75*sin(s*9.)*exp(-s*.55)
		var wave=fposmod(s,1.)
		ring.scale=Vector3(.4+3.4*wave,(1.-wave)*1.6,.4+3.4*wave)
		,0.,4.7,4.7)
	t.chain().tween_property(post,"scale",Vector3(1.2,.01,1.2),.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	t.chain().tween_callback(post.queue_free)

func _burst(at,r,color):
	if not show_visuals: return
	var puff=ball(self,at,.13,Color(color,.64))
	var t=create_tween().set_parallel()
	t.tween_property(puff,"scale",Vector3.ONE*r*7,.28)
	t.tween_property(puff.material_override,"albedo_color:a",0.,.32)
	t.chain().tween_callback(puff.queue_free)

func flash(a,b,color):
	if is_host:
		shot.emit(a,b,color)
		wildlife.scare(a,b)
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
			for landing in bridge_landings():
				if terrain.floor_at(landing.x,landing.y+.7,landing.z)<landing.y-1.:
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
	if is_host and number>1:
		for id in roster:
			var p=roster[id]
			p.gold+=ALLOWANCE+fair.HARVEST*p.perks[4]

func wave_size(number):
	var base=15*mini(number,4)+6*maxi(0,number-4)
	return base+ceili((roster.size()-1)*(2.1+number*.48))

func begin():
	waiting=wave_size(wave)
	bounty=float(BOUNTY)/waiting
	for p in roster.values(): p.ready=false

func gate_count():
	return mini(3,1+floori((wave-1)/3.)+floori(roster.size()/6.))

func _spawn():
	var gate=ENTRY[(lane+sent%gate_count())%3]
	var pos=ground(gate.x,gate.y)
	var kind=Waves.kind(wave,sent)
	var role=Waves.role(wave,sent,kind)
	if airborne(kind): pos.y+=4
	announce(["arrive",next_thief,kind,pos,_life(kind,role),wave,role])
	next_thief+=1
	waiting-=1
	sent+=1

func _life(kind,role=Thieves.ORDINARY):
	var growth=.13*(wave-1)
	var late=maxi(0,wave-4)
	if not airborne(kind): growth+=.24*late
	var team=1.+(roster.size()-1)*(.095+.012*mini(8,late))
	var armor=1.
	if role==Thieves.ARMORED: armor=1.3 if big_enemy(kind) else 1.55
	return roundi(LIFE[kind]*(1.+growth)*team*armor)

func unguarded_sky():
	return wave>=FIRST_GLIDER and not props.values().any(func(p): return Towers.hits_air(p))

func swimming(at:Vector3):
	return at.y<Water.LEVEL-.68 and terrain.voxels.in_water(at.x,at.z)

func walk(p,dt):
	var body=p.body
	var move=Vector3.ZERO if p.down>0 else p.move
	var wet=swimming(body.position)
	var speed=4.5 if wet else 7.5*(1.+minf(.6,.12*p.perks[2]))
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
	if pos.y<BOTTOM:
		if is_host:
			# The original spawn ring can be excavated. Stay within the protected
			# 2.6 m of lawn on either side of the bowl, in this arena's coordinates.
			var spot=ground((p.index%8-3.5)*.3,2.0 if p.index<8 else -2.0)
			_place_player(p,spot+Vector3.UP*.15)
			return
		# Stop client prediction at the bottom until the host's next snapshot.
		pos.y=BOTTOM
		body.velocity=Vector3.ZERO
	pos.x=clampf(pos.x,2-Terrain.HALF_SIZE,Terrain.HALF_SIZE-2)
	pos.z=clampf(pos.z,2-Terrain.HALF_SIZE,Terrain.HALF_SIZE-2)
	body.position=pos
	p.at=pos

func can_build(id,slot,at,brush=0.):
	var p=roster[id]
	if maxf(absf(at.x),absf(at.z))>Terrain.HALF_SIZE-3: return "Am Kartenrand"
	if at.distance_to(p.at)>45: return "Zu weit entfernt"
	var floor_y=terrain.floor_at(at.x,at.y+.7,at.z)
	if slot!=1 and (not is_finite(floor_y) or absf(floor_y-at.y)>.68): return "Boden anvisieren"
	if slot==7: return "" if pit_ready and pit==null else "Kern schon verbraucht"
	if at.length()<4.25: return "Festplatz freihalten"
	for gate in ENTRY:
		if Vector2(at.x,at.z).distance_to(gate)<3.6: return "Zugang freihalten"
	if slot==1:
		if terrain.preview_edit(at,brush if brush else DIG,false)>0: return ""
		return "Hier ist Fels, tiefer geht es nicht" if at.y<terrain.voxels.bedrock_at(at.x,at.z)+.6 else "Keine Erde"
	if slot==2:
		var vol=terrain.preview_edit(at,brush if brush else MOUND,true)
		if vol<=0: return "Kein Halt"
		if vol>p.earth+.001: return "Erst mehr Erde ausheben"
	else:
		if at.y<Water.LEVEL and terrain.voxels.in_water(at.x,at.z): return "Fundament unter Wasser"
		var tower=TOWER_ACTIONS.find(slot)
		if tower<0 or p.gold<COST[tower]: return "Zu wenige Festmarken"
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
		if not add:
			p.stats.dug+=amount
			fair.excavate(p,at,radius)

func act(id,slot,at):
	if not roster.has(id) or not at.is_finite() or slot<1 or slot>15: return
	var p=roster[id]
	if p.down>0 or p.cool>0: return
	p.cool=.16
	var tower=TOWER_ACTIONS.find(slot)
	if slot in [1,2,7] or tower>=0:
		var reason=can_build(id,slot,at)
		if reason:
			notice.emit(id,reason)
			return
	if slot<=7 and p.slot==slot: p.until=age+.10
	if slot==12:
		caves.brace(id,at)
	elif slot==1 or slot==2:
		var add=slot==2
		sculpt(p,at,MOUND if add else DIG,add)
		p.cool=.23
	elif tower>=0:
		p.gold-=COST[tower]
		announce(["put",TOWERS[tower],at,id,next_uid])
	elif slot==7:
		if at.length()>2.: announce(["roll",at,id])
	elif slot==8:
		if p.mark>0 or at.length()>Terrain.HALF_SIZE*1.5: return
		p.mark=1.2
		announce(["ping",at])
	elif slot==9:
		for q in roster.values():
			if q.down>0 and q.at.distance_to(p.at)<3:
				q.down=0.
				q.hp=65
				return
		if p.at.length()<5 and hp<bowl_limit and p.gold>=20:
			p.gold-=20
			hp=mini(bowl_limit,hp+80)
			return
		var plot=village.plot(p.at)
		if plot<0:
			notice.emit(id,"Nah am Napf für 20 Marken reparieren")
			return
		var price=village.PRICE[village.sites[plot].kind]
		var reason="Zu wenige Festmarken" if p.gold<price else village.obstacle(plot)
		if reason:
			notice.emit(id,reason)
			return
		p.gold-=price
		announce(["rebuild",plot])
	else:
		var uid=tower_at(at)
		if uid<0: return
		var obj=props[uid]
		if obj.at.distance_to(p.at)>45.:
			notice.emit(id,"Zu weit entfernt")
			return
		if obj.owner!=id:
			notice.emit(id,"Gehört einem Mitspieler")
			return
		if slot==11:
			p.gold+=Towers.refund(obj)
			announce(["erase",uid])
			return
		var price=Towers.upgrade_cost(obj)
		var branch=0
		if slot==15:
			price=village.repair_cost(obj)
		elif obj.level==2:
			if slot not in [13,14]: return
			branch=slot-12
		elif slot!=10: return
		if price<=0: return
		if p.gold<price:
			notice.emit(id,"Zu wenige Festmarken")
			return
		p.gold-=price
		announce(["repair_tower",uid] if slot==15 else ["boost",uid,branch])

func _break_parts(uid,gone,at):
	var p=props[uid]
	if uid==bridge_id:
		# Either bank can carry the remaining stones up to a gap. A severed
		# middle span loses both bearings, as does the arch without its key.
		var carried=[]
		var last=2*Bridge.REACH-2
		if "K_%d"%(last/2) not in gone:
			for side in [range(last+1),range(last,-1,-1)]:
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
	if p.kind=="pulverfass":
		p.hp=0
		powder.ignite(uid)
		return
	if p.kind=="schutt" or p.kind in GARDEN_HP:
		announce(["erase",uid])
		debris.disturb(p.at,p.extent.length()+1.)
		return
	var top=caves.braces.get(uid)
	announce(["smash",uid,next_uid,at])
	debris.disturb(p.at,p.extent.length()+1.)
	if top!=null: caves.inspect(top,3.)

func _hit(uid,amount,source,tower_id=-1,shooter=null):
	var e=enemies[uid]
	var dir=Vector3(sin(e.yaw),0,cos(e.yaw))
	if e.kind==1 and dir.dot(e.at.direction_to(source))>.3: amount*=.28
	if e.role==Thieves.ARMORED and tower_id>=0: amount*=.48
	if props.has(tower_id):
		var tower=props[tower_id]
		if roster.has(tower.owner): amount*=1.+.2*roster[tower.owner].perks[1]
		if not tower_results.has(tower_id):
			tower_results[tower_id]={"kind":tower.kind,"base":tower.base,"branch":tower.branch,"kills":0,"damage":0.}
		tower_results[tower_id].damage+=minf(e.hp,amount)
		if amount>=e.hp: tower_results[tower_id].kills+=1
		shooter=roster.get(tower.owner)
		if shooter:
			var record=tower_results[tower_id]
			var personal=record.damage-record.get("inherited",0.)
			if personal>shooter.stats.tower_damage:
				shooter.stats.tower_damage=personal
				shooter.stats.tower=Towers.name_of(tower)
	if shooter:
		shooter.stats.damage+=minf(e.hp,amount)
		if amount>=e.hp and e.kind!=Thieves.SMALL: shooter.stats.kills+=1
	total_damage+=minf(e.hp,amount)
	e.hp-=amount
	if e.hp>0: scatter_gear(uid,source)
	else:
		if guard.phase==guard.WATCH: guard.rage=minf(100.,guard.rage+3.)
		if e.kind!=Thieves.SMALL: _reward(e.bounty)
		announce(["defeat",uid])

# The whole team earns the same, whoever lands the last hit.
func _reward(share):
	# A thief can outlive its wave when the next one is called early.
	purse+=share
	var coins=floori(purse+.0001)
	purse-=coins
	for p in roster.values(): p.gold+=coins

func report():
	var best=tower_results.values()
	best.sort_custom(func(a,b): return a.damage>b.damage)
	return [hp,defeats,roundi(total_damage),best.slice(0,3)]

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
		var radius=Towers.reach(tower)
		var best=radius*radius
		var target=-1
		var focus_air=false
		var air_defence=Towers.hits_air(tower)
		for uid in enemies:
			var e=enemies[uid]
			var flying=airborne(e.kind)
			if flying and not air_defence: continue
			if not flying and (t==2 or focus_air): continue
			var d=tower.at.distance_squared_to(e.at)
			if d>radius*radius: continue
			if d<=best or (flying and not focus_air):
				best=d
				target=uid
				focus_air=flying
		if target<0:
			tower.cool=.13
			continue
		tower.cool=Towers.delay(tower)
		announce(["shoot",key,target,enemies[target].at,age])
		wildlife.scare(tower.at,tower.at,8.)

func _fly_projectiles():
	for i in range(projectiles.size()-1,-1,-1):
		var s=projectiles[i]
		var t=(age-s.launch)/s.duration
		if t<0:
			if not props.has(s.tower): projectiles.remove_at(i)
			continue
		# Follow a moving target, or finish the arc at its last known position.
		if enemies.has(s.target): s.aim=enemies[s.target].at
		var end=s.aim+Vector3.UP
		if t>=1.:
			projectiles.remove_at(i)
			if s.has("art"): s.art.queue_free()
			if show_visuals: TowerArt.impact(self,s,end)
			if is_host: _impact(s)
		elif show_visuals:
			if not s.has("art"):
				s.art=TowerArt.projectile(self,s.kind)
				sound.emit("plopp")
			s.art.position=s.origin.lerp(end,t)+Vector3.UP*(4.*s.arc*t*(1.-t))
			TowerArt.animate_projectile(s.art,s.kind,s.origin,end,t,age)

func _impact(s):
	wildlife.scare(s.aim,s.aim,9. if s.kind==3 else 5.)
	if s.kind==3: _crater(s.aim,2.25)
	# Capture the tier at launch so upgrading or selling mid-flight cannot change it.
	var extra=maxi(0,s.level-3)
	var radius=4.
	if s.kind==3: radius+=extra
	elif s.kind in [4,5]: radius=0. if extra==0 else 1.+extra
	elif s.kind in [0,7]: radius=0.
	for uid in [s.target] if radius==0. else enemies.keys():
		if not enemies.has(uid): continue
		var e=enemies[uid]
		if radius>0.:
			if s.kind not in [4,8] and (s.kind==2)!=airborne(e.kind): continue
			if e.at.distance_squared_to(s.aim)>radius*radius: continue
		match s.kind:
			1: e.slow=2.4
			3: launch(uid,s.aim,5.7)
			5: announce(["coating",uid,5,age+(.53 if big_enemy(e.kind) else 1.52)])
			6:
				# Refresh the embers without restarting the half-second damage clock.
				var pulse=e.scorch.next if e.coating.has(6) else age+.5
				e.scorch={"next":pulse,"amount":s.damage*.5,"tower":s.tower,"origin":s.origin}
				announce(["coating",uid,6,age+3.+extra])
			7: _repel(e,s.origin,10.+extra*1.25)
			8:
				# A broad gust sends the whole group in the same direction.
				_repel(e,e.at+s.origin-s.aim,7.2+extra)
			9:
				announce(["coating",uid,9,age+(.48 if big_enemy(e.kind) else 1.06)+extra*.19])
				launch(uid,e.at-Vector3(sin(e.yaw),0,cos(e.yaw)),3.8)
		_hit(uid,s.damage,s.origin,s.tower)

# Absolute deadlines survive late joins. Only the host deals burn damage.
func _tower_effects(uid,_dt):
	var e=enemies[uid]
	if e.coating.is_empty(): return true
	if is_host and e.coating.has(6):
		var burn=e.scorch
		while burn.next<=minf(age,e.coating[6])+.00001:
			burn.next+=.5
			_hit(uid,burn.amount,burn.origin,burn.tower)
			if not enemies.has(uid): return false
	for kind in e.coating.keys():
		var remaining=e.coating[kind]-age
		if show_visuals: TowerArt.coat(self,e,kind,remaining)
		if remaining<=0.:
			e.coating.erase(kind)
			if kind==6: e.erase("scorch")
	return e.flight!=Vector3.ZERO or not (e.coating.has(5) or e.coating.has(9))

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
	# Lower the chosen ledge. Digging only at head height in a deep shaft
	# would repeatedly hollow out the same empty pocket below it.
	var cut=dest
	if dest.y>e.at.y+.88:
		cut.y=maxf(e.at.y+2.05,dest.y+.95)
	elif dest.y<e.at.y-.88:
		# Logs cannot be dug away. Kick in the deck to get down from it.
		var deck=_deck(e.at)
		if deck>=0:
			announce(["drop_logs",deck])
			return
		cut=e.at+Vector3.UP*.95
	else:
		cut=e.at.lerp(dest,.5)+Vector3.UP*1.48
	if terrain.preview_edit(cut,1.65,false)>0:
		announce(["earth",cut,1.65,false])

func _walk_floor(at):
	var floor_y=terrain.floor_at(at.x,at.y+1.,at.z)
	if at.y>=Map.BRIDGE.y-1. and bridge_at(at):
		floor_y=maxf(Map.BRIDGE.y,floor_y)
	var deck=_deck(at)
	if deck>=0: floor_y=maxf(floor_y,log_bridges[deck][0].y)
	return floor_y

# Index of the highest log bridge that carries someone at this place, or -1.
func _deck(at):
	var best=-1
	for i in log_bridges.size():
		var span=log_bridges[i]
		if at.y<span[0].y-.9: continue
		var line=Geometry3D.get_closest_point_to_segment(Vector3(at.x,span[0].y,at.z),span[0],span[1])
		if Vector2(at.x-line.x,at.z-line.z).length()<=.75 and (best<0 or span[0].y>log_bridges[best][0].y): best=i
	return best

# A metre-wide route cell can straddle the lip of a tunnel. If the centre
# of a step misses the lip, the other foot can still stand on the route.
# Otherwise the same corner drops the column back into the tunnel forever.
func _footing(at,step_y):
	var y=_walk_floor(at)
	if not is_finite(y) or (absf(y-step_y)<.35 and absf(y-at.y)<.35): return y
	var support=_walk_floor(Vector3(roundf(at.x),step_y,roundf(at.z)))
	# One route step rises at most .88m, plus .45m for the half-cell approach.
	if absf(support-step_y)<=.88 and absf(support-at.y)<=1.33 and absf(support-y)>.45:
		return support
	return y

func place_logs(start:Vector3,end:Vector3):
	log_bridges.append([start,end])
	var deck=StaticBody3D.new()
	add_child(deck)
	deck.position=(start+end)*.5
	deck.basis=Basis.looking_at(end-start)
	var length=start.distance_to(end)+.7
	collider(deck,Vector3.DOWN*.14,Vector3(.74,.14,length*.5))
	if show_visuals: raiders.lay(deck,length)
	raiders.decks.append(deck)
	raiders.rebuild()

func airborne(kind:int):
	return kind==2 or kind==9

func big_enemy(kind:int):
	return kind==4 or kind==10

func scatter_gear(uid:int,source:Vector3):
	var e=enemies[uid]
	if e.lost or e.role!=Thieves.ORDINARY or e.kind not in [0,1,3,6] or e.hp>e.full*.55 or uid%4==0: return
	announce(["scatter",uid,source])

# A glove can throw a thief more than twelve metres out of range. On
# returning it braces for a short hop instead of repeating the same trip.
func _repel(e,origin,power):
	if e.landing>0. and age<e.landing+12.: power*=.12
	elif e.kind==Thieves.SHIELD or e.role==Thieves.ARMORED: power*=.58
	launch(e.uid,origin,power)

func launch(uid:int,origin:Vector3,power:float):
	if not is_host or not enemies.has(uid): return
	var e=enemies[uid]
	if e.flight!=Vector3.ZERO: return
	# A throw interrupts the action anchored to the previous position.
	if e.stage==1 and e.kind==Thieves.MOLE:
		announce(["raider_stage",uid,2])
	elif e.stage==1 and e.kind==Thieves.LOGGER:
		announce(["raider_stage",uid,0])
	var away=e.at-origin
	away.y=0.
	if away.length()<.05: away=Vector3.RIGHT.rotated(Vector3.UP,uid*2.39)
	if big_enemy(e.kind): power*=.32
	announce(["launch",uid,(away.normalized()*.76+Vector3.UP)*power])

func _tumble(e,dt):
	var before=e.at
	e.at+=e.flight*dt
	e.flight.y-=18.*dt
	var limit=Terrain.HALF_SIZE-1.
	e.at.x=clampf(e.at.x,-limit,limit)
	e.at.z=clampf(e.at.z,-limit,limit)
	var y=terrain.height_at(e.at.x,e.at.z)+4. if airborne(e.kind) else _walk_floor(e.at)
	if not is_finite(y):
		# The horizontal arc would enter solid ground. Rebound off the wall
		# instead of falling through the bottom of the map.
		e.at=before
		e.flight.x*=-.28
		e.flight.z*=-.28
		y=_walk_floor(before)
		if not is_finite(y): y=terrain.height_at(before.x,before.z)
	if (e.flight.y<=0. and e.at.y<=y) or age>=e.landing:
		e.at.y=maxf(e.at.y,y)
		announce(["grounded",e.uid,e.at])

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

func _at_bowl(kind,at):
	return at.length()<CONTACT or (airborne(kind) and Vector2(at.x,at.z).length()<2.4)

func _march(e,dt):
	if e.flight!=Vector3.ZERO:
		_tumble(e,dt)
		return
	var at=e.at
	e.slow-=dt
	e.cool-=dt
	e.skill-=dt
	var speed=SPEED[e.kind]*(.45 if e.slow>0 else 1.)
	speed*=1.+minf(.42,.012*maxi(0,e.wave-4))
	if e.role==Thieves.SPRINTER: speed*=1.7
	if e.role==Thieves.PAVER: raiders.fill_trench(e)
	if e.kind==Thieves.MOLE and raiders.burrow(e): return
	if e.kind==Thieves.LOGGER and raiders.harvest(e,speed,dt): return
	if e.kind==Thieves.BALLOON or e.kind==Thieves.KING or e.role==Thieves.HUNTER:
		raiders.barrage(e)
		if e.kind==Thieves.KING: speed*=1.+e.stage*.25
	var step:Vector4
	if not airborne(e.kind):
		step=routes.step(at)
		var y=_footing(at,step.y)
		if is_finite(y) and at.y>y+.45:
			e.at.y=move_toward(at.y,y,dt*11.)
			return
		if is_finite(y): at.y=y
		if routes.on_road(at): speed*=1.2 if Vector2(at.x,at.z).length()<Map.TOWN else RUN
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
			e.target=at
			announce(["warning","pfiff",at])
		if e.rush>0:
			e.rush-=dt
			if e.rush>2: return
			speed*=3.
			# Tear up the ground in the wake of a charge. Blasting the
			# current footing repeatedly strands the boss under a bridge.
			if e.target.distance_squared_to(at)>=6.25 and at.length()>6:
				_crater(e.target,1.7)
				e.target=at
	if _at_bowl(e.kind,at):
		if _crowded(at,at):
			e.at=at.rotated(Vector3.UP,dt*.85)
		if e.cool<=0:
			hp=maxi(0,hp-(35 if big_enemy(e.kind) else (2 if e.kind==Thieves.SMALL else 6)))
			e.cool=1.1
		return
	for p in roster.values():
		if p.down<=0 and at.distance_squared_to(p.at)<3.2 and e.cool<=0:
			p.hp-=14
			if p.hp<=0: p.down=9.
			e.cool=1.2
			break
	var dest=Vector3.ZERO
	if airborne(e.kind):
		dest.y=4
		at=at.move_toward(dest,dt*speed)
		at.y=terrain.height_at(at.x,at.z)+4
	else:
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
		var y=_footing(next,step.y)
		# A narrow pocket between metre-spaced route samples may end at a
		# solid wall below the planned path. Open it at the actual contact.
		if not is_finite(y):
			_breach(e,Vector4(next.x,at.y,next.z,-1.),dt)
			return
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
		if a.y>Map.BRIDGE.y-1. and bridge_at(a): floor_y=Map.BRIDGE.y+.76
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
				_hit(id,200,a,-1,roster.get(pit.owner))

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
	if in_range and (target!=Vector3.ZERO or hp<bowl_limit-60): act(id,9,p.at)
	if p.cool>0: return
	for enemy in enemies.values():
		if enemy.at.distance_to(p.at)<14:
			p.yaw=atan2(p.at.x-enemy.at.x,p.at.z-enemy.at.z)
			p.slot=0
			p.alt=false
			p.tap=(p.at+fruit.EYE).direction_to(enemy.at+Vector3.UP)
			return
	# Cover the scout before investing in branching upgrades.
	var slot=3+((wave+absi(id))%4 if wave>=FIRST_GLIDER else absi(id)%2)
	var owned=[]
	for obj in props.values():
		if obj.tower>=0 and obj.owner==id: owned.append(obj)
	var air_raid=Waves.air_raid(wave) or Waves.air_raid(wave+1)
	if unguarded_sky() or (air_raid and not owned.any(func(t): return Towers.hits_air(t))):
		slot=5
	else:
		for obj in owned:
			if obj.level>=5 or (obj.level>1 and owned.size()<2): continue
			if p.gold<Towers.upgrade_cost(obj) or p.at.distance_to(obj.at)>45.: continue
			var branch=13+(absi(id)+obj.base)%2
			act(id,branch if obj.level==2 else 10,obj.at)
			return
	if p.gold<COST[slot-3]: return
	for j in 10:
		var offset=Vector3(0,0,-random.randf_range(6,15)).rotated(Vector3.UP,random.randf_range(-1.85,.35))
		var spot=ground(offset.x,offset.z)
		if can_build(id,slot,spot)=="" and not _on_route(spot):
			act(id,slot,spot)
			break

func tick(dt):
	age+=dt
	weather.tick(dt)
	beavers.tick(dt)
	if is_host and not powder.fuses.is_empty(): powder.tick()
	birds.tick(dt)
	wildlife.tick()
	if pools: pools.tick(dt)
	raiders.tick()
	village.tick(dt)
	if routes_dirty and Time.get_ticks_msec()-last_rebuild>=90:
		rebuild()
		if is_host: wildlife.recheck()
	if not is_host:
		for uid in enemies:
			var e=enemies[uid]
			if not e.coating.is_empty(): _tower_effects(uid,dt)
			e.cool-=dt
			e.skill-=dt
		fruit.tick(dt)
		debris.tick(dt)
		_fly_projectiles()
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
			time_to_spawn=Waves.interval(wave,waiting+sent)
	for uid in enemies.keys():
		if enemies.has(uid) and _tower_effects(uid,dt): _march(enemies[uid],dt)
	if wave>0: guard.tick(dt)
	_fly_projectiles()
	_fire(dt)
	_roll(dt)
	terrain.end_batch()

func finale(won):
	if not show_visuals: return
	var ending=preload("res://ending.gd").new()
	add_child(ending)
	ending.setup(self,won)

func render(dt,me):
	if not show_visuals: return
	if is_instance_valid(wheel) and terrain.voxels.in_water(Map.MILL.x,Map.MILL.y+4.): wheel.rotate_x(dt*.47)
	for prop in props.values():
		if prop.tower>=0: TowerArt.idle(prop,dt,age)
	if knoedel: guard.render(dt)
	village.render(dt,roster.get(me))
	for id in roster:
		var p=roster[id]
		if not is_host and id!=me: p.body.position=p.body.position.lerp(p.server_at,minf(dt*14,1))
		p.art.rotation.y=p.yaw+PI
		p.art.rotation.x=lerpf(p.art.rotation.x,1.1 if swimming(p.at) else 0.,minf(dt*5.,1.))
		p.art.position.y=sin(p.art.rotation.x)*1.03
		p.art.rotation.z=1.45 if p.down>0 else 0.
		Avatar.animate(p,dt,age)
	for e in enemies.values():
		e.node.animate(e,dt,_at_bowl(e.kind,e.at))
	if pit!=null:
		var way=(pit.at-pit.body.position)*Vector3(1,0,1)
		pit.body.position=pit.at
		if way.length()>.001: pit.body.rotate(Vector3.UP.cross(way).normalized(),way.length()/.76)
