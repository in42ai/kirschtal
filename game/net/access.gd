extends RefCounted
## One EC-JPAKE exchange per guest. Confirm possession of the same key in
## both directions before releasing WebRTC details or accepting an ENet peer.
const WRONG = "Falsches Passwort."
const REQUIRED = "Diese Partie benötigt ein Passwort."
const RETRY = "Zu viele Beitrittsversuche. Bitte warte kurz."
const CLOSED = "Dieses Spiel ist nicht mehr verfügbar."
static var _base64 := RegEx.create_from_string("^[A-Za-z0-9+/]+={0,2}$")
var _pake := GamePake.new()
var _binding: PackedByteArray
var _key: PackedByteArray
var _crypto := Crypto.new()


func _init(session: String, guest: String) -> void:
	_binding = ("Kirschtal/3/" + session + "/" + guest).to_utf8_buffer()


static func _decode(data) -> PackedByteArray:
	if data is not String or data.length()>1024 or data.length()%4 or not _base64.search(data): return PackedByteArray()
	return Marshalls.base64_to_raw(data)


func begin(password: PackedByteArray) -> Dictionary:
	var one := _pake.start(false, password)
	if one.is_empty(): return {}
	return {"type":"join", "one":Marshalls.raw_to_base64(one)}


func challenge(password: PackedByteArray, join: Dictionary) -> Dictionary:
	var one := _pake.start(true, password)
	var two := _pake.next_round(_decode(join.get("one")))
	if one.is_empty() or two.is_empty(): return {}
	return {"type":"challenge","one":Marshalls.raw_to_base64(one),"two":Marshalls.raw_to_base64(two)}


func _proof(role: String) -> PackedByteArray:
	return _crypto.hmac_digest(HashingContext.HASH_SHA256, _key, _binding + role.to_ascii_buffer())


func answer(request: Dictionary) -> Dictionary:
	var two := _pake.next_round(_decode(request.get("one")))
	if two.is_empty(): return {}
	_key = _pake.finish(_decode(request.get("two")))
	if _key.size()!=32: return {}
	return {"type":"proof","two":Marshalls.raw_to_base64(two),"proof":_proof("/guest").hex_encode()}


func _check(data, role: String) -> bool:
	return _key.size()==32 and data is String and data.length()==64 and _crypto.constant_time_compare(
		_proof(role).hex_encode().to_ascii_buffer(), data.to_utf8_buffer())


func confirm(response: Dictionary) -> String:
	_key = _pake.finish(_decode(response.get("two")))
	if not _check(response.get("proof"), "/guest"): return ""
	return _proof("/host").hex_encode()


func accepted(response: Dictionary) -> bool:
	return _check(response.get("proof"), "/host")
