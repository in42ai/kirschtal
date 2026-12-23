extends SceneTree
## Records poses for art/poster.py from the running game, so the key art shows real animation.
## scripts/godot --fixed-fps 60 -s ../art/cast.gd   writes konzept/posen.json
const Avatar=preload("res://avatar.gd")
var arena
var cast={}

func _initialize(): run.call_deferred()

# Every visible model part below node, relative to a base the poster can place freely.
func record(title,node,base):
	var parts=[]
	for part in node.find_children("*","MeshInstance3D",true,false):
		if not part.is_visible_in_tree() or part.mesh==null: continue
		var source=part.mesh.resource_path
		if not source.begins_with("res://models/"): continue
		var t=base.affine_inverse()*part.global_transform
		var numbers=[]
		for v in [t.basis.x,t.basis.y,t.basis.z,t.origin]:
			for i in 3: numbers.append(snappedf(v[i],.0001))
		var kind=source.get_file().get_slice(".",0)
		var entry=[kind,str(part.mesh.resource_name).trim_prefix(kind+"_"),numbers]
		if part.material_override is ShaderMaterial:
			var tint=part.material_override.get_shader_parameter("tint")
			if tint!=null: entry.append(tint.to_html(false))
		parts.append(entry)
	cast[title]=parts

func figure(title,index,worn,slot,frames,speed=0.,shooting=[],turn=0.):
	var p={"index":index,"body":Node3D.new(),"slot":slot,"shooting":false,"down":0.,"yaw":PI,"worn":worn}
	arena.add_child(p.body)
	p.art=Avatar.create(arena,900+index,index,"")
	p.body.add_child(p.art)
	Avatar.dress(p.art,worn,index)
	p.art.rotation.y=0.
	for i in 60+frames:
		p.body.position+=Vector3(0,0,speed/60.)
		p.shooting=i-60 in shooting
		if slot==0 and p.shooting: Avatar.fire(p,false)
		if slot==0: p.art.rotation.y=0.
		Avatar.animate(p,1./60.,1.+i/60.)
	record(title,p.art,p.body.global_transform*Transform3D(Basis(Vector3.UP,turn),Vector3.ZERO))
	p.body.free()

func thief(title,kind,frames,speed):
	var id=1000+kind*4
	arena.announce(["arrive",id,kind,arena.ground(0,-13),100])
	var e=arena.enemies[id]
	e.yaw=0.
	e.skill=9.
	for i in frames:
		e.at+=Vector3(0,0,speed/60.)
		e.node.position=e.at
		e.node.rotation.y=0.
		e.node.animate(e,1./60.,false)
	record(title,e.node,Transform3D(Basis.IDENTITY,arena.to_global(e.at)))
	arena.announce(["defeat",id])

func tower(title,base,branch,level):
	var uid=arena.put(arena.TOWERS[base],arena.ground(-3,-14))
	for step in range(2,level+1): arena.apply_event(["boost",uid,branch if step==3 else 0])
	var p=arena.props[uid]
	for i in 90: arena.TowerArt.idle(p,1./60.,1.+i/60.)
	record(title,p.art,Transform3D(Basis.IDENTITY,arena.to_global(p.at)))
	arena.erase(uid)

func run():
	root.unfocusable=true
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	AudioServer.set_bus_mute(0,true)
	arena=game.menu_world
	for i in 40: await process_frame
	arena.guard.rage=70.
	for i in 30: await process_frame
	record("knoedel",arena.guard.body,Transform3D(Basis.IDENTITY,arena.global_position))
	arena.set_process(false)
	arena.set_physics_process(false)
	figure("graben",0,Vector3i.ZERO,1,14,0.,[0,1,2])
	figure("schaufeln",3,Vector3i.ZERO,1,6,0.,[0,1,2])
	figure("schiessen",1,Vector3i.ZERO,0,10,0.,[2,9])
	figure("laufen",2,Vector3i.ZERO,3,22,6.5)
	figure("ritter",1,Vector3i(1,3,6),0,9,0.,[8])
	for i in 3: thief("laeufer%d"%i,0,60+[4,11,19][i],2.4)
	thief("sieb",1,68,2.2)
	thief("segler",2,50,2.6)
	thief("sahne",3,73,2.2)
	thief("tante",4,66,1.3)
	thief("maulwurf",5,63,1.8)
	thief("holzfaeller",6,71,2.)
	thief("ballon",9,60,1.2)
	thief("riese",10,74,1.4)
	tower("muehle",0,1,4)
	tower("gelee",1,1,3)
	tower("besen",2,1,2)
	tower("brause",3,1,3)
	tower("bienenstock",0,2,4)
	var file=FileAccess.open("res://../konzept/posen.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(cast).replace("],[\"","],\n[\""))
	print("CAST ",cast.keys().map(func(k): return "%s %d"%[k,cast[k].size()]))
	quit()
