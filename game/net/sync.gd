extends Node
## A host owns one or two arenas. Each client knows only the one it can play in.

signal message(text: String)

const SEGMENT := 8192
const SNAPSHOT_DT := 1.0 / 15
const INPUT_DT := 1.0 / 30
const SNAP_DISTANCE := 1.5

var _arenas := []
var _local
var _snapshot_clock := 0.0
var _audit_clock := 0.0
var _audits := {}
var _repair := PackedByteArray()
var _input_clock := 0.0
var _triggering := false
var _alt := false
var _distance := 0.0
var _press_number := 0
var _aim := Vector3.ZERO
var _input_number := 0
var _jump_number := 0
var _prediction := {}


func bind(arenas: Array) -> void:
	clear()
	_arenas = arenas.duplicate()
	_local = _arena_for(multiplayer.get_unique_id())
	if multiplayer.is_server():
		for a in _arenas:
			a.event_sent.connect(_broadcast.bind(a))
			a.notice.connect(_notify)
			a.shot.connect(_flash.bind(a))


func clear() -> void:
	for a in _arenas:
		if is_instance_valid(a) and a.event_sent.is_connected(_broadcast.bind(a)):
			a.event_sent.disconnect(_broadcast.bind(a))
			a.notice.disconnect(_notify)
			a.shot.disconnect(_flash.bind(a))
	_arenas.clear()
	_local = null
	_audits.clear()
	_repair.clear()
	_prediction.clear()
	_triggering = false
	_alt = false
	_distance = 0.0
	_press_number = 0
	_aim = Vector3.ZERO
	_input_number = 0
	_jump_number = 0
	_input_clock = 0.0
	_snapshot_clock = 0.0
	_audit_clock = 0.0


func forget(id: int) -> void:
	_audits.erase(id)


func _arena_for(id: int):
	for a in _arenas:
		if a.roster.has(id) and not a.roster[id].bot:
			return a
	return null


func _can_send(id: int) -> bool:
	# WebRTC closes channels on a worker thread. SceneMultiplayer can still
	# list that peer until the next network poll, several physics ticks later.
	var transport = multiplayer.multiplayer_peer
	if transport is ENetMultiplayerPeer:
		var peer = transport.get_peer(id)
		return peer != null and peer.is_active() and peer.get_state() == ENetPacketPeer.STATE_CONNECTED
	if transport is WebRTCMultiplayerPeer:
		if not transport.has_peer(id): return false
		for channel in transport.get_peer(id).channels:
			if channel.get_ready_state()!=WebRTCDataChannel.STATE_OPEN: return false
	return true


func _guests(a) -> Array:
	var result := []
	for id in multiplayer.get_peers():
		if a.roster.has(id) and not a.roster[id].bot and _can_send(id):
			result.append(id)
	return result


func input_move(move: Vector3, yaw: float, jump: bool) -> void:
	if not _local:
		return
	var p = _local.roster[multiplayer.get_unique_id()]
	p.move = move
	p.yaw = yaw
	p.jump = jump
	if multiplayer.is_server() or not _can_send(1):
		return
	if jump:
		_jump_number += 1
	_input_clock += get_physics_process_delta_time()
	var active: bool = p.trigger != Vector3.ZERO
	var pressed: bool = active and (not _triggering or _alt != p.alt)
	if active:
		if pressed: _press_number += 1
		_alt = p.alt
		_distance = p.aim_distance
		_aim = p.trigger
	if _input_clock >= INPUT_DT or pressed or active != _triggering:
		_triggering = active
		_input_clock = fmod(_input_clock, INPUT_DT)
		_input_number += 1
		_prediction[_input_number] = p.at
		_prediction.erase(_input_number - 64)
		_move.rpc_id(1, _input_number, move, yaw, _jump_number, p.slot, _aim, _distance, _alt, _press_number, active)


