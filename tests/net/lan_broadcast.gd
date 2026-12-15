extends Node
## Shared by the loopback scene runner and isolated Linux exports.

const TITLE := "Geschütztes Picknick"
const Access = preload("res://net/access.gd")
var host_ip := "127.0.0.1"
var game
var phase := "opening"
var expected := ""

func fail(message: String) -> void:
	push_error("LAN access %s: %s" % [phase, message])
	get_tree().quit(1)

func rejected(reason: String) -> void:
	if expected.is_empty() or reason != expected or game.online or game.room.lan or not game.humans.is_empty():
		fail("Unexpected rejection or lobby access: " + reason)
		return
	expected = ""

func _ready() -> void:
	# Autoloads are ready before the main scene of the exported game.
	call_deferred("start")

func start() -> void:
	game = get_node("/root/Kirschtal")
	var args := OS.get_cmdline_user_args()
	var password := OS.get_environment("KIRSCHTAL_TEST_PASSWORD")
	if args.size() > 2:
		# Use production discovery on all adapters. The expected IP is for
		# direct connections and checking the source of the UDP reply only.
		host_ip = args[2]
	elif args[0] == "guest":
		game.room.lan_interfaces = PackedStringArray([host_ip])
	game.room.nostr_relays = PackedStringArray([args[1]])
	game.room.failed.connect(rejected)
	game.room.joined.connect(func():
		if not expected.is_empty(): fail("Unauthenticated join"))
	get_tree().create_timer(60).timeout.connect(func(): fail("timeout"))
	if args[0] == "host": host_game(password)
	else: join_game(password)

func host_game(password: String) -> void:
	game.host_lan(TITLE, password)
	while game.state != "room": await get_tree().process_frame
	print("LAN_ACCESS_OPEN")
	phase = "first admission"
	while game.humans.size() != 2 or not game.humans.values().all(func(h): return h.ready):
		await get_tree().process_frame
	game.launch()
	phase = "first departure"
	while game.state != "play" or game.humans.size() != 1: await get_tree().process_frame
	phase = "rejoining"
	while game.humans.size() != 2: await get_tree().process_frame
	phase = "second departure"
	while game.humans.size() != 1: await get_tree().process_frame
	game.leave()
	print("LAN_ACCESS_COMPLETE")
	get_tree().quit()

func discover(wave: int, password: String) -> Dictionary:
	game.browse_games()
	while true:
		for entry in game.games:
			if not entry.lan or entry.wave != wave or entry.players != 1: continue
			if not entry.locked or entry.address != host_ip or entry.title != TITLE or JSON.stringify(entry).contains(password):
				fail("Incorrect or unsafe LAN listing")
				return {}
			print("LAN_ACCESS_FOUND ", entry.address, " wave ", wave)
			return entry
		await get_tree().process_frame
	return {}

func join_game(password: String) -> void:
	phase = "missing password via direct IP"
	expected = Access.REQUIRED
	game.join_lan(host_ip, "")
	while not expected.is_empty(): await get_tree().process_frame
	phase = "wrong password via browser"
	var lobby := await discover(0, password)
	expected = Access.WRONG
	game.join_game(lobby, password + "-wrong")
	while not expected.is_empty(): await get_tree().process_frame
	phase = "direct IP"
	game.join_lan(host_ip, password)
	while game.state != "room" or game.humans.size() != 2: await get_tree().process_frame
	game.ready_lobby()
	while game.state != "play": await get_tree().process_frame
	game.leave()
	phase = "live discovery"
	var running := await discover(1, password)
	game.join_game(running, password)
	phase = "live admission"
	while game.state != "play": await get_tree().process_frame
	var me := multiplayer.get_unique_id()
	if not game.room.lan or not game.online or not game.humans.has(me) or game.mine.roster[me].bot:
		fail("Missing player after live join")
		return
	game.leave()
	if game.room.lan or game.online or game.state != "home":
		fail("Guest still connected after leaving")
		return
	print("LAN_ACCESS_REJOINED")
	get_tree().quit()
