extends Node
## LAN uses ENet, Internet games use direct WebRTC connections.
signal opened()
signal joined()
signal failed(reason: String)
signal notice(text: String)

const Listing = preload("res://net/listing.gd")
const Nostr = preload("res://net/nostr.gd")
const LAN = preload("res://net/lan_discovery.gd")
const Auth = preload("res://net/lan_auth.gd")
const TIMEOUT_MS := 20000
const LAN_PORT := 28763
const LAN_FAILURE := "LAN-Host nicht erreichbar. Prüft LAN-Lobby, IP und lokalen Netzwerkzugriff. Bei VPN kann ein Mitspieler im Zielnetz hosten."

var title := ""
var locked := false
var addresses := {}
var lan: bool:
	get: return _lan_peer != null
var _lan_peer: ENetMultiplayerPeer
var _lan_search := LAN.new()
var _lan_auth
var _listing := {}
var lan_interfaces: PackedStringArray
var nostr
var nostr_relays: PackedStringArray
var nostr_ice
var _peer: WebRTCMultiplayerPeer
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
	return LAN.local_ip(address)


static func adapter_label(device: String, friendly: String) -> String:
	var name := friendly if friendly != "" else device
	if device.begins_with("utun"): return "VPN · " + name
	return name


static func _password(value: String) -> PackedByteArray:
	return value.sha256_buffer() if not value.is_empty() else PackedByteArray()


func _create(name: String, password: String) -> bool:
	leave()
	if not Listing.valid_title(name) or password.length()>Listing.MAX_PASSWORD:
		failed.emit("Prüfe Spielname und Passwort.")
		return false
	title = name
	locked = not password.is_empty()
	_hosting = true
	_listing = {"title":title,"locked":locked,"version":Listing.VERSION,"players":1,"duel":false,"wave":0,"building":false}
	return true


func update_listing(players: int, duel: bool, wave: int, building: bool) -> void:
	if not _hosting: return
	_listing.players = players
	_listing.duel = duel
	_listing.wave = wave
	_listing.building = building


func host_lan(name: String, password: String) -> void:
	if not _create(name, password): return
	_lan_peer = ENetMultiplayerPeer.new()
	if _lan_peer.create_server(LAN_PORT,15)!=OK:
		_fail(tr("LAN-Spiel konnte nicht starten. Ist UDP-Port %d schon belegt?") % LAN_PORT)
		return
	for adapter in IP.get_local_interfaces():
		for ip in adapter.addresses:
			if local_ip(ip) and not ip.begins_with("127."):
				addresses[ip] = adapter_label(adapter.name, adapter.friendly)
	if OS.get_name()=="macOS" and DisplayServer.get_name()!="headless":
		# Trigger local network privacy when hosting without first visiting the browser.
		var access := PacketPeerUDP.new()
		access.connect_to_host("224.0.0.1", LAN_PORT)
		access.close()
	_listing.id = Crypto.new().generate_random_bytes(32).hex_encode()
	_lan_auth = Auth.new(multiplayer,true,_listing.id,_password(password))
	multiplayer.multiplayer_peer = _lan_peer
	var discovery := _lan_search.start_host()
	set_process(true)
	opened.emit()
	if discovery!=OK: notice.emit("LAN-Suche nicht verfügbar. Verwende die direkte IP-Verbindung.")


func join_lan(address: String, password: String, session := "") -> void:
	leave()
	if not local_ip(address):
		failed.emit("Gib die lokale IPv4-Adresse aus der Lobby des Hosts ein.")
		return
	_lan_peer = ENetMultiplayerPeer.new()
	if _lan_peer.create_client(address, LAN_PORT) != OK:
		_fail(LAN_FAILURE)
		return
	_lan_auth = Auth.new(multiplayer,false,session,_password(password))
	_lan_auth.failed.connect(_auth_failed.bind(_lan_peer), CONNECT_DEFERRED)
	multiplayer.multiplayer_peer = _lan_peer
	_deadline = Time.get_ticks_msec()+10000
	set_process(true)


