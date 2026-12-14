extends RefCounted
## Short-lived NIP-01 events. The encrypted content is private to this game.
## The invitation combines 128 random bits with a fingerprint of the host.

const KIND := 24883
const MAX_AGE := 90
var _random := Crypto.new()
var _curve := NostrCrypto.new()
var _secret := _random.generate_random_bytes(32)
var _pub := _curve.public_key(_secret).hex_encode()
var _ticket: PackedByteArray
var _host: bool
var _seen := {}
var _base64 := RegEx.create_from_string("^[A-Za-z0-9+/]+={0,2}$")
var _hex := RegEx.create_from_string("^[0-9a-f]+$")
var inbox: String
var code: String


func _init(invitation: String) -> void:
	_host = invitation.is_empty()
	if _host:
		_ticket = _random.generate_random_bytes(16) + _pub.sha256_buffer().slice(0,16)
	else:
		if not valid_code(invitation): return
		_ticket = _decode(invitation)
	code = Marshalls.raw_to_base64(_ticket).replace("+","-").replace("/","_").trim_suffix("=")
	inbox = code.sha256_text() if _host else _pub


static func _decode(token: String) -> PackedByteArray:
	return Marshalls.base64_to_raw(token.replace("-","+").replace("_","/")+"=")


static func valid_code(token: String) -> bool:
	# 32 bytes encoded without padding. The final two bits must be zero.
	return token.length()==43 and RegEx.create_from_string("^[A-Za-z0-9_-]{42}[AEIMQUYcgkosw048]$").search(token)!=null


func _key(other: String, request: bool) -> PackedByteArray:
	# Only the initial knock uses a shared invitation key. Even other guests
	# holding the invitation can't read a peer's connection details.
	var material := "Kirschtal/1/join".to_utf8_buffer()
	if not request:
		var shared := _curve.shared_secret(_secret,other.hex_decode())
		if shared.size()!=32: return PackedByteArray()
		material = "Kirschtal/1/peer".to_utf8_buffer()+shared
	return _random.hmac_digest(HashingContext.HASH_SHA256,_ticket,material)


func pack(other: String, payload: Dictionary) -> Dictionary:
	var join := other.is_empty()
	var address := other if _host else code.sha256_text()
	var tags := [["p",address]]
	var stamp := int(Time.get_unix_time_from_system())
	var key := _key(other,join)
	if key.is_empty(): return {}
	var nonce := _random.generate_random_bytes(24)
	var aad := JSON.stringify([_pub,stamp,KIND,tags]).to_utf8_buffer()
	var encrypted := _curve.encrypt(key,nonce,aad,JSON.stringify(payload).to_utf8_buffer())
	if encrypted.is_empty(): return {}
	var body := ("j" if join else "e")+Marshalls.raw_to_base64(nonce+encrypted)
	var digest := JSON.stringify([0,_pub,stamp,KIND,tags,body]).sha256_buffer()
	var signature := _curve.sign(_secret,digest,_random.generate_random_bytes(32))
	if signature.size()!=64: return {}
	return {"id":digest.hex_encode(),"kind":KIND,"pubkey":_pub,"created_at":stamp,
		"tags":tags,"content":body,"sig":signature.hex_encode()}


func unpack(event: Dictionary) -> Dictionary:
	var now := int(Time.get_unix_time_from_system())
	if typeof(event.get("kind")) not in [TYPE_FLOAT,TYPE_INT] or event.kind!=KIND: return {}
	if event.get("tags") is not Array or event.tags!=[["p",inbox]] or event.get("id") is not String: return {}
	var time = event.get("created_at")
	if typeof(time) not in [TYPE_FLOAT,TYPE_INT] or absf(now-time)>MAX_AGE or time!=int(time): return {}
	var stamp := int(time)
	var sender = event.get("pubkey")
	var body = event.get("content")
	var sig = event.get("sig")
	if sender is not String or sender.length()!=64 or not _hex.search(sender): return {}
	if sig is not String or sig.length()!=128 or not _hex.search(sig): return {}
	if body is not String or body.length()<57 or body.length()>48000: return {}
	if not _host and sender.sha256_buffer().slice(0,16)!=_ticket.slice(16): return {}
	var join: bool = body[0]=="j"
	if (join and not _host) or (not join and body[0]!="e"): return {}
	var digest := JSON.stringify([0,sender,stamp,KIND,event.tags,body]).sha256_buffer()
	var id := digest.hex_encode()
	if id!=event.get("id") or _seen.has(id): return {}
	if not _curve.verify(sender.hex_decode(),digest,sig.hex_decode()): return {}
	var data: String = body.substr(1)
	if data.length()%4 or not _base64.search(data): return {}
	var ciphertext := Marshalls.base64_to_raw(data)
	if ciphertext.size()<=40: return {}
	var key := _key(sender,join)
	if key.is_empty(): return {}
	var aad := JSON.stringify([sender,stamp,KIND,event.tags]).to_utf8_buffer()
	var plain := _curve.decrypt(key,ciphertext.slice(0,24),aad,ciphertext.slice(24))
	if plain.is_empty(): return {}
	var msg = JSON.parse_string(plain.get_string_from_utf8())
	if msg is not Dictionary or msg.get("type") is not String or join!=(msg.type=="join"): return {}
	for prior in _seen.keys():
		if _seen[prior]<now: _seen.erase(prior)
	_seen[id]=stamp+MAX_AGE
	return {"sender":sender,"message":msg}
