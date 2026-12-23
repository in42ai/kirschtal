extends SceneTree
## Exercise aiming in an offset arena, including shots through the lake surface.
const Arena=preload("res://arena.gd")
var failures=0

func check(ok,label):
	if not ok:
		push_error(label)
		failures+=1

func _initialize():
	run.call_deferred()

# The host poses animals without a model, so its pivots have to agree with the art.
func _joints(a):
	for kind in a.wildlife.Gait.JOINTS:
		var art=a.model(kind)
		var joints=a.wildlife.Gait.JOINTS[kind]
		for part in joints:
			check(art.get_node(part).position.distance_to(joints[part])<.001,kind+" pivot of "+part)
		art.free()

# Shoot at the head one sees in the grass, far below the place where it is carried.
func _graze(a,p):
	var w=a.wildlife
	var id=w.kinds.rfind("reh")
	var rig=w.rigs[id]
	var at=w.paths[id].origin
	var path={"origin":at,"goal":at,"yaw":0.,"heading":0.,"start":a.age+3.2,"end":a.age+4.2}
	w.follow(id,path)
	while rig.chance(2.)>=.5: path.start+=.001
	a.age+=1.5
	w.tick()
	var art=null
	if not rig.model:
		art=a.model("reh")
		rig.wear(art)
	rig.apply()
	var skull=rig.head.transform*rig.head.get_aabb().get_center()
	check(skull.y<.8,"deer grazes")
	# The animal stands on a slope. Its body sphere tells how far it is tilted.
	var foot=a.ground(at.x,at.y)
	var stand=w.positions[id]-foot
	var center=w.SPECIES.reh.body
	var seen=foot+skull.rotated(Vector3.RIGHT,atan2(stand.z,stand.y)-atan2(center.z,center.y))
	check(seen.distance_to(w.heads[id])<.2,"head sphere follows the grazing head")
	var eye=seen+Vector3(1.4,.4,0)
	a._place_player(p,eye-a.fruit.EYE)
	p.slot=0
	a.fruit._seed(1,p,eye.direction_to(seen))
	check(not w.positions.has(id),"grazing deer hit at its lowered head")
	if art: art.free()

func run():
	var a=Arena.new()
	root.add_child(a)
	a.position.x=340.
	a.setup(8751,1,{1:false},1,true)
	var w=a.wildlife
	var p=a.roster[1]
	var gold=p.gold
	var start=w.positions.duplicate()
	var moved={}
	var stream=a.random.state
	await physics_frame
	check(start.size()==50 and not start.has(w.gold_id),"ordinary habitats populated")
	for n in 180:
		a.age+=.2
		w.tick()
		for id in w.positions:
			var at=w.positions[id]
			var fish=w.kinds[id]=="fisch"
			check(a.terrain.voxels.in_water(at.x,at.z)==fish,"shore crossing at "+str(at))
			if fish: check(at.y<a.Water.LEVEL and at.y>a.terrain.height_at(at.x,at.z),"fish depth")
			if start.has(id) and at.distance_to(start[id])>1.: moved[w.kinds[id]]=true
	check(moved.size()==5 and a.random.state==stream,"independent wandering for all species")
	_joints(a)
	_graze(a,p)
	a.blood=true
	var burst=a.birds.burst
	for kind in w.SPECIES:
		var id=w.kinds.find(kind)
		var center=w.positions[id]
		var at=center+Vector3.UP*2.
		a._place_player(p,at-a.fruit.EYE)
		var aim=a.fruit.target(at,Vector3.DOWN,4.)
		check(aim and aim.animal and aim.id==id,kind+" in sights")
		check(not a.fruit.target(at,Vector3.DOWN,.4),kind+" behind cover")
		p.slot=1
		p.tap=Vector3.DOWN
		a.fruit.fire(1,p)
		check(w.positions.has(id) and p.tap==Vector3.ZERO,"shovel never fires a saved shot")
		p.slot=0
		a.fruit._seed(1,p,Vector3.DOWN)
		check(not w.positions.has(id) and not w.heads.has(id) and p.impact,kind+" removed on hit")
		if a.show_visuals:
			check(not w.bodies[id].visible and burst.pieces.has(kind),kind+" fragments")
			for part in burst.pieces[kind]:
				check(burst.remains.boned.has(part),kind+" comic bone")
	check(a.defeats==0 and p.gold==gold,"animals do not count as thieves")
	a.blood=false
	a.age+=w.RESPAWN-.01
	w.tick()
	check(not w.positions.has(0),"still absent")
	a.age+=.02
	w.tick()
	check(w.positions.has(0),"respawn")
	var rabbit=w.positions[0]
	check(a.fruit._contact(rabbit-Vector3.RIGHT,rabbit+Vector3.RIGHT),"egg sweep")
	a.fruit.spawn(73,rabbit,Vector3.ZERO)
	a.fruit._explode(73,rabbit)
	check(not w.positions.has(0) and not burst.remains,"egg hit with blood disabled")
	var fish=w.kinds.find("fisch")
	check(w.positions.has(fish),"fish back before dam")
	a.terrain.edit(Vector3(75,-1,19),6.,true)
	w.tick()
	check(not w.positions.has(fish) and not a.terrain.voxels.in_water(0,73),"dry lake hides fish")
	var rim=a.ground(104.,104.)
	a._place_player(p,rim)
	check(a.can_build(1,1,rim)=="","digging in the outer meadow")
	print("WILDLIFE failures ",failures)
	quit(1 if failures else 0)
