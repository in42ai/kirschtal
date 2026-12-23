extends RefCounted
## A solo checkpoint is the same seeded world a joining player receives,
## plus the simulation state that normally stays on the server.

const WorldState = preload("res://net/world_state.gd")
const PATH := "user://spielstand.sav"
const FORMAT := 0x3353544b # KTS3
const HEADER_BYTES := 12
const MAX_BYTES := 64 * 1024 * 1024
const VIEW := ["yaw", "pitch", "distance", "focus", "overhead"]


static func exists(path: String = PATH) -> bool:
	return FileAccess.file_exists(path)


static func clear(path: String = PATH) -> Error:
	return DirAccess.remove_absolute(path) if exists(path) else OK


static func write(game, path: String = PATH) -> Error:
	if path.is_empty() or game.state != "play" or game.online or game.duel or game.bots != 0:
		return ERR_UNAVAILABLE
	var a = game.mine
	if not a.is_host or a.roster.size() != 1 or not a.roster.has(1) or a.hp <= 0 or a.wave < 1:
		return ERR_UNAVAILABLE
	var data := {
		"world":WorldState.capture(a, true), "building":game.building,
		"remaining":game.remaining, "auto_wave":game.auto_wave, "view":{},
	}
	if game.camera:
		for key in VIEW:
			data.view[key] = game.camera[key]
	var raw := var_to_bytes(data)
	if raw.is_empty() or raw.size() > MAX_BYTES:
		return ERR_INVALID_DATA
	var packed := raw.compress(FileAccess.COMPRESSION_ZSTD)
	if packed.is_empty() or packed.size() > MAX_BYTES:
		return ERR_INVALID_DATA
	# Finish writing beside the last good checkpoint before replacing it.
	var temp := path + ".tmp"
	var file := FileAccess.open(temp, FileAccess.WRITE)
	if not file:
		return FileAccess.get_open_error()
	file.store_32(FORMAT)
	file.store_32(raw.size())
	file.store_32(hash([raw.size(), packed]))
	file.store_buffer(packed)
	file.flush()
	var err := file.get_error()
	if err == OK and file.get_length() != HEADER_BYTES + packed.size():
		err = ERR_FILE_CANT_WRITE
	file.close()
	if err == OK:
		err = DirAccess.rename_absolute(temp, path)
	if err != OK:
		DirAccess.remove_absolute(temp)
	return err


static func _read(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if not file or file.get_length() <= HEADER_BYTES or file.get_length() > MAX_BYTES + HEADER_BYTES:
		return {}
	if file.get_32() != FORMAT:
		return {}
	var size := file.get_32()
	var checksum := file.get_32()
	var packed := file.get_buffer(file.get_length() - file.get_position())
	if not size or size > MAX_BYTES or hash([size, packed]) != checksum:
		return {}
	var raw := packed.decompress(size, FileAccess.COMPRESSION_ZSTD)
	if raw.size() != size:
		return {}
	var data = bytes_to_var(raw)
	if not data is Dictionary or not data.has_all(["world", "building", "remaining", "auto_wave", "view"]):
		return {}
	if data.world is not Dictionary or not data.world.has_all(["solo", "seed", "arena"]):
		return {}
	if data.world.arena is not Dictionary or not data.world.arena.has_all(WorldState.ARENA):
		return {}
	return data


static func summary(path: String = PATH) -> Dictionary:
	var data := _read(path)
	if data.is_empty():
		return {}
	return {"wave":data.world.arena.wave, "building":data.building, "bots":0}


static func resume(game, path: String = PATH) -> Error:
	if game.online:
		return ERR_UNAVAILABLE
	if not exists(path):
		return ERR_FILE_NOT_FOUND
	var data := _read(path)
	if data.is_empty():
		return ERR_FILE_CORRUPT
	game.duel = false
	game.bots = 0
	game.humans = {1:{"side":0, "ready":true}}
	game._start([{1:false}], data.world.seed)
	if not WorldState.restore(game.mine, data.world, true):
		return ERR_FILE_CORRUPT
	game.building = data.building
	game.remaining = data.remaining
	game.auto_wave = data.auto_wave
	if game.camera:
		var cam = game.camera
		cam.select(cam.player.slot)
		if not data.view.is_empty():
			if data.view.overhead:
				cam.toggle()
			for key in VIEW:
				cam[key] = data.view[key]
		cam.update(0.0)
	return OK
