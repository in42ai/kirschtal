extends RefCounted
## Only the host owns a fixed socket. Each browser queries from ephemeral ports
## and joins at the reply's source IP, never an address supplied in the listing.

signal found(entry: Dictionary)

const Listing = preload("res://net/listing.gd")
const PORT := 28764
const INTERVAL_MS := 2000
const MAX_PACKET := 512
const NONCE_BYTES := 16
const PREFIX := "Kirschtal/1?"

var _host: PacketPeerUDP
var _probes: Array[PacketPeerUDP] = []
var _next_query := 0
var _query := PackedByteArray()
var _answered := {}
var _reset_at := 0


static func local_ip(address: String) -> bool:
	if not address.is_valid_ip_address() or ":" in address:
		return false
	var octets := address.split(".")
	match int(octets[0]):
		10, 127: return true
		172: return int(octets[1]) in range(16, 32)
		192: return int(octets[1]) == 168
		169: return int(octets[1]) == 254
	return false


func start_host() -> Error:
	close()
	var socket := PacketPeerUDP.new()
	var err := socket.bind(PORT, "0.0.0.0")
	if err == OK: _host = socket
	return err


func start_browser(addresses: PackedStringArray = IP.get_local_addresses()) -> Error:
	close()
	# Send to the broadcast address of each actual subnet, including adapters
	# without a default route. Loopback is unicast for a second local instance.
	var targets := LanInterfaces.broadcasts()
	for ip in addresses:
		if not local_ip(ip): continue
		var loopback := ip.begins_with("127.")
		if not loopback and (not targets.has(ip) or not local_ip(targets[ip])): continue
		var socket := PacketPeerUDP.new()
		if socket.bind(0, ip) != OK: continue
		socket.set_broadcast_enabled(not loopback)
		socket.set_dest_address("127.0.0.1" if loopback else targets[ip], PORT)
		_probes.append(socket)
	return OK if not _probes.is_empty() else ERR_CANT_CREATE


func close() -> void:
	if _host:
		_host.close()
		_host = null
	for probe in _probes: probe.close()
	_probes.clear()
	_answered.clear()
	_next_query = 0


func poll(listing: Dictionary = {}) -> void:
	var now := Time.get_ticks_msec()
	if _host:
		_respond(now, listing)
		return
	if _probes.is_empty(): return
	if now >= _next_query:
		_query = PREFIX.to_ascii_buffer() + Crypto.new().generate_random_bytes(NONCE_BYTES)
		for probe in _probes: probe.put_packet(_query)
		_next_query = now + INTERVAL_MS
	for probe in _probes:
		for i in mini(32, probe.get_available_packet_count()):
			var packet := probe.get_packet()
			if probe.get_packet_port() != PORT or packet.size() > MAX_PACKET: continue
			if packet.size() <= _query.size() or packet.slice(0, _query.size()) != _query: continue
			var ip := probe.get_packet_ip()
			if not local_ip(ip): continue
			var entry = JSON.parse_string(packet.slice(_query.size()).get_string_from_utf8())
			if entry is not Dictionary or not Listing.valid(entry): continue
			entry.players = int(entry.players)
			entry.wave = int(entry.wave)
			entry.lan = true
			entry.address = ip
			found.emit(entry)
			if _probes.is_empty(): return


func _respond(now: int, listing: Dictionary) -> void:
	if now >= _reset_at:
		_answered.clear()
		_reset_at = now + 1000
	for i in mini(32, _host.get_available_packet_count()):
		var packet := _host.get_packet()
		if listing.is_empty() or _answered.size() >= 64: continue
		if packet.size() != PREFIX.length() + NONCE_BYTES: continue
		if packet.slice(0, PREFIX.length()) != PREFIX.to_ascii_buffer(): continue
		var ip := _host.get_packet_ip()
		var port := _host.get_packet_port()
		if not local_ip(ip) or port < 1024: continue
		var endpoint := ip + ":" + str(port)
		if _answered.has(endpoint) or not Listing.valid(listing): continue
		_answered[endpoint] = true
		var reply := packet + JSON.stringify(listing).to_utf8_buffer()
		if reply.size() <= MAX_PACKET and _host.set_dest_address(ip, port) == OK:
			_host.put_packet(reply)
