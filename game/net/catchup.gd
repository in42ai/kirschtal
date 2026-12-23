extends Node
## A joining peer receives one baseline. Events after that point share the
## same reliable ordered channel as the baseline and the final handover.
const WorldState = preload("res://net/world_state.gd")
const SEGMENT := 8192
const WINDOW := 8 * SEGMENT
# The complete 14 by 14 sector grid alone takes just over 37 MiB.
const LIMIT := 48 * 1024 * 1024
const TIMEOUT := 45000
const FAILURE := "Spielstand konnte nicht geladen werden. Bitte erneut beitreten."

@onready var game = get_parent()
var pending := {}
var buffer := PackedByteArray()
var backlog := []
var raw_size := 0
var expected := 0
var deadline := 0

func clear() -> void:
	for id in pending.keys(): remove(id)
	buffer.clear()
	backlog.clear()
	deadline = 0

func remove(id: int) -> void:
	if not pending.has(id): return
	pending[id].arena.event_sent.disconnect(_forward.bind(id))
	pending.erase(id)

func _process(_dt: float) -> void:
	if pending.is_empty() and not deadline: return
	var now := Time.get_ticks_msec()
	if deadline and now > deadline:
		game._failed(FAILURE)
		return
	for id in pending.keys():
		if now > pending[id].until:
			remove(id)
			multiplayer.multiplayer_peer.disconnect_peer(id)

func send(id: int, arena) -> void:
	var players := {}
	var order := []
	order.resize(16)
	for peer in arena.roster:
		var player = arena.roster[peer]
		players[peer] = player.bot
		order[player.index] = peer
	var raw := var_to_bytes([arena.seed_value, arena.team, players, order, WorldState.capture(arena)])
	var data := raw.compress(FileAccess.COMPRESSION_ZSTD)
	if raw.size() > LIMIT or data.is_empty() or data.size() > LIMIT:
		multiplayer.multiplayer_peer.disconnect_peer(id)
		return
	pending[id] = {"arena":arena, "data":data, "offset":0, "checksum":hash(raw)}
	arena.event_sent.connect(_forward.bind(id))
	_begin.rpc_id(id, raw.size(), data.size())
	_send_window(id)

func _send_window(id: int) -> void:
	var job = pending[id]
	job.until = Time.get_ticks_msec() + TIMEOUT
	var end := mini(job.offset + WINDOW, job.data.size())
	for start in range(job.offset, end, SEGMENT):
		_piece.rpc_id(id, job.data.slice(start, start + SEGMENT))
	job.offset = end

func _forward(event: Array, id: int) -> void:
	if game.sync._can_send(id):
		_event.rpc_id(id, event)

@rpc("authority", "reliable")
func _begin(size: int, total: int) -> void:
	if game.state != "connecting": return
	if size <= 0 or size > LIMIT or total <= 0 or total > LIMIT:
		game._failed(FAILURE)
		return
	game.state = "loading"
	game.room.joined_lobby()
	game.ui.loading()
	deadline = Time.get_ticks_msec() + TIMEOUT
	raw_size = size
	expected = total

@rpc("authority", "reliable")
func _event(event: Array) -> void:
	if game.state != "loading": return
	if game.mine: game.mine.apply_event(event)
	else: backlog.append(event)

@rpc("authority", "reliable")
func _piece(data: PackedByteArray) -> void:
	if game.state != "loading" or game.mine: return
	if data.size() != mini(SEGMENT, expected - buffer.size()):
		game._failed(FAILURE)
		return
	buffer.append_array(data)
	deadline = Time.get_ticks_msec() + TIMEOUT
	if buffer.size() < expected:
		if buffer.size() % WINDOW == 0: _ack.rpc_id(1, buffer.size(), 0)
		return
	var raw := buffer.decompress(raw_size, FileAccess.COMPRESSION_ZSTD)
	buffer.clear()
	# bytes_to_var never instantiates Objects from the network.
	var snapshot = bytes_to_var(raw)
	if raw.size() != raw_size or not _restore(snapshot):
		game._failed(FAILURE)
		return
	for event in backlog: game.mine.apply_event(event)
	backlog.clear()
	_ack.rpc_id(1, expected, hash(raw))

func _restore(snapshot) -> bool:
	if snapshot is not Array or snapshot.size() != 5: return false
	var players = snapshot[2]
	var order = snapshot[3]
	if snapshot[0] is not int or snapshot[1] not in [0,1] or snapshot[4] is not Dictionary: return false
	if players is not Dictionary or players.is_empty() or players.size()>16: return false
	if order is not Array or order.size()!=16: return false
	for id in players:
		if id is not int or id not in order or players[id] is not bool: return false
	game.loading.open()
	game._hide_valley()
	var a = game.new_arena()
	game.add_child(a)
	game.arenas.append(a)
	a.position.x = snapshot[1]*340
	a.setup(snapshot[0], snapshot[1], players, multiplayer.get_unique_id(), false, order, true)
	if not WorldState.restore(a, snapshot[4]): return false
	game.mine = a
	game.loading.close()
	return true

@rpc("any_peer", "reliable")
func _ack(offset: int, checksum: int) -> void:
	var id := multiplayer.get_remote_sender_id()
	if not multiplayer.is_server() or not pending.has(id): return
	var job = pending[id]
	if offset != job.offset: return
	if offset < job.data.size():
		_send_window(id)
		return
	if job.checksum != checksum:
		remove(id)
		multiplayer.multiplayer_peer.disconnect_peer(id)
		return
	# Keep forwarding until even this peer's own seat change has been sent.
	game._admit(id, job.arena)
	remove(id)
