extends SceneTree

const Arena=preload("res://arena.gd")
var checks=0

func check(passed,message):
	if not passed:
		printerr("FAIL  ",message)
		quit(1)
		return false
	checks+=1
	return true

func _initialize():
	call_deferred("run")

func run():
	var a=Arena.new()
	root.add_child(a)
	a.setup(870,0,{1:false},1,true)
	await physics_frame
	await physics_frame
	for entry in a.ENTRY:
		var route=a.routes.path(a.ground(entry.x,entry.y))
		print("Lane ",entry," steps ",route.size()," ends ",route[-1])
		if not check(route[-1].length()<1.,"closed entrance"): return
	var over=a.routes.step(a.Map.BRIDGE)
	var under=a.routes.step(Vector3(a.Map.BRIDGE.x,1.7,a.Map.BRIDGE.z))
	if not check(over.y>8 and under.y<3,"bridge layers"): return
	var p=a.roster[1]
	p.at=Vector3(10,-19,4)
	p.body.position=p.at
	a.walk(p,1./60)
	if not check(p.at.y < -18.5,"deep caves are playable"): return
	p.at=Vector3(10,a.BOTTOM-2.,4)
	p.body.position=p.at
	p.body.velocity=Vector3.DOWN*48
	p.earth=7.
	p.hp=63
	a.walk(p,1./60)
	if not check(p.at.y>=0. and p.at.length()<4.25 and p.at==p.body.position and p.at==p.server_at,"return to picnic area"): return
	if not check(p.body.velocity==Vector3.ZERO and p.hp==63 and p.earth==7. and p.gold==140,"stop falling without losing inventory or healing"): return
	for step in 30:
		a.walk(p,1./60)
		await physics_frame
	if not check(p.body.is_on_floor() and absf(p.at.y)<.1,"land on the protected lawn"): return
	p.earth=0.
	p.hp=100
	var at=a.ground(8,3)
	a.act(1,1,at)
	if not check(p.earth>0 and a.ground(8,3).y<at.y-1,"dig"): return
	p.cool=0
	a.act(1,2,a.ground(6,8))
	if not check(a.ground(6,8).y>1,"mound"): return
	p.cool=0
	a.act(1,3,a.ground(-6,0))
	if not check(p.gold==100,"build price"): return
	p.cool=0
	a.act(1,10,a.ground(-6,0))
	if not check(p.gold==60,"upgrade"): return
	p.cool=0
	a.act(1,11,a.ground(-6,0))
	if not check(p.gold==108,"sell"): return
	a.act(1,99,Vector3.ZERO)
	if not check(p.gold==108,"invalid action"): return
	a.prepare(1)
	a.begin()
	a.waiting=1
	a.rebuild()
	for i in 3600:
		a.tick(1./60)
		if a.hp<a.START_HP: break
	if not check(a.hp<a.START_HP,"runner reaches bowl"): return
	var near_id=a.put("muehle",a.ground(6,0),0.,1)
	var far_id=a.put("gelee",a.ground(9,0),0.,1)
	p.cool=0.
	a.act(1,11,Vector3(9,2,0))
	if not check(a.props.has(near_id) and not a.props.has(far_id),"sell targeted tower only"): return
	a.erase(near_id)
	var broom=a.put("besen",a.ground(6,0),0.,1)
	a.announce(["arrive",91,2,Vector3(8,3,0),50])
	a.announce(["arrive",92,0,Vector3(8,0,0),50])
	a._fire(.1)
	if not check(a.enemies[91].hp==50 and a.projectiles.size()==1,"broom winds up before hitting"): return
	a.age+=.2
	a._fly_projectiles()
	if not check(a.enemies[91].hp==50,"shot in flight deals no damage"): return
	a.age+=.5
	a._fly_projectiles()
	if not check(a.enemies[91].hp<50 and a.enemies[92].hp==50,"broom affects flyers only"): return
	a.erase(broom)
	a.announce(["roll",Vector3(0,0,6)])
	for i in 90: a._roll(1./60)
	if not check(a.pit.at.z>7,"pit retains forward momentum"): return
	a.announce(["earth",a.bridge_landings()[1],2.,false])
	if not check(not a.props.has(a.bridge_id),"undermined bridge collapses"): return
	print("PLAY_OK ",checks)
	quit()
