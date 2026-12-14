extends SceneTree
## scripts/godot --headless --script ../tests/terrain/collapse.gd

const Terrain = preload("res://terrain/terrain.gd")
const CAVE := Vector3(0,-4,0)
const RADIUS := 3.35
var land := Terrain.new()
var posts := PackedVector3Array()
var drops := []
var notices := 0
var failures := 0


func check(condition: bool, label: String) -> void:
	if not condition:
		push_error(label)
		failures += 1


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	root.add_child(land)
	land.setup(1771)
	land.detached.connect(func(pieces): drops.append(pieces))
	land.changed.connect(func(_center,_radius): notices += 1)

	# Same roof thickness as the wide cave, but supported by close walls.
	land.edit(Vector3(-7,-2,0),1.35,false)
	check(land.unstable(Vector3(-7,-2,0),1.35,posts)==Vector3.INF, "Narrow tunnel weakened")
	land.edit(Vector3(7,-5.1,0),RADIUS,false)
	check(land.unstable(Vector3(7,-5.1,0),RADIUS,posts)==Vector3.INF, "Thick roof weakened")
	land.edit(CAVE,RADIUS,false)
	var before := land.checksum()
	var at := land.unstable(CAVE,RADIUS,posts)
	check(at.is_finite(), "Wide, thin roof did not warn")
	if not at.is_finite():
		quit(1)
		return
	var layers := land.layers_at(at.x,at.z)
	check(at.y>=layers[1] and at.y<=layers[2], "Warning outside solid roof")
	check(drops.is_empty() and land.checksum()==before, "Warning or regular dig emitted debris")
	var brace := Vector3(at.x,layers[1],at.z)
	posts.append(brace)
	check(land.unstable(CAVE,RADIUS,posts)==Vector3.INF, "Post ignored")
	land.collapse(at,posts)
	check(land.checksum()==before and drops.is_empty() and notices==3, "Post did not cancel pending collapse")
	posts[0] = brace - Vector3.UP*1.1
	check(land.unstable(CAVE,RADIUS,posts)==at, "Short post held up ceiling")

	land.begin_batch()
	land.collapse(at,posts)
	check(drops.size()==1 and notices==3, "Detached pieces were not delivered inline")
	check(land.height_at(at.x,at.z)==layers[0], "Collapse damaged floor or did not open the roof")
	var after := land.checksum()
	land.collapse(at,posts)
	land.end_batch()
	check(after!=before and land.checksum()==after and notices==4, "Duplicate collapse changed terrain")
	check(drops.size()==1 and not drops[0].is_empty(), "Missing or duplicate debris")
	if drops.is_empty():
		quit(1)
		return
	var volume := 0.
	for block: AABB in drops[0]:
		volume += block.get_volume()
		check(block.has_volume() and block.get_longest_axis_size()<=1.51, "Bad debris dimensions")
		check(block.get_center().distance_to(at)<3, "Non-local debris")
	check(volume>1 and volume<30, "Unreasonable debris volume")
	await physics_frame
	await physics_frame
	var ray := PhysicsRayQueryParameters3D.create(at+2*Vector3.UP,at-9*Vector3.UP)
	var hit := root.world_3d.direct_space_state.intersect_ray(ray)
	check(not hit.is_empty() and absf(hit.position.y-layers[0])<.2, "Collapsed roof still collides")

	# Replay without the short post and check both terrain and debris.
	land.setup(1771)
	land.edit(Vector3(-7,-2,0),1.35,false)
	land.edit(Vector3(7,-5.1,0),RADIUS,false)
	land.edit(CAVE,RADIUS,false)
	land.collapse(at,PackedVector3Array())
	check(land.checksum()==after and drops.size()==2 and drops[0]==drops[1], "Replay diverged")
	land.setup(1771)
	land.edit(CAVE,RADIUS,false)
	land.edit(Vector3.ZERO,2.4,true)
	before = land.checksum()
	land.collapse(at,PackedVector3Array())
	check(land.checksum()==before and drops.size()==2, "Repaired roof collapsed")

	land.begin_batch()
	for i in 5:
		land.edit(Vector3(0,i,6),1.2,true)
	land.preview_edit(Vector3(0,2,6),1.8,false)
	check(drops.size()==2, "Preview caused a collapse")
	land.edit(Vector3(0,2,6),1.8,false)
	land.edit(Vector3(0,0,6),.8,true)
	land.end_batch()
	check(drops.size()==3 and not drops[2].is_empty() and land.height_at(0,6)<1, "Detached pillar lost or repeated")

	# Widen a tunnel with the player's actual dig radius, then return rubble
	# to the floor without triggering another fall.
	land.setup(1771)
	var center := Vector3(0,-2.25,0)
	posts.clear()
	for x in [-1.5,0,1.5]:
		for z in [-1.5,0,1.5]:
			land.edit(center+Vector3(x,0,z),1.65,false)
	at = land.unstable(center,1.65,posts)
	check(at.is_finite(), "Tunnel dug by hand never weakened")
	land.collapse(at,posts)
	land.edit(Vector3(0,land.height_at(0,0),0),.9,true)
	check(drops.size()==4 and land.unstable(center,1.65,posts)==Vector3.INF, "Rubble triggered another fall")
	print("Roof %.2f m, %d fragments, %.2f m³. Failures: %d" % [layers[2]-layers[1],drops[0].size(),volume,failures])
	quit(1 if failures else 0)
