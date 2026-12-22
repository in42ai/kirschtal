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
	for weapon in [0,5,6,7,8]:
		p.worn.z=weapon
		Avatar.dress(p.art,p.worn,p.index)
		var name="Kirsche" if not weapon else a.fair.ITEMS[weapon-1]
		for fp in [false,true]:
			p.art.visible=not fp
			step(1)
			var gear=view.hands if fp else torso.get_node("Werkzeug")
			var arm=gear.get_node("HandR")
			var gun=arm.get_node(name)
			check(gun.visible,"Weapon visible in each view")
			var flash=gear.get_node("Funke")
			for egg in [false,true]:
				var barrel=gun.get_node(name+("Ei" if egg else "Lauf"))
				var idle=gun.get_node(name+("Lauf" if egg else "Ei"))
				var rest=barrel.position
				var fixed=idle.transform
				p.yaw+=.27
				var start=Avatar.fire(p,egg)
				if not fp: check(is_equal_approx(angle_difference(p.art.rotation.y,p.yaw+PI),0.),"Muzzle follows the new aim")
				check(start.is_equal_approx(a.to_local(barrel.global_position)),"Shots start at the correct muzzle")
				step(1)
				check(arm.rotation.x>0. and barrel.position.z>rest.z and idle.transform==fixed,"Independent recoil")
				check(flash.visible and flash.global_position.distance_to(barrel.global_position)<.001,"Flash follows muzzle")
				step(18)
				check(not flash.visible and barrel.position==rest and is_zero_approx(arm.rotation.x),"Gun returns to rest")
	# Switching cameras mid-recoil should not replay an old shot on return.
	Avatar.fire(p,false)
	step(1)
	p.art.show()
	view.update(.016,0,true,false)
	Avatar.fire(p,true)
	Avatar.animate(p,.016,a.age)
	p.art.hide()
	step(1)
	check(not view.hands.get_node("Funke").visible and not torso.get_node("Werkzeug/Funke").visible,"Camera switch clears hidden flashes")
	p.art.show()
	p.art.rotation.y=0.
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
