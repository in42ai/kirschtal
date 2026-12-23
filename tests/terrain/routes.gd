extends SceneTree
## scripts/godot --headless --script ../tests/terrain/routes.gd

const Arena = preload("res://arena.gd")
const SEED := 870
const DT := 1.0 / 30
var a := Arena.new()
var failures := 0
var warnings := 0
var earth := 0
var first_dig := -1.0
var deck := Arena.Map.BRIDGE
var west := deck+Vector3(-14,0,0)
var whole := (1<<(2*Arena.Bridge.REACH-1))-1


func check(success: bool, label: String) -> void:
	if not success:
		push_error(label)
		failures += 1


func reset_field() -> void:
	for uid in a.enemies:
		a.enemies[uid].node.queue_free()
	a.enemies.clear()
	for uid in a.props.keys():
		a.erase(uid)
	a.terrain.setup(SEED)
	a.rebuild()
	earth = 0
	warnings = 0
	first_dig = -1
	a.age = 0.


# Four rows of boulders round the western landing, open towards the bridge. Centre and half size.
func fence() -> PackedVector3Array:
	var boxes := PackedVector3Array()
	var half: Vector3 = a.EXTENTS.stein
	for ring in 4:
		for i in 40:
			var offset := Vector2.from_angle(TAU*i/40)*(4.+1.6*ring)
			if offset.x>0 and absf(offset.y)<2.+half.z: continue
			boxes.append(a.ground(west.x+offset.x,west.z+offset.y)+Vector3.UP*half.y)
			boxes.append(half)
	return boxes


func spawn(pos: Vector3):
	var id := a.enemies.size()
	a.apply_event(["arrive",id,0,pos,35])
	return a.enemies[id]


func advance() -> void:
	a.age += DT
	if a.routes_dirty: a.rebuild()
	a.terrain.begin_batch()
	for e in a.enemies.values():
		a._march(e, DT)
	a.terrain.end_batch()


