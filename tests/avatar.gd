extends SceneTree

const Avatar=preload("res://avatar.gd")
var a=preload("res://arena.gd").new()
var view=Avatar.new()
var p
var failures=0

func _initialize():
	call_deferred("run")

func check(ok,label):
	if not ok:
		push_error(label)
		failures+=1

func step(ticks,motion=Vector3.ZERO):
	for i in ticks:
		a.age+=1./60.
		p.body.position+=motion/60.
		a.fruit.fire(1,p)
		Avatar.animate(p,1./60.,a.age)
		view.update(1./60.,p.slot,false,p.shooting)

func run():
	root.add_child(a)
	a._add_player(1,false,0,Vector3.ZERO)
	p=a.roster[1]
	var camera=Camera3D.new()
	a.add_child(camera)
	camera.add_child(view)
	view.setup(a,p)
	var torso=p.art.get_node("Oberkoerper")
	var arms=[torso.get_node("Werkzeug/HandR"),view.hands.get_node("HandR")]
	for slot in Avatar.TOOLS.size():
		p.slot=slot
		step(1)
		for arm in arms:
			for tool in arm.get_children():
				check(tool.visible==(tool.name==Avatar.TOOLS[slot]),"Selected tool follows the hand")
	p.slot=0
	a.act(1,0,Vector3.BACK)
	step(5)
	for arm in arms: check(arm.rotation.x<-.1,"Picker swings in both views")
	step(20)
	for arm in arms: check(is_zero_approx(arm.rotation.x),"Arm returns to rest")
	step(9,Vector3.BACK*7.5)
	var left=p.art.get_node("Hose/BeinL")
	var right=p.art.get_node("Hose/BeinR")
	check(absf(left.rotation.x)>.3 and is_equal_approx(left.rotation.x,-right.rotation.x),"Alternating steps")
	check(absf(torso.rotation.y)>.05,"Torso follows stride")
	step(60)
	check(absf(left.rotation.x)<.001 and absf(torso.rotation.y)<.001,"Stops with the player")
	p.art.rotation.x=1.1
	step(1)
	var kick=left.rotation.x
	step(8)
	check(not view.boots.visible and absf(left.rotation.x-kick)>.1,"Swimmer kicks without first-person boots")
	check(camera.transform==Transform3D.IDENTITY,"Hand motion keeps the camera still")
	a.terrain.free()
	a.free()
	print("Avatar animation failures ",failures)
	quit(1 if failures else 0)
