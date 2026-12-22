extends SceneTree
## Driven by lan.py. Each process runs the production scene on its own ENet peer.

func _initialize() -> void:
	root.add_child.call_deferred(preload("res://main.tscn").instantiate())
	root.add_child.call_deferred(Controls.new())


class Controls extends Node:
	var game
	var phase := "lobby"
	var witnesses := {}

	func failed(reason: String) -> void:
		if phase == "host departure" and game.state == "home" and not game.room.lan:
			print("LAN_CLOSED")
			get_tree().quit()
		else:
			push_error("LAN %s: %s" % [phase, reason])
			get_tree().quit(1)

	@rpc("any_peer", "reliable")
	func witnessed() -> void:
		witnesses[multiplayer.get_remote_sender_id()] = true

	func _ready() -> void:
		name = "Controls"
		game = get_node("/root/Kirschtal")
		game.room.failed.connect(failed)
		get_tree().create_timer(65).timeout.connect(func(): failed("timeout"))
		var args := OS.get_cmdline_user_args()
		var count := int(args[0])
		var role := args[1]
		if role == "host":
			if game.room.adapter_label("utun6", "utun6") != "VPN · utun6" or game.room.adapter_label("en0", "Wi-Fi") != "Wi-Fi":
				failed("Tunnel and local interface labels")
				return
			game.host_lan()
			print("LAN_OPEN")
		else:
			game.join_lan("127.0.0.1")
		if role == "late":
			phase = "late join"
			while game.state != "play": await get_tree().process_frame
			var me := multiplayer.get_unique_id()
			var loaded = game.mine
			if game.building or loaded.wave != 1 or loaded.enemies.is_empty() or not game.humans.has(me):
				failed("Missing running wave")
				return
			var inherited = loaded.roster[me]
			var tower = loaded.tower_at(loaded.ground(-6, -6))
			if inherited.bot or inherited.earth <= 0 or tower < 0 or loaded.props[tower].owner != me:
				failed("Missing previous player's inventory or tower")
				return
			if loaded.props[tower].level != 3 or loaded.props[tower].kind != "bienenstock":
				failed("Missing tower specialization after late join")
				return
			print("TERRAIN ", loaded.terrain.checksum())
			# Wait out the previous bot's action cooldown before the new player digs.
			await get_tree().create_timer(.6).timeout
			game.sync.action(1, loaded.ground(11, -8))
			await check_takeover(loaded, count)
			while game.state != "end": await get_tree().process_frame
			game.leave()
			print("LAN_LATE_LEFT")
			get_tree().quit()
			return
		while game.state != "room" or game.humans.size() != count: await get_tree().process_frame
		if not game.room.lan or not game.online or not game.humans.has(multiplayer.get_unique_id()):
			failed("Invalid LAN roster")
			return
		if role == "rejoin":
			phase = "host departure"
			game.ready_lobby()
			return
		if role == "host":
			while not game.humans.values().all(func(h): return h.ready): await get_tree().process_frame
			game.launch()
			if multiplayer.multiplayer_peer.refuse_new_connections:
				failed("Room locked during play")
				return
		else:
			game.ready_lobby()

		phase = "guest dig"
		while game.state != "play": await get_tree().process_frame
		var arena = game.mine
		if role == "dig":
			game.sync.action(3, arena.ground(-6, -6))
			while arena.tower_at(arena.ground(-6, -6)) < 0: await get_tree().physics_frame
			for upgrade in [10, 14]:
				await get_tree().create_timer(.3).timeout
				game.sync.action(upgrade, arena.ground(-6, -6))
			await get_tree().create_timer(.25).timeout
			game.sync.action(1, arena.ground(8, 3))
		while not arena.dirt_revision or not arena.roster.values().any(func(p): return p.earth > 0):
			await get_tree().physics_frame
		print("TERRAIN ", arena.terrain.checksum())
		phase = "wave"
		if role == "host":
			while not arena.roster.values().all(func(p): return p.ready or p == arena.roster[1]):
				await get_tree().physics_frame
		if not game.building:
			failed("Readiness bypassed")
			return
		game.ready_for_wave()
		while game.building or arena.enemies.is_empty(): await get_tree().physics_frame
		if role == "dig":
			game.leave()
			print("LAN_LEFT")
			get_tree().quit()
			return

		phase = "AI takeover"
		while not arena.roster.values().any(func(p): return p.bot): await get_tree().physics_frame
		if role == "host":
			while witnesses.size() < count-2: await get_tree().process_frame
			witnesses.clear()
			print("LAN_LATE_READY")
		else:
			witnessed.rpc_id(1)
		await check_takeover(arena, count)
		if role == "host":
			while witnesses.size() < count-1: await get_tree().process_frame
			arena.hp = 0
			while game.state != "end" or game.humans.size() != count-1: await get_tree().process_frame
			game.replay()
			if multiplayer.multiplayer_peer.refuse_new_connections:
				failed("Room still locked after rematch")
				return
			print("LAN_REMATCH")

		phase = "rejoin"
		while game.state != "room" or game.humans.size() != count: await get_tree().process_frame
		if role == "host":
			while not game.humans.values().all(func(h): return h.ready): await get_tree().process_frame
			game.leave()
			print("LAN_COMPLETE")
			get_tree().quit()
		else:
			phase = "host departure"
			game.ready_lobby()

	func check_takeover(arena, count: int) -> void:
		phase = "takeover input"
		while arena.dirt_revision < 2: await get_tree().physics_frame
		var tower = arena.tower_at(arena.ground(-6, -6))
		if arena.roster.size() != count or arena.roster.values().any(func(p): return p.bot) or tower < 0:
			failed("Wrong number of players after takeover")
			return
		var owner = arena.props[tower].owner
		if not game.humans.has(owner) or arena.roster[owner].earth <= 0:
			failed("Tower not transferred to a player")
			return
		print("TAKEOVER ", owner, " ", arena.terrain.checksum())
		phase = "early wave"
		if multiplayer.is_server():
			while arena.waiting > 0: arena._spawn()
			while not arena.roster.values().all(func(p): return p.ready or p == arena.roster[1]):
				await get_tree().physics_frame
			if arena.wave != 1 or arena.roster[1].ready:
				failed("The previous ready vote carried over to a new wave")
				return
		else:
			while not game.available_wave(arena): await get_tree().physics_frame
		game.ready_for_wave()
		while arena.wave == 1: await get_tree().physics_frame
		if game.building or arena.wave != 2 or not arena.enemies.has(0) or arena.cleared != 0:
			failed("Early launch lost the previous wave")
			return
		if multiplayer.is_server():
			while witnesses.size() < count-1: await get_tree().process_frame
			witnesses.clear()
			for enemy in arena.enemies.values():
				if enemy.wave == 1: arena._hit(enemy.uid, 1000, Vector3.ZERO)
		else:
			witnessed.rpc_id(1)
		while arena.cleared == 0: await get_tree().physics_frame
		if arena.cleared != 1 or arena.wave != 2:
			failed("A guest missed the wave clear during an overlapping wave")
			return
		if not multiplayer.is_server(): witnessed.rpc_id(1)
