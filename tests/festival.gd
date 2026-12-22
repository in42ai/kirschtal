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
	game.solo(true)
	game.set_physics_process(false)
	var a=game.mine
	var p=a.roster[1]
	var fair=a.fair
	check(a.endless and a.wave==1 and fair.buried.size()==8,"Endless game with buried loot")
	var at=fair.buried.values()[0]+Vector3.UP*.48
	a.sculpt(p,at,a.DIG,false)
	fair.excavate(p,at,a.DIG)
	check(p.gold==170,"Digging the same chest twice only pays once")
	for i in [0,2,5]: game.sync.choose(i)
	check(p.gold==72 and p.worn==Vector3i(1,3,6),"Hat, cape and weapon equipped")
	game.sync.choose(5)
	check(p.worn.z==0,"Unequip axe")
	game.sync.choose(5)
	check(p.worn.z==6 and p.gold==72,"Never pay twice")
	p.gold=0
	for i in [-1,1,6]: game.sync.choose(i)
	check(p.worn==Vector3i(1,3,6) and p.gold==0,"Insufficient funds and invalid item ids")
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
	a.begin()
	var tokens=p.gold
	for i in 5: a._spawn()
	check(a.enemies.values()[-1].kind==a.Thieves.KING,"Next giant guaranteed")
	var tower=a.next_uid
	a.announce(["put",a.TOWERS[4],a.ground(8,3),1,tower])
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
	check(game.mine.endless and game.mine.wave==1 and game.mine.roster[1].owned==0,"Fresh endless rematch")
	game.leave()
	await process_frame
	print("FESTIVAL failures ",failures)
	quit(1 if failures else 0)
