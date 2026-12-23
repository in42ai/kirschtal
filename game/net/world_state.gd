extends RefCounted
## Rebuild one arena from its seeded map. A guest receives live updates after
## joining. Solo saves also need all timers and state to run the simulation.

const ARENA := ["age", "wave", "cleared", "lane", "waiting", "sent", "time_to_spawn", "defeats",
	"hp", "bowl_limit", "next_thief", "next_uid", "bridge_sections", "dirt_revision", "pit_ready"]
const PLAYER := ["at", "worn", "owned", "perks", "next_bonus", "home", "yaw", "hp", "gold", "earth", "down", "ready", "slot",
	"shooting", "alt", "next_egg", "impact", "pulse", "trace", "stats"]
const THIEF := ["kind", "wave", "role", "at", "yaw", "hp", "full", "slow", "anger", "rush", "cool", "skill",
	"flight", "landing", "stage", "timber", "lost", "coating"]
const SOLO_ARENA := ["purse", "bounty", "total_damage", "tower_results"]
const SOLO_PLAYER := ["cool", "mark", "next_seed", "next_edit", "until"]
const SOLO_THIEF := ["target", "bounty", "tree", "start", "drill", "scorch"]


static func _copy(source, fields: Array) -> Dictionary:
	var data := {}
	for key in fields:
		data[key] = source[key]
	return data


static func _piece(piece: Dictionary) -> Dictionary:
	var data := {"pose":piece.body.transform, "hp":piece.get("hp", 60)}
	if piece.material == "earth":
		data.size = piece.size
	elif piece.has("elements"):
		data.source = piece.source
		data.elements = piece.elements
	else:
		data.origin = piece.origin
	return data


static func capture(a, solo := false) -> Dictionary:
	var hashes: PackedInt64Array = a.terrain.section_hashes()
	var state := {
		"seed":a.seed_value, "team":a.team, "arena":_copy(a, ARENA),
		"hashes":hashes, "sections":a.terrain.changed_sections(hashes),
		"players":{}, "props":{}, "pieces":{}, "thieves":{}, "eggs":{}, "projectiles":[],
		"wildlife":a.wildlife.paths.duplicate(true),
		"buried":a.fair.buried.duplicate(), "log_bridges":a.log_bridges.duplicate(true),
		"bombs":a.raiders.bombs.duplicate(true),
		"guard":_copy(a.guard, ["phase", "rage", "at", "yaw", "ends"]),
		"alert":a.birds.alert.duplicate(), "birds":a.birds.away.duplicate(), "warnings":a.caves.pending.duplicate(),
	}
	for id in a.roster:
		state.players[id] = _copy(a.roster[id], PLAYER).duplicate(true)
		state.players[id].velocity = a.roster[id].body.velocity
	for id in a.props:
		var p = a.props[id]
		var data := {"kind":p.kind, "hp":p.hp}
		if p.tower >= 0:
			data.merge(_copy(p, ["at", "owner", "level", "branch", "cool"]))
			data.tower_base = p.base
			if not solo and a.tower_results.has(id): data.record = a.tower_results[id].duplicate()
		elif p.kind == "stuetze":
			data.at = p.at
			data.height = p.extent.y * 2.0
		elif p.kind == "schutt":
			state.pieces[id] = _piece(p.piece)
		elif p.has("parts"):
			data.parts = {}
			for key in p.parts:
				data.parts[key] = p.parts[key].hp
		state.props[id] = data
	for id in a.debris.moving:
		var piece = a.debris.moving[id]
		state.pieces[id] = _piece(piece)
		if solo:
			var motion := _copy(piece, ["start", "rest", "speed", "hit"]).duplicate(true)
			motion.velocity = piece.body.linear_velocity
			motion.spin = piece.body.angular_velocity
			state.pieces[id].motion = motion
	for id in a.enemies:
		var e = a.enemies[id]
		var thief := _copy(e, THIEF)
		if solo:
			for key in SOLO_THIEF:
				if e.has(key): thief[key] = e[key]
		state.thieves[id] = thief.duplicate(true)
	for shot in a.projectiles:
		var flight = shot.duplicate()
		flight.erase("art")
		state.projectiles.append(flight)
	for id in a.fruit.eggs:
		var egg = a.fruit.eggs[id]
		state.eggs[id] = [egg.body.position, egg.body.velocity, egg.fuse]
	if a.pit != null:
		state.pit = _copy(a.pit, ["end", "at", "velocity", "time", "owner"])
		if solo: state.pit.hit = a.pit.hit.duplicate()
	if a.ping_until > a.age:
		state.ping = [a.ping_at, a.ping_until]
	if solo:
		state.solo = {
			"arena":_copy(a, SOLO_ARENA).duplicate(true), "player":_copy(a.roster[1], SOLO_PLAYER),
			"guard":_copy(a.guard, ["bark_at", "next_hit"]).duplicate(true),
			"young":a.raiders.young.duplicate(true), "fuses":a.powder.fuses.duplicate(),
			"impacts":a.debris.impacts.duplicate(true), "serial":a.fruit.serial,
			"rng":a.random.state, "phase":a.weather.phase, "animal_rng":a.wildlife.rng.state,
			"gold_until":a.wildlife.gold_until, "meadow":a.wildlife.homes[a.wildlife.gold_id],
		}
	return state


