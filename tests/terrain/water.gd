extends SceneTree
## scripts/godot --headless --script ../tests/terrain/water.gd

var failures := 0


func check(success: bool, label: String) -> void:
	if not success:
		push_error(label)
		failures += 1


func _initialize() -> void:
	var land := Voxels.new()
	land.setup(1771)
	var lake := land.water_mask()
	check(lake.size()==256*256 and lake.count(255)>2200, "Lake and creek area")
	check(land.in_water(26,33) and land.in_water(63,31), "Lake and source connected")
	check(absf(land.height_at(26,33)+6)<0.2, "Depth at lake centre")
	check(not land.in_water(0,0) and not land.in_water(0,-30), "Water at bowl or gorge")
	for point in [Vector2(36,33),Vector2(43,33.5),Vector2(47,33.5),Vector2(53,32.8),
				  Vector2(56.5,29.8),Vector2(59,29.4),Vector2(63,31)]:
		check(land.height_at(point.x,point.y)<-3.5, "Shallow creek at %s" % point)
	for x in range(44,51):
		for z in range(24,29):
			check(absf(land.height_at(x,z)-.3)<.03, "Uneven mill plot %d/%d" % [x,z])
	check(land.in_water(47,30.5) and land.height_at(47,30.5)<-2., "Mill wheel cannot turn")
	check(absf(land.water_distance(47,29.4))<.01, "Mill bank moved")
	print("Lake floor %.2f m, wheel %.2f m, total water %.1f m²" % [land.height_at(26,33), land.height_at(47,30.5), lake.count(255)*.25])
	var mismatches := 0
	for z in 256:
		for x in 256:
			var wx := x*.5-63.75
			var wz := z*.5-63.75
			var d := land.water_distance(wx,wz)
			var wet := land.in_water(wx,wz)
			if wet!=(lake[z*256+x]==255) or (absf(d)>.15 and wet!=(d<0)):
				mismatches += 1
			if wz<=7. and wet:
				mismatches += 1
	check(mismatches==0, "Shoreline mismatches: %d" % mismatches)
	var previous := land.height_at(4,33)
	for i in range(1,21):
		var current := land.height_at(4+i*.5,33)
		check(absf(current-previous)<.48, "Steep exit at %.1f/33" % (4+i*.5))
		previous = current

	# A wall isolates the pit again, then restoring the original game section
	# must invalidate the same cache even when a client has kept its old mask.
	land.edit(Vector3(6,-1,33),1.6,false,false)
	check(not land.in_water(6,33), "Isolated hole flooded")
	for x in [8,10,12,14]:
		land.edit(Vector3(x,-1,33),1.6,false,false)
	check(land.in_water(6,33), "Open canal did not flood")
	var connected := land.water_mask()
	check(connected!=lake, "Mask snapshot mutated")
	var north := land.read_section(44)
	var south := land.read_section(52)
	land.edit(Vector3(9,-1,33),2.2,true,false)
	check(not land.in_water(6,33), "Restored dam leaked")
	check(land.write_section(44,north) and land.write_section(52,south), "Could not repair sections")
	check(land.water_mask()==connected, "Repair left stale water")
	print("Water failures: ", failures)
	quit(1 if failures else 0)
