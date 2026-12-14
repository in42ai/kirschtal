extends Node
## ENet in the LAN, WebRTC via Nostr or a private room service online.

signal opened(code: String)
signal joined()
signal failed(reason: String)

const TIMEOUT_MS := 20000
const LAN_PORT := 28763
const LAN_FAILURE := "LAN-Host nicht erreichbar. Prüft LAN-Lobby, IP und lokalen Netzwerkzugriff. Bei VPN kann ein Mitspieler im Zielnetz hosten."

var addresses := {}
var lan: bool:
	get: return _lan_peer != null
var _lan_peer: ENetMultiplayerPeer
var nostr
var nostr_relays: PackedStringArray
var nostr_ice

var _socket: WebSocketPeer
var _peer: WebRTCMultiplayerPeer
var _request: Dictionary
var _deadline := 0
var _pending := {}
var _hosting := false


func _ready() -> void:
	multiplayer.server_relay = false
	multiplayer.connected_to_server.connect(_connected)
	multiplayer.connection_failed.connect(_connection_failed)
	multiplayer.server_disconnected.connect(_disconnected)
	multiplayer.peer_connected.connect(_peer_connected)
	multiplayer.peer_disconnected.connect(_peer_disconnected)
	set_process(false)


static func local_ip(address: String) -> bool:
	if not address.is_valid_ip_address() or ":" in address:
		return false
	var octets := address.split(".")
	match int(octets[0]):
		10, 127: return true
		172: return int(octets[1]) in range(16, 32)
		192: return int(octets[1]) == 168
		169: return int(octets[1]) == 254
	return false


static func adapter_label(device: String, friendly: String) -> String:
	var title := friendly if friendly != "" else device
	if device.begins_with("utun"):
		return "VPN · " + title
	return title


func host_lan() -> void:
	leave()
	_lan_peer = ENetMultiplayerPeer.new()
	if _lan_peer.create_server(LAN_PORT, 15) != OK:
		_fail(tr("LAN-Spiel konnte nicht starten. Ist UDP-Port %d schon belegt?") % LAN_PORT)
		return
	for adapter in IP.get_local_interfaces():
		for ip in adapter.addresses:
			if local_ip(ip) and not ip.begins_with("127."):
				addresses[ip] = adapter_label(adapter.name, adapter.friendly)
	if OS.get_name() == "macOS" and DisplayServer.get_name() != "headless":
		# Listening for unicast alone doesn't trigger macOS local network privacy.
		# Connect a UDP socket to the local all-hosts group without sending any data (TN3179).
		var access := PacketPeerUDP.new()
		if access.connect_to_host("224.0.0.1", LAN_PORT) != OK:
			push_warning("Check Local Network access for Kirschtal in macOS Privacy & Security.")
		access.close()
	_hosting = true
	multiplayer.multiplayer_peer = _lan_peer
	print("KIRSCHTAL_LAN listening UDP ", LAN_PORT)
	opened.emit("")


func join_lan(address: String) -> void:
	leave()
	if not local_ip(address):
		failed.emit("Gib die lokale IPv4-Adresse aus der Lobby des Hosts ein.")
		return
	_lan_peer = ENetMultiplayerPeer.new()
	if _lan_peer.create_client(address, LAN_PORT) != OK:
		_fail(LAN_FAILURE)
		return
	multiplayer.multiplayer_peer = _lan_peer
	_deadline = Time.get_ticks_msec() + 10000
	set_process(true)


func joined_lobby() -> void:
	if lan or (nostr and not _hosting):
		set_process(false)


func start_nostr(invitation: String) -> void:
	leave()
	# The standalone WebRTC probe only includes the traditional room client.
	var session = load("res://net/nostr.gd")
	if invitation!="" and not session.Envelope.valid_code(invitation):
		failed.emit("Der Einladungscode ist ungültig. Kopiere ihn vollständig aus der Lobby.")
		return
	var relays := nostr_relays if not nostr_relays.is_empty() else PackedStringArray(session.DEFAULT_RELAYS)
	nostr = session.new(invitation,relays,nostr_ice)
	nostr.received.connect(_receive)
	nostr.failed.connect(_fail)
	_deadline = Time.get_ticks_msec()+(17000 if invitation=="" else 38000)
	set_process(true)


func host(url: String) -> void:
	_start(url, {"type": "host"})


func join(url: String, code: String) -> void:
	_start(url, {"type": "join", "code": code.strip_edges().to_upper()})


func lock() -> void:
	if _hosting:
		multiplayer.multiplayer_peer.refuse_new_connections = true
		if lan: return
		_send({"type": "lock"})
		for id in _pending.keys():
			_reject(id)


func unlock() -> void:
	if _hosting:
		multiplayer.multiplayer_peer.refuse_new_connections = false
		if lan: return
		_send({"type": "unlock"})


func leave() -> void:
	set_process(false)
	_hosting = false
	_pending.clear()
	if nostr:
		nostr.close()
		nostr = null
	if _socket:
		_socket.close()
		_socket = null
	if lan or _peer:
		var active: MultiplayerPeer = _lan_peer if lan else _peer
		_lan_peer = null
		_peer = null
		addresses.clear()
		if multiplayer.multiplayer_peer == active:
			multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
		active.close()


func _exit_tree() -> void:
	leave()


func _start(url: String, request: Dictionary) -> void:
	leave()
	if not (url.begins_with("wss://") or url.begins_with("ws://127.0.0.1:")) or "@" in url:
		failed.emit("Für Internetpartien wird eine wss://-Adresse benötigt.")
		return
	_request = request
	_deadline = Time.get_ticks_msec() + TIMEOUT_MS
	_socket = WebSocketPeer.new()
	if _socket.connect_to_url(url) != OK:
		_fail("Ungültige Adresse des Raumdienstes.")
		return
	set_process(true)