static func _create(a, id: int, data: Dictionary) -> bool:
	if data.kind == "stuetze":
		a.caves.place(id, data.at, data.height)
	elif data.kind in a.TOWERS:
		a.put(a.TOWERS[data.tower_base], data.at, 0.0, data.get("owner", 0), id)
		for level in range(2, data.level+1):
			a.apply_event(["boost", id, data.branch if level==3 else 0])
		if data.has("record"): a.tower_results[id] = data.record.duplicate()
	return a.props.has(id) and a.props[id].kind == data.kind


static func _restore_pieces(a, pieces: Dictionary) -> bool:
	# A fragment needs its original meshes, even if the rest of the house
	# has been cleared. Detach it before removing vanished map objects.
	for id in pieces:
		var piece = pieces[id]
		if piece.has("elements"):
			var source = a.props.get(piece.source)
			if not source or not source.has("parts") or piece.elements.is_empty():
				return false
			if not source.parts.has_all(piece.elements):
				return false
			a.debris.fracture(piece.source, piece.elements, id, source.at)
		elif piece.has("size"):
			a.debris.soil([AABB(piece.pose.origin - piece.size * 0.5, piece.size)], id)
		elif not a.debris.moving.has(id):
			var origin = piece.origin
			if not _create(a, origin.source, origin):
				return false
			a.apply_event(["smash", origin.source, origin.base, origin.at])
		if not a.debris.moving.has(id):
			return false
		var moving = a.debris.moving[id]
		moving.body.transform = piece.pose
		moving.target = piece.pose
		moving.hp = piece.hp
		if piece.has("motion"):
			moving.body.linear_velocity = piece.motion.velocity
			moving.body.angular_velocity = piece.motion.spin
			for key in ["start", "rest", "speed", "hit"]:
				moving[key] = piece.motion[key]
	# A broken tower always creates a base and a rotor. Either may have
	# been removed already while the other is still on the map.
	for id in a.debris.moving.keys():
		if not pieces.has(id):
			a.debris.land(id, a.debris.moving[id].body.transform, false)
	return true


static func _restore_props(a, props: Dictionary) -> bool:
	for id in a.props.keys():
		if not props.has(id):
			a.erase(id)
	for id in props:
		var data = props[id]
		if data.kind == "schutt":
			if not a.debris.moving.has(id):
				return false
			a.debris.land(id, a.debris.moving[id].body.transform, true)
		elif not _create(a, id, data):
			return false
		var p = a.props[id]
		p.hp = data.hp
		if p.kind == "pulverfass" and p.hp == 0: a.powder.spark(p)
		if p.tower >= 0:
			p.cool = data.cool
		if not p.has("parts"):
			continue
		if not p.parts.has_all(data.parts.keys()):
			return false
		# No surviving rubble refers to these missing parts. Remove their
		# colliders and visible geometry without creating another collapse.
		if a.show_visuals and p.parts.size() != data.parts.size():
			a.Structure.expose(p)
		for key in p.parts.keys():
			var part = p.parts[key]
			if data.parts.has(key):
				part.hp = data.parts[key]
			else:
				part.collider.disabled = true
				part.collider.queue_free()
				if a.show_visuals:
					part.visual.queue_free()
				p.parts.erase(key)
	return true


