extends SceneTree
## Exercise the imported rigs, including on a headless test runner.

var failures=0

func check(ok,label):
	if not ok:
		printerr("FAIL  ",label)
		failures+=1

func _initialize():
	run.call_deferred()

func run():
	var a=preload("res://arena.gd").new()
	root.add_child(a)
	a.add_child(a.terrain)
	a.is_host=true
	for i in a.THIEVES.size():
		a.apply_event(["arrive",i,i,Vector3(i*3,0,-12),a.LIFE[i]])
	var runner=a.enemies[0]
	var shield=a.enemies[1]
	var flyer=a.enemies[2]
	var medic=a.enemies[3]
	var boss=a.enemies[4]
	var dt=1./60.
	var steps=[0.,0.]
	var flap=0.
	for frame in 60:
		for e in a.enemies.values(): e.at.z+=dt*a.SPEED[e.kind]
		a.render(dt,1)
		for i in 2:
			var n=a.enemies[i].node
			steps[i]=maxf(steps[i],absf(n.left.rotation.x))
			check(is_equal_approx(n.left.rotation.x,-n.right.rotation.x),"opposite steps")
			var left=(n.left.transform*n.left.get_aabb()).position.y
			var right=(n.right.transform*n.right.get_aabb()).position.y
			check(is_zero_approx(minf(left,right)),"one boot on the ground")
		flap=maxf(flap,absf(flyer.node.left.rotation.z))
	check(steps[0]>steps[1] and steps[1]>.2,"lighter runner takes longer strides")
	check(flap>.35 and is_equal_approx(flyer.node.left.rotation.z,-flyer.node.right.rotation.z),"lid wings flap")
	for frame in 50: a.render(dt,1)
	check(absf(runner.node.left.rotation.x)<.001,"no walking in place")
	var at=runner.at
	runner.cool=1.2
	shield.hp-=10
	medic.skill=.01
	boss.rush=3.
	a.render(dt,1)
	check(runner.node.arm.rotation.x>.8 and runner.at==at,"swing without moving the hitbox")
	check(shield.node.body.rotation.x<-.1,"recoil on damage")
	check(medic.node.arm.rotation.z<-.5,"raise staff for healing")
	check(boss.node.body.rotation.x<-.1,"brace for charge")
	boss.rush=1.
	a.render(dt,1)
	check(boss.node.body.rotation.x>.2 and boss.node.scale.is_equal_approx(Vector3.ONE*1.15),"charge keeps boss size")
	a.is_host=false
	runner.at=Vector3(0,0,-2)
	runner.cool=1.1
	a.render(dt,1)
	check(runner.node.arm.rotation.x>.8,"guest sees attacks at the bowl")
	for kind in a.THIEVES:
		var model=a.model(kind)
		check(model.get_child_count()==4 and model.has_node("Werkzeug"),"unchanged parts for debris")
		model.free()
	a.free()
	print("THIEVES failures ",failures)
	quit(1 if failures else 0)
