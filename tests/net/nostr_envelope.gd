extends SceneTree
## ./scripts/godot --headless --script ../tests/net/nostr_envelope.gd

const Envelope = preload("res://net/envelope.gd")
const Session = preload("res://net/nostr.gd")
var failures := 0

func check(ok: bool, message: String) -> void:
	if not ok:
		printerr("FAIL ", message)
		failures += 1

func check_timeout(invite: String, sender: String) -> void:
	const DIRECT = "candidate:1 1 UDP 1 192.0.2.1 5000 typ srflx"
	const RELAY = "candidate:2 1 UDP 1 192.0.2.2 5001 typ relay"
	const GENERIC = "Keine WebRTC-Verbindung zum Host. Das Netzwerk oder der Relay-Dienst ist nicht erreichbar."
	for side in ["host", "guest", "SDP"]:
		var guest := Session.new(invite, PackedStringArray(), [])
		guest._ready = true
		check(guest.timeout_message().begins_with("Keine Antwort vom Host"), "no host offer")
		var offer := {"type":"offer", "id":2, "sdp":"v=0", "ice":[["0", 0, DIRECT]]}
		guest._incoming(sender, offer)
		guest.send({"type":"ice", "id":1, "mid":"0", "index":0, "candidate":DIRECT})
		check(guest.timeout_message().contains("TURN-Adresse"), "missing TURN candidate")
		if side == "host":
			offer.ice.append(["0", 0, RELAY + " raddr 192.0.2.1 rport 5000"])
			guest._incoming(sender, offer)
		elif side == "SDP":
			guest.send({"type":"answer", "id":1, "sdp":"v=0\r\na=" + RELAY + "\r\n"})
		else:
			guest.send({"type":"ice", "id":1, "mid":"0", "index":0, "candidate":RELAY})
		check(guest.timeout_message() == GENERIC, side + " TURN candidate")

func _initialize() -> void:
	var host := Envelope.new("")
	var guest := Envelope.new(host.code)
	var other := Envelope.new(host.code)
	var stranger := Envelope.new("")
	check(Envelope.valid_code(host.code) and guest.code == host.code, "canonical invite")
	for invalid in ["", host.code.left(42), host.code + "=", host.code.left(42) + "B"]:
		check(not Envelope.valid_code(invalid), "malformed invite")

	var join := guest.pack("", {"type": "join"})
	check(join != guest.pack("", {"type": "join"}), "fresh join nonce")
	check(stranger.unpack(join).is_empty(), "other room")
	for field in ["kind", "created_at", "tags", "pubkey", "sig", "id", "content"]:
		var malformed := join.duplicate()
		malformed[field] = {}
		check(host.unpack(malformed).is_empty(), "malformed " + field)
	for tags in [[{}], [[1, host.inbox]], [["p", {}]]]:
		var malformed := join.duplicate()
		malformed.tags = tags
		check(host.unpack(malformed).is_empty(), "malformed nested tag")
	var forged := join.duplicate()
	forged.sig = "0".repeat(128)
	check(host.unpack(forged).is_empty(), "forged signature")
	var request := host.unpack(JSON.parse_string(JSON.stringify(join)))
	check(request.get("message") == {"type": "join"}, "valid join after invalid attempts")
	check(host.unpack(join).is_empty(), "duplicate delivery")

	var offer := {"type": "offer", "sdp": "opaque WebRTC description"}
	var event := host.pack(guest.inbox, offer)
	check(not JSON.stringify(event).contains(offer.sdp), "offer confidentiality")
	check(other.unpack(event).is_empty(), "other guest")
	check(guest.unpack(stranger.pack(guest.inbox, offer)).is_empty(), "uninvited host")
	var reply := guest.unpack(JSON.parse_string(JSON.stringify(event)))
	check(reply.get("message") == offer, "host to guest")
	if reply.has("sender"):
		check_timeout(host.code, reply.sender)
		var answer := {"type": "answer", "sdp": "connection response"}
		var accepted := host.unpack(guest.pack(reply.sender, answer))
		check(accepted.get("message") == answer and accepted.get("sender") == guest.inbox, "guest to host")
	check(host.unpack(other.pack("", offer)).is_empty(), "non-join message with shared invite key")
	check(host.unpack(other.pack("", {"type": []})).is_empty(), "malformed signed message")
	print("NOSTR_ENVELOPE failures ", failures)
	quit(1 if failures else 0)
