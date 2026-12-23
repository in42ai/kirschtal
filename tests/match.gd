extends SceneTree
# Same trench, purchases and seed. Compare a static defense to a player
# using the starting pistol from the spawn point. No perks or free money.
func _initialize():
	call_deferred("run")

func run():
	var passive=await play(false)
	if passive==0: return
	var active=await play(true)
	if active==0: return
	print("RESULT passive ",passive,"  active ",active)
	if passive<6 or active<=passive or active<10:
		printerr("The detour must buy time and taking part in combat must extend the run")
		quit(1)
		return
	quit()

func aim(a):
	var p=a.roster[1]
	p.trigger=Vector3.ZERO
	var distance=24.
	for e in a.enemies.values():
		if p.at.distance_to(e.at)>=distance: continue
		distance=p.at.distance_to(e.at)
		var center=e.at+Vector3.UP*(1.55 if a.big_enemy(e.kind) else .94)
		p.trigger=(p.at+a.fruit.EYE).direction_to(center)

func site(a,slot,at):
	# Bomb craters and fallen logs can cover the intended footing.
	if a.can_build(1,slot,at)=="": return at
	for radius in [1.,2.,3.]:
		for i in 8:
			var spot=at+Vector3.RIGHT.rotated(Vector3.UP,i*TAU/8)*radius
			spot=a.ground(spot.x,spot.z)
			if a.can_build(1,slot,spot)=="": return spot
	return at

func closing(a):
	# Steps of the first lane within reach of the towers around the bowl.
	var gate=a.ENTRY[0]
	var path=a.routes.path(a.ground(gate.x,gate.y))
	if path.is_empty() or path[-1].length()>1.: return 0
	return Array(path).filter(func(at): return at.length()<22.).size()

func play(active):
	var game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	seed(8751)
	game.solo()
	game.set_physics_process(false)
	var a=game.mine
	# One ring with a single opening towards the farm road leads all three
	# lanes past the same towers.
	var ring=[]
	for i in 62:
		var angle=i*TAU/62
		if absf(angle_difference(angle,PI))>=.35: ring.append(Vector2.from_angle(angle)*12.)
	var sites={}
	var plan=[[3,8,3],[3,3,8],[3,-6,-6],[10,8,3],[5,5,0],[3,4,-6],[10,3,8],[10,5,0],[4,0,8.6],[3,-4,7],
		[10,4,-6],[3,8,-3],[10,-6,-6],[10,0,8.6]]
	# The strongest corner of the plan guards the opening.
	plan=plan.map(func(order):
		var spot=Vector2(order[1],order[2]).rotated(PI*.75)
		return [order[0],spot.x,spot.y])
	var ticks=0
	var last_wave=0
	var expected=0
	while game.state=="play" and ticks<60*2000:
		if game.building:
			a.roster[1].trigger=Vector3.ZERO
			if a.wave!=last_wave+1 or a.cleared!=last_wave or a.defeats!=expected:
				printerr("Wave progression mismatch ",a.wave,"  defeated ",a.defeats," expected ",expected)
				quit(1)
				return 0
			last_wave=a.wave
			expected+=a.wave_size(a.wave)
			var chores=[]
			var direct=closing(a)
			if a.wave==1: chores=ring.map(func(at): return a.ground.bind(at.x,at.y))
			# Loggers bridge the trench. Undermine the inner end of each deck.
			for span in a.log_bridges:
				if span[0].length()<22.: chores.append(func(): return a.ground(span[1].x,span[1].z)+Vector3.DOWN*.5)
			for spot in chores:
				game.sync.action(1,spot.call())
				for i in 15: game._physics_process(1./60)
			if a.routes_dirty: a.rebuild()
			if a.wave==1:
				var detour=closing(a)
				if detour<direct*2:
					printerr("Trench does not lengthen the route: ",direct," to ",detour)
					quit(1)
					return 0
			while plan:
				var order=plan[0]
				var key=Vector2(order[1],order[2])
				var at=a.ground(order[1],order[2])
				var tower=a.TOWER_ACTIONS.find(order[0])
				if order[0]==10:
					at=sites[key]
					var uid=a.tower_at(at)
					if uid<0: # Lost to a bomb.
						plan.pop_front()
						continue
					tower=a.props[uid].tower
				var gold=a.roster[1].gold
				if gold<a.COST[tower]: break
				if order[0]!=10:
					at=site(a,order[0],at)
					sites[key]=at
				plan.pop_front()
				game.sync.action(order[0],at)
				for i in 12: game._physics_process(1./60)
				if a.roster[1].gold>=gold:
					printerr("Purchase failed ",order," ",a.can_build(1,order[0],at))
					quit(1)
					return 0
			game.ready_for_wave()
			print("WAVE ",a.wave,"  HP ",a.hp,"  gold ",a.roster[1].gold,"  defeated ",a.defeats,"  elapsed ",ticks/60)
		# Do not let the wall-clock rebuild interval change the route with CI load.
		if a.routes_dirty: a.rebuild()
		if active and ticks%8==0: aim(a)
		game._physics_process(1./60)
		ticks+=1
		if ticks%60==0: await process_frame
	print("RESULT ",game.state,"  wave ",a.wave,"  hp ",a.hp,"  defeated ",a.defeats,"  seconds ",ticks/60)
	var reached=a.wave
	if game.state!="end" or a.hp>0 or a.cleared!=a.wave-1:
		for e in a.enemies.values(): print("Blocked ",e.at," next ",a.routes.step(e.at))
		quit(1)
		return 0
	game.replay()
	if game.mine.wave!=1 or game.mine.hp!=600 or game.mine.dirt_revision!=0:
		quit(1)
		return 0
	game.leave()
	game.queue_free()
	await process_frame
	print("REPLAY_OK")
	return reached
