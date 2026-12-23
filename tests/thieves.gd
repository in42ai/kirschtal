extends SceneTree
## Exercise the imported rigs, including on a headless test runner.

var failures=0

func check(ok,label):
	if not ok:
		printerr("FAIL  ",label)
		failures+=1

func _initialize():
	run.call_deferred()

# Bends the leg the way the shader does and returns its lowest point above the ground.
func sole(node,leg:MeshInstance3D,side:String) -> float:
	var arrays=leg.mesh.surface_get_arrays(0)
	var poses={}
	for joint in ["knee","foot","toe"]: poses[1+poses.size()]=node.mimic.slots[joint+side][2]
	var low=INF
	for i in range(0,arrays[Mesh.ARRAY_VERTEX].size(),3):
		var v:Vector3=arrays[Mesh.ARRAY_VERTEX][i]
		for layer in [Mesh.ARRAY_CUSTOM0,Mesh.ARRAY_CUSTOM1,Mesh.ARRAY_CUSTOM2]:
			var held=arrays[layer].slice(i*4,i*4+4)
			if held[3]<1.: continue
			var pose:Vector4=poses[int(held[3])]
			var pivot=Vector3(held[0],held[1],held[2])
			v=pivot+(v-pivot).rotated(Vector3.RIGHT,pose.x*fposmod(held[3],1.)/.96)
		low=minf(low,(leg.transform*v).y)
	return low

func pose(e,joint:String) -> Vector4: return e.node.mimic.slots[joint][2]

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
			if frame%7==3: check(absf(minf(sole(n,n.left,"_l"),sole(n,n.right,"_r")))<.035,"one boot on the ground")
		flap=maxf(flap,absf(flyer.node.left.rotation.z))
	check(steps[0]>steps[1] and steps[1]>.2,"lighter runner takes longer strides")
	check(flap>.35 and is_equal_approx(flyer.node.left.rotation.z,-flyer.node.right.rotation.z),"lid wings flap")
	for frame in 50: a.render(dt,1)
	check(absf(runner.node.left.rotation.x)<.001,"no walking in place")
	for e in a.enemies.values():
		check(["lid_l","lid_r","under","gaze","pupil"].all(func(joint): return e.node.mimic.slots.has(joint)),"living eyes of "+a.THIEVES[e.kind])
	var calm=pose(runner,"jaw").x
	runner.hp-=5
	for frame in 15: a.render(dt,1)
	check(pose(runner,"lid_l").x>.8 and pose(runner,"jaw").x>calm+.1 and pose(runner,"mouth_l").x>0.,"a hit thief squeezes his eyes shut and cries out")
	for frame in 90: a.render(dt,1)
	check(pose(runner,"mouth_l").x<0.,"grins again soon")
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
