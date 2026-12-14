extends RefCounted
## Nostr carries only short-lived, authenticated WebRTC negotiations. Peer 1
## owns the lobby. Active gameplay has no dependency on the relay connections.

signal received(message: Dictionary)
signal failed(reason: String)

const Envelope = preload("res://net/envelope.gd")
const DEFAULT_RELAYS = ["wss://nos.lol","wss://relay.primal.net","wss://relay.nostr.net"]
const SUB = "kirschtal"
const RETRY_MS = 3200
const REFUSALS = {
	"locked":"Der Raum ist gesperrt. Warte auf die nächste Lobby.",
	"full":"Alle 16 Plätze sind belegt.",
	"reject":"Die Verbindung zum Host ist fehlgeschlagen."
}
var _box
var _hosting: bool
var _ready := false
var _closed := false
var _locked := false
var _next_id := 2
var _peers := {}
var _sockets := []
var _knock_at := 0
var _ice


func _init(invitation: String, relays: PackedStringArray, servers) -> void:
	_box = Envelope.new(invitation)
	_hosting = invitation.is_empty()
	_ice = servers
	for url in relays:
		_sockets.append({"url":url,"ws":null,"retry":0,"subscribed":false,"ready":false})


func _servers() -> Array:
	if _ice!=null: return _ice
	# Public Static Auth parameters published by https://www.metered.ca/tools/openrelay/
	var turn := turn_server(["turn:staticauth.openrelay.metered.ca:443",
		"turn:staticauth.openrelay.metered.ca:80"],"openrelayprojectsecret")
	return [{"urls":["stun:stun.cloudflare.com:3478"]},turn]


static func turn_server(urls: Array, secret: String) -> Dictionary:
	var user := str(int(Time.get_unix_time_from_system())+3600)+":"+Crypto.new().generate_random_bytes(8).hex_encode()
	var mac := Crypto.new().hmac_digest(HashingContext.HASH_SHA1,
		secret.to_utf8_buffer(),user.to_utf8_buffer())
	return {"urls":urls,"username":user,"credential":Marshalls.raw_to_base64(mac)}


func close() -> void:
	_closed = true
	_peers.clear()
	for link in _sockets:
		if link.ws: link.ws.close()
	_sockets.clear()


func timeout_message() -> String:
	if not _ready: return "Kein Nostr-Relay erreichbar. Prüfe die Internetverbindung."
	if _peers.is_empty(): return "Keine Antwort vom Host. Prüfe Code, Systemzeit und ob die Lobby noch offen ist."
	if not _hosting and not _peers[1].has_turn:
		return "Der Host hat geantwortet. Die Direktverbindung ist gescheitert und für keine Seite liegt eine TURN-Adresse vor."
	return "Keine WebRTC-Verbindung zum Host. Das Netzwerk oder der Relay-Dienst ist nicht erreichbar."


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
	var event: Dictionary = _box.pack(target,msg)
	if event.is_empty():
		failed.emit("Die Einladung konnte nicht verschlüsselt werden.")
		return
	var frame := JSON.stringify(["EVENT",event])
	for link in _sockets:
		if link.ready and link.ws.send_text(frame)!=OK:
			_reset(link)


func _reset(link: Dictionary) -> void:
	link.ws.close()
	link.ws = null
	link.ready = false
	link.subscribed = false
	link.retry = Time.get_ticks_msec()+RETRY_MS


func _poll_relay(link: Dictionary, now: int) -> void:
	if not link.ws:
		if now<link.retry: return
		link.ws = WebSocketPeer.new()
		link.ws.heartbeat_interval = 15.
		link.ws.inbound_buffer_size = 512*1024
		link.ws.outbound_buffer_size = 512*1024
		link.retry = now+10000
		if link.ws.connect_to_url(link.url)!=OK:
			_reset(link)
			return
	var ws: WebSocketPeer = link.ws
	ws.poll()
	if ws.get_ready_state()==WebSocketPeer.STATE_CLOSED or (not link.ready and now>link.retry):
		_reset(link)
		return
	if ws.get_ready_state()!=WebSocketPeer.STATE_OPEN: return
	if not link.subscribed:
		var query := {"kinds":[Envelope.KIND],"#p":[_box.inbox],"limit":0}
		if ws.send_text(JSON.stringify(["REQ",SUB,query]))!=OK:
			_reset(link)
			return
		link.subscribed = true
	for i in mini(32,ws.get_available_packet_count()):
		var raw := ws.get_packet()
		if not ws.was_string_packet() or raw.size()>65536: continue
		var frame = JSON.parse_string(raw.get_string_from_utf8())
		if frame is not Array or frame.size()<2 or frame[1] is not String or frame[1]!=SUB: continue
		match frame[0]:
			"EOSE": link.ready = true
			"CLOSED":
				_reset(link)
				return
			"EVENT":
				if frame.size()!=3 or frame[2] is not Dictionary: continue
				var packet: Dictionary = _box.unpack(frame[2])
				if packet.is_empty(): continue
				_incoming(packet.sender,packet.message)
				if _closed or not link.ws: return