func reach(label: String, e: Dictionary, timeout := 90.0) -> void:
	for i in ceili(timeout/DT):
		if e.at.length() < a.CONTACT:
			print(label, " arrival %.1f s, warnings %d, earth %d" % [a.age,warnings,earth])
			return
		advance()
	check(false, "%s stuck at %s, next step %s, digs %d" % [label,e.at,a.routes.step(e.at),earth])


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	root.add_child(a)
	a.setup(SEED,0,{1:false},1,true)
	a.roster.clear()
	a.event_sent.connect(func(event):
		if event[0] == "warning": warnings += 1
		if event[0] == "earth":
			if earth == 0: first_dig = a.age
			earth += 1
	)
	# No lane leads over the bridge. Whoever stands fenced in on the western bank has to cross it.
	var walls := fence()
	for i in range(0,walls.size(),2): a.put("stein",walls[i]-Vector3.UP*walls[i+1].y)
	a.rebuild()
	var crossed := [false, false]
	spawn(a.ground(a.ENTRY[0].x,a.ENTRY[0].y))
	spawn(west)
	for i in 3000:
		advance()
		for j in 2:
			var p = a.enemies[j].at
			if absf(p.x-deck.x)<2 and absf(p.z-deck.z)<2 and (p.y<3 if j==0 else p.y>8):
				crossed[j] = true
		if a.enemies[0].at.length()<a.CONTACT and a.enemies[1].at.length()<a.CONTACT:
			break
	check(crossed.all(func(value): return value), "Separate bridge routes %s" % [crossed])
	check(earth == 0 and warnings == 0, "Open roads caused a breach")
	for e in a.enemies.values():
		check(e.at.length()<a.CONTACT, "Bridge runner stuck at %s" % e.at)

	reset_field()
	var preview := Routes.new()
	preview.set_lanes(a.Map.ROADS)
	preview.set_bridge(deck,a.Bridge.REACH)
	preview.set_bridge_sections(whole)
	preview.rebuild(a.terrain.voxels, PackedVector3Array(), true)
	for x in [-111,111]:
		for z in [-111,111]:
			var corner := Vector3(x,a.terrain.height_at(x,z),z)
			var path := preview.path(corner)
			check(path[0].is_equal_approx(corner) and path[-1]==Vector3.ZERO, "No route from %s" % corner)
	preview.rebuild(a.terrain.voxels, walls, true)
	var full := preview.path(west)
	check(Array(full).any(func(p): return p.x==deck.x+3 and p.y==deck.y), "Full bridge not traversed")
	# Three strips from 2 to 4 m east of the keystone.
	preview.set_bridge_sections(whole & ~(7 << 14))
	preview.rebuild(a.terrain.voxels, walls, true)
	var stopped := preview.path(west)
	preview.rebuild(a.terrain.voxels, PackedVector3Array(), true)
	var detour := preview.path(west)
	check(detour[-1]==Vector3.ZERO, "Broken bridge blocked a detour")
	for p in stopped+detour:
		var q := p-deck
		check(q.x<2 or q.x>4 or absf(q.z)>2 or p.y==a.terrain.height_at(p.x,p.z), "Crossed missing deck in midair")
	for x in range(-13,14):
		for z in range(-2,3):
			var spot := deck+Vector3(x,0,z)
			var expected: float = a.terrain.height_at(spot.x,spot.z) if x>=2 and x<=4 else 9.0
			check(preview.path(spot)[0].y==expected, "Wrong deck height at %d/%d" % [x,z])
	preview.set_bridge_sections(whole)
	preview.rebuild(a.terrain.voxels, walls, true)
	check(preview.path(west)==full, "Resetting mask did not restore bridge")
	preview.rebuild(a.terrain.voxels, PackedVector3Array(), false)
	check(preview.path(deck)[0].y==a.terrain.height_at(deck.x,deck.z), "Bridge flag ignored")

	var source := Vector3(8,0,0)
	var original: int = a.terrain.checksum()
	preview.set_brush(source,3.8,false)
	preview.rebuild(a.terrain.voxels, PackedVector3Array(), false)
	var planned := preview.path(source)
	check(a.terrain.checksum()==original and planned[0].y < -3, "Preview failed to isolate field")
	preview.rebuild(a.terrain.voxels, PackedVector3Array(), false)
	check(preview.path(source)[0].y==0, "One-shot preview remained active")
	var runner = spawn(Vector3(8,0,0))
	a.terrain.edit(runner.at,3.8,false)
	a.rebuild()
	check(a.routes.path(source)==planned, "Preview differs from actual route")
	for i in 15: advance()
	check(runner.at.y < -3, "Runner did not fall into new crater")
	reach("Deep crater", runner)
	check(first_dig>=2., "Crater needs a warning before a dig")

	reset_field()
	# Successive blasts can leave a shaft deeper than one digging stroke.
	for i in 6: a.terrain.edit(Vector3(8,-i*1.35,0),1.7,false)
	a.rebuild()
	reach("Deep shaft",spawn(a.ground(8,0)))

	reset_field()
	# The straight way along the road clips the rim, which leads back to where it began.
	for i in 2: a.terrain.edit(a.ground(2.5,-14.5),1.7,false)
	a.rebuild()
	reach("Crater rim on the road",spawn(a.ground(4,-15)),20.)

	reset_field()
	a.terrain.edit(Vector3(9,-5,0),2.4,false)
	var bottom := a.terrain.floor_at(9,-5,0)
	reach("Under overhang", spawn(Vector3(9,bottom,0)))
	check(first_dig>=2., "Roof crossed without digging")

	reset_field()
	a.terrain.begin_batch()
	for y in range(5): a.terrain.edit(Vector3(9,y,0),1.3,true)
	a.terrain.end_batch()
	reach("Down from mound", spawn(a.ground(9,0)))
	check(first_dig>=2., "High descent needs a ramp")

	reset_field()
	a.terrain.begin_batch()
	for i in 48:
		var theta := TAU*i/48
		var point := Vector3(cos(theta)*7,0,sin(theta)*7)
		a.terrain.edit(point,1.58,true)
		a.terrain.edit(point+Vector3.UP,1.58,true)
	a.terrain.end_batch()
	reach("Enclosed bowl", spawn(a.ground(11,0)))
	check(first_dig>=2., "Wall crossed without warning")

	reset_field()
	# Staggered walls force a long but open switchback near the goal.
	for z in range(-13,5):
		a.put("stein",a.ground(6,z))
	for z in range(-4,14):
		a.put("stein",a.ground(10,z))
	reach("Open maze", spawn(a.ground(14,0)))
	check(earth == 0 and warnings == 0, "Maze shortcut instead of detour")
	reset_field()
	# The gate opposite the runner has one layer. The nearest wall has two.
	for dz in [-4,4]:
		for x in range(5,14,2):
			a.put("stein",a.ground(x,dz))
			a.put("stein",a.ground(x,dz*1.5))
	for z in range(-2,3,2):
		for x in [3,5,13]:
			a.put("stein",a.ground(x,z))
		if z!=0: a.put("stein",a.ground(15,z))
	a.rebuild()
	var approach=a.routes.path(a.ground(7,0))
	check(approach[-1].x>10, "Attacked nearest wall instead of weak gate")
	reach("Weak gate", spawn(a.ground(7,0)))
	check(earth==0 and warnings==1, "Gate did not open by demolition")

	reset_field()
	for i in 12: spawn(a.ground(0,-35))
	for i in 180: advance()
	var positions := {}
	for e in a.enemies.values():
		positions[Vector3i((e.at*2.).round())] = true
	check(positions.size() >= 11, "Crowd still stacked: %d distinct positions" % positions.size())
	check(warnings == 0 and earth == 0, "Crowding caused needless digging")
	print("Navigation failures: ", failures)
	quit(1 if failures else 0)
