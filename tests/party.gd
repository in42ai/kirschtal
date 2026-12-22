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
	var ticks=0
	while game.state=="play" and ticks<60*2000:
		if a.routes_dirty: a.rebuild()
		game._physics_process(1./60)
		ticks+=1
		if ticks%60==0: await process_frame
	print("COOP ",game.state,"  wave ",a.wave,"  hp ",a.hp,"  defeated ",a.defeats,"  seconds ",ticks/60)
	if game.state!="end" or a.roster.size()!=16 or a.defeats<=0:
		printerr("Cooperative match did not finish")
		for e in a.enemies.values():
			printerr(a.THIEVES[e.kind]," ",e.at," next ",a.routes.step(e.at)," floor ",a._walk_floor(e.at))
		quit(1)
		return
	game.replay()
	if game.state!="room" or game.bots!=15:
		quit(1)
		return
	game.leave()
	await process_frame
	quit()