func _auth_failed(reason: String, peer: ENetMultiplayerPeer) -> void:
	if peer==_lan_peer: _fail(reason)


func joined_lobby() -> void:
	if not _hosting:
		_deadline = 0
		set_process(false)


func host_nostr(name: String, password: String) -> void:
	if not _create(name,password): return
	_start_nostr("",password)
	_listing.id = nostr.identity.pub
	nostr.listing = _listing
	nostr.visibility_changed.connect(func(visible):
		if not visible: notice.emit("Die Partie ist gerade nicht in der Internetliste sichtbar."))


func join_nostr(entry: Dictionary, password: String) -> void:
	leave()
	title = entry.title
	locked = entry.locked
	_start_nostr(entry.id,password)


func _start_nostr(host: String, password: String) -> void:
	nostr = Nostr.new(host, _password(password), nostr_relays, nostr_ice)
	nostr.received.connect(_receive)
	nostr.failed.connect(_fail)
	_deadline = Time.get_ticks_msec()+(17000 if _hosting else 38000)
	set_process(true)


func lock() -> void:
	if _hosting:
		multiplayer.multiplayer_peer.refuse_new_connections = true
		if nostr:
			nostr.set_locked(true)
			for id in _pending.keys(): _reject(id)


func unlock() -> void:
	if _hosting:
		multiplayer.multiplayer_peer.refuse_new_connections = false
		if nostr: nostr.set_locked(false)


func leave() -> void:
	set_process(false)
	_hosting = false
	_pending.clear()
	title = ""
	locked = false
	_listing = {}
	_lan_search.close()
	if _lan_auth:
		_lan_auth.close()
		_lan_auth = null
	if nostr:
		nostr.close()
		nostr = null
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


func _process(_delta: float) -> void:
	if lan:
		if _hosting:
			_lan_search.poll({} if _lan_peer.refuse_new_connections else _listing)
		elif Time.get_ticks_msec() > _deadline:
			if _lan_peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED:
				_fail("LAN-Host erreicht, aber keine Lobby-Antwort. Prüft eure Spielversionen.")
			else:
				_fail(LAN_FAILURE)
		return
	nostr.poll()
	if not nostr: return
	var now := Time.get_ticks_msec()
	if _deadline and now > _deadline:
		if _peer and _peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED:
			_fail("Mit dem Host verbunden, aber keine Antwort auf den Beitritt. Versuche es erneut.")
		else:
			_fail(nostr.timeout_message())
		return
	for id in _pending.keys():
		if now > _pending[id]: _reject(id)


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
				opened.emit()
			else:
				_add(1, msg.ice)
		"add":
			if _peer.refuse_new_connections:
				_reject(id)
			else:
				_pending[id] = Time.get_ticks_msec() + 35000
				_add(id, msg.ice)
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
	nostr.send({"type": kind, "id": id, "sdp": sdp})


func _candidate(mid: String, index: int, candidate: String, id: int) -> void:
	if not _peer or not _peer.has_peer(id): return
	nostr.send({"type": "ice", "id": id, "mid": mid, "index": index, "candidate": candidate})


func _reject(id: int) -> void:
	if _hosting:
		_pending.erase(id)
		if _peer.has_peer(id):
			_peer.remove_peer(id)
		nostr.send({"type": "reject", "id": id})
	else:
		_fail("WebRTC-Verbindung zum Host fehlgeschlagen.")


func _connection_failed() -> void:
	if lan:
		_fail(LAN_FAILURE)


func _connected() -> void:
	if lan or _peer:
		_deadline = Time.get_ticks_msec() + TIMEOUT_MS
		joined.emit()


func _peer_connected(id: int) -> void:
	if nostr: nostr.connected(id)
	_pending.erase(id)


func _peer_disconnected(id: int) -> void:
	if nostr: nostr.departed(id)
	_pending.erase(id)


func _disconnected() -> void:
	if (lan or _peer) and not _hosting:
		_fail(_lan_auth.rejection if _lan_auth and _lan_auth.rejection else "Verbindung zum Host verloren.")


func _fail(reason: String) -> void:
	leave()
	failed.emit(reason)
