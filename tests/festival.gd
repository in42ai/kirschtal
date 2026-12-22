extends SceneTree
# One round, including actions which must be validated on the host.
var failures=0

func _initialize():
	run.call_deferred()

func check(ok,message):
	if not ok:
		push_error(message)
		failures+=1

func run():
	var game=preload("res://main.tscn").instantiate()
	root.add_child(game)
	seed(8751)
	game.solo()
	game.set_physics_process(false)
	var a=game.mine
	var p=a.roster[1]
	var fair=a.fair
	check(a.cleared==0 and a.wave==1 and fair.buried.size()==8,"Endless game with buried loot")
	var at=fair.buried.values()[0]+Vector3.UP*.48
	a.sculpt(p,at,a.DIG,false)
	fair.excavate(p,at,a.DIG)
	check(p.gold==170,"Digging the same chest twice only pays once")
	for i in [0,2,5]: game.sync.choose(i)
	check(p.gold==72 and p.worn==Vector3i(1,3,6),"Hat, cape and weapon equipped")
	game.sync.choose(5)
	check(p.worn.z==0,"Return to cherry pistol")
	game.sync.choose(5)
	check(p.worn.z==6 and p.gold==72,"Never pay twice")
	p.gold=0
	for i in [-1,1,6,8]: game.sync.choose(i)
	check(p.worn==Vector3i(1,3,6) and p.gold==0,"Insufficient funds and invalid item ids")
	p.gold=96
	for i in [6,7]:
		game.sync.choose(i)
		check(p.worn==Vector3i(1,3,i+1),"Switch gun without disturbing clothes")
	check(p.gold==0 and p.owned & 128,"Fourth weapon unlock")
	game.sync.choose(5)
	check(p.worn.z==6 and p.gold==0,"Switch back free of charge")
	a.prepare(5)
	game.sync.choose(3,5)
	check(p.next_bonus==5 and fair.offers(p).is_empty(),"No early gifts")
	var dog=a.guard
	a.announce(["arrive",111,0,Vector3(0,0,4),400])
	dog.rage=100.
	dog.tick(.02)
	check(dog.phase==dog.CHASE and dog.rage==0. and dog.ends==a.age+10.,"Charge begins")
	for i in 20:
		a.age+=.02
		dog.tick(.02)
	check(a.enemies[111].hp==275 and a.enemies[111].flight.y>0.,"Dog hits once and throws the thief")
	a._hit(111,999,Vector3.ZERO)
	var before=dog.at
	for i in 94:
		a.age+=.1
		dog.tick(.1)
	check(dog.phase==dog.CHASE and dog.at.distance_to(before)>.1,"Keeps patrolling for ten seconds")
	for i in 16:
		a.age+=.1
		dog.tick(.1)
	check(dog.phase==dog.NAP and dog.at==dog.HOME,"Runs home and rests")
	a.age+=5.1
	dog.tick(.1)
	check(dog.phase==dog.WATCH,"Wakes up")
	a.prepare(6)
	check(fair.offers(p).is_empty(),"Starting early never grants an unfinished milestone")
	a.cleared=5
	var choices=fair.offers(p)
	check(choices.size()==3 and choices==fair.offers(p),"Three reproducible upgrades")
	for i in fair.PERKS.size():
		if not i in choices: game.sync.choose(i,5)
	check(p.next_bonus==5,"Reject unoffered upgrades")
	game.sync.choose(choices[0],5)
	game.sync.choose(choices[1],5)
	check(p.next_bonus==10 and p.perks[choices[0]]==1 and p.perks[choices[1]]==0,"Only one upgrade")
	a.prepare(9)
	game.building=false
	game._progress(.01)
	check(game.state=="play" and game.building and a.wave==10 and a.wave_size(10)>a.wave_size(9),"Wave ten follows wave nine")
	check(a.cleared==9 and fair.offers(p).is_empty(),"Next choice waits for the next boss")
	a.begin()
	var tokens=p.gold
	for i in 5: a._spawn()
	check(a.enemies.values()[-1].kind==a.Thieves.BOSS,"Wave ten introduces Tante")
	var tower=a.next_uid
	a.announce(["put",a.TOWERS[0],a.ground(8,3),1,tower])
	a.announce(["boost",tower])
	a.announce(["boost",tower,2])
	a.announce(["arrive",112,0,a.ground(7,3),13])
	a._hit(112,60,Vector3.ZERO,tower)
	var report=a.report()
	check(report[2]==413 and report[3][0].kills==1 and report[3][0].damage==13,"Tower ranking and effective damage")
	for i in a.waiting:
		var id=200+10*i
		a.announce(["arrive",id,a.Thieves.SLIME if i%9==0 else 0,a.ground(0,30),20])
		a._hit(id,20,Vector3.ZERO)
	# Shields stop most of a frontal hit.
	for e in a.enemies.values(): a._hit(e.uid,e.hp*4,Vector3.ZERO)
	check(a.enemies.is_empty() and p.gold==tokens+a.BOUNTY,"A whole wave pays its bounty once, slime children pay nothing")
	a.hp=0
	game._progress(.01)
	check(game.state=="end","Endless game ends on defeat")
	game.replay()
	check(game.mine.cleared==0 and game.mine.wave==1 and game.mine.roster[1].owned==0,"Fresh endless rematch")
	# When the next wave is called early the old column must keep its own bounty.
	a=game.mine
	p=a.roster[1]
	fair=a.fair
	var start=p.gold
	for number in [1,2]:
		a.prepare(number)
		a.begin()
		while a.waiting>0: a._spawn()
	while not a.enemies.is_empty():
		var enemy=a.enemies.values()[0]
		a._hit(enemy.uid,enemy.hp*4.,Vector3.ZERO)
	check(p.gold==start+a.ALLOWANCE+2*a.BOUNTY,"Overlapping waves each pay their full bounty")
	for milestone in range(5,106,5):
		a.cleared=milestone
		var offers=fair.offers(p)
		check(offers.size()==3,"Three choices every five cleared waves")
		if p.perks[4]==2: check(not offers.has(4),"No third harvest")
		game.sync.choose(4 if offers.has(4) else offers[0],milestone)
		check(p.next_bonus==milestone+5,"Recurring reward consumed once")
	start=p.gold
	a.prepare(106)
	check(p.perks[4]==2 and p.gold==start+a.ALLOWANCE+20,"Harvest adds at most 20 per wave")
	game.leave()
	await process_frame
	print("FESTIVAL failures ",failures)
	quit(1 if failures else 0)
