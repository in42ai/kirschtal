extends RefCounted
## Only the public fields in this schema travel over discovery channels.
const VERSION = "kirschtal-11"
const KIND = 34883
const TTL = 90
const MAX_TITLE = 32
const MAX_PASSWORD = 64
static var _invalid := RegEx.create_from_string("[\\p{Cc}\\p{Cf}\\p{Zl}\\p{Zp}]")
static var _hex := RegEx.create_from_string("^[0-9a-f]{64}$")


static func valid_title(title: String) -> bool:
	return title.length() in range(1, MAX_TITLE + 1) and title == title.strip_edges() and not _invalid.search(title)


static func valid(entry: Dictionary) -> bool:
	if entry.size() != 8 or entry.get("version") is not String or entry.version != VERSION: return false
	if entry.get("id") is not String or not _hex.search(entry.id): return false
	if entry.get("title") is not String or not valid_title(entry.title): return false
	if entry.get("duel") is not bool or entry.get("locked") is not bool or entry.get("building") is not bool: return false
	for key in ["players", "wave"]:
		if typeof(entry.get(key)) not in [TYPE_FLOAT, TYPE_INT] or entry[key] != int(entry[key]): return false
	return entry.players >= 1 and entry.players <= 16 and entry.wave >= 0 and entry.wave <= 2147483647


static func query() -> Dictionary:
	return {"kinds":[KIND], "#d":[VERSION], "since":int(Time.get_unix_time_from_system())-TTL, "limit":256}


static func announcement(identity, entry: Dictionary, stamp: int) -> Dictionary:
	var tags := [["d", VERSION], ["expiration", str(stamp + TTL)]]
	return identity.sign_event(KIND, tags, JSON.stringify(entry), stamp)


static func read(identity, event: Dictionary) -> Dictionary:
	if not identity.valid_event(event, KIND, 1024, TTL): return {}
	var stamp := int(event.created_at)
	if event.tags != [["d", VERSION], ["expiration", str(stamp + TTL)]]: return {}
	var entry = JSON.parse_string(event.content)
	if entry is not Dictionary: return {}
	# An empty advertisement withdraws this session, including on the results screen.
	if entry.is_empty(): return {"id":event.pubkey}
	if not valid(entry) or entry.id != event.pubkey: return {}
	entry.players = int(entry.players)
	entry.wave = int(entry.wave)
	entry.lan = false
	entry.address = ""
	return entry
