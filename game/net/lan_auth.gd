extends RefCounted
## Only authenticated peers are visible to the lobby, RPCs and live snapshots.
signal failed(reason: String)
const Access = preload("res://net/access.gd")
const Listing = preload("res://net/listing.gd")
const LAN = preload("res://net/lan_discovery.gd")
var _api: SceneMultiplayer
var _host: bool
var _session: String
var _password: PackedByteArray
var _pending := {}
var _attempts := []
var rejection := ""


func _init(api: SceneMultiplayer, hosting: bool, session: String, password: PackedByteArray) -> void:
	_api = api
	_host = hosting
	_session = session
	_password = password
	api.auth_callback = _receive
	api.peer_authenticating.connect(_begin)
	api.peer_authentication_failed.connect(_rejected)


func close() -> void:
	_api.auth_callback = Callable()
	_api.peer_authenticating.disconnect(_begin)
	_api.peer_authentication_failed.disconnect(_rejected)
	_pending.clear()
	_password.clear()


func _begin(id: int) -> void:
	if not _host: return
	var peer = _api.multiplayer_peer.get_peer(id)
	if not peer or not LAN.local_ip(peer.get_remote_address().trim_prefix("::ffff:")) or _api.multiplayer_peer.refuse_new_connections:
		_api.disconnect_peer(id)
		return
	_pending[id] = null
	_send(id, {"type":"hello","version":Listing.VERSION,"session":_session,"locked":not _password.is_empty()})


func _send(id: int, msg: Dictionary) -> void:
	if msg.is_empty() or _api.send_auth(id,JSON.stringify(msg).to_utf8_buffer())!=OK:
		_api.disconnect_peer(id)


func _rejected(id: int) -> void:
	_pending.erase(id)
	if not _host: failed.emit(rejection if rejection else "LAN-Host erreicht, aber keine Lobby-Antwort. Prüft eure Spielversionen.")


func _receive(id: int, bytes: PackedByteArray) -> void:
	if bytes.size()>2048: return
	var msg = JSON.parse_string(bytes.get_string_from_utf8())
	if msg is not Dictionary or msg.get("type") is not String: return
	if _host:
		if _pending.has(id): _host_auth(id, msg)
	elif id == 1: _guest_auth(msg)


func _host_auth(id: int, msg: Dictionary) -> void:
	var proof := ""
	if msg.type=="join" and not _pending[id]:
		if not _password.is_empty():
			var now := Time.get_ticks_msec()
			while not _attempts.is_empty() and now-_attempts.front()>=10000: _attempts.pop_front()
			if _attempts.size()>=24:
				_pending.erase(id)
				_send(id, {"type":"busy"})
				return
			_attempts.append(now)
			_pending[id] = Access.new(_session,str(id))
			_send(id,_pending[id].challenge(_password,msg))
			return
	elif msg.type=="proof" and _pending[id]:
		proof = _pending[id].confirm(msg)
		if proof.is_empty():
			_pending.erase(id)
			_send(id,{"type":"wrong"})
			return
	else: return
	_pending.erase(id)
	_send(id,{"type":"accepted","proof":proof})
	_api.complete_auth(id)


func _guest_auth(msg: Dictionary) -> void:
	match msg.type:
		"hello":
			if _pending.has(1): return
			if msg.get("version") is not String or msg.version!=Listing.VERSION or msg.get("session") is not String or msg.session.length()!=64 or msg.get("locked") is not bool: return
			if _session!="" and _session!=msg.session:
				rejection = Access.CLOSED
				_api.disconnect_peer(1)
				return
			if msg.locked:
				if _password.is_empty():
					rejection = Access.REQUIRED
					_api.disconnect_peer(1)
					return
				_pending[1] = Access.new(msg.session,str(_api.get_unique_id()))
				_send(1,_pending[1].begin(_password))
			else:
				if not _password.is_empty():
					rejection = Access.CLOSED
					_api.disconnect_peer(1)
					return
				_pending[1] = null
				_send(1,{"type":"join"})
		"challenge":
			if _pending.get(1): _send(1,_pending[1].answer(msg))
		"accepted":
			if not _pending.has(1): return
			if _pending[1] and not _pending[1].accepted(msg):
				rejection = Access.WRONG
				_api.disconnect_peer(1)
				return
			_pending.clear()
			_password.clear()
			_api.complete_auth(1)
		"wrong","busy":
			rejection = Access.WRONG if msg.type=="wrong" else Access.RETRY
			_api.disconnect_peer(1)