func poll() -> void:
	if _closed: return
	var now := Time.get_ticks_msec()
	for link in _sockets:
		_poll_relay(link,now)
		if _closed: return
	if not _sockets.any(func(link): return link.ready): return
	if not _ready:
		_ready = true
		if _hosting: received.emit({"type":"open","id":1,"code":_box.code})
	if not _hosting and _peers.is_empty() and now>=_knock_at:
		_knock_at = now+RETRY_MS
		_publish("",{"type":"join"})
	for peer in _peers.values():
		if peer.send_at and now>=peer.send_at:
			peer.send_at = now+RETRY_MS
			_publish(peer.key,peer.bundle)


func _register(id: int, key: String) -> void:
	_peers[id] = {"key":key,"connected":false,"send_at":0,"bundle":{"ice":[]},
		"received_sdp":false,"received_ice":0,"has_turn":false}


# A single relay candidate on either end is enough for a possible TURN path.
static func _observe_ice(peer: Dictionary, text: String) -> void:
	if not peer.has_turn and " typ relay " in text.replace("\r"," ").replace("\n"," ")+" ":
		peer.has_turn = true


func _incoming(sender: String, msg: Dictionary) -> void:
	var kind = msg.get("type")
	if kind is not String: return
	var id := 1
	if _hosting:
		id = 0
		for number in _peers:
			if _peers[number].key==sender:
				id = number
				break
		if kind=="join":
			if id: return
			if _locked or _peers.size()>=15:
				_publish(sender,{"type":"locked" if _locked else "full"})
				return
			id = _next_id
			_next_id += 1
			_register(id,sender)
			received.emit({"type":"add","id":id,"ice":_servers()})
			return
		if not id or kind!="answer": return
	else:
		if REFUSALS.has(kind):
			failed.emit(REFUSALS[kind])
			return
		if kind!="offer": return
	if msg.get("sdp") is not String or msg.get("ice") is not Array or msg.ice.size()>96: return
	if not _hosting and _peers.is_empty():
		if typeof(msg.get("id")) not in [TYPE_INT,TYPE_FLOAT] or msg.id<2 or msg.id>2147483647: return
		_register(1,sender)
		received.emit({"type":"open","id":int(msg.id),"ice":_servers()})
	if not _peers.has(id) or _peers[id].connected: return
	var peer: Dictionary = _peers[id]
	if not peer.received_sdp:
		peer.received_sdp = true
		_observe_ice(peer,msg.sdp)
		received.emit({"type":kind,"id":id,"sdp":msg.sdp})
	# Bundles include all candidates seen so far, so their order across relays
	# doesn't matter. Admit the description just once and only new candidates.
	while _peers.has(id) and peer.received_ice<msg.ice.size():
		var item = msg.ice[peer.received_ice]
		peer.received_ice += 1
		if item is not Array or item.size()!=3 or item[0] is not String or item[2] is not String: continue
		if typeof(item[1]) not in [TYPE_FLOAT,TYPE_INT]: continue
		_observe_ice(peer,item[2])
		received.emit({"type":"ice","id":id,"mid":item[0],"index":int(item[1]),"candidate":item[2]})


func send(message: Dictionary) -> void:
	if _closed: return
	if message.type in ["lock","unlock"]:
		_locked = message.type=="lock"
		return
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
			_observe_ice(peer,message.sdp)
			peer.bundle.type = message.type
			peer.bundle.id = id
			peer.bundle.sdp = message.sdp
		"ice":
			_observe_ice(peer,message.candidate)
			peer.bundle.ice.append([message.mid,message.index,message.candidate])
	# Coalesce candidates per peer to limit writes on public relays.
	if peer.bundle.has("sdp"): peer.send_at = Time.get_ticks_msec()+180
