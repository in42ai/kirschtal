extends SceneTree

func _initialize() -> void:
	root.add_child.call_deferred(Probe.new())


class Probe extends Node:
	const Arena = preload("res://arena.gd")
	const SIDES = [{1:false, 2:false, 3:false}, {4:false}]
	var room := preload("res://net/room.gd").new()
	var sync := preload("res://net/sync.gd").new()
	var arenas := []
	var local
	var me := 0
	var count := 0
	var playing := false
	var finished := false
	var notices := []
	var saw_motion := false
	var saw_attack := false
	var saw_egg := false
	var saw_seed := false
	var age := 0.0

	func _ready() -> void:
		name = "SyncTest"
		add_child(room)
		sync.name = "Sync"
		add_child(sync)
		sync.message.connect(func(text): notices.append(text))
		room.failed.connect(_failed)
		get_tree().create_timer(30).timeout.connect(func(): _failed("Timeout"))
		var args := OS.get_cmdline_user_args()
		room.nostr_relays = PackedStringArray([args[0]])
		room.nostr_ice = []
		if args[1] == "host":
			room.opened.connect(func(): print("ADVERTISED ", room.nostr.identity.pub))
			room.host_nostr("Sync", "")
		else:
			room.joined.connect(room.joined_lobby)
			room.joined.connect(func(): connected.rpc_id(1))
			room.join_nostr({"id":args[1], "title":"Sync", "locked":false}, "")

	func _failed(reason: String) -> void:
		if finished and reason.contains("Host"):
			get_tree().quit()
		else:
			push_error(reason)
			get_tree().quit(1)

	@rpc("any_peer", "reliable")
	func connected() -> void:
		count += 1
		if count == 3:
			count = 0
			room.lock()
			setup.rpc()

	@rpc("authority", "call_local", "reliable")
	func setup() -> void:
		me = multiplayer.get_unique_id()
		for i in SIDES.size():
			if me != 1 and not SIDES[i].has(me): continue
			var a = Arena.new()
			a.position.x = 340 * i
			add_child(a)
			a.setup(181, i, SIDES[i], me, me == 1)
			if a.roster.has(3):
				var swimmer = a.roster[3]
				swimmer.at = Vector3(0, -2.23, 73)
				swimmer.body.position = swimmer.at
			arenas.append(a)
			if a.local_side: local = a
		sync.bind(arenas)
		if me == 3:
			local.terrain.edit(local.ground(104,104), 2.5, false)
		if me != 1:
			loaded.rpc_id(1)

	@rpc("any_peer", "reliable")
	func loaded() -> void:
		count += 1
		if count != 3: return
		count = 0
		begin.rpc()
		for a in arenas:
			a.hp = 505 + a.team
			a.wildlife.hit(a.team)
			if a.team == 0:
				var hare = a.wildlife.gold_id
				a.wildlife.paths[hare].return_at = a.age
				a.wildlife.tick()
				a.wildlife.hit(hare, a.roster[3])
			for uid in a.props.keys():
				var house = a.props[uid]
				if house.kind != "haus": continue
				for key in (["S_NW","S_SE","S_NE"] if a.team else ["W_S_0_1","D_0"]):
					a._damage(uid,120,house.body.transform*house.parts[key].form.bounds.get_center())
				break
			a.announce(["arrive", 1, 0, a.ground(0,-29), 100])
			if a.team == 0:
				var uid = a.next_uid
				a.announce(["put", "muehle", a.ground(-8,4), 2, uid])
				a._hit(1, 120, a.props[uid].at, uid)
			else:
				a.announce(["defeat", 1])
			a.announce(["arrive", 10+a.team, 2, a.ground(0,-42), 73+a.team])
			a.enemies[10+a.team].anger = 3.2
			a.enemies[10+a.team].cool = 1.2
			a.enemies[10+a.team].skill = 9.0
			a.announce(["roll", a.ground(4,4)])
			a.flash(Vector3.UP, Vector3.ZERO, Color.WHITE)
		await get_tree().create_timer(5).timeout
		for i in [2,3,4]:
			var a = arenas[1 if i == 4 else 0]
			var ruins := {}
			for uid in a.props:
				if a.props[uid].kind == "schutt": ruins[uid] = a.props[uid].body.transform
			verify.rpc_id(i, a.terrain.section_hashes(), a.roster[i].at, a.props.size(), ruins)

	@rpc("authority", "call_local", "reliable")
	func begin() -> void:
		playing = true
		if me == 2:
			sync.choose(1)
			sync.action(1, local.fair.buried.values()[0]+Vector3.UP*.48)
		if me == 3:
			sync.action(3, Vector3.ZERO)
		if me == 4:
			sync.action(3, local.ground(-7,1))

	func _physics_process(dt: float) -> void:
		if not playing: return
		if me == 2 and age < 1 and age + dt >= 1:
			local.roster[me].body.position.x += 4
		if me == 1 and age < 2 and age + dt >= 2:
			var fallen = local.roster[2]
			fallen.body.position.y = local.BOTTOM - 2.0
			fallen.body.velocity.y = -48
		age += dt
		var move := Vector3.RIGHT if me == 2 and age < .5 else Vector3.ZERO
		if me == 3: move = Vector3.DOWN
		var p = local.roster[me]
		if me == 2:
			p.trigger = Vector3(1,1,0).normalized() if age < 1.5 else Vector3.ZERO
		if me == 4:
			p.alt = true
			p.trigger = Vector3.BACK if age <= dt else Vector3.ZERO
		sync.input_move(move, .3, false)
		if me != 1:
			local.walk(local.roster[me], dt)
		for a in arenas:
			a.tick(dt)
		var thief = local.enemies.get(10+local.team)
		if thief and thief.cool > 0 and thief.skill > 6: saw_attack = true
		if local.roster.has(2) and local.roster[2].pulse > 0 and local.roster[2].shooting:
			saw_seed = true
		for egg in local.fruit.eggs.values():
			if egg.body.position.z > 8: saw_egg = true
		for piece in local.debris.moving.values():
			if piece.target.origin.distance_to(piece.body.position) > .02: saw_motion = true

	@rpc("authority", "reliable")
	func verify(hashes: PackedInt64Array, position: Vector3, props: int, ruins: Dictionary) -> void:
		if me != 4:
			var uid = local.tower_at(local.ground(-8,4))
			var record = local.tower_results.get(uid)
			if not record or record.kills != 1 or record.damage != 100:
				_failed("Missing live tower statistics")
				return
		elif not local.tower_results.is_empty():
			_failed("Received other team's tower statistics")
			return
		# Falling rubble makes animals hide for a moment. Only a hit keeps them away for longer.
		var hunted := [0,1].filter(func(id): return local.wildlife.paths[id].get("return_at",0.) >= local.wildlife.RESPAWN)
		if hunted != [local.team]:
			_failed("Animal hit applied to the wrong arena")
			return
		if saw_seed != (me != 4) or saw_egg != (me == 4) or not local.fruit.eggs.is_empty():
			_failed("Missing team-specific seeds or egg movement and detonation")
			return
		if not saw_motion or ruins.is_empty():
			_failed("Missing movement or settlement of debris")
			return
		for uid in ruins:
			if not local.props.has(uid) or not ruins[uid].is_equal_approx(local.props[uid].body.transform):
				_failed("Different resting pose of debris " + str(uid))
				return
		print("Shared rubble ", ruins.size())
		if local.terrain.section_hashes() != hashes or local.props.size() != props:
			_failed("World mismatch")
			return
		var p = local.roster[me]
		if me == 2 and (p.at.length() > 2.6 or absf(p.at.y) > .2 or absf(p.body.velocity.y) > .5):
			_failed("Guest did not land beside the bowl after a fall")
			return
		if me == 3 and position.y > -5.0:
			_failed("Diving input did not reach host")
			return
		if p.at.distance_to(position) > .3 or (me == 2 and p.at.distance_to(p.home) < 2):
			_failed("Position mismatch %s, expected %s" % [p.at,position])
			return
		if me == 3 and p.gold != 140 + local.wildlife.GOLD_BONUS:
			_failed("Missing gold hare reward for guest")
			return
		if me == 2 and (p.worn.x != 2 or not (p.owned & 2)):
			_failed("Missing fox hat")
		if (me == 2 and (p.earth <= 0 or p.gold != 140 + local.fair.LOOT - local.fair.PRICE[1])) or (me == 4 and p.gold != 100):
			_failed("Budget mismatch %s %s" % [p.earth, p.gold])
			return
		if notices.size() != int(me == 3) or local.defeats != 1 or local.hp != 505 + local.team:
			_failed("Wrong team or notice %s, defeats %d, health %d" % [notices, local.defeats, local.hp])
			return
		var e = local.enemies.get(10+local.team)
		if local.enemies.size() != 1 or not e or e.hp != 73 + local.team or e.anger < 2 or not saw_attack:
			_failed("Enemy mismatch")
			return
		if not local.pit or local.pit.at == local.pit.start:
			_failed("Cherry pit mismatch")
			return
		finished = true
		sync.clear()
		print("MATCH ", me)
		done.rpc_id(1)

	@rpc("any_peer", "reliable")
	func done() -> void:
		count += 1
		if count == 3:
			print("COMPLETE sync")
			sync.clear()
			room.leave()
			get_tree().quit()
