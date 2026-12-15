extends RefCounted
## Relays store one signed listing per session. All join messages are encrypted
## for one peer and ephemeral. A connected guest no longer needs a relay.
signal received(message: Dictionary)
signal failed(reason: String)
signal visibility_changed(visible: bool)

const Envelope = preload("res://net/envelope.gd")
const Listing = preload("res://net/listing.gd")
const Relays = preload("res://net/relay_pool.gd")
const Access = preload("res://net/access.gd")
const STUN = [{"urls":["stun:stun.cloudflare.com:3478"]}]
const REFUSALS = {
	"locked":"Der Raum ist gesperrt. Warte auf die nächste Lobby.",
	"full":"Alle 16 Plätze sind belegt.",
	"reject":"Die Verbindung zum Host ist fehlgeschlagen.",
	"password":Access.WRONG, "required":Access.REQUIRED, "busy":Access.RETRY
}
var identity
var listing := {}
var _relays
var _ice: Array
var _password: PackedByteArray
var _host: String
var _hosting: bool
var _opened := false
var _closed := false
var _locked := false
var _next_id := 2
var _peers := {}
var _challenges := {}
var _attempts := []
var _access
var _request := {}
var _retry_at := 0
var _ad := {}
var _advertised := {}
var _updated := 0
var _ack := 0
var _visible := false


func _init(host: String, password: PackedByteArray, relays: PackedStringArray, servers) -> void:
	_host = host
	_hosting = host.is_empty()
	_password = password
	_ice = STUN if servers == null else servers
	identity = Envelope.new(host)
	_relays = Relays.new(relays, {"kinds":[Envelope.KIND], "#p":[identity.pub], "limit":0})
	_relays.event_received.connect(_incoming)
	if _hosting:
		_relays.accepted.connect(_accepted)
		_relays.subscribed.connect(_advertise.bind(true))
	else:
		_request = {"type":"join"}
		if not password.is_empty():
			_access = Access.new(host,identity.pub)
			_request = _access.begin(password)
		_password.clear()


func _advertise(force := false) -> void:
	var now := int(Time.get_unix_time_from_system())
	var data := {} if _locked else listing
	if not force and now-_updated < (30 if data==_advertised else 2): return
	# A final withdrawal must be newer than the last active version even if
	# both happened during the same second.
	if _ad.is_empty() or data!=_advertised or now-_updated>=30:
		_updated = maxi(now, _updated+1)
		_ad = Listing.announcement(identity,data,_updated)
		_advertised = data.duplicate()
	_relays.publish(_ad)


func _accepted(id: String) -> void:
	if _ad.is_empty() or id!=_ad.id or _closed: return
	_ack = Time.get_ticks_msec()
	if not _opened:
		_opened = true
		received.emit({"type":"open","id":1})


func close() -> void:
	if _closed: return
	var withdrawal := ""
	if _hosting and _relays.ready and not _ad.is_empty() and not _locked:
		_locked = true
		_advertise(true)
		withdrawal = _ad.get("id","")
	_closed = true
	_peers.clear()
	_challenges.clear()
	_password.clear()
	_relays.close(withdrawal)


func timeout_message() -> String:
	if not _relays.ready: return "Kein Nostr-Relay erreichbar. Prüfe die Internetverbindung."
	if _hosting: return "Kein Relay hat das Spiel veröffentlicht. Versuche es später erneut."
	if _peers.is_empty(): return "Keine Antwort vom Host. Aktualisiere die Spielliste."
	return "Keine direkte Verbindung zum Host möglich. Versucht es mit einem anderen Host."


func connected(id: int) -> void:
	if not _hosting:
		close()
	elif _peers.has(id):
		_peers[id].connected = true
		_peers[id].send_at = 0
		_peers[id].bundle.clear()


func departed(id: int) -> void:
	_peers.erase(id)


func _publish(target: String, msg: Dictionary) -> void:
	var event: Dictionary = identity.pack(target,msg)
	if not event.is_empty(): _relays.publish(event)


func poll() -> void:
	if _closed: return
	_relays.poll()
	if _closed: return
	var now := Time.get_ticks_msec()
	if _hosting:
		for key in _challenges.keys():
			if now >= _challenges[key].until: _challenges.erase(key)
		if _opened and not _locked:
			var visible := now-_ack < Listing.TTL*1000
			if _visible!=visible:
				_visible = visible
				visibility_changed.emit(visible)
	if not _relays.ready: return
	if _hosting:
		_advertise()
	elif _peers.is_empty() and now>=_retry_at:
		if _request.is_empty():
			failed.emit(REFUSALS.reject)
			return
		_retry_at = now+Relays.RETRY_MS
		_publish(_host,_request)
	for peer in _peers.values():
		if peer.send_at and now>=peer.send_at:
			peer.send_at = now+Relays.RETRY_MS
			_publish(peer.key,peer.bundle)