@rpc("any_peer", "unreliable_ordered")
func _move(number: int, move: Vector3, yaw: float, jump_number: int, slot: int, aim: Vector3, distance: float, alt: bool, press: int, active: bool) -> void:
	if not multiplayer.is_server() or not move.is_finite() or not is_finite(yaw):
		return
	var id := multiplayer.get_remote_sender_id()
	var a = _arena_for(id)
	if not a:
		return
	if not is_finite(distance) or distance < 0: return
	if slot < 0 or slot >= a.TOOLS.size() or not aim.is_finite() or aim.length_squared() > 1.01:
		return
	var p = a.roster[id]
	# Keep a short tap even if the release arrives in the same tick or the press packet was lost.
	if p.slot != slot: p.tap = Vector3.ZERO
	p.slot = slot
	p.trigger = aim.normalized() if active else Vector3.ZERO
	if press != p.get("press_number", 0):
		p.press_number = press
		p.tap = aim.normalized()
	p.alt = alt
	p.aim_distance = distance
	p.move = Vector3(move.x, 0, move.z).limit_length()
	p.move.y = clampf(move.y, -1.0, 1.0)
	p.yaw = wrapf(yaw, -PI, PI)
	p.jump = p.jump or jump_number != p.get("jump_number", 0)
	p.jump_number = jump_number
	p.ack = number
	p.last = a.age


func action(slot: int, at: Vector3) -> void:
	if not _local:
		return
	if multiplayer.is_server():
		_local.act(1, slot, at)
	elif _can_send(1):
		_act.rpc_id(1, slot, at)


@rpc("any_peer", "reliable")
func _act(slot: int, at: Vector3) -> void:
	if not multiplayer.is_server():
		return
	var id := multiplayer.get_remote_sender_id()
	var a = _arena_for(id)
	if a:
		# Arena.act owns all range, price, cooldown and placement checks.
		a.act(id, slot, at)


func choose(item: int, milestone: int = 0) -> void:
	if not _local: return
	if multiplayer.is_server():
		_local.fair.choose(1, item, milestone)
	elif _can_send(1):
		_choose.rpc_id(1, item, milestone)


@rpc("any_peer", "reliable")
func _choose(item: int, milestone: int) -> void:
	if not multiplayer.is_server(): return
	var id := multiplayer.get_remote_sender_id()
	var a = _arena_for(id)
	if a: a.fair.choose(id, item, milestone)


func _notify(id: int, text: String) -> void:
	if id == 1:
		message.emit(text)
	elif id in multiplayer.get_peers() and _arena_for(id) and _can_send(id):
		_notice.rpc_id(id, text)


@rpc("authority", "reliable")
func _notice(text: String) -> void:
	message.emit(text)


func _broadcast(data: Array, a) -> void:
	for id in _guests(a):
		_event.rpc_id(id, data)


@rpc("authority", "reliable")
func _event(data: Array) -> void:
	if _local:
		_local.apply_event(data)


func _flash(start: Vector3, end: Vector3, color: Color, a) -> void:
	for id in _guests(a):
		_effect.rpc_id(id, start, end, color)


@rpc("authority", "unreliable")
func _effect(start: Vector3, end: Vector3, color: Color) -> void:
	if _local:
		_local.flash(start, end, color)


func _physics_process(dt: float) -> void:
	if _arenas.is_empty() or not multiplayer.is_server():
		return
	_snapshot_clock += dt
	_audit_clock += dt
	if _snapshot_clock < SNAPSHOT_DT:
		return
	_snapshot_clock = fmod(_snapshot_clock, SNAPSHOT_DT)
	var audit := _audit_clock >= 3.0
	if audit:
		_audit_clock = 0.0
	for a in _arenas:
		var guests := _guests(a)
		if guests.is_empty():
			continue
		var bytes := _pack(a)
		for id in guests:
			var p = a.roster[id]
			if a.age - p.last > 0.3:
				p.move = Vector3.ZERO
				p.trigger = Vector3.ZERO
			_snapshot.rpc_id(id, a.seed_value, bytes)
			if audit:
				_audits[id] = a.dirt_revision
				_audit.rpc_id(id, a.dirt_revision, a.terrain.section_hashes())


# Centimetres in local arena coordinates keep each position to six bytes.
func _put_pos(out: StreamPeerBuffer, pos: Vector3) -> void:
	out.put_16(roundi(pos.x * 100))
	out.put_16(roundi(pos.y * 100))
	out.put_16(roundi(pos.z * 100))


func _get_pos(buf: StreamPeerBuffer) -> Vector3:
	return Vector3(buf.get_16(), buf.get_16(), buf.get_16()) * 0.01


