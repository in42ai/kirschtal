extends RefCounted
## Local geometry is shared across instances. Only the damage, colliders and
## visible sections belong to an individual building or tree.

const Bridge = preload("res://bridge.gd")
const TREES = ["birke","tanne","weide","kirsche"]
const HOUSES = ["haus","backstube","hausblau","hausrosa","markt","scheune","glockenturm","aussicht","muhlhaus"]
const NAMES = {"W":"Wand","S":"Eckpfosten","D":"Dach","B":"Stamm","A":"Ast","K":"Brückenbogen","R":"Brüstung"}
# Things pickers leave at a cherry tree, each one tied to the section it falls with.
const PICKERS = {"Leiter":"A_2_0","Korb":"B_0","Schaukel":"A_2_1","Nest":"B_1","Stuetze":"A_2_1"}
const CORNERS = [["Leiter","Korb"],[],["Schaukel"],["Nest"],["Stuetze"],[],["Korb"],["Stuetze","Nest"]]
const STRENGTH = {"W":80,"S":120,"D":40,"B":80,"A":40,"K":120,"R":40}

static func _layout(arena,kind):
	var source=arena.model("bruecke" if kind=="bruecke" else kind+"_teile")
	var result={}
	for node in source.get_children():
		var key=String(node.name)
		var bounds=node.transform*node.get_aabb()
		if kind=="bruecke": bounds=Bridge.bounds(key)
		var shape=BoxShape3D.new()
		shape.size=bounds.size.max(Vector3.ONE*.06)
		var center=bounds.get_center()
		var transform=Transform3D(Basis(),center)
		# A sloping roof and a forked branch leave large gaps inside their boxes.
		if key[0] in ["D","A"]:
			shape=node.mesh.create_convex_shape(true,true)
			transform=node.transform
		if key[0]=="K":
			shape=Bridge.stone(key)
			transform=Transform3D.IDENTITY
		result[key]={"mesh":node.mesh,"transform":node.transform,"shape":shape,
			"pose":transform,"bounds":bounds}
	source.free()
	return result

static func build(arena,p):
	if not arena.layouts.has(p.kind):
		arena.layouts[p.kind]=_layout(arena,p.kind)
	p.parts={}
	for key in arena.layouts[p.kind]:
		var form=arena.layouts[p.kind][key]
		var hit=CollisionShape3D.new()
		hit.shape=form.shape
		hit.transform=form.pose
		p.body.add_child(hit)
		var part={"form":form,"collider":hit,"hp":STRENGTH[key[0]]}
		if key.begins_with("S_") or key=="B_0":
			var foot=p.body.transform*form.bounds.get_center()
			foot.y=arena.terrain.height_at(foot.x,foot.z)
			part.foot=foot
		p.parts[key]=part
	if not arena.show_visuals: return
	if p.kind=="bruecke": expose(p)
	else:
		p.art.add_child(arena.model(p.kind))
		if p.kind in TREES: _grow(arena,p)

# No two trees of a kind stand alike. Only the drawing varies, by position, never the colliders.
static func _grow(arena,p):
	var rng=RandomNumberGenerator.new()
	rng.seed=hash(Vector2i(roundi(p.at.x*4.),roundi(p.at.z*4.)))
	var lean=Vector3(rng.randf_range(-1.,1.),0,rng.randf_range(-1.,1.))*(.022 if p.kind=="kirsche" else .045)
	var wide=rng.randf_range(.94,1.05)
	p.art.transform=Transform3D(Basis.from_euler(lean).scaled_local(Vector3(wide,rng.randf_range(.92,1.08),wide)),Vector3.ZERO)
	# Loose leaves hide a coarser level well, and 250 trees add up.
	for mesh in p.art.find_children("*","MeshInstance3D",true,false): mesh.lod_bias=.35
	if p.kind!="kirsche": return
	p.extras={}
	var corner=arena.model("obstgarten")
	for title in CORNERS[rng.randi()%CORNERS.size()]:
		var item=corner.get_node(title)
		item.owner=null
		corner.remove_child(item)
		p.art.add_child(item)
		p.extras[title]=item
		# Too small to see from the building view.
		item.visibility_range_end=60.
		if title=="Korb":
			var at=p.body.transform*(p.art.transform*item.position)
			item.position.y+=arena.terrain.height_at(at.x,at.z)-at.y
	corner.free()

static func expose(p):
	if p.has("exposed"): return
	p.exposed=true
	var extras=p.get("extras",{})
	for title in extras: p.art.remove_child(extras[title])
	for original in p.art.get_children():
		original.hide()
		original.queue_free()
	for key in p.parts:
		var part=p.parts[key]
		var node=MeshInstance3D.new()
		node.mesh=part.form.mesh
		node.transform=part.form.transform
		p.art.add_child(node)
		part.visual=node
	for title in extras:
		var part=p.parts[PICKERS[title]]
		extras[title].position-=part.form.transform.origin
		part.visual.add_child(extras[title])
	p.erase("extras")

static func nearest(p,at):
	var point=p.body.transform.affine_inverse()*at
	var best=INF
	var found=""
	for key in p.parts:
		var b=p.parts[key].form.bounds
		var distance=point.distance_to(point.clamp(b.position,b.end))
		# At touching faces favour the exposed frame over a deep window box.
		var score=distance+.012*point.distance_to(b.get_center())
		if score<best:
			best=score
			found=key
	return found

static func unsupported(parts,removed):
	# A tree falls from the lowest broken section. Its crown stays on the log.
	var loose=[]
	if parts.has("B_0"):
		var cut=3
		for key in removed:
			if key[0]=="B": cut=mini(cut,int(key[2]))
		for key in parts:
			if key not in removed and int(key[2])>=cut: loose.append(key)
		return loose
	var posts=[]
	for key in parts:
		if key[0]=="S" and key not in removed: posts.append(key)
	var standing=[]
	for key in parts:
		if key in removed: continue
		if posts.size()<2:
			loose.append(key)
			continue
		if key[0]!="W": continue
		var side=key[2]
		var anchors=0
		for post in posts:
			if side in post.substr(2): anchors+=1
		var row=key.split("_")
		var base=true
		if row.size()==4 and int(row[2])>0:
			for level in int(row[2]):
				var below="W_%s_%d_%s"%[side,level,row[3]]
				if below in removed or not parts.has(below): base=false
		if anchors==0 or (anchors==1 and not base):
			loose.append(key)
		else: standing.append(key)
	if posts.size()<2: return loose
	var roof=[]
	for key in parts:
		if key[0]!="D" or key in removed: continue
		if key[2].is_valid_int() or key.begins_with("D_Giebel"):
			if not _carried(parts,key,posts+standing): loose.append(key)
			elif key[2].is_valid_int(): roof.append(key)
	for key in parts:
		if key[0]=="D" and key not in removed and not key[2].is_valid_int() and not key.begins_with("D_Giebel"):
			if not _carried(parts,key,roof): loose.append(key)
	return loose

static func _carried(parts,key,bearings):
	var overlap=parts[key].form.bounds.grow(.1)
	for bearing in bearings:
		var b=parts[bearing].form.bounds
		if overlap.position.x<b.end.x and overlap.end.x>b.position.x and overlap.position.z<b.end.z and overlap.end.z>b.position.z:
			return true
	return false
