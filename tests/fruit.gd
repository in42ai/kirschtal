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
	var stored=p.earth
	p.fill=true
	var raised=a.ground(3.,8.)
	aim(raised)
	step(1)
	check(p.earth<stored and p.earth>=0 and a.ground(3.,8.).y>raised.y+.3,"fill uses the soil budget")
	release()
	stored=p.earth
	p.earth=0.
	before=a.dirt_revision
	aim(a.ground(2.,9.))
	step(1)
	check(a.dirt_revision==before,"no free soil")
	p.earth=stored
	release()
	p.fill=false
	p.slot=9
	p.trigger=Vector3.BACK
	a.announce(["arrive",25,0,a.ground(0,13),48])
	a.announce(["arrive",26,0,a.ground(1.7,13),48])
	step(8)
	check(a.fruit.eggs.size()==1 and a.fruit.eggs[1].body.position.z>7.5,"egg rolls forward")
	step(20)
	check(a.enemies.is_empty() and a.fruit.eggs.is_empty() and a.defeats==3,"contact and area damage")
	var splats=events.filter(func(e): return e[0]=="splat")
	if splats.size()==1:
		var center=splats[0][2]
		check(center.z>9 and center.z<13 and a.terrain.height_at(center.x,center.z)<center.y-.8,"egg dent at contact")
	else: check(false,"single contact explosion")
	step(18)
	check(a.fruit.serial==2 and a.fruit.eggs.size()==1,"unlimited eggs with cooldown")
	release()
	step(740)
	check(a.fruit.eggs.is_empty() and a.birds.positions.size()==6,"fuse expires and bird returns")
	check(p.gold==start and a.pit_ready,"fruit uses neither gold nor cherry pit")
	print("FRUIT failures ",failures)
	quit(1 if failures else 0)