func _pack(a) -> PackedByteArray:
	var out := StreamPeerBuffer.new()
	out.put_float(a.age)
	out.put_u32(a.hp)
	out.put_u32(a.waiting)
	out.put_u32(a.sent)
	out.put_u32(a.defeats)
	out.put_u8(a.guard.phase)
	out.put_u8(roundi(a.guard.rage))
	if a.guard.phase != a.guard.WATCH:
		_put_pos(out, a.guard.at)
		out.put_float(a.guard.yaw)
		out.put_float(a.guard.ends)
	out.put_u8(int(a.pit != null))
	if a.pit != null:
		_put_pos(out, a.pit.at)
	out.put_u8(a.roster.size())
	for id in a.roster:
		var p = a.roster[id]
		out.put_32(id)
		_put_pos(out, p.at)
		out.put_float(p.yaw)
		out.put_16(p.hp)
		out.put_u16(roundi(maxf(0, p.down) * 100))
		out.put_u32(p.gold)
		out.put_float(p.earth)
		out.put_float(p.next_egg)
		out.put_u32(p.get("ack", 0))
		out.put_u8(p.slot | (16 if p.shooting else 0) | (32 if p.alt else 0) | (64 if p.impact else 0))
		if p.shooting and p.slot == 0 and not p.alt:
			out.put_u8(p.pulse)
			_put_pos(out, p.trace)
	# Only active towers need live counters. The final report includes retired ones.
	var active = a.tower_results.keys().filter(func(uid): return a.props.has(uid))
	out.put_u16(active.size())
	for uid in active:
		var record = a.tower_results[uid]
		out.put_u32(uid)
		out.put_u32(record.kills)
		out.put_u32(roundi(record.damage))
	out.put_u16(a.fruit.eggs.size())
	for id in a.fruit.eggs:
		out.put_u32(id)
		_put_pos(out, a.fruit.eggs[id].body.position)
	out.put_u16(a.enemies.size())
	for id in a.enemies:
		var e = a.enemies[id]
		out.put_u32(id)
		_put_pos(out, e.at)
		out.put_8(roundi(e.yaw * 40))
		out.put_u32(ceili(e.hp))
		out.put_u8(clampi(roundi(e.anger * 100), 0, 255))
		out.put_u8(clampi(roundi(e.slow * 50), 0, 255))
		out.put_u8(clampi(roundi(e.rush * 50), 0, 255))
		out.put_u8(clampi(roundi(e.cool * 100), 0, 255))
		out.put_u8(clampi(roundi(e.skill * 20), 0, 255))
	# Body creation and the exact resting pose travel on the reliable channel.
	# During the fall only send centimetres and a quantised unit quaternion.
	out.put_u16(a.debris.moving.size())
	for uid in a.debris.moving:
		var body = a.debris.moving[uid].body
		out.put_u32(uid)
		_put_pos(out, body.position)
		for component in 4:
			out.put_8(roundi(body.quaternion[component] * 127))
	for uid in a.props:
		var prop = a.props[uid]
		if prop.hp < prop.maxhp:
			out.put_u32(uid)
			out.put_u16(ceili(prop.hp))
	return out.data_array


