extends SceneTree
## scripts/godot --headless --script ../tests/terrain/water.gd

const Terrain = preload("res://terrain/terrain.gd")
const Map = preload("res://map.gd")
const CELLS := Terrain.SIZE * 2

var failures := 0


func check(success: bool, label: String) -> void:
	if not success:
		push_error(label)
		failures += 1


func _initialize() -> void:
	var land := Voxels.new()
	land.setup(1771,Map.SOIL)
	var lake := land.water_mask()
	check(lake.size()==CELLS*CELLS and lake.count(255)>9000, "Lake and creek area")
	check(land.in_water(0,73) and land.in_water(111,15), "Lake and source connected")
	check(absf(land.height_at(0,73)+6)<0.2, "Depth at lake centre")
	check(not land.in_water(0,0) and not land.in_water(-6,-68), "Water at bowl or gorge")
	for point in Map.line(Map.BROOK,3.):
		if point.x>111 or point.distance_to(Map.FORD)<9.: continue
		check(land.height_at(point.x,point.y)<-3.5, "Shallow creek at %s" % point)
	check(land.in_water(Map.FORD.x,Map.FORD.y) and absf(land.height_at(Map.FORD.x,Map.FORD.y)+1.45)<.03, "Nobody can wade through the ford")
	for x in range(-3,4):
		for z in range(-2,2):
			check(absf(land.height_at(Map.MILL.x+x,Map.MILL.y+z)-.3)<.03, "Uneven mill plot %d/%d" % [x,z])
	var wheel := Map.MILL+Vector2(0,4)
	check(land.in_water(wheel.x,wheel.y) and land.height_at(wheel.x,wheel.y)<-1.75, "Mill wheel cannot turn")
	check(absf(land.water_distance(Map.MILL.x,Map.MILL.y+2.88))<.02, "Mill bank moved")
	print("Lake floor %.2f m, wheel %.2f m, total water %.1f m²" % [land.height_at(0,73), land.height_at(wheel.x,wheel.y), lake.count(255)*.25])
	var mismatches := 0
	for z in CELLS:
		for x in CELLS:
			var wx := x*.5-Terrain.HALF_SIZE+.25
			var wz := z*.5-Terrain.HALF_SIZE+.25
			var d := land.water_distance(wx,wz)
			var wet := land.in_water(wx,wz)
			if wet!=(lake[z*CELLS+x]==255) or (absf(d)>.15 and wet!=(d<0)):
				mismatches += 1
			if wz<=7. and wet:
				mismatches += 1
	check(mismatches==0, "Shoreline mismatches: %d" % mismatches)
	var previous := land.height_at(-38,73)
	for i in range(1,21):
		var current := land.height_at(-38+i*.5,73)
		check(absf(current-previous)<.48, "Steep exit at %.1f/73" % (-38+i*.5))
		previous = current

	# A wall isolates the pit again, then restoring the original game section
	# must invalidate the same cache even when a client has kept its old mask.
	land.edit(Vector3(1,-1,50),2.1,false,false)
	check(not land.in_water(1,50), "Isolated hole flooded")
	for z in [52,54,56,58]:
		land.edit(Vector3(1,-1,z),2.1,false,false)
	check(land.in_water(1,50), "Open canal did not flood")
	var connected := land.water_mask()
	check(connected!=lake, "Mask snapshot mutated")
	var west := land.read_section(146)
	var east := land.read_section(147)
	land.edit(Vector3(1,-1,53),2.7,true,false)
	check(not land.in_water(1,50), "Restored dam leaked")
	check(land.write_section(146,west) and land.write_section(147,east), "Could not repair sections")
	check(land.water_mask()==connected, "Repair left stale water")
	# Only the waterfall side of a dam on the upper reach still has a source.
	for z in range(10,24):
		land.edit(Vector3(106,-1,z),1.6,true,false)
	check(land.in_water(111,15) and not land.in_water(98,17), "Wrong side of creek dam flooded")
	print("Water failures: ", failures)
	quit(1 if failures else 0)