func _register(id: int, key: String, proof := "") -> void:
	_peers[id] = {"key":key,"connected":false,"send_at":0,"bundle":{"ice":[],"proof":proof},
		"received_sdp":false,"received_ice":0}


func _join(sender: String, msg: Dictionary) -> void:
	if not _opened or _locked or _peers.size()>=15:
		_publish(sender,{"type":"locked" if not _opened or _locked else "full"})
		return
	var proof := ""
	if not _password.is_empty():
		var now := Time.get_ticks_msec()
		if msg.type=="join":
			if not msg.has("one"):
				_publish(sender,{"type":"required"})
				return
			if _challenges.has(sender):
				_publish(sender,_challenges[sender].message)
				return
			while not _attempts.is_empty() and now-_attempts.front()>=10000: _attempts.pop_front()
			if _attempts.size()>=24 or _challenges.size()>=24:
				_publish(sender,{"type":"busy"})
				return
			_attempts.append(now)
			var access := Access.new(identity.pub,sender)
			var challenge := access.challenge(_password,msg)
			if challenge.is_empty(): return
			_challenges[sender] = {"access":access, "message":challenge, "until":now+15000}
			_publish(sender,challenge)
			return
		if not _challenges.has(sender): return
		proof = _challenges[sender].access.confirm(msg)
		_challenges.erase(sender)
		if proof.is_empty():
			_publish(sender,{"type":"password"})
			return
	elif msg.type!="join" or msg.has("one"):
		_publish(sender,{"type":"reject"})
		return
	var id := _next_id
	_next_id += 1
	_register(id,sender,proof)
	received.emit({"type":"add","id":id,"ice":_ice})


func _incoming(event: Dictionary) -> void:
	var packet: Dictionary = identity.unpack(event)
	if packet.is_empty(): return
	var sender: String = packet.sender
	var msg: Dictionary = packet.message
	var kind: String = msg.type
	var id := 1
	if _hosting:
		id = 0
		for number in _peers:
			if _peers[number].key==sender:
				id = number
				break
		if not id:
			if kind in ["join","proof"]: _join(sender,msg)
			return
		if kind!="answer": return
	else:
		if REFUSALS.has(kind):
			failed.emit(REFUSALS[kind])
			return
		if kind=="challenge" and _access and _request.get("type")=="join":
			_request = _access.answer(msg)
			_retry_at = 0
			return
		if kind!="offer": return
		if _access and not _access.accepted(msg):
			failed.emit(Access.WRONG)
			return
	if msg.get("sdp") is not String or msg.get("ice") is not Array or msg.ice.size()>96: return
	if not _hosting and _peers.is_empty():
		if typeof(msg.get("id")) not in [TYPE_INT,TYPE_FLOAT] or msg.id<2 or msg.id>2147483647 or msg.id!=int(msg.id): return
		_register(1,sender)
		received.emit({"type":"open","id":int(msg.id),"ice":_ice})
	if not _peers.has(id) or _peers[id].connected: return
	var peer: Dictionary = _peers[id]
	if not peer.received_sdp:
		peer.received_sdp = true
		received.emit({"type":kind,"id":id,"sdp":msg.sdp})
	# Bundles include all candidates seen so far, so their order across relays
	# doesn't matter. Admit the description just once and only new candidates.
	while _peers.has(id) and peer.received_ice<msg.ice.size():
		var item = msg.ice[peer.received_ice]
		peer.received_ice += 1
		if item is not Array or item.size()!=3 or item[0] is not String or item[2] is not String: continue
		if typeof(item[1]) not in [TYPE_FLOAT,TYPE_INT] or item[1]<0 or item[1]>255: continue
		received.emit({"type":"ice","id":id,"mid":item[0],"index":int(item[1]),"candidate":item[2]})


func set_locked(value: bool) -> void:
	if _locked == value: return
	_locked = value
	_challenges.clear()
	if _relays.ready: _advertise(true)


func send(message: Dictionary) -> void:
	if _closed: return
	var id: int = message.id
	if not _peers.has(id): return
	var peer: Dictionary = _peers[id]
	if peer.connected: return
	match message.type:
		"reject":
			_publish(peer.key,{"type":"reject"})
			departed(id)
			return
		"offer","answer":
			peer.bundle.type = message.type
			peer.bundle.id = id
			peer.bundle.sdp = message.sdp
		"ice":
			peer.bundle.ice.append([message.mid,message.index,message.candidate])
	if peer.bundle.has("sdp"): peer.send_at = Time.get_ticks_msec()+180
