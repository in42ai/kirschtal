extends SceneTree
## Exercise a real offline run, with an isolated checkpoint for this process.
const SaveGame = preload("res://save_game.gd")
const WorldState = preload("res://net/world_state.gd")
var path := "user://test-save-%d.sav" % OS.get_process_id()
var failures := 0


func _initialize():
	run.call_deferred()


func check(ok, detail):
	if not ok:
		push_error(detail)
		failures += 1


func build(game):
	game.humans = {1:{"side":0, "ready":true}}
	game._start([{1:false}], 870)
	game.building = true
	game.remaining = 13.75
	var a = game.mine
	a.cleared = 5
	a.prepare(6)
	var p = a.roster[1]
	p.gold = 415
	p.earth = 3.25
	for item in [0, 3, 5]:
		a.fair.choose(1, item, 0)
	a.fair.choose(1, a.fair.offers(p)[0], 5)
	a.announce(["treasure", a.fair.buried.keys()[0], p.index])
	a.announce(["earth", a.ground(-12, 4), 2.5, false])
	a.announce(["earth", Vector3(9, -4, 0), 3.35, false])
	a.announce(["brace", a.next_uid, Vector3(7, -6.5, 0), 5.0])
	var tower = a.next_uid
	a.announce(["put", "muehle", a.ground(9, 6), 1, tower])
	a.announce(["boost", tower, 0])
	a.announce(["boost", tower, 2])
	a._damage(tower, 34, a.props[tower].at)
	if game.camera:
		game.camera.toggle()
		game.camera.select(3)
		game.camera.distance = 47.
		game.camera.yaw = 0.125
		game.camera.focus = Vector3(9, 1, -6)
	return tower


func fight(game, tower):
	game.building = false
	game.auto_wave = true
	var a = game.mine
	var p = a.roster[1]
	a.begin()
	a.age = 187.4
	a.weather.phase = 0.6
	a.time_to_spawn = 1.8
	a._reward(1.42)
	a.wildlife.tick()
	a.birds.tick(0.)
	a.wildlife.hit(0)
	for i in 12: a._spawn()
	var mole = a.enemies[9]
	mole.at = a.ground(-12, 0)
	mole.skill = 0.
	check(a.raiders.burrow(mole), "mole starts digging")
	a.enemies[0].at = a.ground(8, 11)
	a.enemies[0].bounty = 2.125
	a._hit(0, 4, p.at, tower)
	a._fire(0.1)
	a.enemies[1].scorch = {"amount":3., "next":a.age+0.3, "tower":tower, "origin":p.at}
	a.announce(["coating", 1, 6, a.age+1.25])
	a.guard.next_hit[1] = a.age+1.
	a.raiders.young.append([a.ground(-16, 5), 14, 6])
	a.announce(["soil", [AABB(Vector3(-12, 3, 0), Vector3.ONE)], a.next_uid])
	for id in a.props:
		if a.props[id].kind == "pulverfass":
			a.powder.ignite(id)
			break
	a.announce(["roll", a.ground(0, -17), 1])
	a._roll(0.65)
	a.pit.hit[1] = true
	a.pit_ready = true
	p.slot = 0
	p.trigger = Vector3.FORWARD
	p.aim_distance = 13.
	p.alt = true
	a.fruit.fire(1, p)
	p.next_edit = a.age + 0.15
	p.next_seed = a.age + 0.08
	p.body.velocity = Vector3(0, 2.4, -1.6)


func run():
	var game = preload("res://main.tscn").instantiate()
	root.add_child(game)
	game.set_physics_process(false)
	check(SaveGame.clear(path) == OK and not SaveGame.exists(path), "empty slot")
	check(SaveGame.resume(game, path) == ERR_FILE_NOT_FOUND, "missing checkpoint")
	var tower = build(game)
	var gold = game.mine.roster[1].gold
	var checksum = game.mine.terrain.checksum()
	check(SaveGame.write(game, path) == OK, "save during construction")
	check(SaveGame.summary(path) == {"wave":6, "building":true, "bots":0}, "checkpoint summary")
	game.online = true
	check(SaveGame.write(game, path) == ERR_UNAVAILABLE, "reject online world")
	game.online = false
	game.bots = 1
	check(SaveGame.write(game, path) == ERR_UNAVAILABLE, "reject bot world")
	game.bots = 0
	game._clear_game()
	if SaveGame.resume(game, path) != OK:
		push_error("cannot resume build phase")
		quit(1)
		return
	var p = game.mine.roster[1]
	check(game.mine.terrain.checksum() == checksum, "changed terrain sections")
	check(game.building and game.remaining == 13.75 and game.mine.cleared == 5, "phase and progress")
	check(p.worn == Vector3i(1, 4, 6) and p.next_bonus == 10 and p.gold == gold, "gear, perk and allowance once")
	check(game.mine.props[tower].level == 3 and game.mine.props[tower].branch == 2, "specialized tower")
	if game.camera:
		check(game.camera.overhead and game.camera.slot == 3 and game.camera.distance == 47., "camera and slot")
		check(game.camera.focus == Vector3(9, 1, -6) and game.camera.yaw == 0.125, "map focus and rotation")
		game.camera.toggle()
		game.camera.select(0)
		game.camera.update(0.)
	fight(game, tower)
	game.paused = true
	game.mine.process_mode = Node.PROCESS_MODE_DISABLED
	var before = WorldState.capture(game.mine, true)
	check(SaveGame.write(game, path) == OK and not SaveGame.summary(path).building, "replace with live checkpoint")
	game._clear_game()
	if SaveGame.resume(game, path) != OK:
		push_error("cannot resume combat")
		quit(1)
		return
	var a = game.mine
	var after = WorldState.capture(a, true)
	for key in before:
		check(before[key] == after[key], "combat snapshot mismatch " + key)
	check(game.auto_wave and not game.building and a.guard.next_hit.has(1), "combat mode and guard")
	check(not a.wildlife.positions.has(0), "hunted animal remains hidden until its return")
	check(a.is_host and is_same(a.fruit.eggs[1].shooter, a.roster[1]), "restored egg owner")
	var hp = a.enemies[1].hp
	var barrel = a.powder.fuses.keys()[0]
	var total = a.total_damage
	check(a.projectiles.size() == 1 and not a.debris.moving.is_empty(), "flight in progress")
	a._hit(2, 9999, a.roster[1].at)
	for i in 36:
		await physics_frame
		a.tick(1.0/60.)
	check(a.enemies[1].hp < hp and a.total_damage > total, "burn and projectiles still inflict damage")
	check(a.enemies[9].drill > before.thieves[9].drill, "mole continues along the same tunnel")
	check(not a.props.has(barrel) and a.raiders.young.is_empty(), "burning barrel and queued slime")
	check(a.fruit.serial == 1 and a.next_thief > 12, "serials continue")
	var file := FileAccess.open(path, FileAccess.READ_WRITE)
	file.seek_end(-1)
	var last := file.get_8()
	file.seek_end(-1)
	file.store_8(last ^ 1)
	file.close()
	check(SaveGame.exists(path) and SaveGame.summary(path).is_empty(), "reject damaged checkpoint")
	check(SaveGame.resume(game, path) == ERR_FILE_CORRUPT and game.mine == a, "reject before replacing game")
	check(SaveGame.clear(path) == OK and not SaveGame.exists(path), "clear checkpoint")
	game.leave()
	print("SAVE_GAME failures ", failures)
	if failures: quit(1)
	else: game.close_game()