func _process(_delta: float) -> void:
	if lan:
		if Time.get_ticks_msec() > _deadline:
			if _lan_peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED:
				_fail("LAN-Host erreicht, aber keine Lobby-Antwort. Prüft eure Spielversionen.")
			else:
				_fail(LAN_FAILURE)
		return
	if nostr:
		nostr.poll()
		if nostr: _check_deadlines()
		return
	_socket.poll()
	if _socket.get_ready_state() == WebSocketPeer.STATE_OPEN and not _request.is_empty():
		_send(_request)
		_request = {}
	while _socket and _socket.get_available_packet_count() > 0:
		var message = JSON.parse_string(_socket.get_packet().get_string_from_utf8())
		if message is not Dictionary or not message.has("type"):
			_fail("Ungültige Antwort des Raumdienstes.")
			return
		_receive(message)
	if not _socket:
		return
	if _socket.get_ready_state() == WebSocketPeer.STATE_CLOSED:
		if _socket.get_close_code() == 4000:
			_fail(_socket.get_close_reason())
		else:
			_fail("Raumdienst nicht erreichbar. Bitte die Verbindung prüfen.")
		return
	_check_deadlines()


func _check_deadlines() -> void:
	var now := Time.get_ticks_msec()
	if _deadline and now > _deadline:
		if nostr:
			_fail(nostr.timeout_message())
		else:
			_fail("Zeitüberschreitung beim Verbindungsaufbau. Bitte den Raumdienst und TURN prüfen.")
		return
	for id in _pending.keys():
		if now > _pending[id]:
			_reject(id)


func _send(message: Dictionary) -> void:
	if nostr:
		nostr.send(message)
		return
	if _socket and _socket.send_text(JSON.stringify(message)) != OK:
		_fail("Nachricht an den Raumdienst fehlgeschlagen.")


func _receive(msg: Dictionary) -> void:
	var id := int(msg.get("id", 0))
	match msg.type:
		"open":
			_peer = WebRTCMultiplayerPeer.new()
			_hosting = id == 1
			var err := _peer.create_server() if _hosting else _peer.create_client(id)
			if err != OK:
				_fail("WebRTC konnte nicht gestartet werden.")
				return
			multiplayer.multiplayer_peer = _peer
			if _hosting:
				_deadline = 0
				opened.emit(msg.code)
			else:
				_add(1, msg.ice)
		"add":
			if _peer.refuse_new_connections:
				_reject(id)
			else:
				_pending[id] = Time.get_ticks_msec() + (35000 if nostr else TIMEOUT_MS)
				_add(id, msg.ice)
		"left":
			_pending.erase(id)
			if _peer.has_peer(id):
				_peer.remove_peer(id)
		"offer", "answer", "ice":
			if not _peer.has_peer(id):
				return
			var connection: WebRTCPeerConnection = _peer.get_peer(id).connection
			var err: Error
			if msg.type == "ice":
				err = connection.add_ice_candidate(msg.mid, int(msg.index), msg.candidate)
			else:
				err = connection.set_remote_description(msg.type, msg.sdp)
			if err != OK:
				_reject(id)


func _add(id: int, servers: Array) -> void:
	var connection := WebRTCPeerConnection.new()
	if connection.initialize({"iceServers": servers}) != OK or _peer.add_peer(connection, id) != OK:
		_reject(id)
		return
	connection.session_description_created.connect(_description.bind(id))
	connection.ice_candidate_created.connect(_candidate.bind(id))
	if _hosting and connection.create_offer() != OK:
		_reject(id)


func _description(kind: String, sdp: String, id: int) -> void:
	if not _peer or not _peer.has_peer(id): return
	var connection: WebRTCPeerConnection = _peer.get_peer(id).connection
	if connection.set_local_description(kind, sdp) != OK:
		_reject(id)
		return
	_send({"type": kind, "id": id, "sdp": sdp})


func _candidate(mid: String, index: int, candidate: String, id: int) -> void:
	_send({"type": "ice", "id": id, "mid": mid, "index": index, "candidate": candidate})


func _reject(id: int) -> void:
	if _hosting:
		_pending.erase(id)
		if _peer.has_peer(id):
			_peer.remove_peer(id)
		_send({"type": "reject", "id": id})
	else:
		_fail("WebRTC-Verbindung zum Host fehlgeschlagen.")


func _connection_failed() -> void:
	if lan:
		_fail(LAN_FAILURE)


func _connected() -> void:
	if lan or _peer:
		_deadline = Time.get_ticks_msec() + TIMEOUT_MS if lan else 0
		joined.emit()


func _peer_connected(id: int) -> void:
	if nostr: nostr.connected(id)
	if lan and _hosting:
		var ip := _lan_peer.get_peer(id).get_remote_address().trim_prefix("::ffff:")
		if not local_ip(ip) or _lan_peer.refuse_new_connections:
			_lan_peer.disconnect_peer(id)
		else:
			print("KIRSCHTAL_LAN guest connected")
	_pending.erase(id)


func _peer_disconnected(id: int) -> void:
	if nostr: nostr.departed(id)
	_pending.erase(id)


func _disconnected() -> void:
	if (lan or _peer) and not _hosting:
		_fail("Verbindung zum Host verloren.")


func _fail(reason: String) -> void:
	leave()
	failed.emit(reason)
