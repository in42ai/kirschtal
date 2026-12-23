extends SceneTree
## scripts/godot --headless --script ../tests/terrain/ballistics.gd

const GRAVITY := 17.0
var land := Voxels.new()
var failures := 0


func check(success: bool, label: String) -> void:
	if not success:
		push_error(label)
		failures += 1


func trace(origin: Vector3, velocity := Vector3.ZERO) -> Vector4:
	return land.ballistic_hits(origin, PackedVector3Array([velocity]), GRAVITY)[0]


func descent(height: float, speed := 0.0) -> float:
	return (speed + sqrt(speed*speed + 2.0*GRAVITY*height)) / GRAVITY


func flat_ground() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 934
	var speeds := PackedVector3Array()
	for i in 1024:
		var v := Vector3(rng.randf_range(-1,1),rng.randf_range(-.3,1),rng.randf_range(-1,1))
		speeds.append(v.normalized()*rng.randf_range(3,9))
	var origin := Vector3(0,1.3,0)
	var hits := land.ballistic_hits(origin,speeds,GRAVITY)
	check(hits.size()==speeds.size(), "Missing trajectories")
	var error := 0.0
	for i in hits.size():
		var h := hits[i]
		error = maxf(error,absf(h.w-descent(origin.y,speeds[i].y)))
		error = maxf(error,Vector3(h.x,h.y,h.z).distance_to(Vector3.UP))
	check(error<.0005, "Incorrect lawn normals or flight times")
	var times: Array[int] = []
	for i in 60:
		var start := Time.get_ticks_usec()
		land.ballistic_hits(origin,speeds,GRAVITY)
		times.append(Time.get_ticks_usec()-start)
	times.sort()
	print("1024 arcs p50 %.3f ms, p95 %.3f ms" % [times[29]*.001,times[56]*.001])


func _initialize() -> void:
	land.setup(1771,preload("res://map.gd").SOIL)
	flat_ground()
	check(land.ballistic_hits(Vector3.ZERO,PackedVector3Array(),GRAVITY).is_empty(), "Empty batch")
	var rim := Vector3(111,land.height_at(111,0)+3,0)
	check(trace(rim,Vector3.RIGHT*9).w==-1, "Arc left the map")

	var x := -18.25
	var z := -60.25
	var slope := Vector3(land.height_at(x-.04,z)-land.height_at(x+.04,z),.08,
			land.height_at(x,z-.04)-land.height_at(x,z+.04)).normalized()
	var bank := trace(Vector3(x,land.height_at(x,z)+1,z))
	check(absf(bank.w-descent(1))<.0005 and Vector3(bank.x,bank.y,bank.z).dot(slope)>.999, "Gorge bank")

	var water := trace(Vector3(0,.75,73),Vector3(3,2,1))
	check(water.y==1 and absf(water.w-descent(1.75,2))<.0005, "Water surface")
	var submerged := trace(Vector3(0,-1.5,73),Vector3.UP*6)
	check(absf(submerged.w-descent(-1.5-land.height_at(0,73),6))<.0005, "Underwater launch must hit the lake bed")

	# Tracing reads edits immediately, before any render mesh or physics update.
	land.edit(Vector3.ZERO,2,false,false)
	check(absf(trace(Vector3.UP).w-descent(3))<.0005, "Crater floor")
	var cave := Vector3(7,-3,0)
	land.edit(cave,1.75,false,false)
	var roof := trace(cave,Vector3.UP*9)
	var rising := (9.0-sqrt(81.0-2.0*GRAVITY*1.75))/GRAVITY
	check(roof.y<-.999 and absf(roof.w-rising)<.0005, "First contact with tunnel ceiling")
	var wall := trace(cave,Vector3(8,1.8,0))
	check(wall.x<-.95 and absf(wall.w*8-1.75)<.02, "Tunnel wall")
	print("Ballistics failures: ", failures)
	quit(1 if failures else 0)
