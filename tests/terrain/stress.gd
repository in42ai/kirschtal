extends SceneTree
## A real Godot client per process. Game traffic uses the ordinary star of WebRTC channels.

func _initialize() -> void:
	root.add_child.call_deferred(Probe.new())


class Probe extends Node:
	const ROUNDS := 24
	const FAULT_AT := 9
	const SEGMENT := 8192
	var room := preload("res://net/room.gd").new()
	var land := preload("res://terrain/terrain.gd").new()
	var routes := Routes.new()
	var waiting := {}
	var tick := 0
	var edits := 0
	var fixes := 0
	var repair := PackedByteArray()
	var times: Array[int] = []
	var finished := false

	func _ready() -> void:
		name = "TerrainStress"
		Engine.max_fps = 60
		add_child(land)
		add_child(room)
		land.setup(1771)
		room.failed.connect(_failed)
		get_tree().create_timer(90).timeout.connect(func(): _failed("Timeout"))
		var args := OS.get_cmdline_user_args()
		room.nostr_relays = PackedStringArray([args[0]])
		room.nostr_ice = []
		if args[1] == "host":
			room.opened.connect(func(): print("ADVERTISED ", room.nostr.identity.pub))
			room.host_nostr("Terrain", "")
		else:
			room.joined.connect(room.joined_lobby)
			room.joined.connect(func(): ready_for_batch.rpc_id(1, tick, land.section_hashes()))
			room.join_nostr({"id":args[1], "title":"Terrain", "locked":false}, "")

	func _failed(reason: String) -> void:
		if finished and reason.contains("Host"):
			get_tree().quit()
		else:
			push_error(reason)
			get_tree().quit(1)

	@rpc("any_peer", "reliable")
	func ready_for_batch(seq: int, hashes: PackedInt64Array) -> void:
		var id := multiplayer.get_remote_sender_id()
		if seq != tick or waiting.has(id):
			_failed("Out of sequence")
			return
		var own := land.section_hashes()
		if hashes != own:
			if id != 2 or seq != FAULT_AT or fixes != 0:
				_failed("Unplanned desync")
				return
			for i in own.size():
				if hashes[i] != own[i]:
					fixes += 1
					var bytes := land.read_section(i)
					var zipped := bytes.compress(FileAccess.COMPRESSION_ZSTD)
					for offset in range(0, zipped.size(), SEGMENT):
						replicate.rpc_id(id, i, offset, zipped.size(), bytes.size(), zipped.slice(offset,offset+SEGMENT))
					print("REPAIR peer=", id, " section=", i, " bytes=", zipped.size())
			return
		waiting[id] = true
		if waiting.size() != 15:
			return
		waiting.clear()
		if tick == ROUNDS:
			times.sort()
			var p95 := times[ceili(0.95 * times.size())-1] / 1000.0
			var p99 := times[ceili(0.99 * times.size())-1] / 1000.0
			print("Host remesh, collision and routes p95=%.2f ms p99=%.2f ms" % [p95,p99])
			if fixes != 1 or edits != ROUNDS*16 or p95 > 250.0:
				_failed("Failed volume, repair or latency requirement")
				return
			print("COMPLETE ", edits, " edits, ", fixes, " repaired section, ", own.size(), " matched hashes per client")
			complete.rpc()
			await get_tree().create_timer(1).timeout
			room.leave()
			get_tree().quit()
			return
		request_stroke.rpc(tick)
		waiting[1] = _stroke(1)

	func _stroke(id: int) -> Vector4i:
		var slot := id - 1
		var x := -24000 + (slot % 4) * 16000 + ((tick%12) - 6)*950
		var z := -18000 + (slot / 4)*12000 + ((tick/12)*2-1)*1500
		var h := roundi(land.height_at(x * 0.001, z * 0.001) * 1000)
		var radius := [1350,-1250,1550,-2250][(tick+slot)%4] as int
		return Vector4i(x,h,z,radius)

	@rpc("authority", "reliable")
	func request_stroke(seq: int) -> void:
		if seq != tick:
			_failed("Skipped batch")
			return
		stroke.rpc_id(1, seq, _stroke(multiplayer.get_unique_id()))

	@rpc("any_peer", "reliable")
	func stroke(seq: int, command: Vector4i) -> void:
		var id := multiplayer.get_remote_sender_id()
		if seq != tick or waiting.has(id) or command != _stroke(id):
			_failed("Out-of-order or inconsistent request")
			return
		waiting[id] = command
		if waiting.size() == 16:
			var commands := waiting.values()
			waiting.clear()
			apply_batch.rpc(tick, commands)
			apply_batch(tick, commands)

	@rpc("authority", "reliable")
	func apply_batch(seq: int, commands: Array) -> void:
		if seq != tick or commands.size() != 16:
			_failed("Invalid batch")
			return
		var start := Time.get_ticks_usec()
		land.begin_batch()
		for c: Vector4i in commands:
			var center := Vector3(c.x,c.y,c.z) * 0.001
			if land.edit(center, absi(c.w)*0.001, c.w>0) > 0:
				edits += 1
		land.end_batch()
		tick += 1
		if multiplayer.is_server():
			routes.rebuild(land.voxels, PackedVector3Array(), true)
			times.append(Time.get_ticks_usec() - start)
		else:
			if multiplayer.get_unique_id() == 2 and tick == FAULT_AT:
				land.edit(Vector3(104,land.height_at(104,104),104), 2.5, false)
			ready_for_batch.rpc_id(1,tick,land.section_hashes())

	@rpc("authority", "reliable")
	func replicate(section: int, offset: int, total: int, size: int, bytes: PackedByteArray) -> void:
		if offset != repair.size():
			_failed("Missing repair segment")
			return
		repair.append_array(bytes)
		if repair.size() == total:
			if not land.write_section(section, repair.decompress(size,FileAccess.COMPRESSION_ZSTD)):
				_failed("Invalid section")
				return
			repair.clear()
			ready_for_batch.rpc_id(1,tick,land.section_hashes())

	@rpc("authority", "reliable")
	func complete() -> void:
		print("MATCH ", edits)
		finished = true
