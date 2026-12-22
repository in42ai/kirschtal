extends RefCounted
## A join snapshot contains only the guest's arena. Rebuild from the same
## seeded map, then continue with the normal ordered events and live samples.

const ARENA := ["age", "endless", "wave", "lane", "waiting", "sent", "time_to_spawn", "defeats",
	"hp", "bowl_limit", "next_thief", "next_uid", "bridge_sections", "dirt_revision", "pit_ready"]
const PLAYER := ["at", "worn", "owned", "perks", "next_bonus", "home", "yaw", "hp", "gold", "earth", "down", "ready", "slot",
	"shooting", "fill", "impact", "pulse", "trace"]
const THIEF := ["kind", "at", "yaw", "hp", "full", "slow", "anger", "rush", "cool", "skill",
	"flight", "landing", "stage", "timber", "lost", "coating"]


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


static func capture(a) -> Dictionary:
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
			data.merge(_copy(p, ["at", "owner", "level", "cool"]))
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
		state.pieces[id] = _piece(a.debris.moving[id])
	for id in a.enemies:
		state.thieves[id] = _copy(a.enemies[id], THIEF).duplicate(true)
	for shot in a.projectiles:
		var flight = shot.duplicate()
		flight.erase("art")
		state.projectiles.append(flight)
	for id in a.fruit.eggs:
		var egg = a.fruit.eggs[id]
		state.eggs[id] = [egg.body.position, egg.body.velocity, egg.fuse]
	if a.pit != null:
		state.pit = _copy(a.pit, ["end", "at", "velocity", "time"])
	if a.ping_until > a.age:
		state.ping = [a.ping_at, a.ping_until]
	return state


static func _create(a, id: int, data: Dictionary) -> bool:
	if data.kind == "stuetze":
		a.caves.place(id, data.at, data.height)
	elif data.kind in a.TOWERS:
		a.put(data.kind, data.at, 0.0, data.get("owner", 0), id)
		if data.level == 2:
			a.apply_event(["boost", id])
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
	for id in state.thieves:
		var data = state.thieves[id]
		a.apply_event(["arrive", id, data.kind, data.at, data.full])
		for key in THIEF:
			a.enemies[id][key] = data[key]
		if a.show_visuals: a.enemies[id].node.animate(a.enemies[id], 0.0, false)
	for bomb in state.bombs: a.raiders.drop(bomb)
	a.projectiles = state.projectiles.duplicate(true)
	for id in state.eggs:
		var egg = state.eggs[id]
		a.fruit.spawn(id, egg[0], Vector3.ZERO)
		a.fruit.eggs[id].body.velocity = egg[1]
		a.fruit.eggs[id].fuse = egg[2]
	if state.has("pit"):
		a.apply_event(["roll", state.pit.end - Vector3.UP * 0.76])
		a.pit.at = state.pit.at
		a.pit.body.position = a.pit.at
		a.pit.velocity = state.pit.velocity
		a.pit.time = state.pit.time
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
	a.wildlife.paths = state.wildlife.duplicate(true)
	a.wildlife.tick()
	a.caves.pending = state.warnings.duplicate()
	if a.show_visuals:
		for at in a.caves.pending:
			var seconds = maxf(0.01, a.caves.pending[at] - a.age)
			a.caves.cracks[at] = a.caves.Dust.warning(a, at, seconds)


static func restore(a, state: Dictionary) -> bool:
	if a.is_host or state.get("seed") != a.seed_value or state.get("team") != a.team:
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
		_restore_actors(a, state)
		a.rebuild()
	a.set_block_signals(blocked)
	return ok
