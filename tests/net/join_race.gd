extends SceneTree
# Drive a duel through a cancelled download, two simultaneous joins, a team
# expansion and edits while the clients are still receiving their baseline.
func _initialize():
	root.add_child.call_deferred(preload("res://main.tscn").instantiate())
	root.add_child.call_deferred(Controls.new())

class Controls extends Node:
	var game
	var reported := {}

	func fail(reason):
		push_error(reason)
		get_tree().quit(1)

	func _ready():
		name = "Controls"
		game = get_node("/root/Kirschtal")
		game.room.failed.connect(fail)
		get_tree().create_timer(50).timeout.connect(func(): fail("join timeout"))
		var role = OS.get_cmdline_user_args()[1]
		if role == "race-host": await host()
		else: await guest(role)

	func host():
		game.host_lan()
		game.set_mode(true)
		game.set_bots(1)
		game.launch()
		for a in game.arenas:
			a.terrain.begin_batch()
			for x in [-42,-24,-8,8,24,42]:
				for z in [-9,12,24]:
					a.announce(["earth",a.ground(x,z),1.25,false])
			a.terrain.end_batch()
		print("RACE_OPEN")
		while game.catchup.pending.is_empty(): await get_tree().process_frame
		while not game.catchup.pending.is_empty(): await get_tree().process_frame
		if game.humans.size()!=1 or not game.arenas[1].roster[-1].bot:
			fail("Cancelled download used a seat")
			return
		print("CANCELLED")
		while game.catchup.pending.size()<2: await get_tree().process_frame
		for a in game.arenas:
			a.announce(["earth",a.ground(8,3),1.65,false])
			a.announce(["put","muehle",a.ground(-6,-6),1,a.next_uid])
		game.ready_for_wave()
		while reported.size()<2: await get_tree().process_frame
		if not game.catchup.pending.is_empty() or game.bots!=1 or game.humans.size()!=3:
			fail("Invalid human/AI count")
			return
		for a in game.arenas:
			if a.roster.size()!=2 or reported.get(a.team)!=a.terrain.checksum():
				fail("Divergent terrain or unequal teams")
				return
		print("RACE_PASS")
		finish.rpc()
		await get_tree().create_timer(.4).timeout
		get_tree().quit()

	func guest(role):
		game.join_lan("127.0.0.1")
		while game.state!="loading": await get_tree().process_frame
		if role=="cancel":
			game.leave()
			print("ABORTED")
			get_tree().quit()
			return
		# Hold network polling on the first window so both guests overlap.
		get_tree().multiplayer_poll=false
		await get_tree().create_timer(1.).timeout
		get_tree().multiplayer_poll=true
		while game.state!="play" or game.humans.size()!=3 or game.building or game.mine.enemies.is_empty():
			await get_tree().physics_frame
		var a=game.mine
		if not game.duel or a.roster.size()!=2 or a.roster[multiplayer.get_unique_id()].bot or a.tower_at(a.ground(-6,-6))<0:
			fail("Missing handover or edit during loading")
			return
		report.rpc_id(1,a.team,a.terrain.checksum())

	@rpc("any_peer","reliable")
	func report(team:int,checksum:int):
		reported[team]=checksum

	@rpc("authority","reliable")
	func finish():
		print("JOINED")
		get_tree().quit()
