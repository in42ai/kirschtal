extends SceneTree

var failures=0
var a
var p
var events=[]

func _initialize():
	call_deferred("run")

func check(pass_test,label):
	if not pass_test:
		printerr("FAIL  ",label)
		failures+=1

func aim(at):
	p.trigger=(p.at+a.fruit.EYE).direction_to(at)

func step(ticks):
	for i in ticks: a.tick(1./60)

func release():
	p.trigger=Vector3.ZERO
	step(17)

func run():
	a=preload("res://arena.gd").new()
	root.add_child(a)
	a.position.x=340
	a.setup(181,1,{1:false},1,true)
	a.event_sent.connect(func(data): events.append(data))
	p=a.roster[1]
	await physics_frame
	await physics_frame
	step(24)
	var start=p.gold
	aim(a.birds.positions[0])
	step(1)
	check(a.birds.positions.size()==5 and a.birds.away.has(0),"bird hit in offset world")
	release()
	a.announce(["arrive",23,0,a.ground(8,5.6),48])
	var stone=a.put("stein",a.ground(4,5.6))
	await physics_frame
	aim(a.enemies[23].at+Vector3.UP)
	step(1)
	check(a.props[stone].hp<110 and a.enemies[23].hp==48,"scenery blocks seeds")
	a.erase(stone)
	await physics_frame
	var pulse=p.pulse
	for i in 28:
		if a.enemies.has(23): aim(a.enemies[23].at+Vector3.UP)
		step(1)
	check(a.defeats==1 and p.pulse-pulse==7,"continuous seeds at 15 Hz")
	release()
	p.down=1.
	aim(Vector3.RIGHT*8)
	step(5)
	check(p.pulse==pulse+7 and not p.shooting,"no shots when down")
	p.down=0.
	var at=a.ground(3.5,5.6)
	var before=a.dirt_revision
	aim(at)
	step(1)
	check(a.dirt_revision==before+1 and p.earth>0 and a.ground(at.x,at.z).y<at.y-.3,"small seed crater harvests soil")
	release()
	for i in 2:
		aim(a.ground(-3.,4.+i*2.))
		step(1)
		release()
	a.act(1,1,a.ground(-7,6))
	release()
	var stored=p.earth
	var raised=a.ground(3.,8.)
	a.act(1,2,raised)
	step(1)
	check(p.earth<stored and p.earth>=0 and a.ground(3.,8.).y>raised.y+.3,"shovel fill uses the soil budget")
	release()
	stored=p.earth
	p.earth=0.
	before=a.dirt_revision
	a.act(1,2,a.ground(2.,9.))
	step(1)
	check(a.dirt_revision==before,"no free soil")
	p.earth=stored
	release()
	check(p.slot==0,"gun is equipped by default")
	p.alt=true
	var target=a.ground(0,12.)
	aim(target)
	a.announce(["arrive",25,0,a.ground(0,13),48])
	a.announce(["arrive",26,0,a.ground(1.7,13),48])
	pulse=p.pulse
	step(18)
	var egg=a.fruit.eggs[1].body
	check(egg.position.z>7.5 and egg.position.y>p.at.y+a.fruit.EYE.y+1.,"egg arcs above the shooter")
	step(54)
	check(a.enemies.is_empty() and a.fruit.eggs.is_empty() and a.defeats==3,"contact and area damage")
	var splats=events.filter(func(e): return e[0]=="splat")
	if splats.size()==1:
		var center=splats[0][2]
		check(center.z>9 and center.z<13 and a.terrain.height_at(center.x,center.z)<center.y-.8,"egg dent at contact")
	else: check(false,"single contact explosion")
	# Switch weapons and aim over a stone in map view while the secondary trigger is held.
	p.worn.z=a.fruit.MELON
	a.put("stein",a.ground(0,9.))
	await physics_frame
	target=a.ground(0,16.)
	aim(target)
	p.aim_distance=target.distance_to(p.at+a.fruit.EYE)
	step(48)
	check(a.fruit.serial==1 and p.pulse==pulse,"shared two-second cooldown with no primary shots")
	step(1)
	check(a.fruit.serial==2 and a.fruit.eggs.size()==1,"held secondary trigger fires after cooldown")
	release()
	step(80)
	splats=events.filter(func(e): return e[0]=="splat")
	check(splats.size()==2 and splats[1][2].distance_to(target)<.6,"map throw lands on target beyond low cover")
	step(740)
	check(a.fruit.eggs.is_empty() and a.birds.positions.size()==6,"no lingering eggs and bird returns")
	check(p.gold==start and a.pit_ready,"fruit uses neither gold nor cherry pit")
	gun_checks()
	print("FRUIT failures ",failures)
	quit(1 if failures else 0)

func gun_checks():
	var guns=a.fruit
	p.alt=false
	p.aim_distance=0.
	var eye=p.at+guns.EYE
	# All rounds encounter the same row. The lemon must stop at the third thief.
	for i in 4:
		a.announce(["arrive",60+i,0,eye+Vector3.RIGHT*(2.+2.*i)-Vector3.UP*.94,400])
	p.worn.z=guns.LEMON
	guns._seed(1,p,Vector3.RIGHT)
	for i in 4:
		check(a.enemies[60+i].hp==(365 if i<3 else 400),"lemon piercing limit")
	a.birds.positions[0]=eye+Vector3.RIGHT*3.
	guns._seed(1,p,Vector3.RIGHT)
	check(a.enemies[60].hp==330 and a.enemies[61].hp==365 and a.birds.away.has(0),"hit thief before bird")
	p.worn.z=guns.BERRY
	guns._seed(1,p,Vector3.RIGHT)
	check(a.enemies[60].slow>1. and a.enemies[61].slow==0.,"sticky berry effect")
	p.worn.z=guns.MELON
	var hp=a.enemies[60].hp
	guns._seed(1,p,Vector3.RIGHT)
	check(hp-a.enemies[60].hp==7*14,"all seven seeds connect at short range")
	var pulse=p.pulse
	p.worn.z=guns.MINIGUN
	p.trigger=Vector3.RIGHT
	for i in 60:
		a.age+=1./60.
		guns.fire(1,p)
	check(p.pulse==pulse+20,"minigun cadence")
