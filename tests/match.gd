extends SceneTree
# Drive a complete match with a trench, ordinary purchases and no changes to game balance.
func _initialize():
	call_deferred("run")

func run():
	var game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	seed(8751)
	game.solo()
	game.set_physics_process(false)
	var a=game.mine
	# One ring with a single opening leads all three lanes past the same towers.
	var ring=[]
	for i in 62:
		var angle=i*TAU/62
		if absf(angle_difference(angle,PI*.25))>=.35: ring.append(Vector2.from_angle(angle)*12.)
	var plan=[[3,8,3],[3,3,8],[3,-6,-6],[10,8,3],[5,5,0],[3,4,-6],[10,3,8],[10,5,0],[4,0,8.6],[3,-4,7],
		[10,4,-6],[3,8,-3],[10,-6,-6],[10,0,8.6]]
	var ticks=0
	var last_wave=0
	var expected=0
	while game.state=="play" and ticks<60*2000:
		if game.building:
			if a.wave==last_wave:
				printerr("Wave failed to start")
				quit(1)
				return
			last_wave=a.wave
			expected+=a.wave_size(a.wave)
			var chores=[]
			if a.wave==1: chores=ring.map(func(at): return a.ground.bind(at.x,at.y))
			# Loggers bridge the trench. Undermine the inner end of each deck.
			for span in a.log_bridges:
				if span[0].length()<22.: chores.append(func(): return a.ground(span[1].x,span[1].z)+Vector3.DOWN*.5)
			for spot in chores:
				game.sync.action(1,spot.call())
				for i in 15: game._physics_process(1./60)
			if a.routes_dirty: a.rebuild()
			if a.wave==1:
				var lengths=a.ENTRY.map(func(gate): return a.routes.path(a.ground(gate.x,gate.y)))
				if lengths[0].size()<120 or lengths[0][-1].length()>1.:
					printerr("Trench does not lengthen the route: ",lengths[0].size())
					quit(1)
					return
			while plan:
				var order=plan[0]
				var at=a.ground(order[1],order[2])
				var tower=a.TOWER_ACTIONS.find(order[0])
				if order[0]==10:
					var uid=a.tower_at(at)
					if uid<0: # Lost to a bomb.
						plan.pop_front()
						continue
					tower=a.props[uid].tower
				var gold=a.roster[1].gold
				if gold<a.COST[tower]: break
				plan.pop_front()
				game.sync.action(order[0],at)
				for i in 12: game._physics_process(1./60)
				if a.roster[1].gold>=gold:
					printerr("Purchase failed ",order)
					quit(1)
					return
			game.ready_for_wave()
			print("WAVE ",a.wave,"  HP ",a.hp,"  gold ",a.roster[1].gold,"  defeated ",a.defeats,"  elapsed ",ticks/60)
		game._physics_process(1./60)
		ticks+=1
		if ticks%60==0: await process_frame
	print("RESULT ",game.state,"  wave ",a.wave,"  hp ",a.hp,"  defeated ",a.defeats,"  seconds ",ticks/60)
	if game.state!="end" or a.wave!=9 or a.hp<=0 or a.defeats!=expected:
		for e in a.enemies.values(): print("Blocked ",e.at," next ",a.routes.step(e.at))
		quit(1)
		return
	game.replay()
	if game.mine.wave!=1 or game.mine.hp!=600 or game.mine.dirt_revision!=0:
		quit(1)
		return
	game.leave()
	await process_frame
	print("REPLAY_OK")
	quit()
