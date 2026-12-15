extends RefCounted
## One subscription per relay, used for either discovery or private messages.
signal event_received(event: Dictionary)
signal accepted(id: String)
signal subscribed()

const DEFAULT_RELAYS = ["wss://nos.lol","wss://relay.primal.net","wss://relay.nostr.net"]
const SUB = "kirschtal"
const RETRY_MS = 3200
var _links := []
var _query: Dictionary
var ready: bool:
	get: return _links.any(func(link): return link.ready)


func _init(relays: PackedStringArray, query: Dictionary) -> void:
	_query = query
	for url in (PackedStringArray(DEFAULT_RELAYS) if relays.is_empty() else relays):
		_links.append({"url":url, "ws":null, "retry":0, "subscribed":false, "ready":false})


func _read_frame(ws: WebSocketPeer) -> Array:
	var raw := ws.get_packet()
	if not ws.was_string_packet() or raw.size()>65536: return []
	var frame = JSON.parse_string(raw.get_string_from_utf8())
	if frame is not Array or frame.size()<2 or frame[0] is not String or frame[1] is not String: return []
	return frame


func close(withdrawal := "") -> void:
	# Don't tear down a TLS stream with our withdrawal still in flight. All
	# relays share one short deadline, including when quitting the application.
	if withdrawal:
		var pending := _links.filter(func(link): return link.ready)
		var until := Time.get_ticks_msec()+600
		while not pending.is_empty() and Time.get_ticks_msec()<until:
			for i in range(pending.size()-1,-1,-1):
				var ws: WebSocketPeer = pending[i].ws
				ws.poll()
				if ws.get_ready_state()!=WebSocketPeer.STATE_OPEN:
					pending.remove_at(i)
					continue
				for packet in mini(32,ws.get_available_packet_count()):
					var frame := _read_frame(ws)
					if frame.size()>=3 and frame[0]=="OK" and frame[1]==withdrawal:
						if frame[2] is not bool or not frame[2]: push_warning("Relay refused withdrawal: "+pending[i].url)
						pending.remove_at(i)
						break
			if not pending.is_empty(): OS.delay_msec(4)
	for link in _links:
		if link.ws:
			link.ws.poll()
			link.ws.close()
			link.ws = null
	_links.clear()


func publish(event: Dictionary) -> void:
	var frame := JSON.stringify(["EVENT", event])
	for link in _links:
		if link.ready and link.ws.send_text(frame) != OK: _reset(link)


func _reset(link: Dictionary) -> void:
	link.ws.close()
	link.ws = null
	link.ready = false
	link.subscribed = false
	link.retry = Time.get_ticks_msec()+RETRY_MS


func poll() -> void:
	var now := Time.get_ticks_msec()
	for link in _links:
		_poll_relay(link, now)
		if _links.is_empty(): return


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
		if ws.send_text(JSON.stringify(["REQ",SUB,_query]))!=OK:
			_reset(link)
			return
		link.subscribed = true
	for i in mini(32,ws.get_available_packet_count()):
		var frame := _read_frame(ws)
		if frame.is_empty(): continue
		if frame[0]=="OK" and frame.size()>=3 and frame[2] is bool and frame[2]:
			accepted.emit(frame[1])
		elif frame[1]==SUB:
			match frame[0]:
				"EOSE":
					if not link.ready:
						link.ready = true
						subscribed.emit()
				"CLOSED":
					_reset(link)
					return
				"EVENT":
					if frame.size()==3 and frame[2] is Dictionary:
						event_received.emit(frame[2])
		if not link.ws: return
