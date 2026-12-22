extends SceneTree

func _initialize():
	call_deferred("run")

func run():
	var game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	seed(1988)
	game.local_party()
	game.set_bots(14)
	game.launch()
	game.set_physics_process(false)
	var a=game.mine
	game.toggle_auto_wave()
	var ticks=0
	while game.state=="play" and a.cleared<10 and ticks<30*1800:
		if game.building:
			print("COOP wave ",a.wave,"  hp ",a.hp,"  elapsed ",ticks/30)
			if a.Waves.air_raid(a.wave) and a.unguarded_sky():
				printerr("No bot prepared for the air raid")
				quit(1)
				return
		if a.routes_dirty: a.rebuild()
		game._physics_process(1./30)
		ticks+=1
		if ticks%30==0: await process_frame
	print("COOP ",game.state,"  wave ",a.wave,"  hp ",a.hp,"  defeated ",a.defeats,"  seconds ",ticks/30)
	var lost=game.state=="end" and a.hp==0 and a.wave==10 and a.cleared==9
	var won=game.state=="play" and a.hp>0 and a.cleared==10 and a.wave==11
	if a.roster.size()!=16 or not (lost or won):
		printerr("Cooperative match did not resolve the second boss wave")
		for e in a.enemies.values():
			printerr(a.THIEVES[e.kind]," ",e.at," next ",a.routes.step(e.at)," floor ",a._walk_floor(e.at))
		quit(1)
		return
	for player in a.roster.values():
		if player.bot and player.next_bonus!=(15 if won else 10):
			printerr("AI missed a milestone")
			quit(1)
			return
	if won:
		a.hp=0
		game._progress(.01)
	if game.state!="end":
		quit(1)
		return
	game.replay()
	if game.state!="room" or game.bots!=15:
		quit(1)
		return
	game.leave()
	await process_frame
	quit()
