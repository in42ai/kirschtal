extends SceneTree
# Transfer a remote arena to a new spectator and continue its reliable stream.
const Arena = preload("res://arena.gd")
const WorldState = preload("res://net/world_state.gd")
var host = Arena.new()
var guest = Arena.new()
var failures = 0


func _initialize():
	call_deferred("run")


func check(ok, detail):
	if not ok:
		push_error(detail)
		failures += 1


func find(kind):
	for id in host.props:
		if host.props[id].kind == kind: return id
	return -1


func center(prop, key):
	return prop.body.transform * prop.parts[key].form.bounds.get_center()


func build():
	host.cleared = 5
	host.prepare(6)
	host.fair.choose(2, 1, 0)
	host.fair.choose(2, host.fair.offers(host.roster[2])[0], 5)
	host.guard.phase = host.guard.CHASE
	host.guard.at = Vector3(3.2, 0, 7.1)
	host.guard.ends = 193.
	host.announce(["treasure",host.fair.buried.keys()[0],host.roster[2].index])
	host.begin()
	host.age = 187.4
	host.powder.ignite(find("pulverfass"))
	host.hp = 505
	host.defeats = 108
	host.roster[2].gold = 72
	host.roster[2].earth = 6.5
	host.roster[-1].hp = 72
	host.roster[-1].at = host.ground(8, 9)
	host.roster[-1].body.position = host.roster[-1].at
	host.announce(["earth", host.ground(-12, 4), 2.5, false])
	host.announce(["earth", Vector3(9, -4, 0), 3.35, false])
	host.announce(["brace", host.next_uid, Vector3(7, -6.5, 0), 5.0])
	host.announce(["soil", [AABB(Vector3(-12, 3, 0), Vector3.ONE)], host.next_uid])
	var house = find("haus")
	var wall = center(host.props[house], "W_S_0_1")
	var id = host.next_uid
	host._damage(house, 80, wall)
	host.announce(["land", id, host.debris.moving[id].body.transform, false])
	host._damage(house, 40, center(host.props[house], "W_S_0_2"))
	var tree = find("kirsche")
	id = host.next_uid
	host._damage(tree, 80, center(host.props[tree], "B_1"))
	host.announce(["land", id, Transform3D(Basis(Vector3.RIGHT, 1.3), Vector3(22, 1, 0)), true])
	host._damage(id, 17, host.props[id].at)
	for x in [9, 16]:
		var tower = host.next_uid
		var spot = host.ground(x, 6)
		host.announce(["put", "muehle", spot, -1, tower])
		host.announce(["boost", tower, 0])
		host.announce(["boost", tower, 2 if x == 9 else 1])
		host.announce(["boost", tower, 0])
		host.announce(["boost", tower, 0])
		host._damage(tower, 34, spot)
		if x == 16:
			id = host.next_uid
			host._damage(tower, 740, spot)
			host.announce(["land", id, host.debris.moving[id].body.transform, false])
	host._damage(host.bridge_id, 120, center(host.props[host.bridge_id], "K_8"))
	for i in 7: host._spawn()
	host.enemies[0].at = host.ground(8, 13)
	host._fire(0.1)
	check(host.projectiles.size() == 1, "tower shot in progress")
	host._hit(2, 16, Vector3.ZERO, find("bienenstock"))
	host.enemies[2].slow = 0.8
	host.announce(["pop", 3, host.birds.positions[3]])
	host.wildlife.tick()
	host.wildlife.hit(0)
	host.birds.tick(0.)
	host.wildlife.scare(host.birds.positions[0],host.birds.positions[0])
	host.announce(["egg", 7, Vector3(3, 1, 6), Vector3(-12, 8, 0), 2])
	host.announce(["roll", host.ground(0, -17), 2])
	host._roll(0.65)
	host.announce(["ping", host.ground(5, 5)])


