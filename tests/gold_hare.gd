extends SceneTree
## Fleeing, rare appearances and host-only rewards on both projectile paths.
const Arena=preload("res://arena.gd")
var failures=0

func check(ok,label):
	if not ok:
		push_error(label)
		failures+=1

func _initialize():
	run.call_deferred()

func run():
	var a=Arena.new()
	root.add_child(a)
	a.setup(8751,0,{1:false,2:false},1,true)
	var w=a.wildlife
	var player=a.roster[1]
	var other=a.roster[2]
	var start_gold=player.gold
	await physics_frame
	var id=w.kinds.find("hase")
	var origin=w.positions[id]
	var far=w.kinds.find("baer")
	var old=w.paths[far]
	# A missed shot at close range sends the rabbit away from the shooter.
	a._place_player(player,origin-Vector3.BACK*3.)
	a.fruit._seed(1,player,Vector3.UP)
	var dash=w.paths[id]
	check(dash.has("flee") and dash.goal.y>dash.origin.y,"flee away from muzzle")
	check(w.paths[far]==old,"distant animals stay calm")
	a.age+=.25
	w.tick()
	a.fruit._seed(1,player,Vector3.UP)
	check(w.paths[id]==dash,"automatic fire does not restart escape")
	a.age=dash.end
	w.tick()
	check(not w.paths[id].has("flee") and w.positions[id].distance_to(origin)>1.,"settle after escape")
	var fish=w.kinds.find("fisch")
	var at=w.positions[fish]
	w.scare(at+Vector3.LEFT*18.+Vector3.UP,at+Vector3.RIGHT*18.+Vector3.UP)
	check(w.paths[fish].has("flee"),"near miss scatters fish")
	var bird=a.birds.positions[0]
	w.scare(bird,bird)
	check(a.birds.alert.has(0),"nearby bird climbs")
	a.age+=5.
	a.birds.tick(0.)
	check(a.birds.alert.is_empty(),"return to orbit")
	var gold=w.gold_id
	check(not w.positions.has(gold),"rare hare absent at start")
	a.age=w.paths[gold].return_at
	w.tick()
	check(w.positions.has(gold),"golden hare visits")
	a.age=w.gold_until+.01
	w.tick()
	check(not w.positions.has(gold) and player.gold==start_gold,"timeout gives no reward")
	a.age=w.paths[gold].return_at
	w.tick()
	at=w.positions[gold]
	a._place_player(player,at+Vector3.UP*.3)
	a.blood=true
	a.fruit._seed(1,player,Vector3.DOWN)
	check(player.impact and player.gold==start_gold+w.GOLD_BONUS and other.gold==start_gold,"seed rewards shooter")
	check(not w.positions.has(gold) and w.paths[gold].return_at>a.age+60.,"long absence after hit")
	if a.show_visuals: check(a.birds.burst.pieces.has("goldhase"),"golden fragments")
	a.blood=false
	a.age=w.paths[gold].return_at
	w.tick()
	at=w.positions[gold]
	other.slot=a.fruit.EGG
	other.tap=Vector3.BACK
	a.fruit.fire(2,other)
	a.fruit._explode(a.fruit.serial,at)
	check(other.gold==start_gold+w.GOLD_BONUS and player.gold==other.gold,"egg rewards only its owner")
	check(a.defeats==0,"no effect on the wave")
	print("GOLD_HARE failures ",failures)
	quit(1 if failures else 0)
