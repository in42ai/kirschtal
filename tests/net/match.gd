extends SceneTree
## Only the controls are scripted. The production main scene owns the match.

func _initialize() -> void:
	root.add_child.call_deferred(preload("res://main.tscn").instantiate())
	root.add_child.call_deferred(Controls.new())


class Controls extends Node:
	var game
	var me := 0
	var phase := "lobby"
	var replaced := false
	var resumed := false
	var replayed := {}

	func _ready() -> void:
		name = "Controls"
		game = get_node("/root/Kirschtal")
		game.room.opened.connect(func():
			game.set_mode(true)
			print("ADVERTISED ", game.room.nostr.identity.pub))
		game.room.failed.connect(func(reason):
			if phase == "replayed" and "Host" in reason:
				get_tree().quit()
			else:
				_fail(reason))
		var args := OS.get_cmdline_user_args()
		game.room.lan_interfaces = PackedStringArray(["127.0.0.1"])
		game.room.nostr_relays = PackedStringArray([args[0]])
		game.room.nostr_ice = []
		get_tree().create_timer(230).timeout.connect(func(): _fail("Timeout in " + phase))
		if args[1] == "host":
			game.host_nostr("Match", "")
			return
		if args[2] == "late": phase = "late"
		game.browse_games()
		while true:
			for entry in game.games:
				if not entry.lan and entry.id == args[1] and entry.players < 16:
					if entry.title != "Match" or entry.locked:
						_fail("Wrong game listing")
						return
					game.join_game(entry, "")
					return
			await get_tree().process_frame

	func _fail(reason: String) -> void:
		push_error(reason)
		get_tree().quit(1)

	func _process(_dt: float) -> void:
		if phase == "late" and game.state == "play":
			me = multiplayer.get_unique_id()
			if me != 17 or not game.duel or game.mine.wave != 1 or game.building or game.mine.enemies.is_empty():
				_fail("Expected to join the first wave in progress")
				return
			print("WAVE ", me)
			phase = "battle"
		if phase == "lobby" and game.state == "room" and game.duel:
			me = multiplayer.get_unique_id()
			if me == 1:
				if game.humans.size() != 16: return
				for player in game.humans.values():
					if not player.ready: return
				game.launch()
			else:
				game.ready_lobby()
			phase = "start"

		if phase == "start" and game.state == "play" and game.building:
			if game.mine.roster.size() != 8 or game.humans.size() != 16:
				_fail("Expected 16 humans in two teams of eight")
				return
			for id in game.mine.roster:
				if game.humans[id].side != game.mine.team or game.mine.roster[id].bot:
					_fail("Wrong roster")
					return
			if me == 1:
				phase = "wait_for_guests"
			else:
				if me % 2 == 0: game.toggle_auto_wave()
				else: game.ready_for_wave()
				phase = "ready"
		if phase == "wait_for_guests":
			if not game.building:
				_fail("Guests bypassed host readiness or never became ready")
				return
			for a in game.arenas:
				for id in a.roster:
					if id != 1 and not a.roster[id].ready: return
			print("READY 15 guests, automatic and manual")
			game.ready_for_wave()
			phase = "ready"
		if phase == "ready" and not game.building and not game.mine.enemies.is_empty():
			if me == 16:
				game.leave()
				print("LEFT 16")
				get_tree().quit()
				return
			print("WAVE ", me)
			phase = "battle"
		if phase == "battle":
			for a in game.arenas:
				if a.roster.has(16) and a.roster[16].bot and not replaced:
					replaced = true
					print("BOT 16 ", a.team, " ", a.roster[16].nickname)
				if a.roster.has(17) and not resumed:
					if a.roster.size() != 8 or a.roster.has(16) or a.roster[17].bot:
						_fail("Late join changed team size or left the AI in control")
						return
					resumed = true
					print("RESUMED 17 ", a.team, " ", a.roster[17].nickname)
			if game.state == "end":
				if (me == 1 or me == 17 or replaced) and not resumed:
					_fail("Missing human takeover")
					return
				phase = "end"
				if me == 1:
					await get_tree().create_timer(1).timeout
					game.replay()
		if phase == "end" and game.state == "room":
			if game.auto_wave or game.humans.size() != 16 or game.humans.has(16) or not game.humans.has(17) or not game.arenas.is_empty():
				_fail("Lobby not restored")
				return
			phase = "replayed"
			print("REPLAY ", me)
			if me != 1: lobby_seen.rpc_id(1)

	@rpc("any_peer", "reliable")
	func lobby_seen() -> void:
		replayed[multiplayer.get_remote_sender_id()] = true
		if replayed.size() == 15:
			print("COMPLETE match")
			game.leave()
			get_tree().quit()