static func _restore_actors(a, state: Dictionary) -> void:
	for name in state.guard: a.guard[name] = state.guard[name]
	for id in a.fair.markers.keys():
		if not state.buried.has(id):
			a.fair.markers[id].queue_free()
			a.fair.markers.erase(id)
	a.fair.buried = state.buried.duplicate()
	for span in state.log_bridges: a.place_logs(span[0], span[1])
	for id in state.players:
		var p = a.roster[id]
		for key in PLAYER:
			p[key] = state.players[id][key]
		if p.art: a.Avatar.dress(p.art, p.worn, p.index)
		p.server_at = p.at
		p.body.position = p.at
		p.body.velocity = state.players[id].velocity
		p.body.reset_physics_interpolation()
	for id in state.thieves:
		var data = state.thieves[id]
		a.apply_event(["arrive", id, data.kind, data.at, data.full, data.wave, data.role])
		for key in THIEF:
			a.enemies[id][key] = data[key]
		if a.is_host:
			for key in SOLO_THIEF:
				if data.has(key): a.enemies[id][key] = data[key]
		if a.show_visuals: a.enemies[id].node.animate(a.enemies[id], 0.0, false)
	for bomb in state.bombs: a.raiders.drop(bomb)
	a.projectiles = state.projectiles.duplicate(true)
	for id in state.eggs:
		var egg = state.eggs[id]
		a.fruit.spawn(id, egg[0], egg[1])
		a.fruit.eggs[id].fuse = egg[2]
		if a.is_host: a.fruit.eggs[id].shooter = a.roster[1]
	if state.has("pit"):
		a.apply_event(["roll", state.pit.end - Vector3.UP * 0.76, state.pit.owner])
		a.pit.at = state.pit.at
		a.pit.body.position = a.pit.at
		a.pit.velocity = state.pit.velocity
		a.pit.time = state.pit.time
		# The previous pit can still be rolling when the next wave begins.
		a.pit_ready = state.arena.pit_ready
		if a.is_host: a.pit.hit = state.pit.hit.duplicate()
	if state.has("ping"):
		a.apply_event(["ping", state.ping[0]])
		a.ping_until = state.ping[1]
	a.birds.away = state.birds.duplicate()
	a.birds.alert = state.alert.duplicate()
	for index in a.birds.away:
		a.birds.positions.erase(index)
		if a.show_visuals:
			a.birds.flock[index].hide()
	a.birds.tick(0.0)
	# Hide hunted animals now. Hosts skip these until the respawn deadline.
	for id in state.wildlife.size():
		a.wildlife.follow(id, state.wildlife[id].duplicate(true))
	a.wildlife.tick()
	a.caves.pending = state.warnings.duplicate()
	if a.show_visuals:
		for at in a.caves.pending:
			var seconds = maxf(0.01, a.caves.pending[at] - a.age)
			a.caves.cracks[at] = a.caves.Dust.warning(a, at, seconds)


static func _restore_solo(a, data: Dictionary) -> void:
	for key in SOLO_ARENA: a[key] = data.arena[key]
	for key in SOLO_PLAYER: a.roster[1][key] = data.player[key]
	for key in data.guard: a.guard[key] = data.guard[key]
	a.raiders.young = data.young
	a.powder.fuses = data.fuses
	a.debris.impacts = data.impacts
	a.fruit.serial = data.serial
	a.random.state = data.rng
	a.weather.phase = data.phase
	a.weather.tick(0.0)
	a.wildlife.rng.state = data.animal_rng
	a.wildlife.gold_until = data.gold_until
	a.wildlife.homes[a.wildlife.gold_id] = data.meadow


static func restore(a, state: Dictionary, solo := false) -> bool:
	if a.is_host != solo or state.has("solo") != solo:
		return false
	if state.get("seed") != a.seed_value or state.get("team") != a.team:
		return false
	if state.players.size() != a.roster.size() or not a.roster.has_all(state.players.keys()):
		return false
	if not a.terrain.restore_sections(state.sections, state.hashes):
		return false
	for key in ARENA:
		a[key] = state.arena[key]
	# Do not replay old construction sounds and clouds of dust on join.
	var blocked: bool = a.is_blocking_signals()
	a.set_block_signals(true)
	a.debris.restoring = true
	var ok := _restore_pieces(a, state.pieces) and _restore_props(a, state.props)
	a.debris.restoring = false
	if ok:
		if solo: _restore_solo(a, state.solo)
		_restore_actors(a, state)
		a.rebuild()
		a.village.refresh()
	a.set_block_signals(blocked)
	return ok
