extends SceneTree
## The cut models replace an intact GLB in place. Local bounds and support names
## must survive the Blender-to-Godot coordinate conversion and reimport.

const Structure=preload("res://structure.gd")
var failures=0

func check(passed,label):
	if not passed:
		push_error(label)
		failures+=1

func bounds(model):
	var result
	for node in model.get_children():
		var b=node.transform*node.get_aabb()
		result=b if result==null else result.merge(b)
	return result

func _initialize():
	var total=0
	for kind in Structure.HOUSES+Structure.TREES:
		var whole=load("res://models/%s.glb"%kind).instantiate()
		var pieces=load("res://models/%s_teile.glb"%kind).instantiate()
		var before=bounds(whole)
		var after=bounds(pieces)
		check(before.position.distance_to(after.position)<.001 and before.end.distance_to(after.end)<.001,
			kind+" changes size on fracture")
		var tree=kind in Structure.TREES
		for anchor in (["B_0","B_1","B_2"] if tree else ["S_NE","S_NW","S_SE","S_SW"]):
			check(pieces.has_node(anchor),kind+" missing "+anchor)
		for node in pieces.get_children():
			var key=String(node.name)
			var label=kind+"/"+key
			check(node.basis.is_equal_approx(Basis.IDENTITY) and node.get_aabb().get_center().length()<.001,
				label+" pivot differs from center")
			check(node.get_aabb().has_volume() and node.mesh.surface_get_format(0)&Mesh.ARRAY_FORMAT_COLOR,
				label+" missing geometry or vertex paint")
			check(key[0] in (["A","B"] if tree else ["S","W","D"]),label+" unknown section")
			if key[0]=="A": check(pieces.has_node("B_"+key[2]),label+" orphaned branch")
			if key[0]=="S":
				check((node.position.x>0)==("E" in key) and (node.position.z<0)==("N" in key),
					label+" faces wrong corner")
			total+=1
		whole.free()
		pieces.free()
	print("Checked ",total," model fragments, failures ",failures)
	quit(1 if failures else 0)
