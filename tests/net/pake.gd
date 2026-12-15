extends SceneTree
## ./scripts/godot --headless --script ../tests/net/pake.gd

var failures := 0


func check(ok: bool, message: String) -> void:
	if not ok:
		printerr("FAIL ", message)
		failures += 1


func exchange(host_password: String, guest_password: String) -> PackedByteArray:
	var host := GamePake.new()
	var guest := GamePake.new()
	var a := host.start(true, host_password.sha256_buffer())
	var b := guest.start(false, guest_password.sha256_buffer())
	check(not a.is_empty() and not b.is_empty() and a != b, "independent first rounds")
	check(host.start(true, host_password.sha256_buffer()).is_empty(), "single start")
	var c := host.next_round(b)
	var d := guest.next_round(a)
	check(not c.is_empty() and not d.is_empty(), "both second rounds")
	check(guest.next_round(a).is_empty(), "single second round")
	var host_key := host.finish(d)
	var guest_key := guest.finish(c)
	check(host_key.size() == 32 and guest_key.size() == 32, "two 256-bit results")
	check((host_key == guest_key) == (host_password == guest_password), "only matching passwords give a common key")
	check(host.finish(d).is_empty() and guest.finish(c).is_empty(), "consume each exchange once")
	return host_key


func _initialize() -> void:
	var password := "Kirschen für Knödel"
	var first := exchange(password, password)
	check(first != exchange(password, password), "fresh keys for the next join")
	exchange(password, "different")
	var digest := password.sha256_buffer()
	check(GamePake.new().start(false, digest.slice(1)).is_empty(), "reject short hash")
	var client := GamePake.new()
	var server := GamePake.new()
	var a := server.start(true, digest)
	var b := client.start(false, digest)
	var c := server.next_round(b)
	client.next_round(a)
	c[-1] ^= 1
	check(client.finish(c).is_empty(), "reject modified second round")
	check(server.finish(PackedByteArray()).is_empty(), "reject empty second round")
	for malformed in [PackedByteArray(), a, b.slice(1), b + b, b + b.slice(0, 1)]:
		var peer := GamePake.new()
		peer.start(true, digest)
		check(peer.next_round(malformed).is_empty(), "reject malformed or reflected first round")
		check(peer.next_round(b).is_empty(), "discard failed exchange")
	print("PAKE failures ", failures)
	quit(1 if failures else 0)
