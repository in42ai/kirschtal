extends SceneTree

func _initialize():
	call_deferred("run")

func check(passed,message):
	if passed: return true
	printerr("FAIL  ",message)
	quit(1)
	return false

func run():
	var game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	game.local_party()
	game.set_mode(true)
	game.set_bots(14)
	game.launch()
	game.set_physics_process(false)
	var a=game.mine
	if not check(a.roster.size()==8 and game.arenas[1].roster.size()==8,"offline 8+8"): return
	await physics_frame
	await physics_frame
	var p=a.roster[1]
	p.at=Vector3(26,.25,33)
	p.body.position=p.at
	for i in 120:
		a.walk(p,1./60)
		await physics_frame
	if not check(absf(p.at.y+2.23)<.12,"float to surface %s"%p.at): return
	p.move=Vector3.DOWN
	for i in 65:
		a.walk(p,1./60)
		await physics_frame
	if not check(p.at.y<-5 and p.at.y>-6.2,"dive to lakebed %s"%p.at): return
	if not check(a.can_build(1,3,a.ground(26,33))=="Fundament unter Wasser","submerged towers"): return
	p.move=Vector3.UP
	for i in 90:
		a.walk(p,1./60)
		await physics_frame
	if not check(p.at.y>-2.4,"surface %s"%p.at): return
	p.move=Vector3.LEFT
	for i in 250:
		a.walk(p,1./60)
		await physics_frame
	if not check(p.at.x<10 and not a.swimming(p.at),"leave lake %s"%p.at): return
	var buildings=0
	for uid in a.props.keys():
		var obj=a.props[uid]
		if obj.kind not in ["haus","backstube","hausblau","hausrosa","scheune","markt","muhlhaus","glockenturm","aussicht"]: continue
		p.at=obj.at+Vector3.BACK*7.
		# The centre is now empty. Aim at three actual load-bearing corners.
		for corner in ["S_NE","S_SE","S_SW"]:
			var hit=obj.body.transform*obj.parts[corner].form.bounds.get_center()
			for i in 3:
				p.cool=0.
				a.act(1,0,hit)
			if not check(not obj.parts.has(corner),"unbroken post "+obj.kind+" "+corner): return
		if not check(not a.props.has(uid),"intact "+obj.kind): return
		buildings+=1
	if not check(buildings==11,"building count"): return
	game.leave()
	await process_frame
	print("LAKE_OK swim, dive, walk ashore, ",buildings," building collapses, local 8v8")
	quit()
