extends SceneTree
## scripts/godot --headless --fixed-fps 60 --script ../tests/living_valley.gd

var failures=0
var game
var a
var guest
var eye

func _initialize():
	run.call_deferred()

func check(ok,label):
	if not ok:
		failures+=1
		push_error(label)

func capture(label,at,target):
	if not eye: return
	eye.position=at
	eye.look_at(target)
	for i in 4: await process_frame
	await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_png("/tmp/welt-"+label+".png")==OK,label)

func run():
	game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	game.humans={1:{"side":0,"ready":true}}
	game._start([{1:false}],8751)
	game.set_physics_process(false)
	game.set_process(false)
	game.ui.hide()
	a=game.mine
	guest=preload("res://arena.gd").new()
	root.add_child(guest)
	guest.position.x=340
	guest.setup(a.seed_value,0,{1:false},3,false)
	a.event_sent.connect(func(data): guest.apply_event(bytes_to_var(var_to_bytes(data))))
	if game.has_display:
		game.camera.hands.hide()
		eye=Camera3D.new()
		a.add_child(eye)
		eye.current=true
		eye.fov=52
	await physics_frame
	await physics_frame
	await dams()
	await garden()
	await rain()
	game.leave()
	await process_frame
	if game.has_display: check(is_equal_approx(game.get_node("Sonne").light_energy,game.Weather.DAYLIGHT),"menu daylight")
	game.queue_free()
	await process_frame
	await create_timer(.14).timeout
	print("LIVING VALLEY failures ",failures)
	quit(1 if failures else 0)

func dams():
	var lake=a.terrain.voxels
	var water=lake.water_mask().count(255)
	for i in 60:
		a.age+=1.
		a.beavers.tick(1.)
		if i==33 and eye:
			var target=a.beavers.animals[0].position+Vector3.UP*.43
			await capture("beaver",target+Vector3(1.8,.73,-1.7),target)
	check(a.dirt_revision==8,"two sets of four mud banks")
	check(lake.water_mask().count(255)<water and lake.in_water(0,73),"river narrows without draining the lake")
	check(guest.terrain.checksum()==a.terrain.checksum(),"dam terrain replicated")
	await capture("dam",Vector3(73,4,16.7),Vector3(76,-.7,20.7))
	var at=a.beavers.site(0,3)
	check(not lake.in_water(at.x,at.z),"beaver dam displaces water")
	a.announce(["earth",at,1.25,false])
	a.beavers.tick(1.)
	check(lake.in_water(at.x,at.z),"digging through the dam restores flow")
	if eye: check(not a.beavers.bundles[0][3].visible,"no hovering sticks")

func garden():
	var examples={}
	var barrels=[]
	for uid in a.props:
		var obj=a.props[uid]
		if obj.kind not in a.GARDEN_HP: continue
		examples[obj.kind]=uid
		if obj.kind=="pulverfass": barrels.append(uid)
	for kind in a.GARDEN_HP:
		check(examples.has(kind),"missing "+kind)
		if kind=="pulverfass" or not examples.has(kind): continue
		var uid=examples[kind]
		a._damage(uid,45,a.props[uid].at)
		check(not a.props.has(uid) and not guest.props.has(uid),"destroy "+kind)
	for first in barrels:
		var at=a.props[first].at
		for second in barrels:
			if second==first or a.props[second].at.distance_to(at)>=2.9: continue
			await capture("fuse",at+Vector3(1.3,1.5,2.4),at+Vector3.UP*.68)
			a.announce(["arrive",71,0,at+Vector3.RIGHT,500])
			a._damage(first,10,at)
			check(a.props[first].hp==8 and a.powder.fuses.is_empty(),"first shot damages barrel")
			a._damage(first,40,at)
			check(a.powder.fuses.has(first) and guest.props[first].hp==0,"lit fuse")
			a.age+=.25
			a.powder.tick()
			check(a.powder.fuses.has(second),"blast lights adjacent fuse")
			check(a.enemies[71].hp<500 and guest.enemies[71].flight.y>0.,"blast damages and launches enemies")
			a.age+=.25
			a.powder.tick()
			check(not guest.props.has(first) and not guest.props.has(second),"replicated chain reaction")
			return
	check(false,"no neighbouring barrels")

func rain():
	var weather=a.weather
	a.age=0.
	weather.tick(.1)
	a.blood=true
	var liquid=a.pools if eye else preload("res://blood.gd").new(a)
	var puff=Node3D.new()
	a.add_child(puff)
	var house=a.props.values().filter(func(p): return p.kind=="haus")[0]
	var out=house.body.basis.z
	var front=house.at+out*(house.extent.z+.46)
	puff.position=a.ground(front.x,front.z)+Vector3.UP*1.3
	var rng=RandomNumberGenerator.new()
	rng.seed=1234
	liquid.drops.burst(puff,a.terrain.voxels,1.,rng)
	check(not liquid.drops.drips.is_empty(),"droplets stick to a house wall")
	for i in 9: liquid.tick(liquid.STEP)
	puff.hide()
	await capture("wall",puff.position+out*1.5+Vector3(.2,.36,.2),puff.position)
	for i in 51: liquid.tick(liquid.STEP)
	var mass=0.
	for value in liquid.depth.values(): mass+=value
	check(liquid.drops.drips.is_empty() and absf(mass-liquid.DEPTH_PER_UNIT)<.0001,"wall drops join the ground liquid")
	a.age=32.
	weather.tick(.1)
	check(weather.rain==1. and not weather.storm,"gentle rain")
	await capture("rain",Vector3(10,4,0),Vector3(2,2,-12))
	for i in 90: liquid.tick(liquid.STEP)
	var washed=0.
	for value in liquid.depth.values(): washed+=value
	check(washed<mass*.85,"rain speeds up absorption")
	if not eye: liquid.dispose()
	a.wave=5
	a.age=56.
	weather.tick(10.)
	check(weather.rainbow==1. and weather.rain==0. and weather.dusk==1.,"evening rainbow")
	await capture("bow",Vector3(0,2,-9),Vector3(0,34,-72))
	a.age=83.
	weather.tick(.3)
	check(weather.fog==1.,"fog rolls in")
	await capture("fog",Vector3(-18,3,-4),Vector3(-25,1.3,-8))
	a.age=115.05
	weather.tick(.3)
	check(weather.storm==1.,"thunderstorm")
	await capture("storm",Vector3(0,2,-9),Vector3(0,34,-72))
	a.wave=7
	a.age=172.
	weather.tick(10.)
	check(weather.night==1.,"nightfall")
	if eye:
		check(weather.flies.visible and weather.lanterns[0].visible,"lanterns and fireflies")
		await capture("night",Vector3(-18,3,-4),Vector3(-25,1.3,-8))
		a.put("muehle",a.ground(4,-9))
		await capture("tower",Vector3(3,2,-5),Vector3(4,1.3,-9))
