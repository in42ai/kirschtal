extends SceneTree
## ./scripts/godot --headless --script ../tests/net/lan_discovery.gd

const LAN = preload("res://net/lan_discovery.gd")
var failures := 0


func _initialize() -> void:
	call_deferred("run")


func check(ok: bool, message: String) -> void:
	if not ok:
		printerr("FAIL ", message)
		failures += 1


func run() -> void:
	var host := LAN.new()
	if host.start_host() != OK:
		printerr("Discovery port unavailable")
		quit(1)
		return
	var listing := {"id":"a".repeat(64), "title":"Knödels Picknick", "locked":true,
		"players":4, "duel":false, "wave":3, "building":false, "version":LAN.Listing.VERSION}
	var browsers := [LAN.new(), LAN.new()]
	var seen := [[], []]
	for i in browsers.size():
		check(browsers[i].start_browser(["127.0.0.1"]) == OK, "bind local guest")
		browsers[i].found.connect(func(entry): seen[i].append(entry))
		browsers[i].poll()
	for frame in 8:
		await process_frame
		host.poll(listing)
		for browser in browsers: browser.poll()
	for games in seen:
		check(games.size() == 1, "two simultaneous browsers receive independent replies")
		if not games.is_empty():
			var entry = games[0]
			check(entry.address == "127.0.0.1" and entry.lan, "use packet source")
			check(entry.title == listing.title and entry.locked and entry.wave == 3, "protected wave")
	check(not listing.has("address") and not listing.has("lan"), "host metadata stays private")
	for browser in browsers: browser.close()

	var probe := PacketPeerUDP.new()
	check(probe.bind(0, "127.0.0.1") == OK, "bind raw test guest")
	probe.set_dest_address("127.0.0.1", LAN.PORT)
	var query := LAN.PREFIX.to_ascii_buffer() + Crypto.new().generate_random_bytes(LAN.NONCE_BYTES)
	probe.put_packet(query)
	await process_frame
	host.poll()
	check(probe.get_available_packet_count() == 0, "closed room does not advertise")
	probe.put_packet(query + query)
	for i in 4: probe.put_packet(query)
	await process_frame
	host.poll(listing)
	await process_frame
	check(probe.get_available_packet_count() == 1, "malformed queries and duplicates ignored")
	if probe.get_available_packet_count() > 0:
		check(probe.get_packet() == query + JSON.stringify(listing).to_utf8_buffer(), "reply contains only challenge and listing")
	probe.close()
	host.close()
	check(host.start_host() == OK, "discovery port is reusable")
	host.close()
	print("LAN_DISCOVERY failures ", failures)
	quit(1 if failures else 0)