func run():
	var players = {2:false, -1:true}
	root.add_child(host)
	host.position.x = 340
	host.setup(870, 1, players, 1, true)
	build()
	var state = WorldState.capture(host)
	check(not WorldState.restore(host, state), "join snapshots cannot replace the host")
	check(not state.has("solo"), "no saved simulation state on the wire")
	var raw = var_to_bytes(state)
	var compressed = raw.compress(FileAccess.COMPRESSION_ZSTD)
	var received = bytes_to_var(compressed.decompress(raw.size(), FileAccess.COMPRESSION_ZSTD))
	check(received.sections.size() > 0 and received.sections.size() < received.hashes.size(), "changed sections")
	check(not received.warnings.is_empty(), "pending cave warning")
	root.add_child(guest)
	guest.setup(870, 1, players, 3, false, [], true)
	var hashes = received.hashes.duplicate()
	received.hashes[0] += 1
	check(not WorldState.restore(guest, received), "reject mismatched terrain")
	received.hashes = hashes
	check(WorldState.restore(guest, received), "restore world")
	var second = bytes_to_var(var_to_bytes(WorldState.capture(guest)))
	for key in received:
		check(received[key] == second[key], "snapshot mismatch " + key)
	var barrel = find("pulverfass")
	check(guest.props[barrel].hp == 0, "barrel fuse burning")
	if guest.show_visuals:
		check(guest.props[barrel].art.has_node("Funke"), "fuse spark restored")
	check(host.props.keys() == guest.props.keys(), "obstacle ordering")
	check(guest.terrain.checksum() == host.terrain.checksum(), "terrain checksum")
	check(guest.roster[-1].body.position == host.roster[-1].at, "character position")
	check(guest.cleared == 5 and guest.pit.owner == 2, "completed wave and pit owner")
	check(not guest.birds.positions.has(3), "missing bird")
	check(guest.birds.alert.has(0), "alarmed bird on join")
	check(guest.wildlife.positions.has(guest.wildlife.gold_id), "golden hare on join")
	check(not guest.wildlife.positions.has(0), "hunted animal must stay hidden on join")
	check(guest.wildlife.positions[1].is_equal_approx(host.wildlife.positions[1]), "same trail on join")
	if guest.show_visuals:
		check(not guest.birds.flock[3].visible, "missing bird is hidden")
		check(not guest.caves.cracks.is_empty(), "cave cracks")
	host.event_sent.connect(func(data): guest.apply_event(bytes_to_var(var_to_bytes(data))))
	host.age += 1.0
	guest.age = host.age
	host._fly_projectiles()
	guest._fly_projectiles()
	check(guest.projectiles.is_empty() and host.enemies[0].hp < guest.enemies[0].hp, "only host applies tower damage")
	host._fire(1.0)
	check(guest.projectiles.size() == 1 and guest.projectiles[0].origin == host.projectiles[0].origin, "next shot replicated")
	host.announce(["defeat", 2])
	host.wildlife.hit(1)
	check(not guest.wildlife.positions.has(1), "animal hit forwarded")
	host.age += host.wildlife.RESPAWN
	guest.age = host.age
	host.wildlife.tick()
	guest.wildlife.tick()
	check(guest.wildlife.positions[1].is_equal_approx(host.wildlife.positions[1]), "same respawn on both peers")
	host.announce(["stop"])
	host.announce(["splat", 7, Vector3(3, 1, 6)])
	host.announce(["earth", host.ground(6, -8), 1.5, false])
	host.announce(["handover", -1, 3, host.roster[-1].at])
	check(guest.terrain.checksum() == host.terrain.checksum(), "next edit")
	check(guest.props[find("bienenstock")].owner == 3, "new owner")
	check(guest.pit == null and guest.enemies.size() == 6 and guest.fruit.eggs.is_empty(), "continued stream")
	await physics_frame
	guest.tick(1.0 / 60.0)
	guest.render(1.0 / 60.0, 3)
	print("WORLD_STATE failures ", failures, "  raw ", raw.size(), "  compressed ", compressed.size())
	quit(1 if failures else 0)
