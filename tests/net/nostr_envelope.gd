extends SceneTree
## ./scripts/godot --headless --script ../tests/net/nostr_envelope.gd

const Envelope = preload("res://net/envelope.gd")
const Listing = preload("res://net/listing.gd")
const Browser = preload("res://net/browser.gd")
const Session = preload("res://net/nostr.gd")
var failures := 0

func check(ok: bool, message: String) -> void:
	if not ok:
		printerr("FAIL ", message)
		failures += 1

func _initialize() -> void:
	var host := Envelope.new()
	var guest := Envelope.new(host.pub)
	var other := Envelope.new(host.pub)
	var stranger := Envelope.new()
	var join := guest.pack(host.pub, {"type":"join"})
	check(join != guest.pack(host.pub, {"type":"join"}), "fresh join nonce")
	check(stranger.unpack(join).is_empty(), "other room")
	for field in ["kind", "created_at", "tags", "pubkey", "sig", "id", "content"]:
		var malformed := join.duplicate()
		malformed[field] = {}
		check(host.unpack(malformed).is_empty(), "malformed " + field)
	for tags in [[{}], [[1, host.pub]], [["p", {}]]]:
		var malformed := join.duplicate()
		malformed.tags = tags
		check(host.unpack(malformed).is_empty(), "malformed nested tag")
	var forged := join.duplicate()
	forged.sig = "0".repeat(128)
	check(host.unpack(forged).is_empty(), "forged signature")
	var request := host.unpack(JSON.parse_string(JSON.stringify(join)))
	check(request.get("message") == {"type":"join"}, "valid join after invalid attempts")
	check(host.unpack(join).is_empty(), "duplicate delivery")
	var offer := {"type":"offer", "sdp":"opaque WebRTC description"}
	var event := host.pack(guest.pub, offer)
	check(not JSON.stringify(event).contains(offer.sdp), "offer confidentiality")
	check(other.unpack(event).is_empty(), "other guest")
	check(guest.unpack(stranger.pack(guest.pub, offer)).is_empty(), "uninvited host")
	var reply := guest.unpack(JSON.parse_string(JSON.stringify(event)))
	check(reply.get("message")==offer,"host to guest")
	check(host.unpack(other.pack(host.pub,{"type":[]})).is_empty(),"malformed signed message")

	var now := int(Time.get_unix_time_from_system())
	var data := {"id":host.pub,"title":"Knödels Fest","version":Listing.VERSION,"players":2,"wave":3,
		"building":false,"locked":true,"duel":false}
	check(Listing.valid(data.merged({"wave":125},true)), "endless wave")
	var ad := Listing.announcement(host,data,now)
	check(Listing.read(guest,ad).get("players")==2,"signed listing")
	check(Listing.read(guest,Listing.announcement(host,data,now-90)).is_empty(),"stale ad")
	check(Listing.read(guest,Listing.announcement(stranger,data,now)).is_empty(),"different host")
	for bad in [{"title":"x".repeat(33)},{"title":"fake\nname"},{"title":" "},{"wave":-1},{"players":1.5},
			{"version":"unsupported"},{"players":0},{"players":17},{"password":"unexpected"},{"id":"a".repeat(65)}]:
		check(not Listing.valid(data.merged(bad,true)), "bad listing "+str(bad))
	var browser := Browser.new(PackedStringArray(["ws://127.0.0.1:28768"]),PackedStringArray(["127.0.0.1"]))
	browser._advertisement(ad)
	browser._advertisement(ad)
	check(browser._records.size()==1,"merged across relays")
	var closed := Listing.announcement(host,{},now+1)
	browser._advertisement(closed)
	browser._advertisement(ad)
	check(not browser._records[host.pub].entry.has("title"),"late relay cannot revive closed game")
	browser.close()
	var session := Session.new(host.pub,PackedByteArray(),PackedStringArray(),null)
	check(session._ice.size()==1 and session._ice[0].urls[0].begins_with("stun:"),"only direct ICE")
	session.close()
	print("NOSTR_ENVELOPE failures ",failures)
	quit(1 if failures else 0)