@rpc("authority", "unreliable_ordered")
func _snapshot(world_seed: int, bytes: PackedByteArray) -> void:
	if not _local or world_seed != _local.seed_value:
		return
	var buf := StreamPeerBuffer.new()
	buf.data_array = bytes
	_local.age = buf.get_float()
	_local.hp = buf.get_u32()
	_local.waiting = buf.get_u32()
	_local.sent = buf.get_u32()
	_local.defeats = buf.get_u32()
	_local.guard.phase = buf.get_u8()
	_local.guard.rage = buf.get_u8()
	if _local.guard.phase != _local.guard.WATCH:
		_local.guard.at = _get_pos(buf)
		_local.guard.yaw = buf.get_float()
		_local.guard.ends = buf.get_float()
	if buf.get_u8():
		var at := _get_pos(buf)
		if _local.pit != null:
			_local.pit.at = at
	for i in buf.get_u8():
		var id := buf.get_32()
		# Roster changes travel reliably. Ignore a sample racing ahead of them.
		if not _local.roster.has(id): return
		var p = _local.roster[id]
		p.server_at = _get_pos(buf)
		var yaw := buf.get_float()
		p.hp = buf.get_16()
		p.down = buf.get_u16() * 0.01
		p.gold = buf.get_u32()
		p.earth = buf.get_float()
		p.next_egg = buf.get_float()
		var ack := buf.get_u32()
		var flags := buf.get_u8()
		var slot := flags & 15
		p.shooting = bool(flags & 16)
		p.impact = bool(flags & 64)
		if id == multiplayer.get_unique_id():
			_correct(p, ack)
		else:
			p.yaw = yaw
			# A rescue is a teleport. Don't interpolate through the ground.
			if p.at.distance_squared_to(p.server_at) > SNAP_DISTANCE * SNAP_DISTANCE:
				_local._place_player(p, p.server_at)
			p.at = p.server_at
			p.slot = slot
			p.alt = bool(flags & 32)
		if p.shooting and slot == 0 and not (flags & 32):
			var pulse := buf.get_u8()
			p.trace = _get_pos(buf)
			if p.pulse != pulse:
				p.pulse = pulse
				_local.fruit.spray(p)
	for i in buf.get_u16():
		var uid := buf.get_u32()
		var kills := buf.get_u32()
		var damage := buf.get_u32()
		if _local.props.has(uid):
			var tower = _local.props[uid]
			_local.tower_results[uid] = {"kind":tower.kind,"base":tower.base,"branch":tower.branch,"kills":kills,"damage":damage}
	for i in buf.get_u16():
		var id := buf.get_u32()
		var at := _get_pos(buf)
		if _local.fruit.eggs.has(id):
			_local.fruit.eggs[id].target = at
	for i in buf.get_u16():
		var id := buf.get_u32()
		var pos := _get_pos(buf)
		var yaw := buf.get_8() * 0.025
		var hp := buf.get_u32()
		var anger := buf.get_u8() * 0.01
		var slow := buf.get_u8() * 0.02
		var rush := buf.get_u8() * 0.02
		var cool := buf.get_u8() * 0.01
		var skill := buf.get_u8() * 0.05
		# Reliable spawn and defeat messages may race this transient sample.
		if _local.enemies.has(id):
			var e = _local.enemies[id]
			e.at = pos
			e.yaw = yaw
			e.hp = hp
			e.anger = anger
			e.slow = slow
			e.rush = rush
			e.cool = cool
			e.skill = skill
	for i in buf.get_u16():
		var uid := buf.get_u32()
		var pos := _get_pos(buf)
		var rot := Quaternion(buf.get_8(),buf.get_8(),buf.get_8(),buf.get_8()).normalized()
		if _local.debris.moving.has(uid):
			_local.debris.moving[uid].target = Transform3D(Basis(rot),pos)
	while buf.get_available_bytes() > 0:
		var uid := buf.get_u32()
		var hp := buf.get_u16()
		if _local.props.has(uid):
			_local.props[uid].hp = hp


func _correct(p, ack: int) -> void:
	var diff: Vector3 = p.server_at - _prediction.get(ack, p.at)
	if diff.length() > SNAP_DISTANCE or p.at.y <= _local.BEDROCK_Y:
		_local._place_player(p, p.server_at)
		_prediction.clear()
	elif diff.length() > 0.1:
		p.body.position += diff * 0.45
		for number in _prediction:
			if number > ack:
				_prediction[number] += diff * 0.45
	p.at = p.body.position


@rpc("authority", "reliable")
func _audit(revision: int, hashes: PackedInt64Array) -> void:
	if not _local or revision != _local.dirt_revision or not _can_send(1):
		return
	var local_hashes: PackedInt64Array = _local.terrain.section_hashes()
	for i in hashes.size():
		if hashes[i] != local_hashes[i]:
			_request.rpc_id(1, revision, i)
			return


@rpc("any_peer", "reliable")
func _request(revision: int, section: int) -> void:
	var id := multiplayer.get_remote_sender_id()
	if not multiplayer.is_server() or _audits.get(id, -1) != revision or revision < 0 or not _can_send(id):
		return
	var a = _arena_for(id)
	if not a or section < 0 or section >= a.terrain.section_hashes().size():
		return
	_audits.erase(id)
	# Repairs follow all earlier edits on the same reliable ordered channel.
	var raw: PackedByteArray = a.terrain.read_section(section)
	var zipped := raw.compress(FileAccess.COMPRESSION_ZSTD)
	for offset in range(0, zipped.size(), SEGMENT):
		_section.rpc_id(id, section, raw.size(), zipped.size(), zipped.slice(offset, offset + SEGMENT))


@rpc("authority", "reliable")
func _section(section: int, size: int, total: int, data: PackedByteArray) -> void:
	if not _local:
		return
	_repair.append_array(data)
	if _repair.size() == total:
		var raw := _repair.decompress(size, FileAccess.COMPRESSION_ZSTD)
		_repair.clear()
		if not _local.terrain.write_section(section, raw):
			message.emit("Geländeabgleich fehlgeschlagen.")
