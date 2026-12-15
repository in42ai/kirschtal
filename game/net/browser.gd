extends RefCounted

signal changed(entries: Array, status: String)
const Listing = preload("res://net/listing.gd")
const Relays = preload("res://net/relay_pool.gd")
const LAN = preload("res://net/lan_discovery.gd")
const LAN_TTL_MS := 7000
const LIMIT := 512
var _lan := LAN.new()
var _relays
var _identity := preload("res://net/envelope.gd").new()
var _records := {}
var _dirty := true
var _next_update := 0
var _started := 0
var _lan_ok := false
var _status := ""


func _init(relays: PackedStringArray, interfaces: PackedStringArray) -> void:
	_relays = Relays.new(relays, Listing.query())
	_relays.event_received.connect(_advertisement)
	_lan.found.connect(_local)
	_lan_ok = _lan.start_browser(interfaces) == OK
	_started = Time.get_ticks_msec()


func close() -> void:
	_relays.close()
	_lan.close()
	_records.clear()


func _local(entry: Dictionary) -> void:
	var key: String = "lan:" + entry.id
	if not _records.has(key) and _records.size() >= LIMIT: return
	var expiry := Time.get_ticks_msec()+LAN_TTL_MS
	if _records.has(key) and _records[key].entry == entry:
		_records[key].expiry = expiry
		return
	_records[key] = {"entry":entry, "expiry":expiry}
	_dirty = true


func _advertisement(event: Dictionary) -> void:
	if event.get("id") is not String or event.get("pubkey") is not String or event.pubkey.length()!=64: return
	var key: String = event.pubkey
	if not _records.has(key) and _records.size() >= LIMIT: return
	if _records.has(key) and event.get("id") == _records[key].hash: return
	var entry := Listing.read(_identity, event)
	if entry.is_empty(): return
	var stamp := int(event.created_at)
	if _records.has(key):
		var old = _records[key]
		if stamp < old.stamp or (stamp == old.stamp and event.id >= old.hash): return
	# Keep withdrawals until the corresponding live announcements have expired.
	var lifetime := clampi(stamp+Listing.TTL-int(Time.get_unix_time_from_system()), 0, Listing.TTL)
	_records[key] = {"entry":entry, "expiry":Time.get_ticks_msec()+lifetime*1000,
		"stamp":stamp, "hash":event.id}
	_dirty = true


func poll(force := false) -> void:
	_lan.poll()
	_relays.poll()
	var now := Time.get_ticks_msec()
	if not force and now < _next_update: return
	_next_update = now + 250
	var status := ""
	if not _lan_ok: status = tr("LAN-Suche nicht verfügbar. Verwende die direkte IP-Verbindung.")
	elif not _relays.ready and now-_started > 6000: status = tr("Internetliste nicht erreichbar. Die LAN-Suche läuft weiter.")
	elif not _relays.ready: status = tr("Suche im LAN und im Internet …")
	for key in _records.keys():
		if now >= _records[key].expiry:
			_records.erase(key)
			_dirty = true
	if not force and not _dirty and _status == status: return
	_status = status
	_dirty = false
	var entries := []
	for record in _records.values():
		if record.entry.has("title"): entries.append(record.entry)
	entries.sort_custom(func(a,b):
		if a.lan != b.lan: return a.lan
		if a.title != b.title: return a.title.naturalnocasecmp_to(b.title)<0
		return a.id < b.id)
	changed.emit(entries, status)
