extends SceneTree
## scripts/godot --headless --script ../tests/terrain/terrain.gd

const Terrain = preload("res://terrain/terrain.gd")
const Map = preload("res://map.gd")
const SEED := 1771

var failures := 0
var notices := 0
var land := Terrain.new()


func check(condition: bool, label: String) -> void:
	if not condition:
		push_error(label)
		failures += 1


func _initialize() -> void:
	run.call_deferred()


func check_collision(x: float, z: float, expected: float) -> void:
	var space := root.world_3d.direct_space_state
	var ray := PhysicsRayQueryParameters3D.create(Vector3(x,39,z), Vector3(x,-11,z))
	var result := space.intersect_ray(ray)
	check(not result.is_empty(), "Missing ground at %s/%s" % [x,z])
	if not result.is_empty():
		check(absf(result.position.y - expected) < 0.21, "Collision out of date at %s/%s. Expected %.2f got %.2f" % [x,z,expected,result.position.y])


func run() -> void:
	root.add_child(land)
	var start := Time.get_ticks_usec()
	land.setup(SEED)
	print("Created terrain in ", (Time.get_ticks_usec() - start) / 1000.0, "ms")
	check(land.section_hashes().size() == 196, "Wrong section count")
	check(land.height_at(0,0) == 0.0, "Lawn must be at 0 m")
	var bed := land.height_at(Map.BRIDGE.x,Map.BRIDGE.z)
	check(absf(bed-1.7) < 0.1, "Incorrect gorge")
	for x in [-13,13]:
		for z in range(-2,3):
			check(land.height_at(Map.BRIDGE.x+x,Map.BRIDGE.z+z) == Map.BRIDGE.y, "Bad bridge approach")
	var original := land.checksum()
	var c := Vector3(8,0,0)
	var volume := land.preview_edit(c, 2.0, false)
	check(land.checksum() == original and volume > 0, "Preview changed field or had no volume")
	check(land.edit(c,2.0,false) == volume, "Preview does not match excavation")
	check(land.edit(c,2.0,false) == 0.0, "Repeated work credited twice")
	check(land.height_at(c.x,c.z) == -2, "Crater depth")
	check(land.edit(Vector3(0,5,0), 1.0, true) == 0.0, "Floating earth accepted")
	await physics_frame
	await physics_frame
	check_collision(c.x,c.z,-2)
	check_collision(Map.BRIDGE.x-13,Map.BRIDGE.z,Map.BRIDGE.y)
	check_collision(Map.BRIDGE.x,Map.BRIDGE.z,bed)

	# Dig a cave below an intact upper floor, then undercut a raised pillar.
	land.edit(Vector3(-8,-3,0), 1.75, false)
	var layers := land.layers_at(-8,0)
	check(layers.size() == 4 and layers[-1] == INF and layers[2] == 0, "Overhang lost")
	check(land.floor_at(-8,-2,0) < -4.5, "Wrong floor under overhang")
	check(land.floor_at(-8,-8,0) == -INF, "Found a floor inside bedrock")
	# Neither the shovel nor an explosion carves the bedrock.
	var pit := Vector2(14,16)
	var rock := land.voxels.bedrock_at(pit.x,pit.y)
	check(rock > -23 and rock < -19.5, "Bedrock at %.2f m" % rock)
	for y in range(0,-24,-1):
		land.edit(Vector3(pit.x,y,pit.y), 2.4, false)
	land.edit(Vector3(pit.x,rock,pit.y), 4.0, false)
	check(absf(land.floor_at(pit.x,0,pit.y) - rock) < .001, "Dug through the bedrock")
	check(land.preview_edit(Vector3(pit.x,rock,pit.y), 1.65, false) == 0.0, "Bedrock yields soil")
	await physics_frame
	await physics_frame
	var fall := PhysicsRayQueryParameters3D.create(Vector3(pit.x,10,pit.y), Vector3(pit.x,-30,pit.y))
	var landing := root.world_3d.direct_space_state.intersect_ray(fall)
	check(not landing.is_empty() and absf(landing.position.y - rock) < .1, "Nothing to stand on")
	land.changed.connect(func(_center,_radius): notices += 1)
	land.begin_batch()
	for i in 5:
		check(land.edit(Vector3(0,i,6), 1.2, true) > 0, "Failed to raise column")
	check(notices == 0, "Published intermediate work")
	land.end_batch()
	check(notices == 5 and land.height_at(0,6) > 5, "Incomplete batch")
	land.edit(Vector3(0, 2, 6), 1.8, false)
	check(land.height_at(0,6) < 1, "Detached pillar still floating")

	# Replay and repair section changes across a four-way junction.
	land.setup(SEED)
	check(land.checksum() == original, "Seed or setup drift")
	var before := land.section_hashes()
	land.edit(Vector3.ZERO, 3, false)
	var after := land.section_hashes()
	var replica := Terrain.new()
	root.add_child(replica)
	replica.setup(SEED)
	var count := 0
	for id in before.size():
		if before[id] != after[id]:
			check(replica.write_section(id,land.read_section(id)), "Could not apply section")
			count += 1
	check(count == 4 and replica.section_hashes() == after, "Incorrect regional repair")
	check(not replica.write_section(0,PackedByteArray([1,2])), "Accepted truncated data")
	# The far corner has an extra row and column of samples and an ID above 63.
	var corner := Vector3(104,land.height_at(104,104),104)
	check(land.edit(corner,2,false)>0, "Cannot dig in outer meadow")
	var edited := land.section_hashes()
	check(edited[195]!=after[195] and edited.slice(0,195)==after.slice(0,195), "Wrong corner sector")
	var repairs := PackedVector3Array()
	replica.changed.connect(func(center,_radius): repairs.append(center))
	check(replica.write_section(195,land.read_section(195)) and replica.section_hashes()==edited, "Corner repair failed")
	check(repairs==PackedVector3Array([Vector3(104,14,104)]), "Wrong repair centre")
	replica.queue_free()
	await physics_frame
	await physics_frame
	check_collision(104,104,land.height_at(104,104))
	check_collision(-111,-111,land.height_at(-111,-111))
	for i in range(-6,7):
		check_collision(i*0.25,0,land.height_at(i*0.25,0))
		check_collision(0,i*0.25,land.height_at(0,i*0.25))

	var timings: Array[int] = []
	for i in 100:
		var pos := Vector3((i%10)-5,0,(i/10)-5)
		var t := Time.get_ticks_usec()
		land.edit(pos,1.4,i%2 == 0)
		timings.append(Time.get_ticks_usec()-t)
	timings.sort()
	print("Local edit with remesh + collision p95=%.2f ms p99=%.2f ms" % [timings[94]/1000.0,timings[98]/1000.0])
	print("Failures: ", failures)
	quit(1 if failures else 0)
