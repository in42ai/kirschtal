extends SceneTree
## ./scripts/godot --headless --script ../tests/net/nostr_envelope.gd

const Envelope = preload("res://net/envelope.gd")
var failures := 0

func check(ok: bool, message: String) -> void:
	if not ok:
		printerr("FAIL ", message)
		failures += 1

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
		var answer := {"type": "answer", "sdp": "connection response"}
		var accepted := host.unpack(guest.pack(reply.sender, answer))
		check(accepted.get("message") == answer and accepted.get("sender") == guest.inbox, "guest to host")
	check(host.unpack(other.pack("", offer)).is_empty(), "non-join message with shared invite key")
	check(host.unpack(other.pack("", {"type": []})).is_empty(), "malformed signed message")
	print("NOSTR_ENVELOPE failures ", failures)
	quit(1 if failures else 0)
