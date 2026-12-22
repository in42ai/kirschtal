extends SceneTree
# Drive a complete match with ordinary purchases and no changes to game balance.
func _initialize():
	call_deferred("run")

func run():
	var game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	seed(8751)
	game.solo()
	game.set_physics_process(false)
	var a=game.mine
	var plan=[
		[[3,4,-6],[3,-6,-6],[3,-8,3]],
		[[10,-6,-6]],
		[[5,5,0]],
		[[3,9,-2],[10,4,-6]],
		[[10,5,0]],
		[[4,1,-9]],
		[[3,-1,6]],
		[[10,9,-2]],
		[[3,-2,-10]],
	]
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
			for order in plan[a.wave-1]:
				game.sync.action(order[0],a.ground(order[1],order[2]))
				for i in 12: game._physics_process(1./60)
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
