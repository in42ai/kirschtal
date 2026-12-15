extends SceneTree

func _initialize() -> void:
	root.add_child.call_deferred(Probe.new())


class Probe extends Node:
	const BYTES := 1024
	const PACKETS := 32

	var room := preload("res://net/room.gd").new()
	var expected: int
	var started_ms := 0
	var acknowledged := 0
	var completed := {}
	var received := {}
	var waiting_for_shutdown := false


	func _ready() -> void:
		name = "Echo"
		var args := OS.get_cmdline_user_args()
		add_child(room)
		room.failed.connect(_failed)
		get_tree().create_timer(35).timeout.connect(func(): _failed("Timeout"))
		room.nostr_relays = PackedStringArray([args[0]])
		room.nostr_ice = []
		if args[1] == "host":
			expected = int(args[3])
			room.opened.connect(func(): print("ADVERTISED ", room.nostr.identity.pub))
			room.host_nostr("Echo", "")
		else:
			room.joined.connect(_joined)
			room.join_nostr({"id":args[1], "title":"Echo", "locked":false}, "")


	func _joined() -> void:
		# A connected data channel alone does not mean the host admitted us.
		var remaining := room._deadline - Time.get_ticks_msec()
		if remaining <= 0 or remaining > room.TIMEOUT_MS or not room.is_processing():
			_failed("Missing lobby response timeout after WebRTC connect")
			return
		room.joined_lobby()
		if room._deadline != 0 or room.is_processing():
			_failed("Lobby timeout still active after admission")
			return
		started_ms = Time.get_ticks_msec()
		var data := PackedByteArray()
		data.resize(BYTES)
		for i in PACKETS:
			data.fill(i)
			request.rpc_id(1, i, data)


	@rpc("any_peer", "reliable")
	func request(index: int, data: PackedByteArray) -> void:
		var id := multiplayer.get_remote_sender_id()
		if received.get(id, 0) != index or data.size() != BYTES or data.count(index) != BYTES:
			_failed("Invalid data at host")
			return
		received[id] = index + 1
		echo.rpc_id(id, index, data)


	@rpc("authority", "reliable")
	func echo(index: int, data: PackedByteArray) -> void:
		if acknowledged != index or data.size() != BYTES or data.count(index) != BYTES:
			_failed("Invalid data at guest")
			return
		if acknowledged == 0:
			print("ECHO_MS ", Time.get_ticks_msec() - started_ms)
		acknowledged += 1
		if acknowledged == PACKETS:
			print("RECEIVED ", BYTES * PACKETS)
			waiting_for_shutdown = true
			done.rpc_id(1)


	@rpc("any_peer", "reliable")
	func done() -> void:
		completed[multiplayer.get_remote_sender_id()] = true
		if completed.size() == expected:
			print("COMPLETE ", expected, " ", BYTES * PACKETS * expected)
			if expected == 15:
				await get_tree().create_timer(5).timeout
			room.lock()
			print("LOCKED")
			await get_tree().create_timer(5).timeout
			room.leave()
			get_tree().quit()


	func _failed(reason: String) -> void:
		if waiting_for_shutdown and "Host" in reason:
			print("HOST LEFT")
			get_tree().quit()
			return
		print("FAILED ", reason)
		get_tree().quit(1)
