extends RefCounted
## Each round has its own shop, milestone choices and buried keepsakes.
const GoldHare=preload("res://gold_hare.gd")
const ITEMS=["Krone","Fuchs","Umhang","Biene","Minigun","Melone","Zitrone","Erdbeere"]
const TITLES=["Kirschkrone","Fuchsmütze","Ritterumhang","Bienenkostüm","Apfel-Minigun","Wassermelonen-Schrotflinte","Zitronenkanone","Erdbeerwerfer"]
const PRICE=[22,16,28,24,36,48,54,42]
const PERKS=["Kernkraft","Feinschliff","Rückenwind","Festkasse","Obsternte","Stärkung"]
const HARVEST=10
const BENEFITS=["+4 Schaden pro Kern","+20 % Turmschaden","+12 % Lauftempo","+80 Marken","+10 Marken je Welle (max. +20)","+100 Schüsselkapazität"]
const LOOT=30
var arena
var buried={}
var markers={}

func _init(world):
	arena=world

func setup():
	var rng=RandomNumberGenerator.new()
	rng.seed=arena.seed_value+74433
	for i in 8:
		for attempt in 24:
			var r=rng.randf_range(26.,31.) if i<2 else rng.randf_range(38.,88.)
			var offset=Vector2.RIGHT.rotated(rng.randf()*TAU)*r
			var at=arena.ground(offset.x,offset.y)
			if not arena._clear(at,1.3) or at.y<-.3: continue
			if buried.values().any(func(other): return at.distance_squared_to(other)<25.): continue
			buried[i]=at-Vector3.UP*.48
			break
	if not arena.show_visuals: return
	for id in buried:
		var root=Node3D.new()
		arena.add_child(root)
		root.position=buried[id]+Vector3.UP*.55
		var point=root.position
		var x=arena.terrain.height_at(point.x-.3,point.z)-arena.terrain.height_at(point.x+.3,point.z)
		var z=arena.terrain.height_at(point.x,point.z-.3)-arena.terrain.height_at(point.x,point.z+.3)
		root.quaternion=Quaternion(Vector3.UP,Vector3(x,.6,z).normalized())
		var cross=arena.model("schatzmarke")
		root.add_child(cross)
		cross.position.y=-.05
		cross.rotation.y=id*2.4
		for j in 3:
			var spark=GoldHare.star()
			root.add_child(spark)
			spark.position=Vector3(.3*cos(j*2.1),.3+j*.13,.3*sin(j*2.1))
			spark.scale=Vector3.ONE*.001
			var tw=spark.create_tween().set_loops()
			tw.tween_interval(.5*j+.2)
			tw.tween_property(spark,"scale",Vector3.ONE*.075,.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tw.parallel().tween_property(spark,"rotation:y",PI*.5,.65).from(0.)
			tw.tween_property(spark,"scale",Vector3.ONE*.001,.35)
			tw.tween_interval(1.4-.5*j)
		markers[id]=root

func excavate(p,at:Vector3,radius:float):
	for id in buried.keys():
		if at.distance_to(buried[id])<radius:
			arena.announce(["treasure",id,p.index])

func uncover(id,index):
	var at=buried[id]
	buried.erase(id)
	for p in arena.roster.values():
		if p.index==index: p.gold+=LOOT
	if not arena.show_visuals: return
	markers[id].queue_free()
	markers.erase(id)
	var chest=arena.model("schatz")
	arena.add_child(chest)
	chest.position=at
	var eye=arena.get_viewport().get_camera_3d()
	if eye:
		var dir=eye.global_position-chest.global_position
		chest.rotation.y=atan2(dir.x,dir.z)
	var open=chest.create_tween()
	open.tween_property(chest,"position:y",at.y+.7,.43).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	open.parallel().tween_property(chest,"scale",Vector3.ONE,.43).from(Vector3(1.22,.6,1.22)).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	open.tween_property(chest.get_node("Deckel"),"rotation:x",-1.92,.34).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	open.tween_interval(1.7)
	open.tween_property(chest,"scale",Vector3.ONE*.001,.41).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	open.tween_callback(chest.queue_free)
	for i in 14:
		var coin=arena.model("marke")
		chest.add_child(coin)
		coin.position=Vector3.UP*.55
		var flight=coin.create_tween()
		flight.tween_interval(.56+.035*i)
		flight.tween_property(coin,"position",Vector3(.77*cos(i*2.4),1.71+.17*(i%4),.54*sin(i*2.4)),.43)
		flight.parallel().tween_property(coin,"rotation:y",TAU*1.5,.66)
		flight.tween_property(coin,"scale",Vector3.ONE*.001,.23)
	var local=arena.roster.get(arena.multiplayer.get_unique_id())
	if local and local.index==index:
		arena.notice.emit(arena.multiplayer.get_unique_id(),arena.tr("Schatz gefunden! +%d Marken")%LOOT)
		arena.sound.emit("glocke")

func offers(p):
	if p.next_bonus>arena.cleared: return []
	var rng=RandomNumberGenerator.new()
	rng.seed=arena.seed_value+1009*p.next_bonus+31*p.index
	var options=range(PERKS.size())
	if p.perks[2]>=5: options.erase(2)
	if p.perks[4]>=2: options.erase(4)
	while options.size()>3: options.remove_at(rng.randi_range(0,options.size()-1))
	return options

func choose(id,item:int,milestone:int):
	if not arena.roster.has(id): return
	var p=arena.roster[id]
	if milestone>0:
		if p.next_bonus!=milestone or not item in offers(p): return
		arena.announce(["bonus",id,item])
		return
	if milestone<0 or item<0 or item>=ITEMS.size(): return
	if not arena.village.works("markt"):
		arena.notice.emit(id,arena.village.LOST.markt)
		return
	if not (p.owned & (1<<item)) and p.gold<PRICE[item]:
		arena.notice.emit(id,"Zu wenige Festmarken")
		return
	arena.announce(["outfit",id,item])

func bonus(p,item):
	p.next_bonus+=5
	p.perks[item]+=1
	if item==3: p.gold+=80
	if item==5:
		arena.bowl_limit+=100
		arena.hp+=100

static func category(item:int)->int:
	# Two hats, two costumes and any number of guns share three equipment slots.
	return mini(item/2,2)

func equip(p,item):
	if not (p.owned & (1<<item)):
		p.owned|=1<<item
		p.gold-=PRICE[item]
	var slot=category(item)
	p.worn[slot]=0 if p.worn[slot]==item+1 else item+1
	if p.art: arena.Avatar.dress(p.art,p.worn,p.index)
