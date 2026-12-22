extends RefCounted

const Dust=preload("res://dust.gd")
const DELAY=4.
var arena
var braces={}
var pending={}
var cracks={}

func _init(world):
	arena=world

func _tips():
	return PackedVector3Array(braces.values())

func inspect(center,radius):
	var at=arena.terrain.unstable(center,radius,_tips())
	if not at.is_finite(): return
	for spot in pending:
		if spot.distance_to(at)<2.: return
	pending[at]=arena.age+DELAY
	arena.announce(["creak",at])
	for id in arena.roster:
		var p=arena.roster[id]
		if not p.bot and at.distance_to(p.at)<15.:
			arena.notice.emit(id,"Einsturzgefahr! Mit B die Decke abstützen")

func end_warning(at):
	if is_instance_valid(cracks.get(at)): cracks[at].queue_free()
	cracks.erase(at)
	pending.erase(at)

func tick():
	for at in pending.keys():
		if arena.age<pending[at]: continue
		arena.announce(["collapse",at,_tips()])
		inspect(at,3.)

func brace(id,at):
	if arena.roster[id].at.distance_to(at)>20. or maxf(absf(at.x),absf(at.z))>arena.Terrain.HALF_SIZE-3: return
	var layers=arena.terrain.layers_at(at.x,at.z)
	for i in range(0,layers.size()-2,2):
		var top=layers[i+1]
		var floor_y=layers[i]
		var h=top-floor_y
		if h<1.6 or h>9. or at.y<floor_y-.35 or at.y>layers[i+2]+.35: continue
		var foot=Vector3(at.x,floor_y,at.z)
		for p in arena.roster.values():
			if foot.distance_to(Vector3(p.at.x,floor_y,p.at.z))<.7 and p.at.y<top and p.at.y+1.8>floor_y:
				arena.notice.emit(id,"Etwas mehr Abstand zum Pfosten")
				return
		for point in braces.values():
			if point.distance_to(foot+Vector3.UP*h)<1.:
				arena.notice.emit(id,"Hier steht schon eine Stütze")
				return
		var uid=arena.next_uid
		arena.announce(["brace",uid,foot,h])
		for spot in pending.keys():
			if spot.distance_to(braces[uid])<4. and not arena.terrain.unstable(spot,.1,_tips()).is_finite():
				arena.announce(["stable",spot])
		arena.notice.emit(id,"Holzstütze gesetzt")
		return
	arena.notice.emit(id,"Auf den Boden oder die Decke einer Höhle zielen")

func place(uid,foot,h):
	var body=StaticBody3D.new()
	body.set_meta("uid",uid)
	arena.add_child(body)
	body.position=foot
	var extent=Vector3(.16,h*.5,.16)
	arena.collider(body,Vector3.UP*extent.y,extent)
	var art=Node3D.new()
	body.add_child(art)
	if arena.show_visuals:
		arena.box(art,Vector3.UP*extent.y,extent*2.,Color("b87841"))
		arena.box(art,Vector3.UP*(h-.11),Vector3(1.48,.23,.42),Color("7d462d"))
		for side in [-1,1]:
			arena.box(art,Vector3(.33*side,h-.46,0),Vector3(.15,.83,.21),Color("995428")).rotation.z=-side*.83
		for y in [.18,h-.32]:
			arena.box(art,Vector3.UP*y,Vector3(.35,.15,.35),Color("47414b"))
	arena.props[uid]={"kind":"stuetze","at":foot,"extent":extent,"body":body,"art":art,
		"hp":80,"maxhp":80,"tower":-1,"owner":0}
	arena.next_uid=maxi(arena.next_uid,uid+1)
	braces[uid]=foot+Vector3.UP*h
	arena.routes_dirty=true

func valid(uid):
	var p=arena.props[uid]
	var layers=arena.terrain.layers_at(p.at.x,p.at.z)
	for i in range(0,layers.size()-2,2):
		if absf(layers[i]-p.at.y)<.45 and absf(layers[i+1]-braces[uid].y)<.45: return true
	return false
