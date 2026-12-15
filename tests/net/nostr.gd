extends SceneTree
## The coordinator runs the production scene on each peer, with loopback-only relays.

func _initialize() -> void:
	root.add_child.call_deferred(preload("res://main.tscn").instantiate())
	root.add_child.call_deferred(Controls.new())


class Controls extends Node:
	const TITLE := "Knödels Test"
	var game
	var phase := "connect"
	var witnesses := {}

	func failed(reason: String) -> void:
		if phase == "wrong password" and reason == "Falsches Passwort." and not game.online:
			print("WRONG_PASSWORD_REJECTED")
			get_tree().quit()
		elif phase == "host departure" and game.state == "home" and not game.online and "Host" in reason:
			print("NOSTR_CLOSED")
			get_tree().quit()
		else:
			push_error("Nostr %s: %s" % [phase, reason])
			get_tree().quit(1)

	@rpc("any_peer", "reliable")
	func saw_wave() -> void:
		witnesses[multiplayer.get_remote_sender_id()] = true

	func _ready() -> void:
		name = "Controls"
		game = get_node("/root/Kirschtal")
		game.room.failed.connect(failed)
		get_tree().create_timer(65).timeout.connect(func(): failed("timeout"))
		var args := OS.get_cmdline_user_args()
		var count := int(args[0])
		var host := args[1] == "host"
		var late := args[1] == "late"
		var password := OS.get_environment("KIRSCHTAL_TEST_PASSWORD")
		game.room.nostr_relays = args.slice(2)
		game.room.nostr_ice = []
		game.room.lan_interfaces = PackedStringArray(["127.0.0.1"])
		if host:
			game.host_nostr(TITLE, password)
			while game.state != "room": await get_tree().process_frame
			print("NOSTR_ADVERTISED")
		else:
			phase = "discover"
			game.browse_games()
			while true:
				var listings: Array = game.games.filter(func(item): return not item.lan)
				if not listings.is_empty():
					var entry: Dictionary = listings[0]
					if listings.size() != 1 or entry.title != TITLE or entry.locked != (password != "") or entry.duel:
						failed("Wrong or duplicate listing")
						return
					if not late or (entry.wave == 1 and entry.building and entry.players == count - 1):
						print("NOSTR_FOUND ", entry.wave, " ", entry.players)
						if args[1] == "wrong":
							phase = "wrong password"
							game.room.joined.connect(func(): failed("Unauthorized WebRTC connection"))
							game.join_game(entry, password + "-wrong")
							return
						game.join_game(entry, password)
						break
				await get_tree().process_frame

		for match_index in 2:
			phase = "lobby %d" % match_index
			if not late or match_index == 1:
				var initial := count-1 if match_index == 0 else count
				while game.state != "room" or game.humans.size() != initial:
					await get_tree().process_frame
				if not game.online or not game.humans.has(multiplayer.get_unique_id()) or not multiplayer.multiplayer_peer is WebRTCMultiplayerPeer:
					failed("Invalid WebRTC lobby")
					return
				if host:
					while not game.humans.values().all(func(h): return h.ready): await get_tree().process_frame
					game.launch()
					if multiplayer.multiplayer_peer.refuse_new_connections:
						failed("Room locked during play")
						return
				else:
					game.ready_lobby()
			phase = "wave %d" % match_index
			while game.state != "play" or not game.building: await get_tree().process_frame
			if match_index == 0:
				phase = "late join during construction"
				if host:
					game.sync.action(1, game.mine.ground(8, 3))
					print("NOSTR_LATE_READY")
				while game.mine.roster.size() != count: await get_tree().process_frame
				var me := multiplayer.get_unique_id()
				if game.mine.wave != 1 or game.mine.dirt_revision != 1 or not game.humans.has(me) or game.mine.roster[me].bot:
					failed("Missing build phase, terrain or human player")
					return
				print("TERRAIN ", game.mine.terrain.checksum())
			game.ready_for_wave()
			while game.building or game.mine.enemies.is_empty(): await get_tree().physics_frame
			print("WAVE ", match_index, " ", game.mine.roster.size())
			if host:
				while witnesses.size() < count - 1: await get_tree().process_frame
				witnesses.clear()
				if match_index == 0:
					game.mine.hp = 0
					while game.state != "end": await get_tree().process_frame
					if not multiplayer.multiplayer_peer.refuse_new_connections:
						failed("Room still open on results screen")
						return
					game.replay()
					if multiplayer.multiplayer_peer.refuse_new_connections:
						failed("Locked after rematch")
						return
			else:
				if match_index == 1: phase = "host departure"
				saw_wave.rpc_id(1)
		if host:
			# A native channel can close between two SceneMultiplayer polls.
			# The next physics tick must skip this guest even while still listed.
			var departing := multiplayer.get_peers()[0]
			var peer: WebRTCMultiplayerPeer = multiplayer.multiplayer_peer
			var channel: WebRTCDataChannel = peer.get_peer(departing).channels[0]
			channel.close()
			var until := Time.get_ticks_msec()+1500
			while channel.get_ready_state()==WebRTCDataChannel.STATE_OPEN and Time.get_ticks_msec()<until:
				OS.delay_msec(1)
			if departing in game.sync._guests(game.mine):
				failed("Closed channel still receives gameplay")
				return
			# A disconnect during map construction can precede the peer-left signal.
			game.start_wave(2)
			game.leave()
			print("NOSTR_COMPLETE")
			get_tree().quit()
