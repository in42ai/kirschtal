extends SceneTree
## Simultaneous player edits with all opponents alive and simulated on the host.

func _initialize() -> void:
	root.add_child.call_deferred(Load.new())


class MeasuredArena extends "res://arena.gd":
	var requests := 0
	var accepted := {}
	var pending := []
	var delays := []

	func act(id, slot, at):
		var start := Time.get_ticks_usec()
		var revision = dirt_revision
		super.act(id, slot, at)
		requests += 1
		if dirt_revision != revision:
			accepted[id] = accepted.get(id, 0) + 1
			pending.append(start)

	func rebuild():
		super.rebuild()
		# Terrain publishes the new collider before marking routes dirty.
		var now := Time.get_ticks_usec()
		for start in pending:
			delays.append(now - start)
		pending.clear()


class MeteredSync extends "res://net/sync.gd":
	var snapshot_bytes := 0

	func _pack(a) -> PackedByteArray:
		var data := super._pack(a)
		snapshot_bytes += data.size() * multiplayer.get_peers().size()
		return data


class Load extends Node:
	const PLAYERS := 16
	const ENEMIES := 150
	const ROUNDS := 24
	var room := preload("res://net/room.gd").new()
	var sync := MeteredSync.new()
	var arena := MeasuredArena.new()
	var me := 0
	var loaded := {}
	var active := false
	var finished := false
	var sample_at := 0
	var frame_times := []
	var echoes := []
	var turn := 0
	var updated := 0
	var positions := PackedVector3Array()
	var verified := {}
	var spraying := {}

	func _ready() -> void:
		name = "Load"
		Engine.max_fps = 60
		add_child(room)
		add_child(sync)
		add_child(arena)
		var args := OS.get_cmdline_user_args()
		room.nostr_relays = PackedStringArray([args[0]])
		room.nostr_ice = []
		room.failed.connect(_failed)
		room.opened.connect(func():
			_setup()
			print("ADVERTISED ", room.nostr.identity.pub))
		room.joined.connect(func():
			room.joined_lobby()
			_setup()
			_ready_on_guest.rpc_id(1))
		get_tree().create_timer(95).timeout.connect(func(): _failed("Timeout"))
		if args[1] == "host":
			room.host_nostr("Load", "")
		else:
			room.join_nostr({"id":args[1], "title":"Load", "locked":false}, "")

	func _setup() -> void:
		me = multiplayer.get_unique_id()
		var players := {}
		for id in range(1, PLAYERS+1):
			players[id] = false
		arena.setup(31711, 0, players, me, me == 1)
		arena.prepare(7)
		if me != 1:
			sync.bind([arena])

	func _failed(reason: String) -> void:
		if finished and reason.contains("Host"):
			get_tree().quit()
		else:
			push_error(reason)
			get_tree().quit(1)

	@rpc("any_peer", "reliable")
	func _ready_on_guest() -> void:
		loaded[multiplayer.get_remote_sender_id()] = true
		if loaded.size() != PLAYERS-1: return
		room.lock()
		sync.bind([arena])
		# Populate all three entrances in formations instead of waiting for wave pacing.
		for i in ENEMIES:
			var gate: Vector2 = arena.ENTRY[i % 3]
			var row := i / 3
			var pos = arena.ground(gate.x + row%10 - 4.5, gate.y + row/10 - 2)
			var kind := i % 3
			if kind == 2: pos.y += 4
			arena.announce(["arrive", i, kind, pos, arena.LIFE[kind]])
		start.rpc()

	@rpc("authority", "call_local", "reliable")
	func start() -> void:
		if arena.enemies.size() != ENEMIES:
			_failed("Missing reliable spawn")
			return
		for e in arena.enemies.values():
			positions.append(e.at)
		if me == 2:
			var before := arena.terrain.checksum()
			arena.terrain.edit(arena.ground(40,40), 1.65, false)
			if before == arena.terrain.checksum():
				_failed("Fault injection did not change terrain")
				return
			print("FAULT injected")
		active = true
		sample_at = Time.get_ticks_usec()
		if me != 1: return
		sync.snapshot_bytes = 0
		print("LOAD start")
		for n in ROUNDS:
			if n==2:
				# Drop a real building outside the enemy formation while all
				# clients keep digging. Compare the ruins after the collapse.
				for uid in arena.props.keys():
					var mill=arena.props[uid]
					if mill.kind!="muhlhaus": continue
					for key in ["S_NE","S_NW","S_SE"]:
						arena._damage(uid,120,mill.body.transform*mill.parts[key].form.bounds.get_center())
					print("FALL ",arena.debris.moving.size()," moving fragments")
					break
			await get_tree().create_timer(0.55).timeout
			stroke.rpc(n, Time.get_ticks_usec())
		while arena.requests < ROUNDS * PLAYERS or not arena.pending.is_empty() or echoes.size() < ROUNDS * (PLAYERS-1):
			await get_tree().physics_frame
		var elapsed := Time.get_ticks_usec() - sample_at
		stop.rpc()
		print("LOAD stop elapsed=%.2fs, snapshot payload=%.3f Mbit/s" % [elapsed/1e6, sync.snapshot_bytes * 8.0/elapsed])
		print("Host accepted ", arena.delays.size(), " / ", arena.requests, " edits, by ", arena.accepted.size(), " players")
		_report("Application round trip", echoes)
		_report("Headless host frame interval", frame_times)
		_report("Accepted edit to collider and rebuilt routes", arena.delays)
		if arena.accepted.size() != PLAYERS or arena.delays.size() < PLAYERS * ROUNDS * 0.8:
			_failed("Too few accepted edits")
			return
		if arena.delays[ceili(0.95 * arena.delays.size())-1] > 250000:
			_failed("Edit p95 above 250 ms")
			return
		# Keep publishing stationary snapshots while unordered samples drain.
		await get_tree().create_timer(1).timeout
		var final := PackedVector3Array()
		for e in arena.enemies.values():
			final.append(e.at)
		var debris:={}
		for uid in arena.props:
			if arena.props[uid].kind=="schutt": debris[uid]=arena.props[uid].body.transform
		print("SETTLED ",debris.size()," obstacles")
		verify.rpc(arena.dirt_revision, arena.terrain.section_hashes(), final, debris)

	func _report(label: String, samples: Array) -> void:
		samples.sort()
		var values := []
		for q in [0.50, 0.95, 0.99]:
			values.append(samples[ceili(q * samples.size())-1] * 0.001)
		print(label, " p50=%.2f p95=%.2f p99=%.2f ms" % values)

	@rpc("authority", "call_local", "reliable")
	func stroke(n: int, timestamp: int) -> void:
		var slot := me - 1
		var x := -24 + 16 * (slot % 4) + (n % 12 - 6) * 0.95
		var z := -24 + 16 * (slot / 4) + (n / 12) * 2 - 1
		sync.action(2 if n % 3 == 2 else 1, arena.ground(x,z))
		if me != 1: echo.rpc_id(1, timestamp)

	@rpc("any_peer", "reliable")
	func echo(timestamp: int) -> void:
		echoes.append(Time.get_ticks_usec() - timestamp)

	func _physics_process(dt: float) -> void:
		if not active: return
		var t: float = arena.age
		arena.roster[me].trigger = Vector3(cos(t), 1.5, sin(t)).normalized()
		sync.input_move(Vector3(cos(t), 0, sin(t)) * .13, t, false)
		if me != 1:
			arena.walk(arena.roster[me], dt)
		arena.tick(dt)
		for id in arena.roster:
			if arena.roster[id].shooting: spraying[id] = true
		if arena.enemies.size() != ENEMIES:
			_failed("Unexpected opponent count")
			return
		var changed := false
		for i in ENEMIES:
			var pos: Vector3 = arena.enemies[i].at
			if positions[i] != pos:
				positions[i] = pos
				changed = true
		if changed: updated += 1

	func _process(_dt: float) -> void:
		if not active or me != 1: return
		var now := Time.get_ticks_usec()
		if frame_times.is_empty():
			turn = sample_at
		frame_times.append(now - turn)
		turn = now

	@rpc("authority", "call_local", "reliable")
	func stop() -> void:
		active = false

	@rpc("authority", "reliable")
	func verify(revision: int, hashes: PackedInt64Array, final: PackedVector3Array, debris: Dictionary) -> void:
		if debris.size()<5:
			_failed("Missing collapsed mill")
			return
		for uid in debris:
			if not arena.props.has(uid) or not debris[uid].is_equal_approx(arena.props[uid].body.transform):
				_failed("Different rubble pose on peer "+str(me))
				return
		if revision != arena.dirt_revision or hashes != arena.terrain.section_hashes():
			_failed("Divergent terrain after automatic repair")
			return
		if spraying.size() != PLAYERS:
			_failed("Missing seed shots")
			return
		if updated < ROUNDS:
			_failed("Missing movement snapshots")
			return
		for i in ENEMIES:
			if arena.enemies[i].at.distance_to(final[i]) > 0.01:
				_failed("Final enemy positions differ by more than 1 cm")
				return
		print("MATCH ", me, " updates=", updated, " revision=", revision)
		finished = true
		done.rpc_id(1)

	@rpc("any_peer", "reliable")
	func done() -> void:
		verified[multiplayer.get_remote_sender_id()] = true
		if verified.size() == PLAYERS-1:
			print("COMPLETE ", PLAYERS, " players ", ENEMIES, " enemies")
			sync.clear()
			room.leave()
			get_tree().quit()
