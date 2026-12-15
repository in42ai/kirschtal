extends RefCounted
## A fresh signing key identifies one host session or one join attempt.
## Public advertisements and private signalling use distinct Nostr kinds.
const KIND := 24883
const MAX_AGE := 90
var _random := Crypto.new()
var _curve := NostrCrypto.new()
var _secret := _random.generate_random_bytes(32)
var pub := _curve.public_key(_secret).hex_encode()
var _host: String
var _seen := {}
static var _hex := RegEx.create_from_string("^[0-9a-f]+$")
static var _base64 := RegEx.create_from_string("^[A-Za-z0-9+/]+={0,2}$")


func _init(host: String = "") -> void:
	_host = host


static func _digest(sender: String, stamp: int, kind: int, tags: Array, body: String) -> PackedByteArray:
	return JSON.stringify([0,sender,stamp,kind,tags,body]).sha256_buffer()


func sign_event(kind: int, tags: Array, body: String, stamp: int) -> Dictionary:
	var digest := _digest(pub, stamp, kind, tags, body)
	var sig := _curve.sign(_secret, digest, _random.generate_random_bytes(32))
	if sig.size() != 64: return {}
	return {"id":digest.hex_encode(), "kind":kind, "pubkey":pub, "created_at":stamp,
		"tags":tags, "content":body, "sig":sig.hex_encode()}


func valid_event(event: Dictionary, kind: int, limit: int, age: int) -> bool:
	if typeof(event.get("kind")) not in [TYPE_FLOAT, TYPE_INT] or event.kind != kind: return false
	if event.get("tags") is not Array or event.tags.size() > 2: return false
	var now := int(Time.get_unix_time_from_system())
	var time = event.get("created_at")
	if typeof(time) not in [TYPE_INT, TYPE_FLOAT] or time <= now-age or time > now+15 or time != int(time): return false
	var sender = event.get("pubkey")
	var body = event.get("content")
	var sig = event.get("sig")
	if sender is not String or sender.length()!=64 or not _hex.search(sender): return false
	if sig is not String or sig.length()!=128 or not _hex.search(sig): return false
	if body is not String or body.length()>limit or event.get("id") is not String: return false
	var digest := _digest(sender, int(time), kind, event.tags, body)
	return digest.hex_encode() == event.id and _curve.verify(sender.hex_decode(), digest, sig.hex_decode())


func _key(sender: String, recipient: String) -> PackedByteArray:
	var other := recipient if sender == pub else sender
	var shared := _curve.shared_secret(_secret,other.hex_decode())
	if shared.size()!=32: return PackedByteArray()
	# Bind the sender and recipient in order, even when both directions use the same ECDH result.
	var context := ("Kirschtal/3/signal/" + sender + recipient).to_utf8_buffer()
	return _random.hmac_digest(HashingContext.HASH_SHA256, shared, context)


func pack(target: String, payload: Dictionary) -> Dictionary:
	var key := _key(pub, target)
	if key.is_empty(): return {}
	var tags := [["p", target]]
	var stamp := int(Time.get_unix_time_from_system())
	var nonce := _random.generate_random_bytes(24)
	var aad := JSON.stringify([pub,stamp,KIND,tags]).to_utf8_buffer()
	var encrypted := _curve.encrypt(key, nonce, aad, JSON.stringify(payload).to_utf8_buffer())
	if encrypted.is_empty(): return {}
	return sign_event(KIND, tags, Marshalls.raw_to_base64(nonce + encrypted), stamp)


func unpack(event: Dictionary) -> Dictionary:
	if event.get("tags") is not Array or event.tags != [["p",pub]]: return {}
	if event.get("pubkey") is not String or event.pubkey == pub: return {}
	if _host != "" and event.get("pubkey") != _host: return {}
	if event.get("id") is not String or _seen.has(event.id) or not valid_event(event, KIND, 48000, MAX_AGE): return {}
	var body: String = event.content
	if body.length()<56 or body.length()%4 or not _base64.search(body): return {}
	var bytes := Marshalls.base64_to_raw(body)
	if bytes.size()<=40: return {}
	var sender: String = event.pubkey
	var key := _key(sender, pub)
	if key.is_empty(): return {}
	var stamp := int(event.created_at)
	var aad := JSON.stringify([sender,stamp,KIND,event.tags]).to_utf8_buffer()
	var plain := _curve.decrypt(key, bytes.slice(0,24), aad, bytes.slice(24))
	if plain.is_empty(): return {}
	var msg = JSON.parse_string(plain.get_string_from_utf8())
	if msg is not Dictionary or msg.get("type") is not String: return {}
	var now := int(Time.get_unix_time_from_system())
	for prior in _seen.keys():
		if _seen[prior] <= now: _seen.erase(prior)
	if _seen.size() >= 2048: return {}
	_seen[event.id] = stamp + MAX_AGE
	return {"sender":sender, "message":msg}
