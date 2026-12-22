extends RefCounted
## Only the host lights fuses, including those touched by the blast from a
## neighbouring barrel. Each charge is removed before detonating.

var fuses={}
var arena

func _init(world):
	arena=world

func ignite(uid:int):
	if fuses.has(uid): return
	fuses[uid]=arena.age+.21
	arena.announce(["fuse",uid])

func spark(p):
	if not arena.show_visuals: return
	var wick=arena.ball(p.art,Vector3(.244,1.29,-.025),.067,Color("ffd43a"))
	wick.name="Funke"
	wick.material_override.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	wick.create_tween().tween_property(wick,"scale",Vector3.ONE*3.,.21)

func tick():
	for uid in fuses.keys():
		if fuses[uid]>arena.age: continue
		fuses.erase(uid)
		if not arena.props.has(uid): continue
		var at=arena.props[uid].at
		arena.announce(["erase",uid])
		arena.wildlife.scare(at,at,15.)
		for id in arena.enemies.keys():
			var distance=arena.enemies[id].at.distance_to(at)
			if distance>=5.: continue
			arena.launch(id,at,11.-distance)
			arena._hit(id,roundi(154.-distance*24.),at)
		arena._crater(at,1.9)
		arena.debris.disturb(at,2.)
